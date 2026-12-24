"""E1, after the fact: what does each rule contribute?

    python -m experiments.benchmark.ablation --out experiments/results

EXPLORATORY. This was written on 24 December 2026 after the official first run of E1 had been
seen and committed. It was not planned in docs/EVALUATION.md, changes no rule and no result of
that run, and is not evidence for a better gate: a gate changed because of these numbers must
be scored on new cases.

For each rule it reports the same cases scored without that rule's findings. "Chance" is the
share of CLEAN cases on which the rule fires: a rule that fires on most clean cases will also
"catch" faults in the fields it looks at, without having noticed anything.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from experiments.benchmark import gates
from experiments.benchmark.classes import TARGETED_BY
from experiments.benchmark.generator import generate
from experiments.benchmark.matching import matches
from experiments.benchmark.score import GateNotFrozen, gate_is_frozen
from experiments.stats import MASTER_SEED, meta, rate, show


def ablate(cases: list, findings: list) -> dict:
    """findings[i] are one arm's findings on cases[i]."""
    clean = [f for c, f in zip(cases, findings) if c["label"]["fault_type"] is None]
    faulty = [(c, f) for c, f in zip(cases, findings) if c["label"]["fault_type"] is not None]
    unplanned = [(c, f) for c, f in faulty if c["label"]["variant"] not in TARGETED_BY]

    def scored(drop):
        def kept(found):
            return [x for x in found if x["code"] != drop]

        def caught(rows):
            return rate(sum(any(matches(x, c) for x in kept(f)) for c, f in rows), len(rows))
        return {
            "caught": caught(faulty), "caught_no_rule_written": caught(unplanned),
            "false_warning": rate(sum(any(x["level"] == "WARN" for x in kept(f))
                                      for f in clean), len(clean)),
            "false_block": rate(sum(any(x["level"] == "BLOCK" for x in kept(f))
                                    for f in clean), len(clean))}

    fires = Counter(code for f in clean for code in {x["code"] for x in f})
    catches = Counter(code for c, f in faulty for code in {x["code"] for x in f if matches(x, c)})
    linked = Counter(code for c, f in faulty
                     for code in {x["code"] for x in f if matches(x, c, linked=True)})
    lucky = Counter(code for c, f in unplanned
                    for code in {x["code"] for x in f if matches(x, c)})
    codes = sorted({x["code"] for f in findings for x in f}, key=lambda k: (-fires[k], k))
    return {"all_rules": scored(None), "rules": {
        code: {"fires_on_clean": rate(fires[code], len(clean)), "catches": catches[code],
               "catches_linked": linked[code],
               "catches_no_rule_written": lucky[code], "without_it": scored(code)}
        for code in codes}}


def markdown(report: dict) -> str:
    lines = ["## E1, exploratory: what each rule contributes", "",
             "**Written after the official results were seen.** It explains them and is not a "
             "test of a better gate. Same cases, same frozen gate; one rule's findings are "
             "left out at a time.", "",
             "All counts of caught faults are strict matches only (the finding is on the "
             "labelled field), except the column \"with linked fields\". A rule that blocks "
             "the other end of a two-ended fault, as DRUG_ALLERGY does, can show 0 strict "
             "catches and still stop the handoff.", ""]
    for arm, title in (("new_gate", "New gate"), ("original", "Original rules")):
        whole = report["arms"][arm]["all_rules"]
        lines += [f"### {title}", "",
                  "| rule | fires on clean cases | faults caught | with linked fields | of those "
                  "caught, on variants no rule was written for | without it: caught | without "
                  "it: false warning |",
                  "|---|---|---|---|---|---|---|",
                  f"| (all rules) | - | {whole['caught']['k']} | - | "
                  f"{whole['caught_no_rule_written']['k']} | {show(whole['caught'])} | "
                  f"{show(whole['false_warning'])} |"]
        for code, row in report["arms"][arm]["rules"].items():
            lines.append(f"| {code} | {show(row['fires_on_clean'])} | {row['catches']} | "
                         f"{row.get('catches_linked', '-')} | {row['catches_no_rule_written']} | {show(row['without_it']['caught'])}"
                         f" | {show(row['without_it']['false_warning'])} |")
        lines.append("")
    return "\n".join(lines)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if not gate_is_frozen():
        raise GateNotFrozen("the gate differs from the one that was scored; nothing was run")
    cases = generate(MASTER_SEED, 200, 600)
    with gates.OriginalGate() as original:
        arms = {"new_gate": ablate(cases, [gates.new_gate(gates.blind(c)) for c in cases]),
                "original": ablate(cases, [original(gates.blind(c)) for c in cases])}
    report = {"meta": meta(MASTER_SEED), "exploratory": True, "arms": arms}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "e1_ablation.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (args.out / "e1_ablation.md").write_text(markdown(report), encoding="utf-8")
    print(f"E1 ablation -> {args.out / 'e1_ablation.md'}")


if __name__ == "__main__":
    main()
