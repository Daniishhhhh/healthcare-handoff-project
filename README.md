# Healthcare Handoff: receiver-verified acceptance

> **Research prototype. Synthetic data only. Not for clinical use.**

When one clinician hands a patient to another, most software checks what the **sender** wrote. This prototype also checks what the **receiver** took in: before responsibility moves, the handoff is hidden and the receiver answers a few short questions about it, starting with the riskier kinds of fact: allergies, medication changes, "if X, do Y" plans and pending tests.

## The one new idea

We found no prior clinical handoff system that combines all of this: normal acceptance needs a passed check, the handoff is hidden during it, a miss cannot be ticked away, and fixed rules compute the questions and the answer key from the handoff's structured fields. Close work exists, some of it only weeks old: see [docs/NOVELTY.md](docs/NOVELTY.md) for what is and is not new.

Two ways around the check exist on purpose: an emergency override and a reassignment by an admin. Both are recorded.

How it works:

1. The sender fills in structured fields: severity, allergies, medication changes, "if X, do Y" plans, and tasks with deadlines. A readiness gate blocks the gaps it has a rule for, such as a missing dose or an unset allergy status, and warns about others. It misses faults it has no rule for (see Results).
2. The receiver reads it, then accepts, declines or queries **each task**. Nobody becomes a task's owner without agreeing to it, apart from an audited reassignment by an admin.
3. The handoff is hidden and the receiver gets 2 questions for a stable patient, 3 for a watcher, 4 for an unstable patient or a critical-priority handoff.
4. A wrong answer shows the exact source line and then, where another can be built, a different question on the same fact. That follow-up teaches but does not count. Passing needs every first answer right. After three failed checks the receiver must return the handoff or use the override.
5. Passing lets them accept. The emergency override is always there: it needs a reason, is recorded, and is shown to the sender.

Questions come from fixed rules, never from a language model, so an answer key cannot be made up.

## Run it

You need Python 3.11, [uv](https://docs.astral.sh/uv/), Node 20.19 or 22.12 (or newer), and git. One command starts everything:

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv -r requirements.txt
.venv/Scripts/python main.py --demo        # Windows
.venv/bin/python main.py --demo            # macOS, Linux
```

Then open http://127.0.0.1:8000. `main.py` sets up the database, builds the web app the first time (this needs npm), and serves the site and the API on one port. `--demo` adds synthetic patients and prints the demo logins once. Without `--demo`, activate the environment and create the first admin with `python -m app.seed admin --email you@example.org`.

Settings are listed in `.env.example`. Never use a secret that has been published anywhere, including in this repository's history.

## Architecture

```mermaid
flowchart LR
  W[Web app<br/>React, web/] -->|/api| M[main.py<br/>one process, one port]
  M --> A[API routes<br/>app/api]
  A --> S[Services<br/>app/services<br/>one transaction per request]
  S --> G[Readiness gate<br/>app/domain/gate.py]
  S --> C[Custody rules<br/>app/domain/custody.py]
  S --> R[Receiver check<br/>app/domain/receiver_check.py]
  S --> D[(SQLite or PostgreSQL<br/>migrations/)]
  X[experiments/] -.-> G
  X -.-> C
  X -.-> R
```

The three rule files are pure functions with no database or clock. The API and the experiments call the same code, so most experiments test what actually runs. The exceptions are listed in [experiments/DEVIATIONS.md](experiments/DEVIATIONS.md).

## Results

Everything here is simulated, on synthetic handoffs. Square brackets are 95% intervals. All tables: [experiments/results/RESULTS.md](experiments/results/RESULTS.md).

### 1. Does the gate catch planted faults?

1,200 handoffs with one planted fault each, and 600 clean ones. The faults were written by a different agent from the one that wrote the gate, and the gate was frozen before it was first run on them. The same person planned both the fault types and the gate, so this is not full independence.

That first test showed one rule, about tasks due after the follow-up date, warning about 439 of 600 clean handoffs. We dropped it and tested the changed gate on 1,800 **new** cases, with the expected result written down first. This is a fresh sample, not an independent test: the generator and its kinds of fault are the same.

| | Original 7 rules, first test | Our first gate, first test | Original 7 rules, new cases | **Gate the app uses now, new cases** |
|---|---|---|---|---|
| Faults caught | 45 of 1,200 (3.7%) | 282 of 1,200 (23.5%) [21.2, 26.0] | 46 of 1,200 (3.8%) | **229 of 1,200 (19.1%)** [17.0, 21.4] |
| of these, by a hard block | 45 | 185 | 46 | 185 |
| Faults that no rule was written for | 0 of 761 | 50 of 761 | 0 of 761 | 4 of 761 |
| Clean handoffs wrongly blocked | 0 of 600 | 0 of 600 | 0 of 600 | 0 of 600 |
| Clean handoffs with a needless warning | 600 of 600 | 538 of 600 (89.7%) | 600 of 600 | **220 of 600 (36.7%)** |

- Our gate catches more than the original, but **still misses about four faults in five**. On the new cases it does best on missing facts (94 of 200) and worst on unclear instructions (3 of 200).
- **Dropping the rule had a price.** On the same new cases our first gate caught 281 faults and the present one 229, all of the difference in impossible deadlines.
- **It met one of our two targets and failed the other.** It caught more than the original rules. But we had also aimed for fewer wrong blocks than the original, which was a tie at zero, and for needless warnings on under 10% of clean handoffs, which it missed by far. The present gate comes closer to that second aim and still misses it.
- Adding the receiver check changes none of these numbers: it cannot ask about something that was never written down.

### 2. Do simultaneous requests, crashes or odd sequences of actions break the handover rules?

| Test | Original code | Finished app |
|---|---|---|
| Accept twice at once: both succeed | 175 of 200 | **0 of 200** |
| Accept while someone escalates: escalation lost | 186 of 200 | **0 of 200** |
| Complete while someone adds a task: closed with open work | 200 of 200 | **0 of 200** |
| Two decisions on one task at once: wrong result | no such feature | **0 of 200** |
| Crash between two writes during accept: half-saved record | 9 of 12 points | **0 of 8 points** |

- We also searched every state the rules can reach with four users and up to two tasks, treating equivalent states as one: 986,880 states, and no broken rule. With three tasks the search ran out of time.
- A similar search through the real API showed that the original code could close a handoff with open work, or reopen a closed one. In the finished app it found nothing, but it **stopped at its time limit**, so that is not proof.
- All of this ran on SQLite on one laptop, before the last two rule changes (the dropped gate rule and the stricter pass rule). Neither touches the ownership code.

### 3. What does the receiver check do?

- **It surfaces only some of what was missed.** Take a handoff of 10 facts for an unstable patient, and a receiver who misses each fact with a chance of 20% and guesses right one time in four. Without a check, 2.0 missed facts go unnoticed on average; with our 4 questions, 1.4, if every correction it shows is taken in.
- **A plain read-back can do better.** In the same setting, a receiver who must go through all 10 points, but ticks one in four of the missed ones unread, is left with 0.5.
- **It can be passed without opening the handoff.** Share of simulated attackers who passed before running out of attempts (exploratory: we wrote this test after seeing the attacks):

| Patient | Questions | Guessing | Best attack we know, typical handoff | The same, handoff with only one fact |
|---|---|---|---|---|
| Stable | 2 | 17% | 36% | 96% |
| Watcher | 3 | 6% | 27% | 100% |
| Unstable | 4 | 2% | **45%** | 99% |

Until 24 December one of the four answers for an unstable patient could be wrong, and the best attack passed 76% of the time. Now every first answer must be right. That cut it to 45%, still the highest of the three. **The price is paid by honest readers:** by calculation, someone who misses 1 fact in 10 now passes a four-question check at the first try 66% of the time instead of 95%, and 96% of the time within three tries.

The one-fact column is a stress test written straight to the database. For watcher and unstable patients the gate would refuse such a handoff, because it has no contingency plan.

Rerun everything with `python -m experiments.run_all` (over an hour on our laptop). The protocol was committed before any result: [docs/EVALUATION.md](docs/EVALUATION.md). Departures from it are in [experiments/DEVIATIONS.md](experiments/DEVIATIONS.md).

## Limitations

- **No people have used it.** Every number comes from synthetic cases and simulated receivers. Nothing here shows that clinicians understand more or that patients are safer. [docs/PILOT_STUDY.md](docs/PILOT_STUDY.md) describes a first small study.
- **A simpler design may do as well or better.** An app that makes the receiver say back or tick every point covers all facts; our check samples 2 to 4. If people ignore a correction equally often in both designs, our own model says read-back never leaves more missed facts than our check. What ours adds is that the handoff is hidden and a miss cannot be ticked away.
- **It can be gamed.** Someone who never opens the handoff often passes, using what the check itself shows (prompts, options and the lines shown after a miss) and knowledge of the source code (table above). So a passed check does not prove that the handoff was read. A second tab opened beforehand, a screenshot or a colleague also defeats the hiding.
- **A right answer shows recall of a fact, not understanding.**
- **The gate warns too often.** It warns about 220 of 600 clean handoffs; we aimed for fewer than 60. Its drug and allergy matching is illustrative, not a clinical reference.
- Nothing escalates by itself: overdue handoffs are only escalated by a person.
- PostgreSQL, real load and real clinical wording are **not verified**.

## Tests

Activate the environment first (`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` elsewhere). The web tests need Node 22.12 or newer.

```bash
python -m pytest -q -n 3
cd web && npm ci && npm run lint && npm test && npm run build
```

## Documents

| File | What is in it |
|---|---|
| [docs/NOVELTY.md](docs/NOVELTY.md) | The claim, and the closest prior work |
| [docs/RESEARCH.md](docs/RESEARCH.md) | Prior-art table, evidence, and the case against us |
| [docs/PLAN.md](docs/PLAN.md) | Design and the rules it must keep |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Protocol, fixed in advance |
| [docs/API_CONTRACT.md](docs/API_CONTRACT.md) | The API calls |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Choices made, with reasons |
| [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) | Confirmed problems that are not fixed yet |
| [docs/PILOT_STUDY.md](docs/PILOT_STUDY.md) | A small study to run next |

## Credit and licence

Built on [healthcare-handoff-project](https://github.com/Daniishhhhh/healthcare-handoff-project) by Danish Sidiq (Daniishhhhh), who wrote the original backend and web app. Their commits are kept unchanged in the history.

The original README says MIT, but that repository has no licence file. Until its author adds one, do not assume you may reuse this code.
