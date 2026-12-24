"""The arms of E1. Every gate is one function: gate(case) -> findings.

A finding is a dict with
    code   what fired
    level  "BLOCK" or "WARN"
    field  where, e.g. "summary", "facts[<id>].dose", "items[<id>].due_date"; "" if nowhere
    about  optional, for a finding on a whole list: the kind of thing that is missing
To score another gate, write such a function and pass it to score.run.

The receiver, severity and so on are read from the case only. No gate sees the label:
``blind`` removes it before the call.
"""

import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from functools import lru_cache
from pathlib import Path
from random import Random
from types import ModuleType

from app.domain.receiver_check import CheckError, build_check
from experiments.benchmark.adapter import view_of, when
from experiments.stats import ROOT, git

ORIGINAL_COMMIT = "d631086"
FROZEN_GATE = "0a248c8"  # the gate of the registered test, docs/EVALUATION.md
GATE_FILE, TYPES_FILE = "app/domain/gate.py", "app/domain/types.py"
BACKEND = "healthcare-handoff-backend"


def blind(case: dict) -> dict:
    return {k: v for k, v in case.items() if k not in ("label", "shorthand")}


def finding(code, level, field, about=None) -> dict:
    found = {"code": code, "level": level, "field": field}
    if about:
        found["about"] = about
    return found


# ------------------------------------------------------------- arm 1

def no_gate(case: dict) -> list:
    return []


# ------------------------------------------------------------- arm 2

class OriginalUnavailable(RuntimeError):
    """The original code cannot be taken from git. There is deliberately no fallback."""


def original_input(case: dict) -> dict:
    """The case in the original's two tables (docs/EVALUATION.md, fairness).

    Medication facts become MEDICATION items with the reason as description, tasks become
    items of their own type (tests are LAB_TEST), the summary carries over. Allergies,
    severity and contingency plans have no place. An item's title is its reference in the
    case: no original rule reads titles, but its messages quote them, which is how a
    message is traced back to a field.
    """
    h = case["handoff"]
    items = []

    def item(ref, kind, description, owner, due):
        items.append({"id": f"i{len(items)}", "title": ref, "description": description,
                      "item_type": kind, "assigned_to": owner, "due_date": due,
                      "status": "OPEN"})

    def plain(value):
        return when(value).isoformat() if value else None

    for fact in h["facts"]:
        if fact["kind"] == "MEDICATION":
            item(f"facts[{fact['id']}]", "MEDICATION", fact["payload"].get("reason"),
                 h["sender"], None)
    for task in h["tasks"]:
        item(f"items[{task['id']}]", task["item_type"], task.get("description"),
             task.get("owner"), plain(task.get("due_date")))
    return {
        "now": plain(case["now"]),
        "handoff": {
            "id": "h", "patient_id": "p", "created_by": h["sender"],
            "assigned_to": h["receiver"], "status": "PENDING_REVIEW",
            "priority": h["priority"], "diagnosis_summary": h["summary"],
            "pending_tests": h.get("pending_test_notes"),
            "medication_changes": h.get("medication_notes"),
            "follow_up_deadline": plain(h["follow_up_deadline"]),
            "additional_notes": h.get("additional_notes")},
        "items": items}


def _text_field(ref: str) -> str:
    return f"{ref}.reason" if ref.startswith("facts[") else f"{ref}.description"


def original_findings(request: dict, answer: dict) -> list:
    """The original returns sentences. Turn each into findings with a field."""
    items = request["items"]
    unowned = [i for i in items if not i["assigned_to"]]
    found = []

    def add(code, level, field, about=None):
        found.append(finding(code, level, field, about))

    for level, messages in (("BLOCK", answer["failures"]), ("WARN", answer["warnings"])):
        for message in messages:
            quoted = re.search(r"'((?:facts|items)\[[^\]]*\])'", message)
            if message.startswith("Diagnosis summary"):
                add("SUMMARY", level, "summary")
            elif message.startswith("Follow-up deadline"):
                add("DEADLINE", level, "follow_up_deadline")
            elif message.endswith("follow-up items are unassigned"):
                for i in unowned:
                    if i["item_type"] == "FOLLOW_UP":
                        add("FOLLOW_UP_UNASSIGNED", level, f"{i['title']}.owner")
            elif message.startswith("Medication ") and quoted:
                add("RATIONALE", level, _text_field(quoted[1]))
            elif message.endswith("lab test items are missing due dates"):
                for i in items:
                    if i["item_type"] == "LAB_TEST" and not i["due_date"]:
                        add("LAB_DUE", level, f"{i['title']}.due_date")
            elif message.startswith("CRITICAL handoff"):
                for i in unowned:
                    add("CRITICAL_UNOWNED", level, f"{i['title']}.owner")
            elif message.startswith("Diagnosis contains vague language"):
                add("VAGUE", level, "summary")
            elif message.startswith("Item ") and quoted:
                add("VAGUE", level, _text_field(quoted[1]))
            elif message == "Handoff has no items":
                add("NO_ITEMS", level, "items", "TASK")
            elif message.endswith("items are still open"):
                # about no field, so it can never count as a catch
                add("ITEMS_OPEN", level, "")
            else:
                raise ValueError(f"unknown message from the original rules: {message!r}")
    return found


class OriginalGate:
    """The 7 original rules, run from a git archive of d631086 in one long-lived process."""

    def __init__(self, commit: str = ORIGINAL_COMMIT):
        self.commit = commit
        self.process = None
        self.folder = None

    def __enter__(self):
        self.folder = Path(tempfile.mkdtemp(prefix="original-"))
        try:
            archive = self.folder / "original.tar"
            try:
                git("archive", "--format=tar", "-o", str(archive), self.commit, BACKEND)
            except (OSError, subprocess.CalledProcessError) as error:
                raise OriginalUnavailable(
                    f"cannot take {BACKEND} at commit {self.commit} from git history in {ROOT}; "
                    f"arm 2 needs the real history. {getattr(error, 'stderr', error)}") from error
            source = self.folder / "source"
            with tarfile.open(archive) as tar:
                tar.extractall(source, filter="data")
            worker = Path(__file__).with_name("original_worker.py")
            self.process = subprocess.Popen(
                [sys.executable, "-I", "-B", str(worker), str(source / BACKEND)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8",
                cwd=self.folder)
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def __call__(self, case: dict) -> list:
        request = original_input(case)
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError("the original-rules process stopped; see its error above")
        return original_findings(request, json.loads(line))

    def __exit__(self, *exc):
        if self.process:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
            self.process.stdout.close()
            self.process = None
        if self.folder:
            shutil.rmtree(self.folder, ignore_errors=True)
            self.folder = None


# ------------------------------------------------------------- arms 3 and 4

_ABOUT = {"NO_CONTINGENCY": "CONTINGENCY", "STABLE_NO_CONTINGENCY": "CONTINGENCY",
          "NO_TASKS": "TASK"}


class GateNotFrozen(RuntimeError):
    """The registered gate cannot be run as it was, so nothing may be scored as if it were."""


def source_at(commit: str, path: str = GATE_FILE) -> bytes:
    """A file as committed, byte for byte."""
    done = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True)
    if done.returncode:
        raise GateNotFrozen(f"cannot read {path} at {commit}: {done.stderr.decode()}")
    return done.stdout


@lru_cache(maxsize=None)
def gate_at(commit: str) -> ModuleType:
    """app/domain/gate.py as it was at a commit. The app itself may have moved on.

    It is run on the present types.py, so that file must not have changed since.
    """
    present = (ROOT / TYPES_FILE).read_bytes().replace(b"\r\n", b"\n")
    if present != source_at(commit, TYPES_FILE).replace(b"\r\n", b"\n"):
        raise GateNotFrozen(f"{TYPES_FILE} differs from the one at {commit}; nothing was run")
    module = ModuleType(f"gate_{commit}")
    sys.modules[module.__name__] = module  # typing.NamedTuple looks its module up there
    exec(compile(source_at(commit), f"{commit}:{GATE_FILE}", "exec"), module.__dict__)
    return module


def _findings(evaluate, case: dict) -> list:
    return [finding(f.code, f.level, f.field, _ABOUT.get(f.code))
            for f in evaluate(view_of(case), when(case["now"]))]


def registered_gate(case: dict) -> list:
    """The gate that the registered test scored, whatever the app uses now."""
    return _findings(gate_at(FROZEN_GATE).evaluate, case)


def present_gate(case: dict) -> list:
    """The gate the app uses."""
    from app.domain.gate import evaluate
    return _findings(evaluate, case)


def asked_refs(case: dict, seed: int) -> set:
    """Arm 4: the facts the receiver check would ask about. A check raises no finding."""
    try:
        questions = build_check(view_of(case), Random(f"{seed}:arm4:{case['case_id']}"))
    except CheckError:
        return set()
    return {q.fact_ref for q in questions}


registered_gate_and_check = registered_gate  # same findings by design; see asked_refs


# ------------------------------------------------------------- stubs for development

def stub_original(case: dict) -> list:
    """Not a gate. Exercises the scoring code without running any real rule."""
    h = case["handoff"]
    found = [] if h["follow_up_deadline"] else [finding("STUB", "BLOCK", "follow_up_deadline")]
    return found + [finding("STUB", "WARN", f"facts[{f['id']}].reason")
                    for f in h["facts"] if f["kind"] == "MEDICATION"][:1]


def stub_new(case: dict) -> list:
    """Not a gate. See stub_original."""
    h = case["handoff"]
    found = [] if h["illness_severity"] else [finding("STUB", "BLOCK", "illness_severity")]
    if not h["tasks"]:
        found.append(finding("STUB", "WARN", "items", "TASK"))
    return found
