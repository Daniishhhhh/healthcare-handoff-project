"""A benchmark case (SCHEMA.md) as the read-only view the pure modules take."""

from datetime import datetime, timezone

from app.domain.types import FactView, HandoffView, TaskView


def when(value):
    """An ISO 8601 time as naive UTC, or None."""
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def view_of(case: dict) -> HandoffView:
    h = case["handoff"]
    staff = {s["id"]: s for s in case["staff"]}

    def active(person):
        return bool(staff.get(person, {}).get("active", False))

    return HandoffView(
        id=case["case_id"], summary=h["summary"], priority=h["priority"],
        illness_severity=h["illness_severity"], allergy_status=h["allergy_status"],
        follow_up_deadline=when(h["follow_up_deadline"]),
        facts=tuple(FactView(f["id"], f["kind"], f["payload"]) for f in h["facts"]),
        tasks=tuple(TaskView(
            id=t["id"], title=t["title"], item_type=t["item_type"],
            description=t.get("description"), due_date=when(t.get("due_date")),
            owner_id=t.get("owner"), owner_label=staff.get(t.get("owner"), {}).get("label"),
            owner_active=active(t.get("owner")), proposed_to=t.get("proposed_to"))
            for t in h["tasks"]),
        medication_notes=h.get("medication_notes"),
        pending_test_notes=h.get("pending_test_notes"),
        additional_notes=h.get("additional_notes"),
        sender_id=h["sender"], receiver_id=h["receiver"],
        sender_active=active(h["sender"]), receiver_active=active(h["receiver"]),
        staff_labels=tuple(s["label"] for s in case["staff"] if s["active"]))
