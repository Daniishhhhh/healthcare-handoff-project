"""E1: score every arm on the fault benchmark.

    python -m experiments.benchmark.score --out experiments/results     (the OFFICIAL run)
    python -m experiments.benchmark.score --dev --out <scratch folder>  (stubs, other seed)

The official run uses the frozen gate, the original rules and seed 20261224. It refuses
to start unless app/domain/gate.py and types.py are those of FROZEN_GATE. While developing
use --dev only: it runs stub gates and no real rule.
"""

import argparse
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from experiments.benchmark import gates
from experiments.benchmark.classes import NO_ORIGINAL_COLUMN, NOT_REPRESENTABLE, TARGETED_BY
from experiments.benchmark.generator import VARIANTS, generate
from experiments.benchmark.matching import matches
from experiments.stats import MASTER_SEED, ROOT, git, meta, rate, show

ARMS = ("no_gate", "original", "new_gate", "new_gate_and_check")
ARM_NAMES = {"no_gate": "1 no gate", "original": "2 original rules", "new_gate": "3 new gate",
             "new_gate_and_check": "4 new gate + check"}
DEV_SEED = 1
FROZEN_GATE = "0a248c8"
GATE_FILES = ("app/domain/gate.py", "app/domain/types.py")


def score_case(case: dict, findings: list) -> dict:
    """What one arm did on one case."""
    levels = {f["level"] for f in findings}
    result = {"blocked": "BLOCK" in levels, "warned": "WARN" in levels,
              "codes": sorted({f["code"] for f in findings})}
    if case["label"]["fault_type"] is None:
        return result
    for name, linked in (("", False), ("linked_", True)):
        matched = [f for f in findings if matches(f, case, linked)]
        hits = {f["level"] for f in matched}
        if not linked:
            result["caught_by"] = sorted({f["code"] for f in matched})
        result[name + "caught"] = bool(hits)
        result[name + "by_block"] = "BLOCK" in hits
        result[name + "by_warn_only"] = bool(hits) and "BLOCK" not in hits
    result["unrelated_block"] = not result["caught"] and result["blocked"]
    return result


def _recall(rows: list) -> dict:
    n = len(rows)
    counts = {key: rate(sum(r[field] for r in rows), n) for key, field in (
        ("caught", "caught"), ("by_block", "by_block"), ("by_warn_only", "by_warn_only"),
        ("caught_linked", "linked_caught"), ("unrelated_block", "unrelated_block"))}
    unrelated = [r for r in rows if r["unrelated_block"]]
    counts["unrelated_block_on_linked_field"] = rate(
        sum(r["linked_by_block"] for r in unrelated), len(unrelated))
    return counts


def _leading_rule(unplanned: list, clean: list) -> dict:
    """EXPLORATORY. The rule behind most catches on variants no rule was written for, how
    often it fires on clean cases, and what is still caught without it."""
    catches = Counter(code for r in unplanned for code in r["caught_by"])
    if not catches:
        return None
    code = min(catches, key=lambda c: (-catches[c], c))
    return {"code": code,
            "catches": rate(catches[code], len(unplanned)),
            "fires_on_clean": rate(sum(code in r["codes"] for r in clean), len(clean)),
            "caught_without_it": rate(sum(any(c != code for c in r["caught_by"])
                                          for r in unplanned), len(unplanned))}


def summarise(cases: list, results: list) -> dict:
    """The metrics of one arm. results[i] is score_case of cases[i]."""
    clean = [(c, r) for c, r in zip(cases, results) if c["label"]["fault_type"] is None]
    faulty = [(c["label"], r) for c, r in zip(cases, results)
              if c["label"]["fault_type"] is not None]

    def recall(keep):
        return _recall([r for label, r in faulty if keep(label)])

    by_type, by_variant, token = defaultdict(list), defaultdict(list), defaultdict(list)
    for label, r in faulty:
        by_type[label["fault_type"]].append(r)
        by_variant[f"{label['fault_type']}/{label['variant']}"].append(r)
    for case, r in clean:
        for name in case["shorthand"]:
            token[name].append(r)

    def false_rates(rows):
        return {"false_block": rate(sum(r["blocked"] for r in rows), len(rows)),
                "false_warning": rate(sum(r["warned"] for r in rows), len(rows))}

    precision, all_flagged = {}, {}
    for name, hit, flagged in (
            ("block", "by_block", lambda r: r["blocked"]),
            ("any_finding", "caught", lambda r: r["blocked"] or r["warned"])):
        true = sum(r[hit] for _, r in faulty)
        false = sum(flagged(r) for _, r in clean)
        precision[name] = rate(true, true + false)
        all_flagged[name] = rate(true, false + sum(flagged(r) for _, r in faulty))

    return {
        "recall": {
            "all": recall(lambda label: True),
            "representable": recall(lambda lb: lb["variant"] not in NOT_REPRESENTABLE),
            "representable_with_a_column": recall(
                lambda lb: lb["variant"] not in NOT_REPRESENTABLE | NO_ORIGINAL_COLUMN),
            "no_rule_written": recall(lambda lb: lb["variant"] not in TARGETED_BY),
            "rule_written": recall(lambda lb: lb["variant"] in TARGETED_BY),
        },
        "by_type": {k: _recall(v) for k, v in sorted(by_type.items())},
        "by_variant": {k: _recall(v) for k, v in sorted(by_variant.items())},
        "precision": precision,
        "precision_all_flagged": all_flagged,
        "leading_rule_no_rule_written": _leading_rule(
            [r for label, r in faulty if label["variant"] not in TARGETED_BY],
            [r for _, r in clean]),
        "clean": false_rates([r for _, r in clean]),
        "clean_by_token": {k: false_rates(v) for k, v in sorted(token.items())},
    }


def run(cases: list, arms: dict, seed: int) -> dict:
    """arms: name -> gate(case). The arm "new_gate_and_check" also gets the check's facts."""
    report = {"cases": len(cases),
              "clean": sum(c["label"]["fault_type"] is None for c in cases),
              "faulty": sum(c["label"]["fault_type"] is not None for c in cases),
              "arms": {}}
    for name, gate in arms.items():
        results = [score_case(c, gate(gates.blind(c))) for c in cases]
        report["arms"][name] = summarise(cases, results)
        if name == "new_gate_and_check":
            faulty = [c for c in cases if c["label"]["field"] and "[" in c["label"]["field"]]
            asked = sum(c["label"]["field"].split("].")[0] + "]" in
                        gates.asked_refs(gates.blind(c), seed) for c in faulty)
            report["check_asks_about_the_faulty_record"] = rate(asked, len(faulty))
    return report


class GateNotFrozen(RuntimeError):
    """The gate in the working tree is not the frozen one, so it must not be scored."""


def gate_is_frozen() -> bool:
    """Do the gate's files equal those of FROZEN_GATE? Uncommitted edits count."""
    try:
        git("diff", "--quiet", FROZEN_GATE, "--", *GATE_FILES)
    except subprocess.CalledProcessError as error:
        if error.returncode == 1:
            return False
        raise GateNotFrozen(f"cannot compare the gate with {FROZEN_GATE}: {error.stderr}") from error
    return True


def gate_identity() -> dict:
    path = ROOT / "app" / "domain" / "gate.py"
    text = path.read_bytes().replace(b"\r\n", b"\n")
    return {"frozen_gate_commit": git("rev-parse", FROZEN_GATE),
            "matches_frozen_gate": gate_is_frozen(),
            "gate_commit": git("log", "-1", "--format=%H", "--", "app/domain/gate.py",
                               "app/domain/types.py"),
            "gate_uncommitted": bool(git("status", "--porcelain", "--", "app/domain")),
            "gate_sha256": hashlib.sha256(text).hexdigest(),
            "generator_commit": git("log", "-1", "--format=%H", "--",
                                    "experiments/benchmark/generator.py"),
            "original_commit": gates.ORIGINAL_COMMIT}


def _leading_text(lead: dict) -> str:
    without = lead["caught_without_it"]
    return (f"**Exploratory, not registered.** {lead['catches']['k']} of the arm 3 catches in "
            f"this table come from one rule, {lead['code']}, which also fires on "
            f"{lead['fires_on_clean']['k']}/{lead['fires_on_clean']['n']} clean cases. Without "
            f"it arm 3 catches {without['k']}/{without['n']}.")


def _verdicts(report: dict) -> list:
    """What the registered questions came to, worked out from the counts."""
    arms = report["arms"]
    if report["stub"] or not {"original", "new_gate"} <= set(arms):
        return []
    old, new = arms["original"], arms["new_gate"]

    def count(r):
        return f"{r['k']}/{r['n']}"

    h1_new = new["recall"]["representable"]["caught"]
    h1_old = old["recall"]["representable"]["caught"]
    block_new, block_old = new["clean"]["false_block"], old["clean"]["false_block"]
    warn = new["clean"]["false_warning"]
    fewer, under = block_new["k"] < block_old["k"], warn["rate"] < 0.10
    tie = block_new["k"] == block_old["k"]
    h2 = ("holds" if fewer and under else
          "fails on both parts" if not fewer and not under else "fails on one part")
    q1 = new["recall"]["no_rule_written"]["caught"]
    lines = ["### Verdicts on the registered questions", "",
             f"- **H1 {'holds' if h1_new['k'] > h1_old['k'] else 'fails'}.** On faults the "
             f"original can represent, the new gate caught {count(h1_new)} and the original "
             f"rules {count(h1_old)} (strict matching).",
             f"- **H2 {h2}.** Fewer false blocks: {'yes' if fewer else 'no'}"
             f"{', a tie' if tie else ''} ({count(block_new)} against {count(block_old)}). "
             f"False warnings below 10%: {'yes' if under else 'no'}, {count(warn)} "
             f"({warn['rate']:.1%}).",
             f"- **Q1.** On variants that no rule was written for, the new gate caught "
             f"{count(q1)} ({q1['rate']:.1%})."]
    lead = new.get("leading_rule_no_rule_written")
    if lead:
        noisy = "one noisy rule" if lead["fires_on_clean"]["rate"] > 0.5 else "one rule"
        share = "Almost all" if lead["catches"]["k"] >= 0.9 * q1["k"] else "Most"
        lines[-1] += (f" {share} of this is {noisy}, {lead['code']}: without it "
                      f"{count(lead['caught_without_it'])} (exploratory)."
                      if lead["catches"]["k"] > q1["k"] / 2 else "")
    return lines + [""]


def markdown(report: dict) -> str:
    arms = report["arms"]
    names = [a for a in ARMS if a in arms]
    lines = []

    def table(title, header, rows):
        lines.extend([f"### {title}", "", "| " + " | ".join(header) + " |",
                      "|" + "---|" * len(header)])
        lines.extend("| " + " | ".join(row) + " |" for row in rows)
        lines.append("")

    def per_arm(title, getter):
        table(title, ["measure", *(ARM_NAMES[a] for a in names)],
              [[label, *(show(get(arms[a])) for a in names)] for label, get in getter])

    lines += ["## E1. Fault benchmark", ""]
    if report["stub"]:
        lines += ["**DEVELOPMENT RUN WITH STUB GATES. These are not results.**", ""]
    lines += [f"Cases: {report['cases']} ({report['faulty']} faulty, {report['clean']} clean). "
              f"Gate commit {report['gate']['gate_commit']} (frozen at "
              f"{report['gate']['frozen_gate_commit']}, files match: "
              f"{'yes' if report['gate']['matches_frozen_gate'] else 'NO'}), sha256 "
              f"{report['gate']['gate_sha256'][:16]}. Intervals are 95% Wilson; they describe "
              "this generator only.", ""]

    lines += _verdicts(report)

    def recall_rows(group):
        return [(label, lambda a, key=key: a["recall"][group][key]) for label, key in (
            ("caught", "caught"), ("caught by a block", "by_block"),
            ("caught by warnings only", "by_warn_only"),
            ("caught, linked fields", "caught_linked"),
            ("blocked, but not on the labelled field", "unrelated_block"))]

    per_arm("Q1. Variants that no rule was written for", recall_rows("no_rule_written"))
    lead = arms.get("new_gate", {}).get("leading_rule_no_rule_written")
    if lead:
        lines.extend([_leading_text(lead), ""])
    per_arm("Variants that a rule was written for", recall_rows("rule_written"))
    per_arm("Recall, all faults", recall_rows("all"))
    per_arm("Recall, faults the original can represent (H1)", recall_rows("representable"))
    per_arm("Sensitivity: also without dose, route and frequency faults",
            recall_rows("representable_with_a_column"))
    rows = [
        ("false block", lambda a: a["clean"]["false_block"]),
        ("false warning", lambda a: a["clean"]["false_warning"]),
        ("precision, blocks", lambda a: a["precision"]["block"]),
        ("precision, any finding", lambda a: a["precision"]["any_finding"])]
    every = all("precision_all_flagged" in arms[a] for a in names)
    if every:
        rows += [(f"precision over every flagged case, {label}",
                  lambda a, key=key: a["precision_all_flagged"][key])
                 for label, key in (("blocks", "block"), ("any finding", "any_finding"))]
    per_arm("Clean cases (H2) and precision", rows)
    lines += ["Precision is by case: caught faulty cases over those plus clean cases flagged. "
              "It depends on the 1,200 to 600 mix and is not a real-world figure. The original "
              "warns about every open item, which drives its false-warning rate. Arm 4 has the "
              "findings of arm 3 by design: a check cannot ask about what was never written.", ""]
    if every:
        lines += ["The first two precision rows leave out faulty cases that were flagged, but "
                  "only on another field. The rows \"over every flagged case\" count them in "
                  "the denominator.", ""]
    other = arms.get("new_gate", {}).get("recall", {}).get("all", {}).get(
        "unrelated_block_on_linked_field")
    if other:
        lines += [f"\"Blocked, but not on the labelled field\": in arm 3, {other['k']} of "
                  f"these {other['n']} cases have their block on the linked field, the other "
                  "end of the same fault (for example an allergy and the drug that conflicts with it). "
                  "The registered primary metric stays the strict one.", ""]
    if "check_asks_about_the_faulty_record" in report:
        lines += ["Faulty cases whose faulty record the check would ask about (not a catch): "
                  f"{show(report['check_asks_about_the_faulty_record'])}.", ""]

    def breakdown(title, key):
        rows = []
        for item in arms[names[0]][key]:
            variant = item.split("/")[-1]
            extra = ([TARGETED_BY.get(variant, "none"),
                      "no" if variant in NOT_REPRESENTABLE else "yes"]
                     if key == "by_variant" else [])
            rows.append([item, *extra, *(
                f"{arms[a][key][item]['caught']['k']}/{arms[a][key][item]['caught']['n']} "
                f"({arms[a][key][item]['caught_linked']['k']})" for a in names)])
        head = ["rule written", "representable"] if key == "by_variant" else []
        table(title, [key[3:], *head, *(ARM_NAMES[a] for a in names)], rows)

    breakdown("Recall per type, caught k/n (with linked fields)", "by_type")
    breakdown("Recall per variant, caught k/n (with linked fields)", "by_variant")

    tokens = arms[names[0]]["clean_by_token"]
    table("Clean cases per shorthand token: false block, then false warning (k/n)",
          ["token", *(ARM_NAMES[a] for a in names)],
          [[t, *("{}/{}, {}/{}".format(
              arms[a]["clean_by_token"][t]["false_block"]["k"],
              arms[a]["clean_by_token"][t]["false_block"]["n"],
              arms[a]["clean_by_token"][t]["false_warning"]["k"],
              arms[a]["clean_by_token"][t]["false_warning"]["n"]) for a in names)]
           for t in tokens])
    return "\n".join(lines)


def e1(dev: bool = False, seed: int = None, n_per_fault: int = 200, n_clean: int = 600) -> dict:
    if dev:
        seed = DEV_SEED if seed is None else seed
        if seed == MASTER_SEED:
            raise ValueError("a development run must not use the benchmark seed")
    else:
        seed = MASTER_SEED if seed is None else seed
        if not gate_is_frozen():
            raise GateNotFrozen(f"{' and '.join(GATE_FILES)} differ from the gate frozen at "
                                f"{FROZEN_GATE}; nothing was run")
    cases = generate(seed, n_per_fault, n_clean)
    if dev:
        report = run(cases, {"no_gate": gates.no_gate, "original": gates.stub_original,
                             "new_gate": gates.stub_new,
                             "new_gate_and_check": gates.stub_new}, seed)
    else:
        with gates.OriginalGate() as original:
            report = run(cases, {"no_gate": gates.no_gate, "original": original,
                                 "new_gate": gates.new_gate,
                                 "new_gate_and_check": gates.new_gate_and_check}, seed)
    text = json.dumps(cases, sort_keys=True).encode()
    return {"meta": meta(seed), "gate": gate_identity(), "stub": dev,
            "cases_sha256": hashlib.sha256(text).hexdigest(),
            "variants": len(VARIANTS), **report}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dev", action="store_true", help="stub gates and another seed")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--n-per-fault", type=int, default=200)
    parser.add_argument("--n-clean", type=int, default=600)
    args = parser.parse_args(argv)
    report = e1(args.dev, args.seed, args.n_per_fault, args.n_clean)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "e1.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (args.out / "e1.md").write_text(markdown(report), encoding="utf-8")
    print(f"E1: {report['cases']} cases -> {args.out / 'e1.json'}")


if __name__ == "__main__":
    main()
