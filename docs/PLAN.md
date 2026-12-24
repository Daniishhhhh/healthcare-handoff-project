# Plan (Phases 4 to 6)

Contribution: **A** receiver-verified acceptance, **B** per-task custody, **C** a handoff fault benchmark as evidence.
D (rules that earn their place) is a stretch goal and has no lane; it is dropped unless everything else is finished.

This is the build specification. Request and response shapes are in `docs/API_CONTRACT.md`, section "Phase 4". Revised once after an independent critique; what changed is listed at the end.

**The claim we want to be able to support:** acceptance needs a passed check on the current content or an audited override, and a task changes owner only by the new owner's explicit acceptance or an audited admin reassignment. Nothing about clinical understanding or patient safety.

## 1. Data model (migration 0002, one lane only)

**handoffs**, new columns
- `illness_severity`: STABLE, WATCHER, UNSTABLE; nullable in DRAFT, required to submit
- `allergy_status`: UNKNOWN (default), NONE_KNOWN, HAS_ALLERGIES
- `responsible_id` NOT NULL: who is accountable for the patient now. The sender until first acceptance, then the receiver.
- `content_version`: bumped only when clinical content changes (summary, severity, allergy status, facts, deadline, notes, task title, type, description, due date, task added to a draft). A task added after acceptance does not bump it, and an edit that leaves every value as it was does not either. `version` stays for compare-and-swap and changes on every write.
- `acknowledged_warnings`: JSON list of `{code, field, reason, user_id, at}`

**handoff_facts**, new: `id, handoff_id, kind, payload (JSON), position, created_at`. Payload validated by kind:
- MEDICATION `{drug, action: START|STOP|INCREASE|DECREASE|HOLD, dose?, route?, frequency?, reason?}`
- ALLERGY `{substance, reaction?, severity?: MILD|MODERATE|SEVERE}`
- CONTINGENCY `{condition, action}`

Pending tests are not facts. They are LAB_TEST items, because they need an owner and a deadline. The free-text `pending_tests` and `medication_changes` stay as optional notes.

**handoff_items**: the `assigned_to` column becomes `owner_id` NOT NULL (a SQLAlchemy `synonym` named `assigned_to` keeps old code working until step 3). New: `proposed_to` nullable, `transfer_state` (NONE, PROPOSED, ACCEPTED, DECLINED, QUERIED), `pending_decision` nullable (ACCEPT, DECLINE, QUERY), `transfer_note` nullable, `reply_note` nullable.

Migrating old rows: decided by `accepted_at IS NOT NULL`, not by status. If set: `owner_id = assigned_to`, state ACCEPTED, `responsible_id = handoffs.assigned_to`. Otherwise `owner_id = created_by`, `proposed_to = handoffs.assigned_to`, state PROPOSED, `responsible_id = created_by`. The downgrade restores `assigned_to`.

**receiver_checks**: `id, handoff_id, receiver_id, content_version, status (OPEN|PASSED|FAILED|VOID|CONSUMED), budget, first_correct, created_at, finished_at`. At most one OPEN check per handoff.
**receiver_check_questions**: `id (random), check_id, fact_ref, kind, field, prompt, options (JSON [{id, text}]), correct_option_id, is_follow_up, selected_option_id, is_correct, source_line, asked_at, answered_at`

New audit actions: SUBMIT, RETURN, RESOLVE, TASK_ACCEPT, TASK_DECLINE, TASK_QUERY, TASK_REPLY, TASK_PROPOSE, TASK_REASSIGN, REASSIGN, CHECK_START, CHECK_PASS, CHECK_FAIL, CHECK_VOID, ACCEPT_OVERRIDE. `AuditService` must raise on an unknown action instead of silently writing UPDATE.

## 2. Custody: `app/domain/custody.py`, pure, no database

`apply(state, event) -> (new_state, effects)` or raises `Rejected(code)`. The services **and** the state explorer call this same function. State: status, sender, receiver, responsible, active users, `content_version`, the check (status, receiver, content_version) and per task: owner, proposed_to, transfer_state, pending_decision, done.

- Status: DRAFT -submit-> PENDING_REVIEW -accept-> ACCEPTED -complete-> COMPLETED. PENDING_REVIEW -return-> DRAFT (sender or receiver, reason, audited, voids the check and pending decisions). ESCALATED from PENDING_REVIEW or ACCEPTED only; a draft cannot be escalated. Resolve: ESCALATED to PENDING_REVIEW. COMPLETED is terminal.
- Clinical content can change only in DRAFT, so what the receiver was checked on is what they accept. After acceptance the responsible person may still add tasks.
- **Ownership moves only by the new owner's own act**, or an audited admin reassignment. Being named by someone else never makes you the owner.
- A new task is owned by whoever creates it. `proposed_to` may only be the handoff's sender or receiver, and is reset when the receiver changes. In a draft, tasks are proposed to the receiver.
- In PENDING_REVIEW the receiver records a decision per task (`pending_decision`). Decisions take effect in the same transaction as accepting. Declined and queried tasks stay with the sender.
- Accepting needs every proposed task decided (409 `UNDECIDED_TASKS`). With the override, undecided tasks stay with the sender as PROPOSED, so nobody silently receives work.
- After acceptance the owner may propose a task to the other party, or answer a query, and the decision then takes effect at once.
- Only the owner, or an admin, may change a task's work status. Escalating, resolving and returning never change an owner.
- Deactivating a user who owns open tasks or is responsible for an unfinished handoff is refused (409 `OWNS_OPEN_WORK`). An admin first uses task reassign or handoff reassign (moves `responsible_id` and that person's open tasks together).

Invariants
- I1: every open task's owner is an active user.
- I2: that owner took it knowingly: created it, accepted it, or was assigned it by an audited admin act.
- I3: a COMPLETED handoff has no open task, and COMPLETED is never left.
- I4: each ownership change has exactly one audit record, and the records form an unbroken chain.
- I5: ACCEPTED is entered only with a PASSED check by that receiver on that exact `content_version`, or an audited override.
- I6: `responsible` is always one active user and moves only on acceptance or an audited admin act.
- I7: PENDING_REVIEW is first entered only through submit with no BLOCK finding.

That a task has exactly one owner follows from a NOT NULL column and is not claimed as a result. A declined task stays with the sender on paper even if they have gone home, so the claim is "no silent transfer", not "someone is always acting on it". Senders get a "still yours" list. I2 to I7 cover handoffs created after migration 0002.

## 3. Readiness gate: `app/domain/gate.py`, pure

`evaluate(handoff_view, now) -> [Finding(code, level: BLOCK|WARN, field, message, fix)]`. Runs at submit. Accept does not rerun it, because content cannot have changed.

BLOCK: no illness severity; empty summary; allergy status UNKNOWN, or HAS_ALLERGIES with none listed, or NONE_KNOWN with some listed; no deadline or one not in the future; medication without drug or action, or START/INCREASE without a dose; LAB_TEST without a due date; a task due in the past; an inactive receiver or owner; a started or increased drug matching a listed allergy; the same drug both started and stopped; WATCHER or UNSTABLE without a contingency plan.
WARN: STABLE without a contingency plan; medication change without a reason, or with a padded or repeated one; vague wording; no tasks; a task due after the follow-up deadline; PRN drug without an indication; free text in `medication_changes` or `pending_tests` with no matching structured entry.

PRN, STAT, NPO, q8h and similar shorthand are never flagged for being shorthand. Each warning needs its own reason at submit, identified by `{code, field}`; otherwise 409 `WARNINGS_NOT_ACKNOWLEDGED`.

## 4. Receiver check: `app/domain/receiver_check.py`, pure

Order for the receiver: read, decide each task, check, accept.

1. `POST /handoffs/{id}/checks` starts a check bound to `content_version`, or returns the one already open (so a page refresh is safe). Starting, answering or finishing a check never bumps `content_version`.
2. **While it is OPEN** that user, admin or not, gets only id, patient name, status and check id for that handoff from **every** endpoint: reads, lists, items, `/me/tasks`, mutation responses and error details. Direct reads answer 423 `CHECK_IN_PROGRESS`. The lock ends at PASSED, FAILED or VOID.
3. One question at a time. Option order and ids are random; no response says which option is correct before it is answered.
4. A wrong answer, or "I am not sure", shows the exact source line, then asks a different question about the same fact. **That follow-up is teaching only and never counts towards passing.**
5. **Passing depends on first answers only**: none wrong when 2 or 3 facts are asked, at most 1 wrong when 4 are asked. Otherwise FAILED, the handoff opens for reading again, and a new check is needed. Guessing evenly among 4 options therefore passes one check with probability 1/16, 1/64 and 13/256 for 2, 3 and 4 facts.
6. After 3 FAILED checks on the same content, no new check starts (409 `CHECK_ATTEMPTS_USED`). The receiver talks to the sender and returns the handoff, or uses the override.
7. `POST /checks/{id}/reopen` lets the receiver read again at any time. That check becomes VOID, or FAILED if a first answer in it was already wrong, or if the receiver has already closed 2 checks of this content this way without it counting (changed on 24 December: with VOID, someone could guess, give up at every miss and never use up an attempt; later that day, an attack passed every time without reading by restarting checks for free until the right texts were known). The next check prefers facts and fields not yet asked. The sender sees the number of failed and voided checks.
An escalation also ends an open check (VOID; it counts as a reopen only if the receiver escalated).
8. `POST /handoffs/{id}/accept` consumes the PASSED check in the same transaction.
9. **Override**: `accept {override: true, reason}`, at least 10 characters, from PENDING_REVIEW or ESCALATED, whatever the check says, including while a check is OPEN. Audited with what was skipped, and shown to the sender. An override that ends an open check makes it FAILED (changed on 24 December: it was VOID, and a receiver could override, escalate, resolve and start again without ever using up an attempt). ESCALATED always means the handoff was submitted, because drafts cannot be escalated.

Budget: 2 facts for STABLE, 3 for WATCHER, 4 for UNSTABLE or CRITICAL priority.
Askable facts: medications, allergies, contingencies, LAB_TEST items, and always illness severity, allergy status (including "no known allergies") and the follow-up deadline. So a check never has zero questions. Not asked: tasks the receiver added after an earlier accept, and who owns a task the receiver already holds.
Choosing: the high-risk kinds (allergy, medication, contingency, pending test) before the always-available ones, one of each kind first, with the order of kinds and the choice inside a kind random. A question whose answer an earlier check on this content already put on screen (a prompt, or the source line of a miss) is asked only if the budget cannot be filled otherwise. The random generator is passed in, so tests and experiments repeat.
Questions: at least 2 per kind, on different fields. 4 options plus "I am not sure". Wrong options come from fixed synthetic pools, matched in style and length where possible, and are the same in every check for the same question (seeded from the server secret), so that restarting does not show which text is constant. An option may never also be true for this handoff (compared after normalising), and a prompt may not give away another question's answer.
Records: first answers are stored apart from follow-ups. `GET /me/missed-facts` gives a sender counts by kind and field over their own handoffs, without naming receivers.

Known limits, for the README: a second tab opened beforehand, a screenshot, a printout or a colleague defeats hiding; a sender's own wording can stand out against pool-made options; correct answers show recall of selected facts, not clinical understanding; a prompt of one question can name another's answer and a missed question shows its source line, so someone who never opens the handoff can still collect the facts from the at most 5 checks they see on one content (measured on 24 December with a script and a synthetic handoff of one medication, one allergy and one contingency, after later checks stopped asking what earlier ones had shown; passes out of 80 STABLE, 40 WATCHER, 40 UNSTABLE: using prompts only 9, 6, 24; source lines only 22, 9, 36; both 8, 10, 35; pure guessing 16, 1, 3). An UNSTABLE handoff with few facts is the weak case: it asks 4, allows one miss and has too little left to ask that was not shown. A passed check does not prove the handoff was opened or understood.

Own wording against pool options (measured on 24 December). Drug, allergen, reaction, test title, condition and action are answered by picking among pool entries, so a true value that no pool holds is the only one outside them. A field like that is now asked only when the fact has no other question. A contingency often has none (a threshold with one number is the exception), so this limit is reduced, not removed. Pass rates over 1000 synthetic handoffs per severity, each with one medication, one allergy with a reaction, one contingency in wording outside the pools and one pending test, by someone who knows the pools (STABLE, WATCHER, UNSTABLE), before and after: one check, no source lines 0.323, 0.172, 0.444 and 0.168, 0.062, 0.166; three checks, also copying source lines 0.711, 0.379, 0.968 and 0.463, 0.238, 0.960; for comparison, after the change, copying source lines alone 0.185, 0.193, 0.919 and one guessed check 0.066, 0.016, 0.048.

Restarts and remembered prompts (measured by an independent reviewer on 24 December, before the change above, 200 synthetic handoffs per severity, three failed checks and the two free restarts): remembering prompts and options passed 0.105, 0.175 and 0.630 (STABLE, WATCHER, UNSTABLE) against 0.215, 0.095 and 0.480 for copying source lines, so the two free restarts are worth something to someone who never reads the handoff. A contingency prompt quotes the whole condition or action.

## 5. Web
Structured editor; gate findings with a reason box per warning; the check, with source line after a miss, reopen, and an override that is always visible; accept, decline or query per task, with the current owner always shown; return to sender; "still yours" list; the missed-facts page.

## 6. Lanes

| Step | Lane | Files | Done when |
|---|---|---|---|
| 0 | merge | stabilise lanes into `receiver-verified` | suite and web build green |
| 1 | model | models, schemas, migration, repositories, exceptions, audit actions, `conftest`, `requirements.txt`, router registration in `app/main.py`, `require_no_open_check`, stubs in `app/domain` | old rows survive upgrade and downgrade; suite green |
| 2a | custody | `app/domain/custody.py`, `experiments/custody/explore_model.py`, `tests/custody` | explorer finds no violation and catches 3 deliberately broken guards |
| 2b | gate | `app/domain/gate.py`, `tests/gate` | each rule has a firing and a non-firing test |
| 2c | check | `app/domain/receiver_check.py`, `tests/check` | property tests: one correct option, no true distractor, pass rule exact |
| 2d | web | `web/` | type-check, lint, build |
| 3 | integration | all of `app/services`, `app/api`, seed, `tests/integration` | full journey through the API; Hypothesis state machine against the real API; leak test over every endpoint |
| 4 | attack | own tests | pass unread, leak answers, accept twice, take or lose a task silently: all fail |

2a to 2d run in parallel and touch no shared file; 2a to 2c are pure functions. The benchmark generator is written during step 2, in a folder that holds only the schema and the definitions.
Build freeze 07:45 IST. If late, drop in this order: D, the missed-facts page, contradiction faults.

## 7. What the critique changed
Passing now depends on first answers only (before, copying from the source line always passed). That closed copying within one check, not across the 3 attempts: in E3 (simulated, commit 6de3b9b, before later changes to the check) a source-line copier never passed on the first attempt and still passed within 3 attempts in 7 of 9 settings, all but 10 askable facts with a stable or watcher patient. Drafts cannot be escalated. `content_version` was added so that deciding tasks does not cancel the receiver's own check. Return-to-sender, handoff reassign and the "still yours" list were added. Checks can no longer have zero questions. Free text without structured entries is a warning. The pure lanes no longer depend on the integration step. Kept against its advice, because the brief asks for them: the query option on tasks, benchmark arm 4 and precision.
