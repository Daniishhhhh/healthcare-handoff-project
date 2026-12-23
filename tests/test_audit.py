"""Nothing secret may reach the audit trail."""

import json

from app.models.audit_log import AuditLog
from app.services.audit_service import AuditService
from tests import helpers


def test_secrets_are_removed_at_any_depth(db_session):
    log = AuditService(db_session).log_action(
        user_id=None,
        entity_type="USER",
        entity_id="u1",
        action="UPDATE",
        old_values={"hashed_password": "$2b$04$secret", "role": "nurse"},
        new_values={
            "password": "Secret-Pass-123",
            "nested": [{"access_token": "eyJ.secret", "Authorization": "Bearer secret"}],
            "medication_changes": "kept",
        },
    )

    assert log.old_values == {"role": "nurse"}
    assert log.new_values == {"nested": [{}], "medication_changes": "kept"}


def test_account_actions_leave_no_hash_or_token_in_the_trail(client, db_session):
    admin_id, admin = helpers.user(client, "admin@example.com", "admin")
    signup = client.post(
        "/auth/signup", json={"email": "n@example.com", "password": helpers.PASSWORD}
    )
    client.patch(f"/users/{signup.json()['id']}", json={"role": "nurse"}, headers=admin)

    logs = db_session.query(AuditLog).all()
    trail = json.dumps([log.to_dict() for log in logs])

    assert len(logs) == 2
    for secret in ("hashed_password", "$2b$", helpers.PASSWORD, admin["Authorization"][7:]):
        assert secret not in trail
