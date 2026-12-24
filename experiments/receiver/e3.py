"""E3: operating characteristics of the receiver check, on app/domain/receiver_check.py.

    python -m experiments.receiver.e3 --out experiments/results [--handoffs N]

This is arithmetic made concrete, not a finding about people. The receivers are simulated.

With n askable facts, b asked, miss rate p and chance g of picking the right option for a
missed fact, the expected number of undetected misses is p(n - b) + p b g. The read-back or
tick comparator covers all n facts and a missed one is ticked unread with probability t:
p n t. Setting them equal gives t* = 1 - (b/n)(1 - g).

That formula, the registered one, assumes that the source line shown after a miss is always
taken in. EXPLORATORY, written after a review: if it is ignored with chance s, the check
leaves p(n - b) + p b g + p b (1 - g) s and t* = 1 - (b/n)(1 - g)(1 - s). With s = t,
read-back is never worse than the check at any setting.

Every answer goes through start(), answer() and result(). Which wrong option is picked
cannot change an outcome, so a handoff is replayed once for each pattern of right and wrong
first answers and the outcome is reused.
"""

import argparse
import json
import math
from contextlib import contextmanager
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from random import Random

from app.domain import receiver_check as rc
from app.domain.types import (
    ALLERGY, CONTINGENCY, HAS_ALLERGIES, MEDICATION, NONE_KNOWN, STABLE, UNSTABLE, WATCHER,
    FactView, HandoffView, TaskView,
)
from experiments.stats import MASTER_SEED, meta, rate, show

MISS_RATES = (0.05, 0.1, 0.2, 0.3, 0.5, 1.0)
SIZES = (3, 6, 10)
CHANCES = (0.0, 0.25, 0.5, 0.75)
SEVERITIES = (STABLE, WATCHER, UNSTABLE)
TICK_RATES = (0.1, 0.25, 0.5, 0.75, 0.9)
IGNORED_LINE_RATES = (0.25, 0.5, 0.75)  # s, for the exploratory form of t*
RUSHED_MISS_RATE = 0.8
ATTEMPTS = 3

_DUE = datetime(2027, 1, 12, 14, 0)
_DRUGS = ("Doxycycline", "Metformin", "Furosemide", "Enoxaparin", "Ceftriaxone", "Morphine",
          "Ramipril", "Bisoprolol", "Apixaban", "Spironolactone", "Digoxin", "Ondansetron")
_DOSES = ("5 mg", "25 mg", "40 mg", "100 mg", "500 mg")
_REASONS = ("pneumonia", "acute kidney injury", "low blood pressure", "clot prevention",
            "rate control", "vomiting")
_PLANS = (("oxygen need rises above 4 litres", "repeat the blood gas and call the registrar"),
          ("systolic BP falls under 90", "give a 250 ml fluid bolus and reassess"),
          ("temperature above 38 degrees", "send blood cultures and a chest X-ray"),
          ("new chest pain", "record a 12-lead ECG and give oxygen"),
          ("urine output below 30 ml per hour", "call the medical registrar and review fluids"),
          ("drain output becomes bloody", "page the surgical team and crossmatch blood"))
_TESTS = ("Repeat renal function", "Sputum culture result", "Haemoglobin recheck",
          "Magnesium level", "Potassium recheck", "Digoxin level")
_ALLERGIES = (("Penicillin", "Rash"), ("Latex", "Hives"), ("Ibuprofen", "Wheeze"))


def make_view(rng: Random, n: int, severity: str) -> HandoffView:
    """A synthetic handoff with exactly n askable facts: 3 that always are, and n - 3."""
    kinds = rng.sample([ALLERGY] + [MEDICATION] * 3 + [CONTINGENCY] * 2 + ["TEST"] * 2, n - 3)
    drugs, plans, tests = (iter(rng.sample(pool, len(pool))) for pool in (_DRUGS, _PLANS, _TESTS))
    facts, tasks = [], []
    for i, kind in enumerate(kinds):
        if kind == MEDICATION:
            facts.append(FactView(f"f{i}", kind, {
                "drug": next(drugs), "action": rng.choice(("START", "STOP", "INCREASE", "HOLD")),
                "dose": rng.choice(_DOSES), "route": "oral", "frequency": "twice daily",
                "reason": rng.choice(_REASONS)}))
        elif kind == ALLERGY:
            substance, reaction = rng.choice(_ALLERGIES)
            facts.append(FactView(f"f{i}", kind, {
                "substance": substance, "reaction": reaction, "severity": "MODERATE"}))
        elif kind == CONTINGENCY:
            condition, action = next(plans)
            facts.append(FactView(f"f{i}", kind, {"condition": condition, "action": action}))
        else:
            tasks.append(TaskView(
                id=f"t{i}", title=next(tests), item_type="LAB_TEST",
                due_date=_DUE - timedelta(hours=rng.randrange(1, 9)),
                owner_label="dr.a@example.test"))
    return HandoffView(
        id="e3", summary="Synthetic patient admitted for observation.", priority="MEDIUM",
        illness_severity=severity,
        allergy_status=HAS_ALLERGIES if ALLERGY in kinds else NONE_KNOWN,
        follow_up_deadline=_DUE + timedelta(hours=rng.randrange(0, 24)),
        facts=tuple(facts), tasks=tuple(tasks),
        staff_labels=("dr.b@example.test", "nurse.c@example.test", "nurse.d@example.test"))


def build(seed: int, n: int, severity: str, handoffs: int) -> list:
    built = []
    for i in range(handoffs):
        rng = Random(f"{seed}:e3:view:{n}:{severity}:{i}")
        view = make_view(rng, n, severity)
        refs = [f.ref for f in rc.askable_facts(view)]
        if len(refs) != n:
            raise AssertionError(f"view has {len(refs)} askable facts, wanted {n}")
        state = rc.start(view, rng)
        draw = Random(f"{seed}:e3:reader:{n}:{severity}:{i}")
        built.append({
            "view": view, "refs": refs, "state": state, "memo": {},
            "asked": [q.fact_ref for q in state.questions],
            "miss": {r: draw.random() for r in refs},
            "guess": {r: draw.random() for r in refs},
            "tick": {r: draw.random() for r in refs},
            "rushed": draw.random()})
    return built


@contextmanager
def cached_text():
    """The module's pure text helpers, memoised for the run: same answers, far fewer calls.

    Most of the time of building a check goes into normalising the same pool entries.
    """
    names = ("normalise", "_concepts", "_words")
    plain = {name: getattr(rc, name) for name in names}
    try:
        for name, function in plain.items():
            setattr(rc, name, lru_cache(maxsize=None)(function))
        yield
    finally:
        for name, function in plain.items():
            setattr(rc, name, function)


def _choose(question: rc.Question, right: bool) -> str:
    return question.correct_option_id if right else question.options[-1].id  # "not sure"


def replay(state: rc.CheckState, right: tuple) -> tuple:
    """(surfaced fact refs, questions shown, passed) for this pattern of first answers."""
    by_ref = {q.fact_ref: ok for q, ok in zip(state.questions, right)}
    surfaced, shown = set(), 0
    question = rc.next_question(state)
    while question:
        shown += 1
        state, outcome = rc.answer(state, question.id,
                                   _choose(question, by_ref[question.fact_ref]))
        if not question.is_follow_up and not outcome.correct:
            surfaced.add(question.fact_ref)
        question = rc.next_question(state)
    return frozenset(surfaced), shown, rc.result(state).passed


def exact_pass(b: int, p: float, g: float) -> float:
    """Under the real rule, when each of b asked facts is answered wrong with p(1 - g)."""
    q = p * (1 - g)
    total = (1 - q) ** b
    if rc.passes(b, 1):
        total += b * q * (1 - q) ** (b - 1)
    return total


def cluster(p: float) -> tuple:
    """(share of rushed handoffs, their miss rate), keeping the average at p."""
    r = max(RUSHED_MISS_RATE, p)
    return p / r, r


def _mean(values: list) -> dict:
    n = len(values)
    mean = sum(values) / n
    spread = sum((v - mean) ** 2 for v in values) / (n - 1) if n > 1 else 0.0
    return {"mean": mean, "se": math.sqrt(spread / n)}


def setting(built: list, n: int, severity: str, p: float, g: float, clustered: bool) -> dict:
    share, rushed_rate = cluster(p)
    without, with_check, asked_counts, shown_counts = [], [], [], []
    read_back = {t: [] for t in TICK_RATES}
    missed_total = surfaced_total = unasked_total = passed_total = 0
    for h in built:
        threshold = (rushed_rate if h["rushed"] < share else 0.0) if clustered else p
        missed = [r for r in h["refs"] if h["miss"][r] < threshold]
        right = tuple(not (h["miss"][r] < threshold) or h["guess"][r] < g for r in h["asked"])
        if right not in h["memo"]:
            h["memo"][right] = replay(h["state"], right)
        surfaced, shown, passed = h["memo"][right]
        missed_total += len(missed)
        surfaced_total += len(surfaced)
        unasked_total += sum(r not in h["asked"] for r in missed)
        passed_total += passed
        without.append(len(missed))
        with_check.append(len(missed) - len(surfaced))
        asked_counts.append(len(h["asked"]))
        shown_counts.append(shown)
        for t in TICK_RATES:
            read_back[t].append(sum(h["tick"][r] < t for r in missed))
    asked = set(asked_counts)
    if len(asked) != 1:
        raise AssertionError(f"the number asked varies: {asked}")
    b = asked.pop()
    pass_formula = (share * exact_pass(b, rushed_rate, g) + (1 - share) if clustered
                    else exact_pass(b, p, g))
    ranked = sorted(shown_counts)
    return {
        "model": "clustered" if clustered else "independent",
        "n": n, "severity": severity, "b": b, "p": p, "g": g,
        "undetected_with_check": {**_mean(with_check), "formula": p * (n - b) + p * b * g},
        "undetected_without_check": {**_mean(without), "formula": p * n},
        "surfaced_share": {**rate(surfaced_total, missed_total),
                           "formula": b * (1 - g) / n},
        "undetected_because_not_asked": {
            **rate(unasked_total, missed_total - surfaced_total),
            "formula": (n - b) / (n - b + b * g) if n - b + b * g else None},
        "missed_and_never_asked": {**rate(unasked_total, missed_total),
                                   "formula": (n - b) / n},
        "questions": {"asked": b, "shown_mean": sum(ranked) / len(ranked),
                      "shown_p95": ranked[math.ceil(0.95 * len(ranked)) - 1]},
        "pass": {**rate(passed_total, len(built)), "formula": pass_formula},
        "read_back": [{"t": t, **_mean(read_back[t]), "formula": p * n * t} for t in TICK_RATES],
    }


# ------------------------------------------------------------- cheating strategies

def _guess(question, rng, memory):
    return rng.choice(question.options[:-1]).id


def _not_sure(question, rng, memory):
    return question.options[-1].id


def _copy(question, rng, memory):
    lines = memory.get(question.fact_ref, ())
    found = [o for o in question.options[:-1] if any(rc.contains(x, o.text) for x in lines)]
    return rng.choice(found).id if found else question.options[-1].id


STRATEGIES = {"guess": _guess, "not_sure": _not_sure, "copy_source_line": _copy}


def attempts(view, state, choose, rng: Random, limit: int = ATTEMPTS) -> int:
    """The attempt (1..limit) that passed, or 0. Source lines are remembered."""
    memory, history = {}, []
    for attempt in range(1, limit + 1):
        if attempt > 1:
            state = rc.start(view, rng, history)
        question = rc.next_question(state)
        while question:
            state, outcome = rc.answer(state, question.id, choose(question, rng, memory))
            if outcome.source_line:
                memory.setdefault(question.fact_ref, set()).add(outcome.source_line)
            question = rc.next_question(state)
        if rc.result(state).passed:
            return attempt
        history += rc.history_of(state)
    return 0


def cheating(seed: int, built: list, n: int, severity: str) -> list:
    rows = []
    b = len(built[0]["asked"])
    for name, choose in STRATEGIES.items():
        passed = [attempts(h["view"], h["state"], choose,
                           Random(f"{seed}:e3:cheat:{name}:{n}:{severity}:{i}"))
                  for i, h in enumerate(built)]
        one = exact_pass(b, 1.0, 0.25) if name == "guess" else 0.0
        three = 1 - (1 - one) ** ATTEMPTS if name != "copy_source_line" else None
        rows.append({
            "strategy": name, "n": n, "severity": severity, "b": b,
            "first_attempt": {**rate(sum(a == 1 for a in passed), len(passed)), "formula": one},
            "within_3_attempts": {**rate(sum(a > 0 for a in passed), len(passed)),
                                  "formula": three}})
    return rows


def t_star(n: int, b: int, g: float, s: float = 0.0) -> float:
    """Read-back or tick leaves fewer undetected misses when t < t*. s is the chance that a
    source line shown after a miss is ignored; the registered formula is s = 0."""
    return 1 - (b / n) * (1 - g) * (1 - s)


def break_even() -> list:
    """t* = 1 - (b/n)(1 - g) for every n and budget. Read-back is better when t < t*."""
    rows = []
    for n in SIZES:
        for budget in (2, 3, 4):
            b = min(budget, n)
            for g in CHANCES:
                star = t_star(n, b, g)
                rows.append({
                    "n": n, "budget": budget, "b": b, "g": g, "t_star": star,
                    "read_back_better_at": [t for t in TICK_RATES if t < star - 1e-9],
                    "check_better_at": [t for t in TICK_RATES if t > star + 1e-9]})
    return rows


def e3(seed: int = MASTER_SEED, handoffs: int = 2000) -> dict:
    with cached_text():
        return _e3(seed, handoffs)


def _e3(seed: int, handoffs: int) -> dict:
    settings, cheats = [], []
    for n in SIZES:
        for severity in SEVERITIES:
            built = build(seed, n, severity, handoffs)
            cheats += cheating(seed, built, n, severity)
            settings += [setting(built, n, severity, p, g, clustered)
                         for clustered in (False, True) for p in MISS_RATES for g in CHANCES]
    return {"meta": meta(seed), "handoffs_per_setting": handoffs,
            "rushed_miss_rate": RUSHED_MISS_RATE, "settings": settings,
            "cheating": cheats, "break_even": break_even()}


def markdown(report: dict) -> str:
    lines = ["## E3. Receiver check: operating characteristics", "",
             "Arithmetic made concrete on simulated receivers, not a finding about people. "
             f"{report['handoffs_per_setting']} synthetic handoffs per setting; p, g and the "
             "miss model share the handoffs and random draws of their n and severity. "
             "Proportions carry 95% Wilson intervals, which are too narrow under clustered "
             "misses and for shares of facts. Means carry a standard error. In every cell "
             "\"f\" is the exact formula.", ""]

    def table(title, header, rows):
        lines.extend([f"### {title}", "", "| " + " | ".join(header) + " |",
                      "|" + "---|" * len(header)])
        lines.extend("| " + " | ".join(str(c) for c in row) + " |" for row in rows)
        lines.append("")

    def m(x):
        return f"{x['mean']:.3f} ±{x['se']:.3f} (f {x['formula']:.3f})"

    def p(x):
        if not x["n"]:
            return "-"
        formula = "no closed form" if x["formula"] is None else f"f {x['formula']:.3f}"
        return f"{x['rate']:.3f} ({formula})"

    lines.extend(["The later attempts here do not get the fixed wrong options per question, "
                  "or the text already shown, that the service now passes to a new check "
                  "(`experiments/DEVIATIONS.md`, 14).", ""])
    table("Cheating strategies: pass rate", ["strategy", "n", "severity", "b",
                                             "first attempt", "within 3 attempts"],
          [[c["strategy"], c["n"], c["severity"], c["b"],
            *(f"{show(c[k])} " + ("(no closed form)" if c[k]["formula"] is None
                                  else f"(f {c[k]['formula']:.4f})")
              for k in ("first_attempt", "within_3_attempts"))] for c in report["cheating"]])

    table("Break-even t*: read-back or tick leaves fewer undetected misses when t < t*",
          ["n", "budget", "b", "g", "t*", "read-back better at t", "check better at t"],
          [[r["n"], r["budget"], r["b"], r["g"], f"{r['t_star']:.3f}",
            ", ".join(map(str, r["read_back_better_at"])) or "-",
            ", ".join(map(str, r["check_better_at"])) or "-"] for r in report["break_even"]])

    lines.extend([
        "The table above assumes that a correction shown after a miss is always taken in "
        "(s = 0, where s is the chance that a source line shown after a miss is ignored). "
        "**With s = t, that is, if a shown line is ignored as often as a highlighted one is "
        "ticked unread, read-back is never worse than our check at any setting. Our "
        "advantage in the registered table exists only because it assumes that a shown "
        "correction is always taken in.**", ""])
    table("Exploratory, written after a review: t* = 1 - (b/n)(1-g)(1-s)",
          ["n", "budget", "b", "g", *(f"t* at s = {s}" for s in IGNORED_LINE_RATES),
           "s = t"],
          [[r["n"], r["budget"], r["b"], r["g"],
            *(f"{t_star(r['n'], r['b'], r['g'], s):.3f}" for s in IGNORED_LINE_RATES),
            "read-back never worse"] for r in report["break_even"]])
    lines.extend(["Why, with s = t: the check leaves p(n - b) + p b g + p b (1-g) t and "
                  "read-back p n t. The difference is p (1-t) (n - b + b g), which is never "
                  "below zero. The simulation does not model a shown line being ignored; this "
                  "is algebra.", ""])

    for model, title in (("independent", "Independent misses"),
                         ("clustered", "Clustered misses (rushed reader)")):
        rows = [s for s in report["settings"] if s["model"] == model]
        head = ["n", "severity", "b", "p", "g"]

        def key(s):
            return [s["n"], s["severity"], s["b"], s["p"], s["g"]]

        table(f"{title}: undetected misses per handoff",
              [*head, "with check", "without check", "share of misses surfaced",
               "undetected because never asked (share of undetected)"],
              [[*key(s), m(s["undetected_with_check"]), m(s["undetected_without_check"]),
                p(s["surfaced_share"]), p(s["undetected_because_not_asked"])] for s in rows])
        table(f"{title}: questions and pass rate",
              [*head, "questions shown, mean", "95th percentile", "pass rate"],
              [[*key(s), f"{s['questions']['shown_mean']:.3f}", s["questions"]["shown_p95"],
                p(s["pass"])] for s in rows])
        table(f"{title}: read-back or tick, undetected misses per handoff",
              ["n", "severity", "p", *(f"t = {t}" for t in TICK_RATES)],
              [[s["n"], s["severity"], s["p"], *(m(x) for x in s["read_back"])]
               for s in rows if s["g"] == CHANCES[0]])
    return "\n".join(lines)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=MASTER_SEED)
    parser.add_argument("--handoffs", type=int, default=2000)
    args = parser.parse_args(argv)
    report = e3(args.seed, args.handoffs)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "e3.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (args.out / "e3.md").write_text(markdown(report), encoding="utf-8")
    print(f"E3: {len(report['settings'])} settings -> {args.out / 'e3.json'}")


if __name__ == "__main__":
    main()
