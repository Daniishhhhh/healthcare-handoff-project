"""I1 to I7 judged from what a build stored, one transition at a time.

Each returns a list of problems. A state invariant reports only what the transition broke,
so one breach is not counted again on every later step.
"""

OWNERSHIP_ACTIONS = ("CREATE", "TASK_ACCEPT", "TASK_REASSIGN")


def i1(before, after, name, actor):
    def bad(obs):
        return {t["id"] for t in obs["tasks"] if not t["done"] and t["owner"] not in obs["active"]}
    return ["an open task's owner is inactive"] if bad(after) - bad(before) else []


def i2(before, after, name, actor):
    old = {t["id"]: t for t in before["tasks"]}
    problems = []
    for task in after["tasks"]:
        was = old.get(task["id"])
        owner = task["owner"]
        if was is not None and was["owner"] == owner:
            continue
        if was is None:
            fine = name.startswith("add_task") and actor == owner
        elif name.startswith(("accept", "decide_accept")):
            fine = actor == owner and was["proposed_to"] == owner
        else:
            fine = name.startswith("reassign_") and actor == "A"
        if not fine:
            problems.append(f"{owner} got a task without taking it")
    return problems


def i3(before, after, name, actor):
    def bad(obs):
        return obs["status"] == "COMPLETED" and any(not t["done"] for t in obs["tasks"])
    problems = []
    if bad(after) and not bad(before):
        problems.append("completed with an open task")
    if before["status"] == "COMPLETED" and after["status"] != "COMPLETED":
        problems.append(f"left COMPLETED for {after['status']}")
    return problems


def i4(before, after, name, actor):
    seen = len(before["audit"])
    records = [r for r in after["audit"][seen:]
               if r["entity"] == "HANDOFF_ITEM" and r["action"] in OWNERSHIP_ACTIONS]
    old = {t["id"]: t["owner"] for t in before["tasks"]}
    problems = []
    for task in after["tasks"]:
        changed = old.get(task["id"]) != task["owner"]
        found = sum(r["entity_id"] == task["id"] for r in records)
        if found != int(changed):
            problems.append(f"{found} ownership records for {int(changed)} change")
    if set(old) - {t["id"] for t in after["tasks"]}:
        problems.append("a task disappeared")
    return problems


def i5(before, after, name, actor):
    if after["status"] != "ACCEPTED" or before["status"] == "ACCEPTED":
        return []
    if name == "accept_override" and actor == "R":
        new = after["audit"][len(before["audit"]):]
        return [] if any(r["action"] == "ACCEPT_OVERRIDE" for r in new) else [
            "override without an audit record"]
    if name == "accept" and actor == "R" and before["passed_now"]:
        return []
    return ["accepted without a passed check on this content or an override"]


def i6(before, after, name, actor):
    def inactive(obs):
        return obs["status"] != "COMPLETED" and obs["responsible"] not in obs["active"]
    problems = []
    if inactive(after) and not inactive(before):
        problems.append("the responsible user is inactive")
    if before["responsible"] != after["responsible"]:
        fine = ((name.startswith("accept") and after["status"] == "ACCEPTED"
                 and after["responsible"] == actor)
                or (name.startswith("reassign_handoff") and actor == "A"))
        if not fine:
            problems.append(f"responsibility moved by {name}")
    return problems


def i7(before, after, name, actor):
    if before["status"] == after["status"]:
        return []
    if before["status"] == "DRAFT":
        if after["status"] == "PENDING_REVIEW" and name == "submit" and before["ready"]:
            return []
        return [f"left DRAFT for {after['status']} by {name}"]
    if after["status"] == "PENDING_REVIEW" and not (
            before["status"] == "ESCALATED" and name == "resolve"):
        return [f"entered review from {before['status']} by {name}"]
    return []


INVARIANTS = {"I1": i1, "I2": i2, "I3": i3, "I4": i4, "I5": i5, "I6": i6, "I7": i7}
