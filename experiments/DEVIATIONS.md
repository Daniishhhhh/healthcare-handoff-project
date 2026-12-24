# Deviations from, and clarifications of, docs/EVALUATION.md

Written by the harness author before the first official run of E1. The author did not write
the gate or the generator. No gate had been run on the benchmark when this was written: the
harness was developed with stub gates on seed 1 and tried on one hand-written case.
The E3 entries were written before the first E3 run that was kept.

None of these changes a question, a metric, a seed or a sample size. They fill gaps.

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
