# Report, 24 December 2026

**The contribution in one sentence.** We found no prior clinical handoff system in which the receiver cannot accept in the normal way until they pass a short check, with the handoff hidden, no way to tick past a miss, and questions and answers computed by fixed rules; we built one, measured what it can and cannot catch, and made a fault benchmark for handoff gates.

**Closest prior work.** [shift-handoff-kit](https://github.com/moataz-eldekin/shift-handoff-kit) (December 2026) already blocks acceptance until the receiver has said back or ticked every key point. The handoff stays visible there and a tick clears a miss. Three sceptical reviewers called our idea an obvious combination of known parts, so the evidence has to carry it. See `NOVELTY.md`.

## What works

One command serves everything: login, patients, handoffs, readiness gate, accept or decline per task, the receiver check, the emergency override, and the sender's missed-facts page.

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv -r requirements.txt
.venv\Scripts\python main.py --demo        # then open http://localhost:8000
.venv\Scripts\python -m pytest -q -n 3     # 1,753 passed
```

The demo logins are printed in the terminal the first time you start it. To get new ones, stop the server, delete `test.db` and start again. These steps were tried in the real project folder, where the first two are already done. A fresh clone of this branch also passes all tests and reproduces the benchmark and receiver-check results exactly. The long searches and the 200-trial races were only repeated there in a very small size.

## Results (all simulated, synthetic data)

| Question | Original | Now |
|---|---|---|
| Planted faults the gate catches | 45 of 1,200 (3.7%) | **282 of 1,200 (23.5%)** |
| Clean handoffs wrongly blocked | 0 of 600 | 0 of 600 |
| Clean handoffs with a needless warning | 600 of 600 | **538 of 600**, target under 10% **missed** |
| Two people accept at once, both succeed | 175 of 200 | **0 of 200** |
| Crash during accept leaves a half-saved record | 9 of 12 points | **0 of 8 points** |
| Passing the check without opening the handoff (stable, watcher, unstable) | no check | 36%, 27%, **76%** |

## What is weak, failed or not verified

- **The check can be passed without reading**, most easily for unstable patients and for handoffs with few facts. Never claim that it proves reading.
- **Plain read-back can do better.** In our example it leaves 0.5 unnoticed misses against our 1.4, even if every correction we show is taken in. Expect this question from an examiner.
- **The gate still misses about three faults in four, and one of our two registered targets failed:** it did not beat the original on wrong blocks (both had none) and it warns far too often.
- The search of the finished app through its API stopped at a time limit. Only the rules themselves were searched completely, with up to two tasks.
- **Not verified:** PostgreSQL, real load, real clinical wording, screen readers, any real person using it.
- **Confirmed but not fixed:** nine smaller problems, among them outdated web packages with known vulnerabilities. See `KNOWN_ISSUES.md`.
- **Skipped:** idea D (rules that earn their place), and a TLA+ specification. About four hours of the night were lost, probably to the laptop sleeping.

## Decisions for you

1. **Allow no wrong answer for unstable patients?** It cuts 76% to 45%, but a careful reader who misses 1 fact in 10 would pass the first try 66% of the time instead of 95%. I would do it, because retries and the override remain.
2. **Drop the gate rule that warns when a task is due after the follow-up date?** It causes most needless warnings (538 would become 239) but also 49 of the 282 catches. A changed gate needs new test cases.
3. **Ask Danish to add a licence file.** The old README said MIT, but there is none.
4. **Change the old database password** if it was ever used anywhere. It is still in the git history.
5. **Repeat the prior-art search before you submit.** The four closest items are all from October to December 2026.
6. **Ask your college about ethics approval** before trying `PILOT_STUDY.md` with classmates.

## Pushing

I have pushed nothing. An earlier state of this branch (`2c04495`) has been on your fork since 12:35 today, probably from VS Code's "Publish Branch" button. To send the finished version:

```powershell
cd C:\Users\toruc\OneDrive\Desktop\FYP\healthcare-handoff-project
git push origin receiver-verified
```

Every choice made along the way is in `DECISIONS.md`.
