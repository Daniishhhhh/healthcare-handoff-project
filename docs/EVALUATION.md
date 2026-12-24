# Evaluation protocol

Written and committed before the new gate, the benchmark and the simulator were built. It is not edited after results are seen. Any deviation goes in `experiments/DEVIATIONS.md`.

Everything runs with `python -m experiments.run_all`. Master seed: 20261224. Intervals are 95% Wilson intervals. No p-values.

## What this can and cannot show
Synthetic data and simulated receivers show how the mechanism behaves. They do not show that clinicians understand more, or that patients are safer. The faults are ones we thought of, so recall here is not recall on real handoffs. Cases made from templates are not independent draws from real practice, so the intervals describe this generator only and look tighter than our real uncertainty. Every rate is therefore shown with its count (k/n), per variant.

## E1. Fault benchmark (C)

**Data.** Structured synthetic handoffs. Each faulty case is a clean case with exactly one injected fault and a label naming the type, variant and field.
Types: `missing_fact`, `contradiction`, `wrong_owner`, `impossible_deadline`, `padded_rationale`, `unclear_instruction`; 200 cases each. Clean controls: 600, at least half with valid shorthand (PRN, STAT, NPO, q8h, BD and similar), each token recorded.
**Clean** means: severity set; allergy status set and consistent; a non-empty summary; a future deadline; every medication change has drug, action and a specific reason, and a dose when started or increased; every pending test has a due date; WATCHER and UNSTABLE patients have a contingency plan; no contradiction.
Every type includes subtler variants, for example a plausible but wrong owner, a dose wrong by a factor of ten, or a reason that is fluent but empty.

**Independence.** The generator is written by an agent working in a folder with only the data schema, the definition of clean and the six type names, without the gate's rules, code or this file. The gate is frozen before its first run on the benchmark, and its commit is recorded. The same person designed the fault types and the gate, so this is separation of authors, not full independence.

**Arms.** (1) no gate; (2) the original 7 rules, run in a checkout of `d631086`; (3) the new gate; (4) the new gate plus the receiver check.

**Outcome.** *Caught*: the arm raises a finding about the faulty field. Blocks and warnings are reported separately. A block for an unrelated reason is not a catch and is counted on its own. *False block*: a clean case is blocked. *False warning*: a clean case gets a warning.

**Fairness to the original rules.** Medication facts become MEDICATION items with the reason as description, tests become LAB_TEST items, and the summary carries over, because those are the only places the original rules look. Allergies, severity and contingency plans have no place in the original and are reported as "not representable": recall is given over all faults and over representable faults only.

**Metrics.** Recall per type and variant; precision (depends on our 1,200 to 600 mix, so it is not a real-world figure); false-block and false-warning rates on clean cases, overall and per shorthand token.

**Questions that could go either way**
- H1: on representable faults, the new gate catches more than the original rules.
- H2: the new gate has fewer false blocks on clean cases, and its false-warning rate stays below 10%.
- Q1 (main result): on variants that no rule was written for, how much does the new gate catch? We expect it to be low, and will show it first.

**Design limit, not a hypothesis.** Arm 4 cannot catch more sender faults than arm 3: a check cannot ask about a fact that was never written, and does not know that a written fact is wrong. It is included to show that A and the gate solve different problems.

## E2. Custody (B)

Three builds: the original (`d631086`), the stabilised code (the last commit before migration 0002) and the final code. The middle one separates ordinary bug fixes from contribution B.

- **Model exploration.** Breadth-first search over every reachable state of `app/domain/custody.py` with 2 tasks, and 3 if it finishes within 5 minutes: states, transitions, violations of I1 to I7. The explorer must also catch three deliberately broken versions of the rules; otherwise its silence means nothing.
- **Same harness on all three builds.** Abstract actions driven through each build's real HTTP routes in-process, breadth-first, merging sequences that reach the same abstract state, with a stated cap. I3 exists in all three builds. I2 and I4 to I7 use ideas the original never claimed, so they are reported in a separate table as "property absent", not as bugs in it. The original's I3 failure was already known from reading the code: this is a demonstration, not a discovery.
- **Simultaneous requests.** Two server processes on one file-based SQLite database, requests released together, 200 trials per pair: accept/accept, accept/escalate, complete/add task, two decisions on one task. Allowed outcomes are listed per pair in the code before running. Any 5xx other than 503 `DATABASE_BUSY` is a failure, and 503s are counted.
- **Crash.** The process exits at each named point between writes during accept, once per point. Afterwards the database must hold the whole old state or the whole new one.
- PostgreSQL: used only if already running, otherwise "not verified".

H3: the final code shows no violation of I1 to I7 in any of these.

## E3. Receiver check (A): operating characteristics

This is arithmetic made concrete, not a finding about people. With n askable facts, b asked, miss rate p and chance g of picking the right option for a missed fact, the expected number of undetected misses is p(n - b) + p·b·g. The simulation checks that the real code matches the formula, and shows what the design can and cannot catch.

Settings: p in {0.05, 0.1, 0.2, 0.3, 0.5, 1.0}; n in {3, 6, 10}; g in {0.25 (even guess), 0.5, 0.75 (options that give themselves away), 0 (honest "not sure")}; each severity; 2,000 handoffs per setting, on the pure functions. One extra setting makes misses cluster in the same handoff (a rushed reader).

**Metrics.** Undetected misses with and without the check; share of missed facts surfaced; questions asked (mean, 95th percentile); pass rate under the real pass rule; pass rate for three cheating strategies: guess, always "not sure", and copy from the source line; the same over the 3 attempts allowed.

Reported whichever way it comes out: the share of misses that stay undetected because the fact was never asked.

---

# Amendment 1

Added 24 December 2026, 03:40 IST, **before any gate had been run on the benchmark, before the simulator existed and before any result** (see the git history). The benchmark generator was being written at that time, in a separate folder, by an agent that does not see this file. Reason: the prior-art search found `shift-handoff-kit`, a handoff app that blocks acceptance until each key point is said back or ticked, with the handoff visible. Comparing only with "no check" would flatter our design.

**E3, extra comparator: read-back or tick.** It covers all n facts. A missed fact is highlighted, and the receiver ticks it without taking it in with probability t. Expected undetected misses: p·n·t. Settings: t in {0.1, 0.25, 0.5, 0.75, 0.9}. This models the idea of that design. It is not a test of that software, and t is an assumption that we have no data for.

Setting the two formulas equal gives a break-even point t* = 1 - (b/n)(1 - g). Our check leaves fewer undetected misses only when receivers tick without attention more often than t*. We will report t* for every n and b, and say plainly where read-back is better.

**E1, benchmark interface.** Gates plug in through one function, `gate(case) -> findings`, so gates that are not ours can be scored. The original 7 rules use the same interface.

**Claim B** is reported as an engineering check, not as something new.
