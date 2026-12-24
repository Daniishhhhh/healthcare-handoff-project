# Decisions

Choices made overnight without asking, newest last. "IST" is the machine's local time.

| # | Decision | Why |
|---|---|---|
| 1 | **Nothing is pushed**, even after testing. | The brief says commit locally only. A later message said "don't push without proper testing", which could be read as allowing it, so the stricter reading wins. Push commands are in the morning report. |
| 2 | "One main file, not frontend and backend separate" is read as **one project with one entry point**: `python main.py` serves the API and the web app on one port. The backend moved to the repo root, the React source to `web/`. | Merging all code into one literal source file would break the tests and make review impossible. |
| 3 | The test-coverage branch was fetched by URL from the fork's parent and no `upstream` remote was added. | It is not on `origin`. Without the remote, nothing can be pushed there by accident. |
| 4 | Lane worktrees and the Python environment live outside OneDrive. | Avoids file locks and syncing thousands of files. |
| 5 | Self-registration allows `intern` and `nurse` only. An admin grants `doctor` or `admin`. | Doctors can create patients and handoffs, so that role is privileged too. |
| 6 | Accepting is for the named receiver only. An admin can no longer accept for someone else. | Accepting on someone's behalf would defeat any check of what the receiver understood. |
| 7 | An explicit `submit` step was added, and accepting no longer submits a draft automatically. | The sender-side gate needs a moment to run before the receiver is involved. |
| 8 | ESCALATED can no longer jump straight to ACCEPTED, except by the audited emergency override. Drafts cannot be escalated. | Every path to ACCEPTED must pass the same checks. |
| 9 | No licence file was added. | The README claims MIT but the original repo has no LICENSE file. Only its author can grant one. |
| 10 | Passing the check depends on first answers only. The follow-up question after a wrong answer teaches but does not count. | The brief asks for a source line and then another question on the same fact. If that second answer counted, someone who read nothing could always pass by copying from the line. |
| 11 | After 3 failed checks on the same content the receiver must return the handoff or use the override. | Unlimited retries would let guessing succeed in the end. The override keeps urgent care possible. |
| 12 | The override also works on ESCALATED handoffs. | Escalated patients are the most urgent, and the brief says the override is always available. |
| 13 | Clinical content is locked once submitted; `return` sends it back to draft. | What the receiver is checked on must be what they accept. |
| 14 | Medications, allergies and contingency plans share one `handoff_facts` table with a validated JSON payload. | One small migration instead of three tables. The cost is that the database itself does not enforce the payload's shape. |
| 15 | The evaluation protocol was committed before the gate and the benchmark existed. | It can be checked in the git history. |
| 16 | Idea A was narrowed and idea B is no longer claimed as new. | `shift-handoff-kit` (December 2026) already blocks acceptance on a checked read-back. See `docs/NOVELTY.md`. |
| 17 | The evaluation protocol got one amendment before any result existed: a "read-back or tick" comparator. | The closest prior design is a fairer comparison than no check at all. |
| 18 | The Ambe et al. 2026 paper is kept. | It exists: Emergency Medicine Australasia, doi 10.1111/1742-6723.70247, confirmed with Crossref. It argues against checklist-style handover, so it is cited as criticism of our approach. |
| 19 | From 08:12 no subagent runs on Opus. | The owner asked for it. Three workflows were stopped and the unfinished work restarted on Sonnet; finished work was kept. |
| 20 | The 10:00 stop no longer applies. Everything else in the brief does, including no pushing. | The owner's later message asked for most of the work to be finished by the time they return from college. |
| 21 | Reading the handoff again during a check now counts as a failed check if an answer was already wrong. My plan had called it void. | In a simulation, someone who never read the handoff could guess, give up at every miss and still pass nearly always for a stable patient, with no failed check on record (`experiments/receiver/restart.py`; an earlier version of this entry quoted 97.6% from a script that was not kept). |
| 22 | The readiness gate stays exactly as it was when scored, although one rule (`TASK_AFTER_DEADLINE`) warns on 439 of 600 clean handoffs. | Removing it after seeing the results would be tuning to the test. The results show its effect separately. Whether to drop it is the owner's decision, and a changed gate needs new test cases. |
| 23 | At most 2 free restarts of a check per content, and the wrong options of a question never change. | An attacker who never read the handoff passed every time by restarting without answering wrongly and keeping the one option that always came back. |
| 24 | Times are shown in the receiver's own time zone, written the same way on the page and in the check. | The browser review found the check asking in UTC while the page showed local time, so someone who had read it could be marked wrong. |
| 25 | We report that read-back can beat our check. | A reviewer showed that our registered comparison assumes a correction in our check is always taken in, but not in the rival design. With equal inattention, read-back is never worse. I confirmed the algebra. The registered formula stays; the fairer one is added and marked as added later. |
| 26 | Removed the unused background-job setting. Overdue handoffs are not escalated automatically. | The setting did nothing. Building a scheduler is outside the brief. |
| 27 | Opus will be used as a subagent only if Sonnet's repair of the receiver check fails its re-test. | The owner allows it where needed. So far Sonnet's reviews and repairs have been good enough. |
| 28 | An override that ends an open check uses up an attempt, and the receiver is not asked about tasks they added or who owns a task they hold. | An independent attacker overrode, escalated, resolved and started again without ever running out of checks, or answered questions about tasks they had just added. Neither route gives extra attempts or known questions now (tests in `tests/check_api/test_flow.py`). Handoffs with very few facts stay easy to pass unread for the reasons in `docs/PLAN.md`. |
| 29 | No Opus subagent was used for that repair, although decision 27 allowed one. | Each fix was a small rule change, so the main session made it. |
| 30 | The pass rule for unstable patients stays at "one of four may be wrong". A stricter rule was measured but not adopted. | A stricter rule makes urgent acceptance harder, so it is the owner's decision. `experiments/receiver/unread.py` shows what it gains against someone who never reads, and what it costs someone who did. |
| 31 | The message "A unstable patient has no contingency plan" keeps its grammar mistake. | It is in the gate, which must stay exactly as it was when scored. Fix it when the gate is next changed. |
| 32 | The copy of this branch on GitHub was left as it is. | It appeared there on 24 December at 12:35 IST. No session or agent log contains a push, and the branch settings carry the marker of VS Code, so it was probably published from there (not verified). |
