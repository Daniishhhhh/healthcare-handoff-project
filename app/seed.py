"""Create the first admin, or a small synthetic data set.

    python -m app.seed admin --email you@example.com
    python -m app.seed demo [--force]

The admin password is read from SEED_ADMIN_PASSWORD or typed at a hidden
prompt, never taken from the command line, where other users can see it.
Run "alembic upgrade head" first.
"""

import argparse
import getpass
import os
import secrets
import sys
from datetime import date, datetime, timedelta
from typing import List, Optional, Tuple

from pydantic import EmailStr, TypeAdapter, ValidationError as PydanticValidationError
from sqlalchemy import inspect
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.auth.passwords import PASSWORD_RULE, is_strong_password
from app.db.database import engine as configured_engine
from app.db.unit_of_work import unit_of_work
from app.exceptions import BaseAPIException
from app.models.patient import Patient
from app.models.user import RoleEnum
from app.repositories.patient_repo import PatientRepository
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService
from app.services.escalation_service import EscalationService
from app.services.handoff_service import HandoffService
from app.services.readiness_service import ReadinessService
from app.services.user_service import UserService

PASSWORD_VARIABLE = "SEED_ADMIN_PASSWORD"

# @example.com is reserved for examples; names like .test would fail login's email check.
DEMO_ACCOUNTS = (
    ("admin", "demo.admin@example.com", RoleEnum.ADMIN),
    ("medic", "demo.doctor1@example.com", RoleEnum.DOCTOR),
    ("surgeon", "demo.doctor2@example.com", RoleEnum.DOCTOR),
    ("nurse", "demo.nurse@example.com", RoleEnum.NURSE),
    ("intern", "demo.intern@example.com", RoleEnum.INTERN),
)


class SeedError(Exception):
    """A refusal, with the message to show."""


def create_admin(db: Session, email: str) -> str:
    try:
        email = TypeAdapter(EmailStr).validate_python(email)
    except PydanticValidationError:
        raise SeedError(f"{email!r} is not a valid email address")
    if UserRepository(db).find_by_email(email):
        raise SeedError(f"{email} is already registered")

    password = os.environ.get(PASSWORD_VARIABLE)
    if not password:
        password = getpass.getpass("Password for the new admin: ")
        if getpass.getpass("Repeat it: ") != password:
            raise SeedError("The passwords do not match")
    if not is_strong_password(password):
        raise SeedError(PASSWORD_RULE)

    with unit_of_work(db):
        UserService(db).create_user(
            email, password, RoleEnum.ADMIN, reason="Created with app.seed admin"
        )
    return f"Created admin {email}"


def _random_password() -> str:
    # the fixed start satisfies the strength rule; the rest is the secret
    return "A1!" + secrets.token_urlsafe(12)


def _patient(db: Session, mrn: str, name: str, born: date, creator_id: str) -> str:
    patient = PatientRepository(db).create(
        Patient(id=f"demo-{mrn.lower()}", mrn=mrn, name=name, date_of_birth=born,
                created_by=creator_id)
    )
    AuditService(db).log_action(
        user_id=creator_id,
        entity_type="PATIENT",
        entity_id=patient.id,
        action="CREATE",
        new_values=patient.to_dict(),
        reason="Demo data",
    )
    return patient.id


def _demo_records(db: Session, ids: dict) -> None:
    """One handoff in every status, built by the same services the API uses."""
    handoffs = HandoffService(db)
    readiness = ReadinessService(db)
    now = datetime.utcnow()

    first = _patient(db, "DEMO-001", "Synthetic Patient One", date(1958, 3, 12), ids["medic"])
    second = _patient(db, "DEMO-002", "Synthetic Patient Two", date(1971, 8, 4), ids["medic"])
    third = _patient(db, "DEMO-003", "Synthetic Patient Three", date(1990, 1, 27), ids["surgeon"])

    def handoff(patient_id, sender, receiver, priority, summary):
        return handoffs.create_handoff(
            patient_id=patient_id,
            created_by=ids[sender],
            assigned_to=ids[receiver],
            priority=priority,
            diagnosis_summary=summary,
            follow_up_deadline=now + timedelta(days=3),
        ).id

    def task(handoff_id, sender, assignee, title, item_type, description=None, status=None):
        item = handoffs.add_item(
            handoff_id=handoff_id,
            title=title,
            item_type=item_type,
            assigned_to=ids[assignee],
            user_id=ids[sender],
            description=description,
            due_date=now + timedelta(days=2),
        )
        if status:
            handoffs.update_item_status(item.id, status, ids[assignee])

    def move(handoff_id, status, actor):
        if status == "ACCEPTED":
            readiness.assert_ready(handoffs.require_handoff(handoff_id))
        handoffs.transition_status(handoff_id, status, ids[actor])

    draft = handoff(first, "medic", "surgeon", "LOW", "Recovering well after a chest infection.")
    task(draft, "medic", "intern", "Book a clinic visit", "FOLLOW_UP")

    pending = handoff(second, "medic", "surgeon", "HIGH", "Day two after appendix removal.")
    task(pending, "medic", "nurse", "Check the wound dressing", "MONITORING")
    task(pending, "medic", "intern", "Repeat full blood count", "LAB_TEST")
    move(pending, "PENDING_REVIEW", "medic")

    accepted = handoff(third, "surgeon", "medic", "MEDIUM", "Type 2 diabetes, dose being adjusted.")
    task(accepted, "surgeon", "nurse", "Record glucose before meals", "MONITORING",
         status="IN_PROGRESS")
    task(accepted, "surgeon", "medic", "Review metformin dose", "MEDICATION",
         description="Dose raised after three high fasting readings.")
    move(accepted, "PENDING_REVIEW", "surgeon")
    move(accepted, "ACCEPTED", "medic")

    completed = handoff(first, "surgeon", "medic", "LOW", "Fracture review, cast is comfortable.")
    task(completed, "surgeon", "intern", "Collect the X-ray report", "OTHER", status="COMPLETED")
    move(completed, "PENDING_REVIEW", "surgeon")
    move(completed, "ACCEPTED", "medic")
    move(completed, "COMPLETED", "medic")

    escalated = handoff(second, "surgeon", "medic", "CRITICAL", "Fever and rising heart rate.")
    task(escalated, "surgeon", "nurse", "Take blood cultures", "LAB_TEST")
    move(escalated, "PENDING_REVIEW", "surgeon")
    EscalationService(db).escalate_handoff(
        handoff_id=escalated,
        triggered_by="MANUAL",
        reason="Condition worsening",
        user_id=ids["surgeon"],
        action_taken="Senior review requested",
    )


def create_demo(db: Session) -> str:
    repo = UserRepository(db)
    if any(repo.find_by_email(email) for _, email, _ in DEMO_ACCOUNTS):
        raise SeedError("The demo accounts already exist; nothing was changed")

    ids, lines = {}, []
    with unit_of_work(db):
        users = UserService(db)
        for name, email, role in DEMO_ACCOUNTS:
            password = _random_password()
            ids[name] = users.create_user(email, password, role, reason="Demo data").id
            lines.append(f"  {email}  {role.value}  {password}")
        _demo_records(db, ids)

    # only once everything is saved
    return "\n".join(
        ["Created synthetic demo data. These passwords are shown only now:", *lines]
    )


def _parse(argv: Optional[List[str]]) -> argparse.Namespace:
    # no abbreviations and no password option of any kind
    parser = argparse.ArgumentParser(prog="python -m app.seed", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("admin", help="create an admin account", allow_abbrev=False)
    admin.add_argument("--email", required=True)
    demo = commands.add_parser("demo", help="create synthetic demo data", allow_abbrev=False)
    demo.add_argument("--force", action="store_true", help="allow a database that is not SQLite")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None, engine: Engine = configured_engine) -> int:
    args = _parse(argv)
    try:
        if args.command == "demo" and engine.dialect.name != "sqlite" and not args.force:
            raise SeedError("This is not a SQLite database. Pass --force to add demo data to it.")
        if not inspect(engine).has_table("users"):
            raise SeedError("The database has no tables. Run: alembic upgrade head")
        with Session(engine, autoflush=False) as db:
            print(create_admin(db, args.email) if args.command == "admin" else create_demo(db))
    except SeedError as refusal:
        print(refusal, file=sys.stderr)
        return 1
    except BaseAPIException as error:
        print(error.detail["message"], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
