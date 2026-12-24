"""Guess and restart at every miss, without ever reading the handoff. EXPLORATORY.

    python -m experiments.receiver.restart --out experiments/results [--handoffs N]

docs/DECISIONS.md (decision 21) quotes a 97.6% pass rate for this attack on a stable patient.
The simulation behind that figure was not kept, so this script replaces it with one that
can be rerun. It plays the attack on app/domain/receiver_check.py the way the service builds
a check (same wrong options every time, earlier questions and shown text passed on), under
two rules for closing a check before its end:

- old: a restart never counts. The check is void, whatever was answered.
- present: as app/domain/custody.py and the service do it. A restart after a wrong answer is
  a failed check, and after 3 failed checks no new one starts.

A check whose last question is wrong and has no follow-up ends by itself and counts as
failed under both rules. The attacker restarts at the first wrong answer.

This is one attack, not the best one, and its pass rates are no upper bound.
"""

import argparse
import json
from pathlib import Path
from random import Random

from app.domain import receiver_check as rc
from app.domain.types import STABLE
from experiments.receiver import e3
from experiments.stats import MASTER_SEED, meta, rate, show

RULES = ("old", "present")
STRATEGIES = {"guess": "guess", "guess_and_remember": "guess, then use the source lines shown"}
CHECKS = (3, 10, 20, 40, 60, 100)  # the attacker gives up after this many checks
MAX_FAILED = 3
QUOTED = 0.976


def _asked(state: rc.CheckState) -> list:
    """The questions that reached the screen, as the service records them."""
    current = rc.next_question(state)
    return [q for q in rc.records(state)
            if q.answered or (current is not None and q.id == current.id)]


def attack(view, rule: str, remember: bool, seed: str, limit: int = max(CHECKS)) -> tuple:
    """(the check that passed, counting from 1, or 0; failed checks on record)."""
    rng = Random(seed)
    memory, seen, failed = {}, [], 0

    def options(fact_ref, field):
        return Random(f"{seed}:options:{fact_ref}:{field}")

    for number in range(1, limit + 1):
        state = rc.start(view, rng, [(q.fact_ref, q.field) for q in seen], options,
                         rc.shown_text(seen))
        question = rc.next_question(state)
        while question:
            fact_ref = question.fact_ref
            lines = memory.get(fact_ref, ())
            found = [o for o in question.options[:-1]
                     if any(rc.contains(x, o.text) for x in lines)]
            choice = rng.choice(found or question.options[:-1])
            state, outcome = rc.answer(state, question.id, choice.id)
            question = rc.next_question(state)
            if not outcome.correct:
                if remember:
                    memory.setdefault(fact_ref, set()).add(outcome.source_line)
                break
        seen += _asked(state)
        result = rc.result(state)
        if result and result.passed:
            return number, failed
        # finished and not passed, or given up on after a miss
        if result or rule == "present":
            failed += 1
        if failed >= MAX_FAILED:
            break
    return 0, failed


def restart(seed: int = MASTER_SEED, handoffs: int = 500) -> dict:
    rows = []
    with e3.cached_text():
        for n in e3.SIZES:
            built = e3.build(seed, n, STABLE, handoffs)
            for strategy in STRATEGIES:
                for rule in RULES:
                    runs = [attack(h["view"], rule, strategy == "guess_and_remember",
                                   f"{seed}:restart:{strategy}:{n}:{i}")
                            for i, h in enumerate(built)]
                    rows.append({
                        "rules": rule, "strategy": strategy, "n": n, "severity": STABLE,
                        "b": len(built[0]["asked"]),
                        "passed_within": {str(k): rate(sum(0 < at <= k for at, _ in runs),
                                                       len(runs)) for k in CHECKS},
                        "failed_checks_on_record_mean": sum(f for _, f in runs) / len(runs)})
    return {"meta": meta(seed), "handoffs_per_setting": handoffs, "rows": rows}


def markdown(report: dict) -> str:
    rows = report["rows"]
    lines = ["## Guess and restart at every miss (exploratory)", "",
             "A receiver who never reads the handoff, simulated: not a finding about people. "
             "Stable patient, so 2 questions. "
             f"{report['handoffs_per_setting']} synthetic handoffs per row. Each cell is the "
             "share that had passed by the time that many checks were started, with its 95% "
             "Wilson interval. \"old\" rules: a restart never counts. \"present\" rules: a "
             "restart after a wrong answer is a failed check, at most 3.", "",
             "**This is one attack, not the best one, and these figures are no upper bound.** "
             "It gives up at the first miss, so it sees few source lines, and it never uses "
             "the 2 restarts that the present rules do not count. `docs/PLAN.md` section 4 "
             "records an attack on the present check that passes far more often.", "",
             "| rules | strategy | n | " + " | ".join(f"within {k} checks" for k in CHECKS)
             + " | failed checks on record, mean |",
             "|" + "---|" * (len(CHECKS) + 4)]
    for r in rows:
        lines.append(f"| {r['rules']} | {STRATEGIES[r['strategy']]} | {r['n']} | "
                     + " | ".join(show(r["passed_within"][str(k)]) for k in CHECKS)
                     + f" | {r['failed_checks_on_record_mean']:.2f} |")
    close = min(((r, k) for r in rows if r["rules"] == "old" for k in CHECKS),
                key=lambda x: abs(x[0]["passed_within"][str(x[1])]["rate"] - QUOTED))
    row, k = close
    lines += ["", f"docs/DECISIONS.md quotes {QUOTED:.1%} for the old rules. How many checks "
              "that simulation allowed, and what it remembered, was not recorded, and under "
              "the old rules the share tends to 1 as more checks are allowed. The nearest "
              f"cell here is {row['passed_within'][str(k)]['rate']:.1%} ({STRATEGIES[row['strategy']]}, "
              f"n = {row['n']}, within {k} checks). This is not a reproduction of the quoted "
              "figure.", ""]
    return "\n".join(lines)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=MASTER_SEED)
    parser.add_argument("--handoffs", type=int, default=500)
    args = parser.parse_args(argv)
    report = restart(args.seed, args.handoffs)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "restart.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (args.out / "restart.md").write_text(markdown(report), encoding="utf-8")
    print(f"restart: {len(report['rows'])} rows -> {args.out / 'restart.json'}")


if __name__ == "__main__":
    main()
