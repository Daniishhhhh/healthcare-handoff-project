"""What a well-formed state looks like, beyond I1 to I7."""


def shape_problems(state):
    wrong = []

    def need(ok, text):
        if not ok:
            wrong.append(f"{text}: {state}")

    check = state.check
    need(state.receiver != state.sender, "sender is the receiver")
    if check is not None:
        need(check.content_version <= state.content_version, "check on future content")
        if check.status in ("OPEN", "PASSED"):
            need(state.status in ("PENDING_REVIEW", "ESCALATED"), "live check outside review")
            need((check.receiver, check.content_version)
                 == (state.receiver, state.content_version), "live check does not fit")
    for t in state.tasks:
        offered = t.transfer_state in ("PROPOSED", "QUERIED")
        need((t.proposed_to is not None) == offered, "proposed_to without an offer")
        need(t.proposed_to in (None, state.sender, state.receiver), "offered to a third person")
        need(t.proposed_to != t.owner, "offered to its owner")
        need(not (t.done and offered), "finished task on offer")
        if t.pending_decision is not None:
            need(t.transfer_state == "PROPOSED" and t.proposed_to == state.receiver
                 and state.status in ("PENDING_REVIEW", "ESCALATED"), "stray decision")
        if state.status == "DRAFT" and not t.done and t.owner != state.receiver:
            need(t.transfer_state == "PROPOSED" and t.proposed_to == state.receiver,
                 "draft task not offered to the receiver")
    return wrong
