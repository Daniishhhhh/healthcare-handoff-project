"""Access that must end, or must never start, however requests are ordered."""

import pytest

from tests import helpers

@pytest.fixture
def w(file_client):
    return helpers.World(file_client)


def test_replaced_receiver_cannot_keep_access_with_a_self_assigned_item(file_client, w):
    """Named by mistake on a DRAFT, the receiver gives themselves a task before the sender corrects it."""
    r = file_client.post(f"{w.url}/items", json=helpers.item_body(), headers=w.receiver)
    assert r.status_code == 403, r.text
    new = helpers.register(file_client, "new@example.com")
    r = file_client.patch(w.url, json={"assigned_to": new, "additional_notes": "ADDED AFTER REMOVAL"}, headers=w.sender)
    assert r.status_code == 200
    direct = file_client.get(w.url, headers=w.receiver)
    listed = file_client.get("/handoffs", headers=w.receiver)
    patient = file_client.get(f"/patients/{w.patient_id}", headers=w.receiver)
    print("GET handoff", direct.status_code, "| patient", patient.status_code, "| list", listed.json()["total"],
          "| new text visible:", "ADDED AFTER REMOVAL" in listed.text)
    assert patient.status_code == 403 and "ADDED AFTER REMOVAL" not in listed.text


@pytest.mark.parametrize("who", ["receiver", "admin", "sender"])
def test_draft_cannot_be_pushed_to_review_without_submit(file_client, w, who):
    """submit is sender only and gated. escalate + resolve reaches the same status."""
    h = helpers.user(file_client, "admin@example.com", "admin")[1] if who == "admin" else getattr(w, who)
    file_client.patch(w.url, json={"facts": [{"kind": "MEDICATION", "payload": {"drug": "Amoxicillin", "action": "START"}}]},
                      headers=w.sender)
    direct = helpers.submit(file_client, f"{w.url}", h)
    one = file_client.post(f"{w.url}/escalate", json={"reason": "x"}, headers=h)
    two = file_client.post(f"{w.url}/resolve-escalation", json={"action_taken": "x"}, headers=h)
    now = w.handoff()
    edit = file_client.patch(w.url, json={"diagnosis_summary": "Finished"}, headers=w.sender)
    accept = file_client.post(f"{w.url}/accept", headers=w.receiver)
    print("submit", direct.status_code, direct.json().get("error"), "| escalate", one.status_code, "| resolve", two.status_code,
          "| status", now["status"], "is_ready", now["is_ready"], "| sender edit", edit.status_code, edit.json().get("error"),
          "| accept", accept.status_code, accept.json().get("error"))
    assert now["status"] != "PENDING_REVIEW"


def test_receiver_cannot_take_over_a_draft_the_sender_never_submitted(file_client, w):
    assert helpers.submit(file_client, f"{w.url}", w.receiver).status_code == 403
    file_client.post(f"{w.url}/escalate", json={"reason": "x"}, headers=w.receiver)
    file_client.post(f"{w.url}/resolve-escalation", json={"action_taken": "x"}, headers=w.receiver)
    r = file_client.post(f"{w.url}/accept", headers=w.receiver)
    print("accept", r.status_code, r.json().get("status"))
    done = file_client.post(f"{w.url}/complete", headers=w.receiver)
    print("complete", done.status_code, done.json().get("status"))
    assert r.status_code != 200


def _between_check_and_write(monkeypatch, method, action):
    """Run action once, after the route's access check and before the service reads the handoff again."""
    from app.services.handoff_service import HandoffService

    real, done = getattr(HandoffService, method), []

    def wrapped(self, *a, **k):
        if not done:
            done.append(1)
            action()
        return real(self, *a, **k)

    monkeypatch.setattr(HandoffService, method, wrapped)


def _as_another_worker(sessions, change):
    from app.services.handoff_service import HandoffService

    def action():
        with sessions() as other:
            change(HandoffService(other))
            other.commit()

    return action


def test_receiver_replaced_mid_request_cannot_add_an_item(file_client, file_sessions, w, monkeypatch):
    new = helpers.register(file_client, "new@example.com")
    _between_check_and_write(monkeypatch, "add_item", _as_another_worker(
        file_sessions, lambda s: s.update_handoff(w.handoff_id, w.sender_id, assigned_to=new)))
    r = file_client.post(f"{w.url}/items", json=helpers.item_body(), headers=w.receiver)
    p = file_client.get(f"/patients/{w.patient_id}", headers=w.receiver)
    print("add item", r.status_code, r.json().get("error"), "| receiver now", w.handoff()["assigned_to"] == new, "| patient", p.status_code)
    assert r.status_code in (403, 409) and p.status_code == 403


def test_receiver_replaced_mid_request_cannot_accept(file_client, file_sessions, w, monkeypatch):
    new = helpers.register(file_client, "new@example.com")

    def change(s):
        s.update_handoff(w.handoff_id, w.sender_id, assigned_to=new)
        s.submit_handoff(w.handoff_id, w.sender_id)

    _between_check_and_write(monkeypatch, "accept_handoff", _as_another_worker(file_sessions, change))
    r = file_client.post(f"{w.url}/accept", headers=w.receiver)
    print("accept", r.status_code, r.json().get("status"), "| receiver is someone else", w.handoff()["assigned_to"] == new)
    assert r.status_code in (403, 409)
