# Deviations from, and clarifications of, docs/EVALUATION.md

Entries 1 to 12 were written by the harness author before the first official run of E1,
except 8b. The author did not write the gate or the generator. No gate had been run on the
benchmark when they were written: the harness was developed with stub gates on seed 1 and
tried on one hand-written case. The E3 entries 9 to 12 were written before the first E3 run
that was kept. They fill gaps and change no question, metric, seed or sample size.

**Entries 8b and 13 onwards were written on 24 December 2026 after results had been seen,
13 onwards after an independent review.** They are marked as such.

## E1
1. **Matching.** "A finding about the faulty field" is defined in
   `experiments/benchmark/matching.py`: exact field after one shared vocabulary. A second
   figure, "linked fields", also counts a finding on the other end of a two-ended fault (an
   allergy and the drug that conflicts with it, a change named in a note and the list it is
   missing from). Both are reported. The primary one is the strict one.
2. **Original rules, other tasks.** The protocol names medication facts and tests. Every
   other task is carried over too, with its own type, because the original rules read all
   item descriptions and follow-up assignment.
3. **Original rules, clock.** They read the real clock, and each case has its own "now".
   Every date of a case is moved by the difference. The code of d631086 is not changed.
4. **Original rules, messages.** They return sentences. Each is mapped to a field in
   `gates.original_findings`. "N items are still open" gets no field, so it can never be a
   catch; it does count as a warning on a clean case.
5. **Representable.** The list is per variant, in `experiments/benchmark/classes.py`. Dose,
   route and frequency have no column in the original either; the protocol does not exclude
   them, so they stay in, and a sensitivity figure without them is added.
6. **Q1, "no rule written for it".** The protocol does not list those variants. The list is
   in `classes.py`: a rule counts only if its written definition is meant to fire on the
   variant. It is a judgement by the harness author. It was revised for the gate frozen at
   0a248c8, before any benchmark run: `dose_by_reference` (a placeholder rule now says a
   dose that only points elsewhere is empty) and `deferred_to_authority` (the filler words
   of the padded-reason rule are words about who decided) were added. Both count as having a
   rule whether or not the rule's word list happens to cover the generator's wording.
   The generic "no tasks" warning names the list `tasks`, so when the removed task was the
   only one it counts as a catch of `drug_monitoring_not_listed`, which is listed as having
   no rule. Such catches show in the per-variant table.
7. **Precision** is computed by case, not by finding.
8. **Arm 4** has the findings of arm 3. The harness also reports how often the check would
   ask about the faulty record, which is not a catch.
8a. **Frozen gate.** The official run refuses to start unless `app/domain/gate.py` and
   `types.py` equal those of commit 0a248c8, and records that commit.

8b. **Exploratory analysis, added after the results.** The official first run (commit 84f27b9)
   gave a false-warning rate of 89.7% on clean cases, against the 10% of H2.
   `experiments/benchmark/ablation.py` was then written to see which rules cause it. It was
   not planned, changes no result, and the gate was not changed because of it.

## E3
9. **Actual number asked.** b is min(budget, n). With n = 3 an unstable patient is asked 3
   facts, not 4, so the pass rule is "none wrong". The formulas and t* use this b.
10. **Clustered misses.** A handoff is "rushed" with probability w = p / r and then misses
    each fact with probability r = max(0.8, p); otherwise it misses nothing. The average miss
    rate stays p. r = 0.8 is an assumption.
11. **Source-line copier.** It answers "I am not sure" until it has been shown a source line
    for the fact, and afterwards picks an option found in a line it remembers, across the 3
    attempts. It is assumed to know which line belongs to which question.
12. **Shared handoffs.** The same 2,000 handoffs and the same random draws are used for
    every p and g at a given n and severity. Settings are therefore not independent.

### After the results (written after a review)
13. **E3, t\* assumes a shown correction is taken in. Exploratory.** The registered formula
    t\* = 1 - (b/n)(1 - g) counts a first wrong answer as a miss detected. If a source line
    shown after a miss is ignored with chance s, the general form is
    t\* = 1 - (b/n)(1 - g)(1 - s). **With s = t, read-back is never worse than our check at
    any setting:** the difference in undetected misses is p (1 - t)(n - b + b g), never below
    zero. Our advantage in the registered table exists only because it assumes that a shown
    correction is always taken in. We have no data for s or t. The registered formula and
    table stay; the general form is printed beside them.
14. **E3, the cheating strategies do not model the present service.** `e3.attempts()` gives
    each new attempt the history of questions asked, but not the fixed wrong options per
    question or the text already shown, both of which the service now passes. Its 3-attempt
    pass rates are for the check without them. Not changed.
15. **Guess and restart, added.** DECISIONS 21 quotes 97.6% from a simulation that was not
    kept. `experiments/receiver/restart.py` replays the attack under the old and the present
    rules. It is exploratory and does not reproduce that figure exactly: the number of checks
    the old simulation allowed is not recorded.
15b. **Passing without opening the handoff, added.** `experiments/receiver/unread.py` plays the
    strongest strategies an independent attacker found against the app's own check service. It
    was written after the attacks had been seen, so it is exploratory. It also compares the
    pass rule used until entry 24 with the present one.

## E1, reporting added after the results
16. The text now states the verdicts (H1 holds; H2 fails on both parts), how much of Q1
    comes from one rule, how many "blocked, but not on the labelled field" cases are blocked
    on the linked field, and precision over every flagged case. The ablation also counts
    linked matches. No metric registered before, no rule and no case changed. The row was
    called "not caught but blocked for something else".

## E2. Custody
17. **An outcome outside the table.** In "two decisions on one task", one trial of 200 gave
    the responses `ok, 403` (INSUFFICIENT_PERMISSIONS), with the task accepted and taken
    once. This happened in both recorded runs of the final build: at commit 08fc7fb
    (`results/custody_races.json` as of commit 4fb2317) and at 795a04d (`results/custody_races_795a04d.json`).
    The table fixed before the first run allows `ok` with 409 or 503 only, so both count as
    not allowed. **The table has not been changed.** In both runs it was trial 0, the first
    pair sent after the servers started. Sent one after the other on the build that was
    measured, the same two decisions give 200 and then this 403: `custody._decide` checked
    that the task was proposed to the caller before it checked its state. So it is inferred,
    not traced, that in trial 0 the second request read after the first had committed, while
    in the other trials where accept won the loser had read the old state and got 409. H3
    (no violation in any of these) is therefore not met for the recorded runs without this
    qualification. A later app change (commit fae4a4c) answers that order with 409, which
    the table allows, and a test (`tests/experiments/test_custody_harness.py`) now expects
    409. **The final run, on commit 89e0401, had no outcome outside the table in 200 trials of
    any pair.** The two earlier runs stay on record here.
18. **The search of the final build was not complete.** Both runs stopped at their time
    limit (`results/custody_builds.json`), so "none found" holds only as far as they went.
19. **Search limits used** (states, seconds per task bound): original 2000 and 240 for 1 and
    2 tasks; stabilised 8000 and 900 for 1 and 2 tasks; final 30000, with 780 for 1 task and
    480 for 2. Race trials: 200. `run_all` now passes these; before, it used the smaller
    defaults of `compare_builds` and could not repeat the recorded searches.
20. **Search key changed after the recorded searches.** The key of the final build left out
    how many checks of the current content had been closed without counting; after two, the
    next restart fails. So states that behave differently could be merged. The count is now
    part of the key. The final searches (commit 89e0401) were made with it.
21. **Harness key.** The application now refuses the `SECRET_KEY` that was written in the
    harness. Each run makes its own.
22. **How the final runs were made (24 December, commit 89e0401).** Two `run_all` commands ran at
    the same time, so the searches with a time limit shared the machine and got less far than
    in the earlier run; a repeat will reach a different number of states. The laptop ran short
    of memory after the search of the three builds had been saved, and the race test was
    stopped before it wrote anything. It was then run once more, alone and in full.

## Changes after the results (24 December 2026, the owner's decisions)
23. **The gate was changed, and is tested again on new cases.** The rule `TASK_AFTER_DEADLINE`
    was dropped because the registered results showed it warning about 439 of 600 clean
    handoffs. The registered result (E1, commit 0a248c8 of the gate) stands and is not replaced;
    `score.py` and `ablation.py` now read that gate from git. The changed gate is scored once by
    `experiments/benchmark/revised.py`, with **seed 20261225** (the master seed plus one), the
    same sizes, the same measures and the same matching, next to the original rules and the
    registered gate on the same cases.
    *Written before that run.* From the ablation on the old cases we expect about 233 of 1,200
    faults caught (fewer than the 282 of the registered gate) and a needless warning on about
    239 of 600 clean handoffs, so **the aim of under 10% will most likely be missed again**. We
    expect no clean handoff to be blocked.
    It is a fresh sample, not an independent test: the generator, its templates and its kinds of
    fault are the same, and the change was made knowing the results on them.
24. **The pass rule of the check was changed.** No first answer may be wrong any more, also when
    4 are asked. Before, one of four could be. E3 reports "the pass rate under the real pass
    rule", so its pass rates for 4 questions change; the undetected misses do not depend on the
    rule. The E3 results under the old rule are in the git history (commit 89e0401).
    `unread.py` reports both rules side by side.
25. **E2 was not run again.** The custody rules and services did not change after commit 89e0401.
    The two changes above are in `app/domain/gate.py` and `app/domain/receiver_check.py`.
