# API contract

Shared by the backend and web lanes. Change it here first, then in code.

## Serving
- `python main.py` serves everything on one port (default 8000): the API under `/api`, the built web app at `/`.
- Inside the code the API app (`app.main:app`) has no `/api` prefix, so tests call `/handoffs`. `main.py` mounts it at `/api`.
- The web client always calls `/api/...`. In development Vite proxies `/api` to port 8000 and strips the prefix.

## Conventions
- Times: stored as naive UTC. Requests may send any ISO 8601 offset; the server converts to UTC. A value with no offset is read as UTC. **Every datetime in a response ends in `Z`.** The web app converts `datetime-local` values with `new Date(v).toISOString()`.
- Errors: `{"error": CODE, "message": text, "details"?: object}`.
  401 = not signed in, invalid token, or inactive user. 403 = signed in but not allowed. 404 = not found. 409 = state or version conflict. 422 = invalid body. 413 `REQUEST_TOO_LARGE` = a body over 1,000,000 bytes (`MAX_BODY_BYTES`).
- A field the call does not take is 422, on patients, handoffs (also their action bodies), tasks and checks. Spaces around a text are dropped, and do not make it new content. A text made only of combining marks has no visible character.
- Abuse limits, counted per server process: after 10 failed logins for one account from one address, or 50 from one address, within 5 minutes, and after 20 signups from one address within an hour, the answer is 429 `TOO_MANY_ATTEMPTS` with `Retry-After`.
- `/docs`, `/redoc` and `/openapi.json` exist only in development (`DEBUG=True` or a SQLite database).
- Lists: `{"total": int, "limit": int, "offset": int, "items": [...]}`; query `limit` (1-100, default 50), `offset` (0 to 2^63-1).
- Concurrency: handoffs and items carry an integer `version`. Every write is compare-and-swap. Mutating bodies accept optional `expected_version`; if it is stale the answer is 409 `VERSION_CONFLICT` with `details.current_version`. Any change to an item also bumps its parent handoff's version.

## Auth and users
| Call | Who | Notes |
|---|---|---|
| `POST /auth/signup` `{email, password, role}` | anyone | password >= 12 chars with 1 uppercase, 1 digit, 1 special, and at most 72 bytes in UTF-8. Emails are stored in lower case and matched ignoring case. `role` may be `intern` or `nurse` only (default `intern`). `doctor` or `admin` gives 403 `ROLE_NOT_SELF_ASSIGNABLE`. |
| `POST /auth/login` `{email, password}` | anyone | `{access_token, token_type, expires_in, user: {id, email, role, is_active, created_at}}`. The web app uses `user` from here and never decodes the token. |
| `GET /auth/me` | signed in | the same `user` object |
| `GET /users?q=&limit=&offset=` | signed in | list of `{id, email, role}` for active users, for the assignee picker |
| `PATCH /users/{id}` `{role?, is_active?}` | admin | returns the `user` object; audited; the last active admin cannot be demoted or deactivated (409 `LAST_ADMIN`) |

A login password over 72 bytes is refused like a wrong one (401), and over 1024 characters is 422. `q` is at most 255 characters. An admin who is demoted or deactivated while their `PATCH` is running gets 403.

The role and active flag are read from the database on every request, never trusted from the token.

`python main.py` upgrades the database with Alembic before it starts. A database that has the application's tables but no Alembic revision is refused with a message and left unchanged. With `--demo`, demo accounts that already exist are kept and the server starts.

After `alembic upgrade head`, `python -m app.seed admin --email X` creates the first admin (password from `SEED_ADMIN_PASSWORD` or a hidden prompt), and `python -m app.seed demo [--force]` creates synthetic demo data and prints its random passwords once (`--force` is needed for a database that is not SQLite).

Receivers and task assignees (create and update): an unknown id is 404 `USER_NOT_FOUND`. An inactive receiver, or one who is the sender, is 422 `INVALID_RECEIVER`; an inactive task assignee is 422 `INVALID_ASSIGNEE`. A task may be assigned to the sender.

## Patients
A duplicate MRN is 409 `MRN_ALREADY_EXISTS`.

Patient: `{id, mrn, name, date_of_birth, created_by, created_at, updated_at}`; `date_of_birth` may be null.

| Call | Who |
|---|---|
| `GET /patients` | list, scoped |
| `POST /patients` `{mrn, name, date_of_birth?}` | doctor, admin |
| `GET /patients/{id}` | scoped, else 403 |

Scope: admin sees all. Others see patients they created, or that appear in a handoff they sent, received or have a task in.

## Handoffs
| Call | Who |
|---|---|
| `GET /handoffs?status=&patient_id=` | list, scoped: sender, receiver, task owner, admin |
| `POST /handoffs` | doctor, admin; must have access to the patient; the receiver must be an active user and not the sender |
| `GET /handoffs/{id}` | sender, receiver, admin |
| `PATCH /handoffs/{id}` | sender, DRAFT only, partial body: a field left out is kept, null clears `pending_tests`, `medication_changes` or `additional_notes` and is 422 for the other fields; `patient_id` cannot be changed |
| `POST /handoffs/{id}/submit` | sender; DRAFT to PENDING_REVIEW; runs the readiness gate (409 `HANDOFF_NOT_READY`, `details.failures`) |
| `POST /handoffs/{id}/readiness-check` | sender, receiver, admin |
| `POST /handoffs/{id}/accept` | receiver only; PENDING_REVIEW only |
| `POST /handoffs/{id}/escalate` `{reason}` | sender, receiver, admin; never from COMPLETED (409) |
| `POST /handoffs/{id}/resolve-escalation` `{action_taken}` | sender, receiver, admin; ESCALATED to PENDING_REVIEW |
| `POST /handoffs/{id}/complete` | sender, receiver, admin; ACCEPTED only; 409 `OPEN_ITEMS` with `details.item_ids` while any item is not COMPLETED |

Status changes: DRAFT to PENDING_REVIEW (submit), PENDING_REVIEW to ACCEPTED (accept), ACCEPTED to COMPLETED (complete), PENDING_REVIEW or ACCEPTED to ESCALATED (escalate), ESCALATED to PENDING_REVIEW (resolve). COMPLETED is final. Anything else is 409 `INVALID_STATE_TRANSITION`. Escalating a handoff that is already ESCALATED, or a draft, is 409 `INVALID_STATE_TRANSITION`. Returning to PENDING_REVIEW or DRAFT clears `accepted_at`.

Resolve always returns to PENDING_REVIEW, where the receiver must accept again.

Nothing escalates by itself: no scheduler runs, so an overdue task or deadline changes no status.

The readiness gate also fails when the receiver's account is not active. `is_ready` is false in DRAFT (return sets it back); afterwards it is updated on submit and every item change, not on accept or resolve. It does not change by itself when a deadline passes or an account is deactivated, so use readiness-check for the current answer.

Replacing the receiver of a draft moves the old receiver's tasks to the new one (audited as REASSIGN). `reason` and `action_taken` are trimmed and must then be 1-255 characters.

submit, accept, resolve-escalation, complete and PATCH return the handoff; escalate returns `{escalation_event, handoff_status}`.

Handoff: `id, patient_id, patient_name, created_by, created_by_email, assigned_to, assigned_to_email, status, priority, is_ready, diagnosis_summary, pending_tests, medication_changes, follow_up_deadline, additional_notes, version, created_at, updated_at, accepted_at, completed_at`.
`status`: DRAFT, PENDING_REVIEW, ACCEPTED, COMPLETED, ESCALATED. `priority`: LOW, MEDIUM, HIGH, CRITICAL.

## Items (tasks)
| Call | Who |
|---|---|
| `GET /handoffs/{id}/items` | sender, receiver, admin: `{handoff_id, item_count, items: [...]}`; a task owner who is none of these gets only their own tasks, and `item_count` counts those |
| `POST /handoffs/{id}/items` | sender, receiver, admin; never when COMPLETED (409) |
| `GET /handoffs/{id}/items/{item_id}` | sender, receiver, admin, the item's assignee |
| `PATCH /handoffs/{id}/items/{item_id}` `{status?, description?, due_date?, expected_version?}` | same as above, but only sender, receiver and admin may send `description` or `due_date`; never when COMPLETED (409) |

Lists are newest first. A task owner who is not the sender or receiver sees the handoff in the list but cannot open it with `GET /handoffs/{id}`.

Item: `id, handoff_id, title, description, item_type, assigned_to, assigned_to_email, due_date, status, version, created_at, updated_at, completed_at`.
An item moves freely between the three statuses while its handoff is not COMPLETED; reopening clears `completed_at`, and a later completion sets a new time. Sending COMPLETED to an already completed item keeps the original time. An unknown status is 422.

`PATCH` needs at least one of `status`, `description` and `due_date`; a field left out is kept, null is 422, and `due_date` must be in the future. This is how a task that blocks the readiness gate is corrected.

`item_type`: LAB_TEST, MEDICATION, FOLLOW_UP, MONITORING, CONSULTATION, OTHER. `status`: OPEN, IN_PROGRESS, COMPLETED.

---

# Phase 4 (replaces the above where they differ)

## Handoff: new fields
`illness_severity` (STABLE, WATCHER, UNSTABLE or null), `allergy_status` (UNKNOWN, NONE_KNOWN, HAS_ALLERGIES), `facts: [{id, kind, payload}]`, `responsible_id`, `responsible_email`, `content_version`, `acknowledged_warnings: [{code, field, reason, user_id, at}]`,
`check: {open_check_id | null, passed: bool, failed_count, void_count, attempts_left}` (about the current content),
`override: {reason, at, skipped: [...]} | null` (the last override; it stays after later accepts and returns),
`returned: {reason, at, by_email} | null` (the latest return, only while DRAFT),
`escalation: {reason, action_taken, at, by_email} | null` (the latest escalation, only while ESCALATED; `action_taken` is the text recorded with the escalation itself, not the one of resolving it, and is null when a person escalated in the app; `by_email` is null when the system escalated).
- `check.passed` is true after a passed check on the current content, also once the accept has used it up, for as long as the handoff stays accepted (`accepted_at` set), except when the present accept is an override that skipped the check. Resolving an escalation clears `accepted_at`: `passed` is then false and a new check is needed.
- `returned` and `escalation`, like every other field, are not in the reduced entry of a receiver with an open check.
- `POST /handoffs` and `PATCH /handoffs/{id}` (sender, DRAFT) accept `illness_severity`, `allergy_status` and `facts: [{kind, payload}]`. Sending `facts` replaces the whole list.
- Access: sender, receiver, `responsible_id`, admin.

Payloads: MEDICATION `{drug, action: START|STOP|INCREASE|DECREASE|HOLD, dose?, route?, frequency?, reason?}`; ALLERGY `{substance, reaction?, severity?: MILD|MODERATE|SEVERE}`; CONTINGENCY `{condition, action}`.

## Gate
Finding: `{code, level: BLOCK|WARN, field, message, fix}`. `field` looks like `summary`, `facts[<fact id>].dose` or `items[<item id>].due_date`.
- `POST /handoffs/{id}/readiness-check` -> `{handoff_id, is_ready, blocks: [Finding], warnings: [Finding], checked_at}`. `is_ready` means no blocks.
- `POST /handoffs/{id}/submit` `{acknowledgements: [{code, field, reason}], expected_version?}`. 409 `HANDOFF_NOT_READY` with `details.blocks`; 409 `WARNINGS_NOT_ACKNOWLEDGED` with `details.warnings`. A reason has at least 5 characters.

## Handoff actions
| Call | Who, when |
|---|---|
| `POST /handoffs/{id}/return` `{reason}` | sender or receiver; PENDING_REVIEW to DRAFT |
| `POST /handoffs/{id}/accept` `{expected_version?, override?: bool, reason?}` | receiver. Normal: PENDING_REVIEW, all tasks decided, passed check. 409 `CHECK_REQUIRED` or `UNDECIDED_TASKS` (`details.item_ids`). Override: PENDING_REVIEW or ESCALATED, `reason` at least 10 visible characters |
| `POST /handoffs/{id}/escalate` `{reason}` | sender, receiver, responsible, admin; PENDING_REVIEW or ACCEPTED only |
| `POST /handoffs/{id}/reassign` `{to, reason}` | admin; moves responsibility and that person's open tasks |

## Tasks
Item: `assigned_to` and `assigned_to_email` are replaced by `owner_id, owner_email, proposed_to, transfer_state (NONE|PROPOSED|ACCEPTED|DECLINED|QUERIED), pending_decision (ACCEPT|DECLINE|QUERY|null), transfer_note, reply_note`. `POST .../items` no longer takes an assignee: the creator owns the task, and in a draft it is proposed to the receiver. The receiver cannot add tasks to a draft (403): a replaced receiver must not keep access through a task of their own.
| Call | Who, when |
|---|---|
| `POST /handoffs/{id}/items/{item_id}/decision` `{decision: ACCEPT|DECLINE|QUERY, note?}` | the person it is proposed to. In PENDING_REVIEW it is recorded and can be changed until accepting; after acceptance it takes effect at once, and a second decision by the same person on that task is 409 `INVALID_STATE_TRANSITION`. DECLINE and QUERY need a note |
| `POST .../reply` `{note}` | the owner, on a QUERIED task; proposes it again |
| `POST .../propose` | the owner, after acceptance; proposes it to the other party |
| `POST .../reassign` `{to, reason}` | admin |
| `PATCH .../items/{item_id}` `{status}` | the owner or an admin; from ACCEPTED on |
| `PATCH .../items/{item_id}` `{title?, description?, item_type?, due_date?}` | the sender, DRAFT only; corrects a task and bumps `content_version` |
| `GET /me/tasks` | open tasks I own, or that are proposed to me: `{owned: [...], proposed: [...]}`, each with `handoff_id` and `patient_name` |

## Receiver check
| Call | Answer |
|---|---|
| `POST /handoffs/{id}/checks` `{timezone?}` | receiver, PENDING_REVIEW. Starts a check or returns the open or passed one: **Check**. The body is optional; see Times in a check. 409 `CHECK_ATTEMPTS_USED` after 3 failures on this content |
| `GET /checks/{check_id}` | **Check** |
| `POST /checks/{check_id}/answers` `{question_id, option_id}` | `{correct: bool, source_line: string or null, check: Check}`; `source_line` only when wrong |
| `POST /checks/{check_id}/reopen` | **Check** with status VOID, or FAILED (uses up an attempt) if a first answer in it was already wrong or the receiver has already had 2 VOID reopens on this content |
| `GET /me/missed-facts` | `{total_checks, by_kind: [{kind, field, asked, missed}]}` for handoffs I sent; first answers only |

**Check**: `{id, handoff_id, status: OPEN|PASSED|FAILED|VOID|CONSUMED, asked, budget, question: {id, prompt, is_follow_up, options: [{id, text}]} | null}`. "I am not sure" is always the last option.

An escalation ends an open check (VOID). An accept with an override ends it as FAILED, which uses up an attempt. The receiver is never asked about tasks they added themselves after an earlier accept, nor who owns a task they already hold.

### Times in a check
`timezone` is an IANA name such as `Asia/Kolkata`; the default is `UTC` and an unknown name is 422. Every time and date in that check's prompts, options and source lines is in that zone. A time is written `25 Dec 2026, 10:41 UTC+05:30` (`UTC` alone when the offset is zero), with the offset in force at that instant; a date is written `25 Dec 2026`, and a question about a date names the zone. The web app writes every time in exactly this form, in the browser's zone, and sends that zone, so that someone who read the page can recognise the answer word for word. A check that is already open or passed is returned as it was built, in its own zone.

While a check is OPEN, that user gets 423 `CHECK_IN_PROGRESS` with `details: {check_id}` from `GET /handoffs/{id}`, its items and readiness check. In lists and `/me/tasks` the entry holds only `id, patient_name, status, locked: true, check_id`; in `/me/tasks` such entries come first. No other response or error detail may show content of that handoff.

## Users
`PATCH /users/{id}` deactivating someone who owns open tasks or is responsible for an unfinished handoff: 409 `OWNS_OPEN_WORK`.
