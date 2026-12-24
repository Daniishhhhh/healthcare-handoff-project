"""Calls the integration tests share. Everything goes through the API; only the correct
answers of a check are read from the database, because the API never says them."""

from tests import helpers
from tests.check_api.conftest import correct_option, wrong_option

FACTS = [
    {"kind": "MEDICATION", "payload": {
        "drug": "Amoxicillin", "action": "START", "dose": "500 mg", "route": "PO",
        "frequency": "q8h", "reason": "Community acquired pneumonia"}},
    {"kind": "ALLERGY", "payload": {
        "substance": "Latex", "reaction": "Rash", "severity": "MILD"}},
    {"kind": "CONTINGENCY", "payload": {
        "condition": "Temperature above 38.5 C", "action": "Take blood cultures"}},
]


def ok(response, status: int = 200):
    assert response.status_code == status, response.text
    return response.json()


def refused(response, status: int, error: str):
    assert response.status_code == status, response.text
    body = response.json()
    assert body["error"] == error, body
    return body.get("details")


class Ward:
    """A sender, a receiver, a colleague, an admin and a patient."""

    def __init__(self, client, db):
        self.client, self.db = client, db
        self.ids, self.heads = {}, {}
        for name, role in (("sender", "doctor"), ("receiver", "doctor"),
                           ("colleague", "doctor"), ("admin", "admin")):
            self.ids[name], self.heads[name] = helpers.user(client, f"{name}@example.com", role)
        self.patient_id = ok(client.post(
            "/patients", json=helpers.patient_body("MRN-I1"), headers=self.heads["sender"]),
            201)["id"]

    def call(self, who: str, method: str, url: str, body=None):
        return self.client.request(method, url, json=body, headers=self.heads[who])

    def create(self, tasks=("Repeat chest film", "Ring the family"), **extra) -> str:
        """A draft with three facts and the sender's tasks. Returns its url."""
        body = helpers.handoff_body(
            self.patient_id, self.ids["receiver"],
            diagnosis_summary="Pneumonia on day two. Monitor closely overnight.",
            illness_severity="WATCHER", allergy_status="HAS_ALLERGIES", facts=FACTS)
        body.update(extra)
        url = f"/handoffs/{ok(self.call('sender', 'POST', '/handoffs', body), 201)['id']}"
        for title in tasks:
            ok(self.call("sender", "POST", f"{url}/items", helpers.item_body(title=title)), 201)
        return url

    def handoff(self, url: str, who: str = "sender") -> dict:
        return ok(self.call(who, "GET", url))

    def items(self, url: str, who: str = "sender") -> dict:
        """{title: item}"""
        return {i["title"]: i for i in ok(self.call(who, "GET", f"{url}/items"))["items"]}

    def submit(self, url: str) -> dict:
        return ok(helpers.submit(self.client, url, self.heads["sender"]))

    def decide(self, url: str, title: str, decision: str, note=None, who="receiver") -> dict:
        item = self.items(url, who)[title]
        return ok(self.call(who, "POST", f"{url}/items/{item['id']}/decision",
                            {"decision": decision, "note": note}))

    def start_check(self, url: str) -> dict:
        return ok(self.call("receiver", "POST", f"{url}/checks"))

    def answer(self, check: dict, right: bool = True) -> dict:
        """Answer the current question and return the whole response."""
        question = check["question"]
        pick = correct_option if right else wrong_option
        return ok(self.call("receiver", "POST", f"/checks/{check['id']}/answers", {
            "question_id": question["id"], "option_id": pick(self.db, question["id"])}))

    def finish(self, check: dict, miss_first: bool = False) -> dict:
        while check["question"] is not None:
            check = self.answer(check, right=not miss_first)["check"]
            miss_first = False
        return check

    def pass_check(self, url: str) -> dict:
        check = self.finish(self.start_check(url))
        assert check["status"] == "PASSED", check
        return check

    def accept(self, url: str, **body):
        return self.call("receiver", "POST", f"{url}/accept", body)

    def complete_tasks(self, url: str) -> None:
        for item in self.items(url, "admin").values():
            owner = next(n for n, i in self.ids.items() if i == item["owner_id"])
            ok(self.call(owner, "PATCH", f"{url}/items/{item['id']}", {"status": "COMPLETED"}))
