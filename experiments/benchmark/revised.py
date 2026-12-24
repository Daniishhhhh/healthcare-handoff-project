"""E1 again: the gate as changed after the first results, on new cases.

    python -m experiments.benchmark.revised --out experiments/results

The registered test (score.py, seed 20261224) scored the gate of commit 0a248c8. Its results
showed one rule, TASK_AFTER_DEADLINE, warning about most clean handoffs, and the owner decided
to drop it. A gate changed because of its results must not be scored on the same cases again,
so this run uses another seed, with the same sizes and measures. The seed and the expected
numbers were committed in experiments/DEVIATIONS.md (23) before the run.

This is a fresh sample, NOT an independent test: the generator, its templates and its kinds of
fault are the same, and the change was made after seeing results on them.

All gates are scored on the same cases, so their differences are not due to the sample.
"""

import argparse
import hashlib
import json
from pathlib import Path

from experiments.benchmark import gates
from experiments.benchmark.generator import generate
from experiments.benchmark.score import run
from experiments.stats import MASTER_SEED, git, meta, show

SEED = 20261225
DROPPED = "TASK_AFTER_DEADLINE"
ARMS = {"original": "original 7 rules", "registered": "gate of the registered test",
        "present": "gate the app uses now"}


class GateNotCommitted(RuntimeError):
    """The gate has uncommitted changes, so a result could not be traced to a version."""


def differs_only_by_the_dropped_rule(case: dict) -> bool:
    before = [f for f in gates.registered_gate(case) if f["code"] != DROPPED]
    return before == gates.present_gate(case)


def revised(seed: int = SEED, n_per_fault: int = 200, n_clean: int = 600) -> dict:
    if seed == MASTER_SEED:
        raise ValueError("the changed gate must not be scored on the cases that led to the change")
    files = (gates.GATE_FILE, gates.TYPES_FILE)
    if git("status", "--porcelain", "--", *files):
        raise GateNotCommitted(f"{' or '.join(files)} has uncommitted changes; nothing was run")
    cases = generate(seed, n_per_fault, n_clean)
    with gates.OriginalGate() as original:
        report = run(cases, {"original": original, "registered": gates.registered_gate,
                             "present": gates.present_gate}, seed)
    same = sum(differs_only_by_the_dropped_rule(gates.blind(c)) for c in cases)
    text = json.dumps(cases, sort_keys=True).encode()
    return {"meta": meta(seed), "present_gate_commit": git("log", "-1", "--format=%H", "--", *files),
            "registered_gate_commit": git("rev-parse", gates.FROZEN_GATE),
            "cases_sha256": hashlib.sha256(text).hexdigest(),
            "cases_where_only_the_dropped_rule_differs": same, **report}


def markdown(report: dict) -> str:
    arms = report["arms"]
    now = arms["present"]
    warned = now["clean"]["false_warning"]
    lines = ["## E1 again: the changed gate on new cases", "",
             f"The gate the app uses now (commit {report['present_gate_commit'][:7]}) is the gate "
             f"of the registered test ({report['registered_gate_commit'][:7]}) without the rule "
             f"{DROPPED}. The rule was dropped after the registered results had been seen, so "
             f"this run uses {report['cases']} new cases ({report['faulty']} faulty, "
             f"{report['clean']} clean).", "",
             "**A fresh sample, not an independent test:** the generator, its templates and its "
             "kinds of fault are the same as before. The registered result stands as it was.", "",
             "| measure | " + " | ".join(ARMS.values()) + " |", "|" + "---|" * (len(ARMS) + 1)]

    def row(label, get):
        lines.append(f"| {label} | " + " | ".join(show(get(arms[a])) for a in ARMS) + " |")

    for label, group in (("faults caught", "all"),
                         ("faults the original can represent, caught", "representable"),
                         ("faults a rule was written for, caught", "rule_written"),
                         ("faults that no rule was written for, caught", "no_rule_written")):
        row(label, lambda a, group=group: a["recall"][group]["caught"])
    row("faults caught by a block", lambda a: a["recall"]["all"]["by_block"])
    row("clean handoffs blocked", lambda a: a["clean"]["false_block"])
    row("clean handoffs with a warning", lambda a: a["clean"]["false_warning"])
    lines += ["", "| kind of fault | " + " | ".join(ARMS.values()) + " |",
              "|" + "---|" * (len(ARMS) + 1)]
    for kind in now["by_type"]:
        lines.append(f"| {kind} | " + " | ".join(
            "{k}/{n}".format(**arms[a]["by_type"][kind]["caught"]) for a in ARMS) + " |")
    same = report["cases_where_only_the_dropped_rule_differs"]
    lines += ["", f"On {same} of {report['cases']} cases the two gates differ only by that rule's "
              "warnings.", "",
              f"The registered aim of warning about fewer than 10% of clean handoffs is "
              f"{'met' if warned['rate'] < 0.1 else '**still missed**'}: {warned['k']} of "
              f"{warned['n']} ({warned['rate']:.1%}).", ""]
    return "\n".join(lines)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    report = revised()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "e1_revised.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (args.out / "e1_revised.md").write_text(markdown(report), encoding="utf-8")
    print(f"E1 revised: {report['cases']} cases -> {args.out / 'e1_revised.json'}")


if __name__ == "__main__":
    main()
