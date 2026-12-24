"""Migration 0002 on a database that already holds rows."""

import pytest
from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from tests.test_migrations import alembic_config, empty_database, schema_differences  # noqa: F401

# id, status, accepted
HANDOFFS = (
    ("draft", "DRAFT", False),
    ("pending", "PENDING_REVIEW", False),
    ("accepted", "ACCEPTED", True),
    ("completed", "COMPLETED", True),
    ("esc_before", "ESCALATED", False),
    ("esc_after", "ESCALATED", True),
)
WHEN = "2026-01-01 00:00:00.000000"


def rows(engine, sql):
    with engine.connect() as connection:
        return {row[0]: tuple(row[1:]) for row in connection.execute(text(sql))}


def run(engine, sql, **values):
    with engine.begin() as connection:
        connection.execute(text(sql), values)


@pytest.fixture
def old_database(empty_database):
    command.upgrade(alembic_config(), "0001")
    for user in ("sender", "receiver", "other"):
        run(empty_database,
            "INSERT INTO users (id, email, hashed_password, role, is_active, created_at) "
            "VALUES (:id, :id || '@example.com', 'x', 'DOCTOR', 1, :at)", id=user, at=WHEN)
    run(empty_database,
        "INSERT INTO patients (id, mrn, name, created_by, created_at) "
        "VALUES ('p', 'MRN-1', 'Synthetic Patient', 'sender', :at)", at=WHEN)
    for handoff, state, accepted in HANDOFFS:
        run(empty_database,
            "INSERT INTO handoffs (id, patient_id, created_by, assigned_to, status, priority, "
            "created_at, accepted_at) VALUES (:id, 'p', 'sender', 'receiver', :status, 'MEDIUM', :at, :accepted)",
            id=handoff, status=state, at=WHEN, accepted=WHEN if accepted else None)
        # assigned to somebody who is neither sender nor receiver
        run(empty_database,
            "INSERT INTO handoff_items (id, handoff_id, title, item_type, assigned_to, status, created_at) "
            "VALUES (:id, :handoff, 'Task', 'OTHER', 'other', 'OPEN', :at)",
            id=f"item_{handoff}", handoff=handoff, at=WHEN)
    run(empty_database,
        "INSERT INTO audit_logs (id, entity_type, entity_id, action, created_at) "
        "VALUES ('a', 'HANDOFF', 'draft', 'CREATE', :at)", at=WHEN)
    return empty_database


def test_old_rows_are_given_an_owner_and_a_responsible_person(old_database):
    command.upgrade(alembic_config(), "head")

    handoffs = rows(old_database,
                    "SELECT id, responsible_id, allergy_status, content_version, version FROM handoffs")
    items = rows(old_database, "SELECT id, owner_id, proposed_to, transfer_state FROM handoff_items")
    for handoff, _, accepted in HANDOFFS:
        assert handoffs[handoff] == ("receiver" if accepted else "sender", "UNKNOWN", 1, 1)
        expected = ("other", None, "ACCEPTED") if accepted else ("sender", "receiver", "PROPOSED")
        assert items[f"item_{handoff}"] == expected
    assert schema_differences(old_database) == []


def test_downgrade_restores_the_old_shape_and_upgrades_again(old_database):
    command.upgrade(alembic_config(), "head")
    run(old_database,
        "INSERT INTO audit_logs (id, entity_type, entity_id, action, reason, created_at) "
        "VALUES ('b', 'HANDOFF', 'accepted', 'ACCEPT_OVERRIDE', 'urgent', :at)", at=WHEN)

    # offered back to the sender after acceptance, so still the owner's task
    run(old_database, "UPDATE handoff_items SET transfer_state = 'PROPOSED', proposed_to = 'sender' "
                      "WHERE id = 'item_accepted'")

    command.downgrade(alembic_config(), "0001")

    items = rows(old_database, "SELECT id, assigned_to FROM handoff_items")
    for handoff, _, accepted in HANDOFFS:
        # an unaccepted task was offered to the receiver; its third-party assignee is not kept
        assert items[f"item_{handoff}"] == ("other" if accepted else "receiver",)
    assert rows(old_database, "SELECT id, action, reason FROM audit_logs") == {
        "a": ("CREATE", None), "b": ("ACCEPT", "[ACCEPT_OVERRIDE] urgent")}
    assert "handoff_facts" not in inspect(old_database).get_table_names()
    assert "responsible_id" not in {c["name"] for c in inspect(old_database).get_columns("handoffs")}

    command.upgrade(alembic_config(), "head")
    assert schema_differences(old_database) == []


@pytest.mark.parametrize("action", ["ACCEPT", "ACCEPT_OVERRIDE"])
def test_downgrade_keeps_the_owner_after_an_accept_that_resolve_cleared(old_database, action):
    """Accepted, escalated and resolved: accepted_at is empty, and a later offer of a task
    is still only an offer."""
    command.upgrade(alembic_config(), "head")
    run(old_database,
        "INSERT INTO audit_logs (id, entity_type, entity_id, action, created_at) "
        "VALUES ('b', 'HANDOFF', 'pending', :action, :at)", action=action, at=WHEN)
    run(old_database, "UPDATE handoff_items SET owner_id = 'other', proposed_to = 'sender', "
                      "transfer_state = 'PROPOSED' WHERE id = 'item_pending'")

    command.downgrade(alembic_config(), "0001")

    items = rows(old_database, "SELECT id, assigned_to FROM handoff_items")
    assert items["item_pending"] == ("other",)
    assert items["item_draft"] == ("receiver",)  # never accepted, as before


def test_only_one_check_of_a_handoff_can_be_open(old_database):
    command.upgrade(alembic_config(), "head")
    insert = ("INSERT INTO receiver_checks (id, handoff_id, receiver_id, content_version, status, budget, "
              "created_at) VALUES (:id, 'pending', 'receiver', 1, :status, 2, :at)")
    run(old_database, insert, id="one", status="OPEN", at=WHEN)
    run(old_database, insert, id="two", status="FAILED", at=WHEN)

    with pytest.raises(IntegrityError):
        run(old_database, insert, id="three", status="OPEN", at=WHEN)
