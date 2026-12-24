"""Receiver check: plan questions about a handoff, take answers, decide pass or fail.

Pure. The random generator is passed in (use ``random.SystemRandom()`` in the service).
No function needs the clock. All wrong options, and the follow-up of every question,
are fixed when the check is built, so answering needs neither the view nor a generator.

A service stores the records of ``records(state)`` as rows and rebuilds the state with
``restore(rows)``.
"""

import re
import unicodedata
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone, tzinfo
from functools import lru_cache
from random import Random
from typing import Callable, Iterable, List, Optional, Sequence, Tuple

from app.domain import check_pools as pools
from app.domain.types import (
    ALLERGY, CONTINGENCY, HAS_ALLERGIES, MEDICATION, NONE_KNOWN, STABLE, UNKNOWN, UNSTABLE,
    WATCHER, FactView, HandoffView, TaskView,
)

PENDING_TEST = "PENDING_TEST"
ILLNESS_SEVERITY = "ILLNESS_SEVERITY"
ALLERGY_STATUS = "ALLERGY_STATUS"
DEADLINE = "DEADLINE"
HIGH_RISK_KINDS = (ALLERGY, MEDICATION, CONTINGENCY, PENDING_TEST)
ALWAYS_KINDS = (ILLNESS_SEVERITY, ALLERGY_STATUS, DEADLINE)

NOT_SURE = "I am not sure"
NOT_RECORDED = "Not recorded"

ACTION_LABELS = {"START": "Start", "STOP": "Stop", "INCREASE": "Increase dose",
                 "DECREASE": "Decrease dose", "HOLD": "Hold"}
SEVERITY_LABELS = {STABLE: "Stable", WATCHER: "Watcher", UNSTABLE: "Unstable"}
ALLERGY_SEVERITY_LABELS = {"MILD": "Mild", "MODERATE": "Moderate", "SEVERE": "Severe"}
PRIORITY_LABELS = {"LOW": "Low", "MEDIUM": "Medium", "HIGH": "High", "CRITICAL": "Critical"}
ALLERGY_STATUS_LABELS = {NONE_KNOWN: "No known allergies", HAS_ALLERGIES: "Allergies recorded",
                         UNKNOWN: "Allergy status unknown"}
_ASSESSMENT_PENDING = "Allergy testing pending"
_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


class CheckError(Exception):
    """A rejected answer or an unusable set of records."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class AskableFact:
    ref: str  # "facts[<id>]", "items[<id>]" or a handoff field name
    kind: str


@dataclass(frozen=True)
class Option:
    id: str
    text: str


@dataclass(frozen=True)
class Question:
    id: str
    fact_ref: str
    kind: str
    field: str
    prompt: str
    options: Tuple[Option, ...]
    correct_option_id: str
    source_line: str
    is_follow_up: bool = False
    selected_option_id: Optional[str] = None
    follow_up: Optional["Question"] = None

    @property
    def answered(self) -> bool:
        return self.selected_option_id is not None

    @property
    def is_correct(self) -> Optional[bool]:
        return self.selected_option_id == self.correct_option_id if self.answered else None

    @property
    def correct_text(self) -> str:
        return next(o.text for o in self.options if o.id == self.correct_option_id)


@dataclass(frozen=True)
class CheckState:
    questions: Tuple[Question, ...]  # the planned (first) questions, in asking order


@dataclass(frozen=True)
class AnswerOutcome:
    correct: bool
    source_line: Optional[str]  # only after a wrong answer


@dataclass(frozen=True)
class Result:
    passed: bool
    asked: int
    first_correct: int


# ---------------------------------------------------------------- text

def _clean(value) -> str:
    """One line of text; empty if there is nothing comparable in it."""
    if value is None:
        return ""
    text = " ".join(str(value).split())
    return text if normalise(text) else ""


@lru_cache(maxsize=8192)  # the pools are compared against every handoff
def normalise(text: str) -> str:
    """Lower-case words and numbers only, so "500mg" equals "500 MG."."""
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    tokens = re.findall(r"\d+(?:\.\d+)?|[^\W\d_]+|[%<>+&]", text)
    return " ".join(
        (t.rstrip("0").rstrip(".") if "." in t else t) for t in tokens)


def contains(haystack: str, needle: str) -> bool:
    """Whole-token containment: "5 mg" is not in "25 mg"."""
    needle = normalise(needle)
    return bool(needle) and f" {needle} " in f" {normalise(haystack)} "


_DOSE = re.compile(r"^(\d+(?:\.\d+)?)(\s*)(mg|mcg|micrograms?|µg|μg|g|units?|ml|mmol|puffs?|tablets?)$",
                   re.IGNORECASE)
_UNITS = {"microgram": "mcg", "micrograms": "mcg", "µg": "mcg", "μg": "mcg", "unit": "units",
          "puff": "puffs", "tablet": "tablets"}
_MASS = {"g": 1000.0, "mg": 1.0, "mcg": 0.001}


def parse_dose(text: str):
    """(amount, spacing, unit as written, unit) or None."""
    match = _DOSE.match(re.sub(r"(?<=\d),(?=\d{3})", "", text.strip()))
    if not match:
        return None
    unit = match.group(3).lower()
    return float(match.group(1)), match.group(2), match.group(3), _UNITS.get(unit, unit)


def _dose_key(amount: float, unit: str):
    if unit in _MASS:
        return "mass", round(amount * _MASS[unit], 6)
    return unit, round(amount, 6)


def _alias_table(groups, spellings) -> dict:
    table = {normalise(word): index for index, group in enumerate(groups) for word in group}
    for spelling, shorthand in spellings.items():
        table[normalise(spelling)] = table[normalise(shorthand)]
    return table


_ROUTE_INDEX = _alias_table(pools.ROUTES, pools.ROUTE_SPELLINGS)
_FREQUENCY_INDEX = _alias_table(pools.FREQUENCIES, pools.FREQUENCY_SPELLINGS)


_CONCEPT_WORDS = tuple(tuple(f" {normalise(w)} " for w in group) for group in pools.CONCEPT_GROUPS)


def _concepts(text: str) -> set:
    haystack = f" {normalise(text)} "
    return {index for index, group in enumerate(_CONCEPT_WORDS)
            if any(word in haystack for word in group)}


def _words(text: str) -> set:
    return {w for w in normalise(text).split()
            if len(w) > 2 and w.isalpha() and w not in pools.STOPWORDS}


def _local(value: datetime, zone: tzinfo) -> datetime:
    """A naive UTC time as an aware time in ``zone``; in UTC if the zone cannot hold it."""
    aware = value.replace(tzinfo=timezone.utc)
    try:
        return aware.astimezone(zone)
    except (OverflowError, ValueError):
        return aware


def format_datetime(value: datetime, zone: tzinfo = timezone.utc) -> str:
    """"25 Dec 2026, 10:41 UTC+05:30", or "... UTC" when the offset is zero.

    ``value`` is naive UTC. The web app writes times the same way.
    """
    local = _local(value, zone)
    minutes = int(local.utcoffset().total_seconds() / 60)
    offset = ""
    if minutes:
        hours, rest = divmod(abs(minutes), 60)
        offset = f"{'-' if minutes < 0 else '+'}{hours:02d}:{rest:02d}"
    return f"{_format_date(local)}, {local:%H:%M} UTC{offset}"


def _zone_name(zone: tzinfo) -> str:
    name = getattr(zone, "key", "UTC")
    return name if name == "UTC" else f"{name} time"


def _format_date(value: datetime) -> str:
    return f"{value.day} {_MONTHS[value.month - 1]} {value.year}"


# ---------------------------------------------------------------- the view

def _value(fact: FactView, key: str) -> str:
    return _clean(fact.payload.get(key))


def _action(fact: FactView) -> str:
    return ACTION_LABELS.get(_value(fact, "action"), "")


def _facts(view: HandoffView, kind: str) -> List[FactView]:
    required = {MEDICATION: ("drug",), ALLERGY: ("substance",),
                CONTINGENCY: ("condition", "action")}[kind]
    found = [f for f in view.facts if f.kind == kind and all(_value(f, k) for k in required)]
    if kind == MEDICATION:
        found = [f for f in found if _action(f)]
    return found


def _pending_tests(view: HandoffView) -> List[TaskView]:
    return [t for t in view.tasks
            if t.item_type == "LAB_TEST" and not t.done and _clean(t.title)]


def budget(view: HandoffView) -> int:
    if view.illness_severity == UNSTABLE or view.priority == "CRITICAL":
        return 4
    return 3 if view.illness_severity == WATCHER else 2


def askable_facts(view: HandoffView) -> List[AskableFact]:
    facts = [AskableFact(f"facts[{f.id}]", kind)
             for kind in (ALLERGY, MEDICATION, CONTINGENCY) for f in _facts(view, kind)]
    facts += [AskableFact(f"items[{t.id}]", PENDING_TEST) for t in _pending_tests(view)]
    facts += [AskableFact("illness_severity", ILLNESS_SEVERITY),
              AskableFact("allergy_status", ALLERGY_STATUS),
              AskableFact("follow_up_deadline", DEADLINE)]
    return list({f.ref: f for f in facts}.values())


def _find(view: HandoffView, ref: str):
    if ref.startswith("facts["):
        return next(f for f in view.facts if f"facts[{f.id}]" == ref)
    if ref.startswith("items["):
        return next(t for t in view.tasks if f"items[{t.id}]" == ref)
    return None


def source_line(view: HandoffView, fact_ref: str, field: str = "",
                zone: tzinfo = timezone.utc) -> str:
    """The one rendering of a fact. The web app's wording must match it.

    ``field`` only matters for ``illness_severity``, where "priority" has its own line.
    """
    if fact_ref == "illness_severity":
        if field == "priority":
            return f"Priority: {PRIORITY_LABELS.get(view.priority, view.priority)}"
        return f"Illness severity: {SEVERITY_LABELS.get(view.illness_severity, NOT_RECORDED)}"
    if fact_ref == "allergy_status":
        status = ALLERGY_STATUS_LABELS.get(view.allergy_status, ALLERGY_STATUS_LABELS[UNKNOWN])
        return f"Allergy status: {status}; allergies listed: {_allergy_count(view)}"
    if fact_ref == "follow_up_deadline":
        due = view.follow_up_deadline
        return f"Follow-up deadline: {format_datetime(due, zone) if due else NOT_RECORDED}"
    record = _find(view, fact_ref)
    if isinstance(record, TaskView):
        due = format_datetime(record.due_date, zone) if record.due_date else NOT_RECORDED
        owner = _clean(record.owner_label) or NOT_RECORDED
        return f"Pending test: {_clean(record.title)}; due: {due}; owner: {owner}"
    if record.kind == MEDICATION:
        parts = [f"Medication: {_action(record)} {_value(record, 'drug')}"]
        parts += [_value(record, k) for k in ("dose", "route", "frequency") if _value(record, k)]
        line = ", ".join(parts)
        reason = _value(record, "reason")
        return f"{line}; reason: {reason}" if reason else line
    if record.kind == ALLERGY:
        line = f"Allergy: {_value(record, 'substance')}"
        if _value(record, "reaction"):
            line += f"; reaction: {_value(record, 'reaction')}"
        severity = ALLERGY_SEVERITY_LABELS.get(_value(record, "severity"))
        return f"{line}; severity: {severity}" if severity else line
    return f"Contingency: if {_value(record, 'condition')}, then {_value(record, 'action')}"


def _allergy_count(view: HandoffView) -> str:
    count = len(_facts(view, ALLERGY))
    return "None" if count == 0 else (str(count) if count < 3 else "3 or more")


def _blob(view: HandoffView) -> str:
    """Every piece of free text the receiver can read in this handoff."""
    parts = [view.summary, view.medication_notes, view.pending_test_notes, view.additional_notes]
    for fact in view.facts:
        parts += [str(v) for v in fact.payload.values() if v is not None]
    for task in view.tasks:
        parts += [task.title, task.description]
    return " | ".join(p for p in parts if p)


# ---------------------------------------------------------------- wrong options

def _match_case(candidate: str, correct: str) -> str:
    if correct[:1].islower():
        return " ".join(w if sum(c.isupper() for c in w) > 1 or w == "C" else w.lower()
                        for w in candidate.split())
    if correct[:1].isupper():
        return candidate[:1].upper() + candidate[1:]
    return candidate


def _style(text: str) -> tuple:
    return (bool(re.search(r"[<>=/+,;()&?]", text)),
            bool(re.search(r"\b[A-Z]{2,4}s?\b", text)),
            min(len(text.split()), 7) // 2)


def _pick(rng: Random, candidates: Sequence[str], correct: str,
          nearest: int = 8) -> Optional[List[str]]:
    """Three candidates among those written most like the right answer."""
    if len(candidates) < 3:
        return None
    shape = _style(correct)

    def distance(candidate):
        other = _style(candidate)
        return (2 * (other[0] != shape[0]) + 2 * (other[1] != shape[1])
                + abs(other[2] - shape[2]), abs(len(candidate) - len(correct)))

    return rng.sample(sorted(candidates, key=distance)[:nearest], 3)


def _from_pool(rng: Random, pool: Sequence[str], correct: str, blob: str,
               related: Iterable[str] = (), nearest: int = 8) -> Optional[List[str]]:
    """Pool entries that nothing in the handoff could make true."""
    concepts = _concepts(blob) | _concepts(correct)
    words = _words(blob) | _words(correct)
    for text in related:
        words |= _words(text)
    usable = [c for c in pool
              if not contains(blob, c) and normalise(c) != normalise(correct)
              and not contains(correct, c) and not contains(c, correct)
              and not (_concepts(c) & concepts) and not (_words(c) & words)]
    chosen = _pick(rng, usable, correct, nearest)
    return None if chosen is None else [_match_case(c, correct) for c in chosen]


def _number(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")


def _wrong_doses(rng: Random, correct: str, true_doses: Sequence[str],
                 blob: str) -> Optional[List[str]]:
    parsed = parse_dose(correct)
    if parsed is None or not 0.001 <= parsed[0] <= 1e6:
        return None
    amount, space, written, unit = parsed
    taken = {_dose_key(amount, unit)}
    for text in true_doses:
        other = parse_dose(text)
        if other:
            taken.add(_dose_key(other[0], other[3]))
    for number, found in re.findall(r"(\d+(?:\.\d+)?)\s*(mg|mcg|g|units|ml|mmol)\b", blob,
                                    re.IGNORECASE):
        taken.add(_dose_key(float(number), found.lower()))

    def usable(values):
        return [v for v in values
                if _number(v) != "0" and _dose_key(v, unit) not in taken]

    values = usable(v for v in pools.DOSE_LADDERS[unit] if amount / 8 <= v <= amount * 8)
    if len(values) < 3:
        values = usable(amount * f for f in (0.25, 0.5, 1.5, 2, 3, 4, 5, 6, 8, 10))
    lower = sorted(v for v in values if v < amount)
    higher = sorted(v for v in values if v > amount)
    ranks = [k for k in range(4) if k <= len(lower) and 3 - k <= len(higher)]
    if not ranks:
        return None
    k = rng.choice(ranks)  # four neighbouring strengths
    chosen = lower[len(lower) - k:] + higher[:3 - k]
    return [f"{_number(v)}{space}{_inflect(written, unit, v)}" for v in chosen]


def _inflect(written: str, unit: str, amount: float) -> str:
    """"1 tablet", "2 tablets": the unit must not give the right answer away."""
    if unit not in ("tablets", "puffs", "units"):
        return written
    word = unit[:-1] if amount == 1 else unit
    if written.isupper():
        return word.upper()
    return word.capitalize() if written[:1].isupper() else word


_THRESHOLD = re.compile(r"(?<![\w./:-])\d+(?:\.\d+)?(?![\w:-]|\.\d)")


def _wrong_numbers(rng: Random, correct: str, blob: str,
                   related: Sequence[str]) -> Optional[List[str]]:
    """The same sentence with another number, when it holds exactly one threshold or amount."""
    found = list(_THRESHOLD.finditer(correct))
    if len(found) != 1:
        return None
    start, end = found[0].span()
    text = found[0].group()
    value = float(text)
    rest = correct[end:]
    if not 0 < value <= 1e6 or (value == 1 and re.match(r"\s*[A-Za-z]", rest)):  # "1 unit"
        return None
    if value >= 1000 and not re.match(r"\s*(ml|mg|mcg|g|l|units?)\b", rest):  # a phone number
        return None
    over = re.match(r"/(\d+)", correct[end:])
    top = float(over.group(1)) if over else (
        100.0 if re.match(r"\s*(%|percent)", rest) else None)
    if re.search(r"\bgcs\b", correct, re.IGNORECASE):
        top = 15.0
    decimals = len(text.partition(".")[2])
    temperature = 34 <= value <= 43 and re.search(r"temp|fever|degree|\d\s*c\b", correct,
                                                  re.IGNORECASE)
    if decimals:
        steps = [0.5, 1.0]
    elif temperature:
        steps = [1]
    else:  # the roundest step the value sits on, so that no option looks rounder than it
        band = next(b for limit, b in ((12, (1,)), (30, (2, 5)), (60, (2, 5, 10)),
                                       (150, (2, 5, 10)), (400, (10, 25, 50)),
                                       (1e7, (50, 100, 500))) if value <= limit)
        steps = [max((s for s in band if value % s == 0), default=1)]
    ranks = rng.sample(range(4), 4)
    for rank in ranks:
        for step in rng.sample(steps, len(steps)):
            values = [value + step * (i - rank) for i in range(4) if i != rank]
            if any(v <= 0 or (top is not None and v > top) for v in values):
                continue
            texts = [f"{correct[:start]}{v:.{decimals}f}{correct[end:]}" for v in values]
            if not any(contains(blob, t) or any(contains(r, t) for r in related)
                       for t in texts):
                return texts
    return None


def _wrong_coded(rng: Random, table: dict, groups, correct: str,
                 true_values: Sequence[str], blob: str) -> Optional[List[str]]:
    """Route and frequency: only asked for recognised values, answered in the same style."""
    index = table.get(normalise(correct))
    if index is None:
        return None
    style = 0 if len(correct) <= 4 else 1
    taken = {table.get(normalise(v)) for v in true_values} | {index}
    if table is _FREQUENCY_INDEX:  # q8h is three times daily; at night is once daily
        for pair in (("TDS", "q8h"), ("QDS", "q6h"), ("OD", "ON")):
            both = {table[normalise(v)] for v in pair}
            if both & taken:
                taken |= both
    usable = [group[style] for i, group in enumerate(groups)
              if i not in taken and not any(contains(blob, word) for word in group)]
    chosen = _pick(rng, usable, correct)
    return None if chosen is None else [_match_case(c, correct) for c in chosen]


def _shift(base: datetime, delta: timedelta) -> Optional[datetime]:
    try:
        return base + delta
    except OverflowError:
        return None


def _minute(value: datetime) -> datetime:
    return value.replace(second=0, microsecond=0)


def _wrong_times(rng: Random, base: datetime, steps: Sequence[timedelta], render,
                 true_values: Sequence[datetime] = (),
                 key=_minute) -> Optional[List[str]]:
    """Four evenly spaced values with the right one at a random place, so all fit alike.

    Values are compared by ``key``, never as written: which ones are offered must not
    depend on the zone they are written in.
    """
    taken = {key(v) for v in true_values} | {key(base)}
    ranks = rng.sample(range(4), 4)
    steps = rng.sample(list(steps), len(steps))
    for rank in ranks:
        for step in steps:
            values = [_shift(base, step * (i - rank)) for i in range(4) if i != rank]
            if any(v is None for v in values):
                continue
            if not taken & {key(v) for v in values}:
                return [render(v) for v in values]
    return None


# every pair differs by at least 2 hours
_HOUR_STEPS = tuple(timedelta(hours=h) for h in (2, 3, 4, 6))
# never one day apart: the reader's local date must not be among the wrong ones
_DAY_STEPS = tuple(timedelta(days=d) for d in (2, 3, 4))


# ---------------------------------------------------------------- questions

def _fields(view: HandoffView, fact: AskableFact) -> List[str]:
    if fact.kind == ILLNESS_SEVERITY:
        return ["severity", "priority"]
    if fact.kind == ALLERGY_STATUS:
        return ["status", "count"]
    if fact.kind == DEADLINE:
        return ["due", "date"]
    if fact.kind == MEDICATION:
        return ["drug", "action", "dose", "route", "frequency"]
    if fact.kind == ALLERGY:
        return ["substance", "reaction", "severity"]
    if fact.kind == CONTINGENCY:
        return ["condition", "action"]
    if view.receiver_id and _find(view, fact.ref).owner_id == view.receiver_id:
        return ["title", "due_date"]  # they took it themselves after an earlier accept
    return ["title", "due_date", "owner"]


def _draft(view: HandoffView, fact: AskableFact, field: str, rng: Random, blob: str,
           zone: tzinfo):
    """(prompt, correct text, three wrong texts), or None if this cannot be asked."""
    if fact.kind == ILLNESS_SEVERITY:
        if field == "priority":
            correct = PRIORITY_LABELS.get(view.priority)
            if not correct:
                return None
            return ("Which priority is this handoff marked with?", correct,
                    [v for v in PRIORITY_LABELS.values() if v != correct])
        correct = SEVERITY_LABELS.get(view.illness_severity, NOT_RECORDED)
        options = list(SEVERITY_LABELS.values())
        if correct == NOT_RECORDED:
            wrong = options
        else:
            extra = [e for e in pools.EXTRA_SEVERITIES
                     if e != PRIORITY_LABELS.get(view.priority)]
            wrong = [v for v in options if v != correct] + [rng.choice(extra)]
        return "How ill is this patient marked as being?", correct, wrong

    if fact.kind == ALLERGY_STATUS:
        if field == "count":
            correct = _allergy_count(view)
            return ("How many allergies are listed for this patient?", correct,
                    [v for v in ("None", "1", "2", "3 or more") if v != correct])
        correct = ALLERGY_STATUS_LABELS.get(view.allergy_status, ALLERGY_STATUS_LABELS[UNKNOWN])
        return ("What is this patient's allergy status?", correct,
                [v for v in (*ALLERGY_STATUS_LABELS.values(), _ASSESSMENT_PENDING)
                 if v != correct])

    if fact.kind == DEADLINE:
        due = view.follow_up_deadline
        # the zone by name: the offset on the day would hint at which side of a clock
        # change the answer is
        prompt = ("When is the follow-up deadline?" if field == "due"
                  else f"On which date ({_zone_name(zone)}) does the follow-up fall due?")
        if due is None:
            wrong = (["Within 6 hours", "Within 12 hours", "Within 24 hours"] if field == "due"
                     else ["Today", "Tomorrow", "In 2 days"])
            return prompt, NOT_RECORDED, wrong
        if field == "due":
            render, steps, key = (lambda v: format_datetime(v, zone)), _HOUR_STEPS, _minute
        else:  # whole days on the local calendar, so that a clock change cannot uneven them
            due = _local(due, zone).replace(tzinfo=None)
            render, steps, key = _format_date, _DAY_STEPS, datetime.date
        wrong = _wrong_times(rng, due, steps, render, key=key)
        return None if wrong is None else (prompt, render(due), wrong)

    record = _find(view, fact.ref)
    if fact.kind == PENDING_TEST:
        title = _clean(record.title)
        same = [t for t in view.tasks if normalise(t.title or "") == normalise(title)]
        if field == "title":
            wrong = _from_pool(rng, pools.TESTS, title, blob)
            return None if wrong is None else (
                "Which of these tests is still pending?", title, wrong)
        if field == "due_date":
            if record.due_date is None:
                return None
            wrong = _wrong_times(rng, record.due_date, _HOUR_STEPS,
                                 lambda v: format_datetime(v, zone),
                                 [t.due_date for t in same if t.due_date])
            return None if wrong is None else (
                f"When is the pending test \"{title}\" due?",
                format_datetime(record.due_date, zone), wrong)
        owner = _clean(record.owner_label)
        if not owner:
            return None
        taken = {normalise(owner)} | {normalise(t.owner_label or "") for t in same}
        others = {}
        for label in map(_clean, view.staff_labels):
            if label and normalise(label) not in taken:
                others.setdefault(normalise(label), label)
        wrong = _pick(rng, list(others.values()), owner)
        return None if wrong is None else (
            f"Who owns the pending test \"{title}\"?", owner, wrong)

    peers = _facts(view, fact.kind)
    correct = _action(record) if (fact.kind, field) == (MEDICATION, "action") \
        else _value(record, field)

    if fact.kind == MEDICATION:
        drug = _value(record, "drug")
        same = [f for f in peers if normalise(_value(f, "drug")) == normalise(drug)]
        if field != "drug" and len({normalise(_action(f) if field == "action"
                                              else _value(f, field)) for f in same}) > 1:
            return None
        parsed = parse_dose(correct) if field == "dose" else None
        if parsed and 0.001 <= parsed[0] <= 1e6:  # "05 mg", "5.0 mg", "1,000 mg"
            correct = f"{_number(parsed[0])}{parsed[1]}{parsed[2]}"
        stopped = _action(record) in ("Stop", "Hold")
        if field == "drug":
            phrase = {"Start": "to be started", "Stop": "to be stopped",
                      "Increase dose": "to have its dose increased",
                      "Decrease dose": "to have its dose decreased",
                      "Hold": "to be held"}[_action(record)]
            wrong = _from_pool(rng, pools.DRUGS, correct, blob)
            prompt = f"Which medication is {phrase}?"
        elif field == "action":
            true = {_action(f) for f in same}
            wrong = rng.sample([v for v in ACTION_LABELS.values() if v not in true], 3) \
                if len(ACTION_LABELS) - len(true) >= 3 else None
            prompt = f"What is the planned change for {drug}?"
        elif not correct:
            return None
        elif field == "dose":
            wrong = _wrong_doses(rng, correct, [_value(f, "dose") for f in same], blob)
            prompt = f"What dose of {drug} is written?"
        else:
            table, groups = ((_ROUTE_INDEX, pools.ROUTES) if field == "route"
                             else (_FREQUENCY_INDEX, pools.FREQUENCIES))
            wrong = _wrong_coded(rng, table, groups, correct,
                                 [_value(f, field) for f in same], blob)
            if stopped:  # nothing is to be given: ask what is written
                prompt = (f"Which route is written for {drug}?" if field == "route"
                          else f"What frequency is written for {drug}?")
            else:
                prompt = (f"By which route is {drug} to be given?" if field == "route"
                          else f"How often is {drug} to be given?")
    elif fact.kind == ALLERGY:
        substance = _value(record, "substance")
        if field == "substance":
            # wide, so that a short word is not always among short foods
            wrong = _from_pool(rng, pools.ALLERGENS, correct, blob, nearest=24)
            prompt = "Which of these is recorded as an allergy for this patient?"
        elif field == "reaction":
            if not correct:
                return None
            wrong = _from_pool(rng, pools.REACTIONS, correct, blob)
            prompt = f"What reaction is recorded for the {substance} allergy?"
        else:
            correct = ALLERGY_SEVERITY_LABELS.get(correct, NOT_RECORDED)
            same = {ALLERGY_SEVERITY_LABELS.get(_value(f, "severity"), NOT_RECORDED)
                    for f in peers
                    if normalise(_value(f, "substance")) == normalise(substance)}
            options = (*ALLERGY_SEVERITY_LABELS.values(), NOT_RECORDED)
            wrong = [v for v in options if v != correct] if len(same) == 1 else None
            prompt = f"What severity is recorded for the {substance} allergy?"
    else:
        related = [_value(f, field) for f in peers]
        if field == "condition":
            wrong = (_wrong_numbers(rng, correct, blob, related)
                     or _from_pool(rng, pools.CONDITIONS, correct, blob, related))
            prompt = (f"In the contingency plan, which situation is written for this step: "
                      f"\"{_value(record, 'action')}\"?")
        else:
            wrong = (_wrong_numbers(rng, correct, blob, related)
                     or _from_pool(rng, pools.ACTIONS, correct, blob, related))
            prompt = (f"In the contingency plan, what should be done if "
                      f"\"{_value(record, 'condition')}\"?")
    return None if wrong is None else (prompt, correct, wrong)


def _new_id(rng: Random) -> str:
    return f"{rng.getrandbits(64):016x}"


# the generator that chooses the wrong options of one (fact_ref, field)
OptionRng = Callable[[str, str], Random]


def _build(view, fact, field, rng, blob, option_rng: Optional[OptionRng] = None,
           is_follow_up=False, zone: tzinfo = timezone.utc) -> Optional[Question]:
    draft = _draft(view, fact, field, option_rng(fact.ref, field) if option_rng else rng, blob,
                   zone)
    if draft is None:
        return None
    prompt, correct, wrong = draft
    correct, *wrong = [t.rstrip(". ") or t for t in (correct, *wrong)]  # a full stop stands out
    if len({normalise(t) for t in (correct, *wrong, NOT_SURE)}) != 5:
        return None
    options = [Option(_new_id(rng), text) for text in (correct, *wrong)]
    correct_id = options[0].id
    rng.shuffle(options)
    options.append(Option(_new_id(rng), NOT_SURE))
    return Question(
        id=_new_id(rng), fact_ref=fact.ref, kind=fact.kind, field=field, prompt=prompt,
        options=tuple(options), correct_option_id=correct_id,
        source_line=source_line(view, fact.ref, field, zone), is_follow_up=is_follow_up)


# the fields whose wrong options may come from a pool, while the true one is free wording
_POOLED = {
    (MEDICATION, "drug"): pools.DRUGS,
    (ALLERGY, "substance"): pools.ALLERGENS,
    (ALLERGY, "reaction"): pools.REACTIONS,
    (CONTINGENCY, "condition"): pools.CONDITIONS,
    (CONTINGENCY, "action"): pools.ACTIONS,
    (PENDING_TEST, "title"): pools.TESTS,
}


@lru_cache(maxsize=None)
def _pool_texts(kind: str, field: str) -> frozenset:
    return frozenset(map(normalise, _POOLED.get((kind, field), ())))


def _stands_out(question: Question) -> bool:
    """The right answer is the only option that is not in the pool, so whoever knows the
    pools can pick it without having read the handoff."""
    pool = _pool_texts(question.kind, question.field)
    return (normalise(question.correct_text) not in pool
            and all(normalise(o.text) in pool for o in question.options
                    if o.id != question.correct_option_id and o.text != NOT_SURE))


# ---------------------------------------------------------------- planning

def _shown_by_prompt(question: Question) -> str:
    """The prompt, plus what its wording implies."""
    if question.kind == MEDICATION and question.field == "drug":
        phrases = {"started": "Start", "stopped": "Stop", "increased": "Increase dose",
                   "decreased": "Decrease dose", "held": "Hold"}
        for word, label in phrases.items():
            if question.prompt.endswith(f"{word}?"):
                return f"{question.prompt} | {label}"
    return question.prompt


def shown_text(questions: Iterable, view: Optional[HandoffView] = None,
               zone: tzinfo = timezone.utc) -> str:
    """What a receiver has read by being asked these: each prompt, and the source line of
    each one answered wrongly. Takes anything with the fields of a stored question.

    With ``view`` those lines are also written in ``zone``, so that a time read in an
    earlier check's zone is still known as read.
    """
    parts = []
    for question in questions:
        parts.append(_shown_by_prompt(question))
        if question.is_correct is False:
            parts.append(question.source_line)
            if view is not None:
                parts.append(source_line(view, question.fact_ref, question.field, zone))
    return " | ".join(parts)


def _gives_away(question: Question, other: Question) -> bool:
    return contains(_shown_by_prompt(question), other.correct_text)


def _compatible(new: Question, chosen: Sequence[Question]) -> bool:
    if _gives_away(new, new):
        return False
    for old in chosen:
        # an allergy question says that there are allergies
        if {new.kind, old.kind} == {ALLERGY, ALLERGY_STATUS}:
            return False
        if new.prompt == old.prompt or _gives_away(new, old) or _gives_away(old, new):
            return False
    return True


def _source_lines_safe(new: Question, chosen: Sequence[Question]) -> bool:
    """A line shown after a miss should not answer a question still to come."""
    return not any(contains(old.source_line, new.correct_text) for old in chosen)


def _ordered(facts: Sequence[AskableFact], asked: dict, rng: Random) -> List[AskableFact]:
    """High-risk first, one of each kind first, unasked before asked, otherwise random."""
    shuffled = list(facts)
    rng.shuffle(shuffled)
    kinds = list(HIGH_RISK_KINDS + ALWAYS_KINDS)
    rng.shuffle(kinds)
    # asked only when there is no allergy to ask about, so "none" is nearly always right
    kinds.sort(key=lambda k: k == ALLERGY_STATUS)
    shuffled.sort(key=lambda f: asked.get(f.ref, 0))
    seen: dict = {}
    keys = {}
    for fact in shuffled:
        turn = seen[fact.kind] = seen.get(fact.kind, -1) + 1
        high = fact.kind in HIGH_RISK_KINDS
        keys[fact.ref] = (0 if high else 1, turn if high else 0,
                          asked.get(fact.ref, 0), kinds.index(fact.kind))
    return sorted(shuffled, key=lambda f: keys[f.ref])


# fields a receiver can often answer unread: the budget shows the severity, the sender owns new
# tasks, and a drug's route is mostly ordinary clinical knowledge
_WEAK_FIELDS = {(ILLNESS_SEVERITY, "severity"), (PENDING_TEST, "owner"), (MEDICATION, "route")}


def _field_order(view, fact, asked_fields: dict, rng: Random) -> List[str]:
    fields = _fields(view, fact)
    rng.shuffle(fields)
    return sorted(fields, key=lambda f: asked_fields.get((fact.ref, f), 0))


def build_check(view: HandoffView, rng: Random,
                history: Iterable[Tuple[str, str]] = (),
                option_rng: Optional[OptionRng] = None,
                shown: str = "",
                zone: tzinfo = timezone.utc) -> Tuple[Question, ...]:
    """The planned questions, each carrying its follow-up (or None).

    ``history``: (fact_ref, field) pairs already asked on this content.
    ``option_rng``: a fresh, repeatable generator per question, so that every check offers
    the same texts for it. Without it the right answer is the one that keeps coming back.
    ``shown``: what earlier checks on this content put on screen (``shown_text``). A
    question it already answers is asked only when the budget cannot be filled otherwise.
    """
    def burnt(question: Question) -> bool:
        return bool(shown) and contains(shown, question.correct_text)

    spent: List[Question] = []
    asked_fields: dict = {}
    asked: dict = {}
    for ref, field in history:
        asked_fields[(ref, field)] = asked_fields.get((ref, field), 0) + 1
        asked[ref] = asked.get(ref, 0) + 1
    blob = _blob(view)
    ordered = _ordered(askable_facts(view), asked, rng)
    limit = budget(view)
    chosen: List[Question] = []
    for fact in ordered:
        if len(chosen) >= limit:
            break
        fallback = telling = None
        for field in sorted(_field_order(view, fact, asked_fields, rng),
                            key=lambda f: (asked_fields.get((fact.ref, f), 0),
                                           (fact.kind, f) in _WEAK_FIELDS)):
            question = _build(view, fact, field, rng, blob, option_rng, zone=zone)
            if question is None or not _compatible(question, chosen):
                continue
            if burnt(question):
                spent.append(question)
                continue
            if _stands_out(question):  # only if the fact has no other question
                telling = telling or question
                continue
            if _source_lines_safe(question, chosen):
                chosen.append(question)
                break
            fallback = fallback or question
        else:
            # keep the fact in its place even if an earlier line repeats its answer
            if fallback or telling:
                chosen.append(fallback or telling)
    for question in spent:  # better a question already answered on screen than too few
        if (len(chosen) < limit and question.fact_ref not in {q.fact_ref for q in chosen}
                and _compatible(question, chosen)):
            chosen.append(question)
    if len(chosen) < 2:  # the pass rule is not defined for fewer
        raise CheckError("NOT_ENOUGH_QUESTIONS")

    facts = {f.ref: f for f in ordered}
    planned = []
    for question in chosen:
        others = [q for q in chosen if q is not question]
        options = []
        for field in _field_order(view, facts[question.fact_ref], asked_fields, rng):
            if field == question.field:
                continue
            extra = _build(view, facts[question.fact_ref], field, rng, blob, option_rng,
                           is_follow_up=True, zone=zone)
            if (extra and not _gives_away(extra, extra)
                    and not any(_gives_away(extra, q) for q in others)):
                options.append(extra)
        # best: one that does not repeat the answer just missed
        options.sort(key=lambda e: (burnt(e), _gives_away(e, question), _stands_out(e)))
        planned.append(replace(question, follow_up=options[0] if options else None))
    return tuple(planned)


# ---------------------------------------------------------------- answering

def start(view: HandoffView, rng: Random,
          history: Iterable[Tuple[str, str]] = (),
          option_rng: Optional[OptionRng] = None, shown: str = "",
          zone: tzinfo = timezone.utc) -> CheckState:
    return CheckState(build_check(view, rng, history, option_rng, shown, zone))


def records(state: CheckState) -> Tuple[Question, ...]:
    """Every question to store: the planned ones in order, then their follow-ups."""
    follow_ups = tuple(q.follow_up for q in state.questions if q.follow_up)
    return tuple(replace(q, follow_up=None) for q in state.questions) + follow_ups


def restore(stored: Iterable[Question]) -> CheckState:
    """Rebuild a state from stored records; planned ones must be in asking order."""
    stored = list(stored)
    follow_ups = {q.fact_ref: q for q in stored if q.is_follow_up}
    return CheckState(tuple(replace(q, follow_up=follow_ups.get(q.fact_ref))
                            for q in stored if not q.is_follow_up))


def next_question(state: CheckState) -> Optional[Question]:
    for question in state.questions:
        if not question.answered:
            return question
        if not question.is_correct and question.follow_up and not question.follow_up.answered:
            return question.follow_up
    return None


def answer(state: CheckState, question_id: str,
           option_id: str) -> Tuple[CheckState, AnswerOutcome]:
    """Answer the current question; anything else is rejected."""
    current = next_question(state)
    if current is None or current.id != question_id:
        raise CheckError("NOT_CURRENT_QUESTION")
    if option_id not in {o.id for o in current.options}:
        raise CheckError("UNKNOWN_OPTION")
    done = replace(current, selected_option_id=option_id)
    questions = tuple(
        done if q.id == question_id
        else replace(q, follow_up=done) if q.follow_up and q.follow_up.id == question_id
        else q
        for q in state.questions)
    correct = done.is_correct
    return CheckState(questions), AnswerOutcome(correct, None if correct else done.source_line)


def passes(asked: int, wrong: int) -> bool:
    """No first answer may be wrong, however many are asked.

    Until 24 December 2026 one of four could be: docs/DECISIONS.md, 33.
    """
    return wrong == 0


def result(state: CheckState) -> Optional[Result]:
    """None while a question is waiting. Follow-ups never count."""
    if next_question(state) is not None:
        return None
    asked = len(state.questions)
    right = sum(1 for q in state.questions if q.is_correct)
    return Result(passes(asked, asked - right), asked, right)


def history_of(state: CheckState) -> Tuple[Tuple[str, str], ...]:
    """(fact_ref, field) pairs the receiver has seen, for the next check's history.

    Includes the question on screen: reopening to look it up must not bring it straight back.
    """
    current = next_question(state)
    return tuple((q.fact_ref, q.field) for q in records(state)
                 if q.answered or (current is not None and q.id == current.id))
