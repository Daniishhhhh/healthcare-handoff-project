# API contract (Phase 1)

Shared by the backend and web lanes. Change it here first, then in code.

## Serving
- `python main.py` serves everything on one port (default 8000): the API under `/api`, the built web app at `/`.
- Inside the code the API app (`app.main:app`) has no `/api` prefix, so tests call `/handoffs`. `main.py` mounts it at `/api`.
- The web client always calls `/api/...`. In development Vite proxies `/api` to port 8000 and strips the prefix.

## Conventions
- Times: stored as naive UTC. Requests may send any ISO 8601 offset; the server converts to UTC. A value with no offset is read as UTC. **Every datetime in a response ends in `Z`.** The web app converts `datetime-local` values with `new Date(v).toISOString()`.
- Errors: `{"error": CODE, "message": text, "details"?: object}`.
  401 = not signed in, invalid token, or inactive user. 403 = signed in but not allowed. 404 = not found. 409 = state or version conflict. 422 = invalid body.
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

After `alembic upgrade head`, `python -m app.seed admin --email X` creates the first admin (password from `SEED_ADMIN_PASSWORD` or a hidden prompt), and `python -m app.seed demo [--force]` creates synthetic demo data and prints its random passwords once (`--force` is needed for a database that is not SQLite).

Receivers and task assignees (create and update): an unknown id is 404 `USER_NOT_FOUND`. An inactive receiver, or one who is the sender, is 422 `INVALID_RECEIVER`; an inactive task assignee is 422 `INVALID_ASSIGNEE`. A task may be assigned to the sender.

## Patients
A duplicate MRN is 409 `MRN_ALREADY_EXISTS`.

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
| `POST /handoffs/{id}/accept` | receiver only; PENDING_REVIEW only; runs the readiness gate again |
| `POST /handoffs/{id}/escalate` `{reason}` | sender, receiver, admin; never from COMPLETED (409) |
| `POST /handoffs/{id}/resolve-escalation` `{action_taken}` | sender, receiver, admin; ESCALATED to PENDING_REVIEW, or to DRAFT (see below) |
| `POST /handoffs/{id}/complete` | sender, receiver, admin; ACCEPTED only; 409 `OPEN_ITEMS` with `details.item_ids` while any item is not COMPLETED |

Status changes: DRAFT to PENDING_REVIEW (submit), PENDING_REVIEW to ACCEPTED (accept), ACCEPTED to COMPLETED (complete), any of the first three to ESCALATED (escalate), ESCALATED to PENDING_REVIEW or DRAFT (resolve). COMPLETED is final. Anything else is 409 `INVALID_STATE_TRANSITION`. Escalating an ESCALATED handoff records another event and an audit row, and changes no status. Returning to PENDING_REVIEW or DRAFT clears `accepted_at`.

Resolve goes to PENDING_REVIEW only for a handoff that was submitted and passes the readiness gate now. Otherwise it goes to DRAFT, where the sender can correct it (deadline, receiver, text) and must submit it again. Clients must read `status` from the response.

The readiness gate also fails when the receiver's account is not active. `is_ready` is false in DRAFT; afterwards it is updated on submit, accept, resolve and every item change. It does not change by itself when a deadline passes or an account is deactivated, so use readiness-check for the current answer.

Replacing the receiver of a draft moves the old receiver's tasks to the new one (audited as REASSIGN). `reason` and `action_taken` are trimmed and must then be 1-255 characters.

submit, accept, resolve-escalation, complete and PATCH return the handoff; escalate returns `{escalation_event, handoff_status}`.

Handoff: `id, patient_id, patient_name, created_by, created_by_email, assigned_to, assigned_to_email, status, priority, is_ready, diagnosis_summary, pending_tests, medication_changes, follow_up_deadline, additional_notes, version, created_at, updated_at, accepted_at, completed_at`.
`status`: DRAFT, PENDING_REVIEW, ACCEPTED, COMPLETED, ESCALATED. `priority`: LOW, MEDIUM, HIGH, CRITICAL.

## Items (tasks)
| Call | Who |
|---|---|
| `GET /handoffs/{id}/items` | sender, receiver, admin: `{handoff_id, item_count, items: [...]}` |
| `POST /handoffs/{id}/items` | sender, receiver, admin; never when COMPLETED (409) |
| `GET /handoffs/{id}/items/{item_id}` | sender, receiver, admin, the item's assignee |
| `PATCH /handoffs/{id}/items/{item_id}` `{status?, description?, due_date?, expected_version?}` | same as above, but only sender, receiver and admin may send `description` or `due_date`; never when COMPLETED (409) |

Lists are newest first. A task owner who is not the sender or receiver sees the handoff in the list but cannot open it with `GET /handoffs/{id}`.

Item: `id, handoff_id, title, description, item_type, assigned_to, assigned_to_email, due_date, status, version, created_at, updated_at, completed_at`.
An item moves freely between the three statuses while its handoff is not COMPLETED; reopening clears `completed_at`, and a later completion sets a new time. Sending COMPLETED to an already completed item keeps the original time. An unknown status is 422.

`PATCH` needs at least one of `status`, `description` and `due_date`; a field left out is kept, null is 422, and `due_date` must be in the future. This is how a task that blocks the readiness gate is corrected.

`item_type`: LAB_TEST, MEDICATION, FOLLOW_UP, MONITORING, CONSULTATION, OTHER. `status`: OPEN, IN_PROGRESS, COMPLETED.
