"""Regressions for the low findings of the security review."""

import pytest
from fastapi.testclient import TestClient

from app import main
from app.config import Settings
from app.domain.text import visible_length
from tests import helpers

PG = "postgresql://user:password@db.example:5432/handoff"


def _submitted(client):
    sender_id, sender = helpers.user(client, "sender@example.com")
    receiver_id, receiver = helpers.user(client, "receiver@example.com")
    patient = client.post("/patients", json=helpers.patient_body(), headers=sender).json()
    made = client.post("/handoffs", headers=sender,
                       json=helpers.handoff_body(patient["id"], receiver_id))
    url = f"/handoffs/{made.json()['id']}"
    return url, sender, receiver, patient["id"], receiver_id


# ---------------------------------------------------------------- invisible reasons

def test_combining_marks_alone_are_not_visible_characters():
    assert visible_length("\u0301" * 10) == 0
    assert visible_length("e\u0301") == 2  # the vowel signs of many scripts are marks


def test_an_override_reason_of_combining_marks_is_refused(client):
    url, sender, receiver, _, _ = _submitted(client)
    helpers.submit(client, url, sender)
    refused = client.post(f"{url}/accept", headers=receiver,
                          json={"override": True, "reason": "\u0301" * 10})
    assert refused.status_code == 422, refused.text


# ---------------------------------------------------------------- secret key

@pytest.mark.parametrize("secret", [
    "abcdefgh" * 4,
    "12345678" * 4,
    "abcdefghij" * 3 + "abc",
    "REPLACE-WITH-A-RANDOM-STRING-OF-AT-LEAST-32-CHARACTERS",
    "replace-with-a-random-string-of-at-least-32-characters ",
    "your_super_secret_key_change_in_production_123456",
])
def test_a_near_copy_or_a_repeated_key_is_refused(monkeypatch, secret):
    monkeypatch.setenv("SECRET_KEY", secret)
    monkeypatch.setenv("DATABASE_URL", PG)
    monkeypatch.setenv("DEBUG", "False")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        Settings()


# ---------------------------------------------------------------- spaces are not content

def test_spaces_around_a_text_are_not_new_content(client):
    url, sender, _, _, _ = _submitted(client)
    before = client.get(url, headers=sender).json()
    after = client.patch(url, headers=sender, json={
        "diagnosis_summary": f"  {before['diagnosis_summary']} \n"})
    assert after.status_code == 200, after.text
    assert after.json()["content_version"] == before["content_version"]
    assert after.json()["diagnosis_summary"] == before["diagnosis_summary"]


def test_spaces_around_a_task_title_are_not_new_content(client):
    url, sender, _, _, _ = _submitted(client)
    item = client.post(f"{url}/items", headers=sender, json=helpers.item_body()).json()
    before = client.get(url, headers=sender).json()
    client.patch(f"{url}/items/{item['id']}", headers=sender,
                 json={"title": item["title"] + "  "})
    assert client.get(url, headers=sender).json()["content_version"] == before["content_version"]


def test_a_summary_of_spaces_is_refused(client):
    url, sender, _, _, _ = _submitted(client)
    assert client.patch(url, headers=sender,
                        json={"diagnosis_summary": "   "}).status_code == 422


# ---------------------------------------------------------------- unknown fields and size

def test_unknown_fields_are_refused(client):
    url, sender, receiver, patient_id, receiver_id = _submitted(client)
    calls = [
        client.post("/patients", headers=sender,
                    json={**helpers.patient_body("MRN-U"), "nonsense": 1}),
        client.post("/handoffs", headers=sender,
                    json=helpers.handoff_body(patient_id, receiver_id, nonsense=1)),
        client.patch(url, headers=sender, json={"allergy_stauts": "NONE_KNOWN"}),
        client.post(f"{url}/items", headers=sender, json=helpers.item_body(assigned_to="x")),
        client.post(f"{url}/return", headers=sender, json={"reason": "Wrong dose", "x": 1}),
    ]
    assert [c.status_code for c in calls] == [422] * len(calls)


def test_a_huge_body_is_refused_with_or_without_a_length(client):
    _, headers = helpers.user(client, "sender@example.com")
    body = b'{"mrn": "m", "name": "' + b"a" * 2_000_000 + b'"}'
    headers = {**headers, "Content-Type": "application/json",
               "Origin": "http://localhost:5173"}
    for content in (body, iter([body[:1000], body[1000:]])):  # the second is chunked
        refused = client.post("/patients", content=content, headers=headers)
        assert refused.status_code == 413
        assert refused.json()["error"] == "REQUEST_TOO_LARGE"
        assert refused.headers["access-control-allow-origin"] == "http://localhost:5173"


# ---------------------------------------------------------------- guessing passwords

def _login(client, email, password):
    return client.post("/auth/login", json={"email": email, "password": password})


def test_repeated_wrong_passwords_are_throttled(client):
    helpers.register(client, "victim@example.com")
    helpers.register(client, "other@example.com")
    tries = [_login(client, "victim@example.com", "wrong").status_code for _ in range(10)]
    assert tries == [401] * 10
    refused = _login(client, "Victim@example.com", helpers.PASSWORD)
    assert refused.status_code == 429
    assert refused.json()["error"] == "TOO_MANY_ATTEMPTS"
    assert _login(client, "other@example.com", helpers.PASSWORD).status_code == 200


def test_right_passwords_are_not_counted(client):
    helpers.register(client, "busy@example.com")
    assert {_login(client, "busy@example.com", helpers.PASSWORD).status_code
            for _ in range(15)} == {200}


def test_signup_is_throttled(client):
    codes = [client.post("/auth/signup", json={
        "email": f"new{i}@example.com", "password": "LongEnough1!x", "role": "nurse"}
    ).status_code for i in range(21)]
    assert codes == [201] * 20 + [429]


# ---------------------------------------------------------------- documentation

@pytest.mark.parametrize("url,debug,shown", [
    (PG, "False", False), (PG, "True", True), ("sqlite:///./test.db", "False", True)])
def test_the_api_documentation_is_for_development(monkeypatch, url, debug, shown):
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("DEBUG", debug)
    assert Settings().docs_enabled is shown


@pytest.mark.parametrize("field", ["pending_tests", "medication_changes", "additional_notes"])
def test_blank_in_an_empty_field_is_not_new_content_but_clearing_one_is(client, field):
    url, sender, _, _, _ = _submitted(client)

    def version(value):
        response = client.patch(url, headers=sender, json={field: value})
        assert response.status_code == 200, response.text
        return response.json()["content_version"]

    start = client.get(url, headers=sender).json()["content_version"]
    assert version("  ") == start
    assert version(None) == start
    assert version("Synthetic note") == start + 1
    assert version("   ") == start + 2


def test_a_blank_description_of_a_task_without_one_is_not_new_content(client):
    url, sender, _, _, _ = _submitted(client)
    item = client.post(f"{url}/items", headers=sender, json=helpers.item_body()).json()
    before = client.get(url, headers=sender).json()["content_version"]
    changed = client.patch(f"{url}/items/{item['id']}", headers=sender,
                           json={"description": "   "})
    assert changed.status_code == 200, changed.text
    assert client.get(url, headers=sender).json()["content_version"] == before


def test_outside_development_the_documentation_pages_are_not_served(monkeypatch):
    monkeypatch.setattr(main.settings, "docs_enabled", False)
    served = TestClient(main.create_app())
    assert [served.get(p).status_code for p in ("/docs", "/redoc", "/openapi.json")] == [404] * 3
