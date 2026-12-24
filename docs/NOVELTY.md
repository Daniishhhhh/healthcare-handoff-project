# What is new here, and what is not

Searches ran to 24 December 2026. Sources and search limits are in `docs/RESEARCH.md`.

## Claim, in one sentence

We found no prior clinical handoff system that does not let the receiver accept in the normal way until they have passed a short check **with the handoff hidden and with no way to tick past a miss**, questions whose wording and answer keys are computed by fixed rules from the handoff's structured fields; we build one, measure what such a check can and cannot catch, and publish a fault benchmark that other handoff gates can be run against.

What the code does, to be said with the claim:
- The check passes with no first answer wrong when 2 or 3 facts are asked, and with **at most one of four** wrong when 4 are asked (an unstable patient or critical priority, if there is enough to ask). So a receiver can miss a fact and still accept.
- After 3 failed checks on the same content no new one starts.
- Two other paths do not need a passed check: an **audited emergency override** by the receiver, with a typed reason, and an **admin reassignment**, which moves responsibility and that person's open tasks.

## The decision

The rule set in advance was: build A + B + C unless a system already does A for clinicians, and if one does, narrow A or lead with B + C.

One partly does. So:

| Idea | Decision | Why |
|---|---|---|
| **A** receiver check | **Kept, but narrowed** to the exact combination above | `shift-handoff-kit` already blocks acceptance on a rule-checked read-back. The handoff stays visible there, and ticking a box clears a miss. |
| **B** per-task custody | **Built, not claimed as new** | Air traffic control and workflow standards already require it, and verified clinical delegation has been published. Our part is the engineering and the check that the code obeys the rule. |
| **C** fault benchmark | **Claimed as a resource**, not as a method | Planting faults to test clinical software is old. We found no public set aimed at handoff readiness gates that works across systems. |

Three independent sceptics were asked to show that the idea is not new. All three rated A "obvious combination", B "obvious combination" and C "narrow novelty". None found one source containing all of A. **A reviewer may reasonably call A an obvious combination. The defence is the evidence, not the idea alone.**

## Closest prior work

| Source | What it already has | What it does not have |
|---|---|---|
| [shift-handoff-kit](https://github.com/moataz-eldekin/shift-handoff-kit), December 2026 | A clinical app whose server refuses acceptance until plain code finds every key point said back or ticked; misses are shown to the sender. We read this in its source (`app/lib/readback.ts`, `acceptHandoff` in `app/lib/pipeline.ts`). | The handoff is visible while reading back. A tick clears a miss. No questions. |
| [Handoff Quiz](https://github.com/warmarkn/handoff-quiz), October 2026 | Rule-built questions from a clinical sign-out, asked without showing it, quoting the source line | A study aid. No transfer of responsibility. |
| [Sealed-Plan publication](https://github.com/unpatentable/innovation-sealed-plan-handoff-fit-test-with-receptor-model-inversion-of-receiver-understan), December 2026 | Hides parts of the handoff, weights by criticality, shows gaps to both sides, logged bypass | A proposal that relies on language models and opens by itself after 90 seconds |
| [Research proposal, Unjuno issue 6112](https://github.com/Unjuno/agent-interface/issues/6112), 2026 | The receiver restates critical fields; mismatches are resolved before responsibility starts, with deterministic checks and an emergency release | A proposal for AI-to-human takeover: not clinical, no participants |
| [PKAT, Bates et al. 2014](https://pubmed.ncbi.nlm.nih.gov/24482325/), doi 10.1002/jhm.2147 | Questions about one patient, answered around 90 real ICU handoffs. The authors wrote that pairs "could use the PKAT as a final handoff safety check to confirm consensus before transfer of responsibility." | Suggested, not built. Measures agreement between people, with no answer key. |
| [Beskow et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5391302/) and [US5799282A](https://patents.google.com/patent/US5799282A/en), 1998 | Show supporting text after a wrong answer (Beskow: the matching consent section; the patent: a new explanation), then ask a different or differently worded question | Consent, not handoff. The patent does not quote the source line. |
| [US12325453B2](https://patents.google.com/patent/US12325453B2/en), 2025 | Its description discloses that a wrong multiple-choice answer can block handover | Car to driver. The claims cover a confusion gate, not the question. |

The four closest items appeared between October and December 2026. Several groups are working on this at once, so the search should be repeated before anything is submitted.

## Do not write
- "the first", "novel loop", "nobody checks the receiver", "ensures" or "proves understanding"
- "validated benchmark", "improves patient safety", "reduces errors"
- "a guarantee that no task lacks an owner" without saying what was checked, on which model and under which assumptions

## The hardest question to expect
*Why not just use read-back, which covers every point instead of a sample?* It is a fair question, and for long handoffs read-back may well catch more. `docs/EVALUATION.md`, amendment 1, compares the two directly. Its break-even point assumes that a correction shown after a miss is always taken in. If a shown line is ignored as often as a highlighted one is ticked unread, read-back is never worse than our check at any setting (algebra written after a review; `experiments/DEVIATIONS.md`, 13).
