"""Short Markdown tables of the E2 results, for RESULTS.md. Every number comes from the JSON."""

INVARIANTS = tuple(f"I{i}" for i in range(1, 8))
CUT = "none found, search truncated"


def _table(header, rows) -> list:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header),
            *("| " + " | ".join(str(c) for c in row) + " |" for row in rows), ""]


def _builds_in(report: dict, part: str):
    return [(build, entry) for build, entry in report.items()
            if isinstance(entry, dict) and part in entry]


def _verdict(found: dict) -> str:
    result = found["result"]
    if result == "violated":
        return f"VIOLATED ({found['violating_transitions']})"
    if result.startswith(CUT):
        return "none found (cut)"
    return {"no violation found": "none found", "property absent": "absent"}.get(result, result)


def builds(report: dict) -> str:
    runs = [(build, entry["ref"], run) for build, entry in _builds_in(report, "runs")
            for run in entry["runs"]]
    rows = []
    for build, ref, r in runs:
        complete = "yes"
        if not r["complete"]:
            depth = r.get("expanded_all_below_depth")
            complete = f"NO, {r['truncated_by']}" + (f"; all below depth {depth}" if depth else "")
        rows.append([build, ref, r["max_tasks"], r["states"], r["states_not_expanded"], complete,
                     r["transitions_tried"],
                     sum(e["count"] for e in r["server_errors_5xx"].values())])
    lines = ["### Search of each build through its HTTP routes", "",
             *_table(["build", "commit", "tasks at most", "states", "not expanded", "complete",
                      "transitions", "5xx"], rows),
             "A search that was cut at a limit shows only that nothing was found as far as it "
             "went. \"absent\" means the build has no such idea, which is not a pass. The number "
             "after VIOLATED counts violating transitions.", "",
             *_table(["build", "tasks at most", *INVARIANTS],
                     [[build, r["max_tasks"], *(_verdict(r["invariants"][i]) for i in INVARIANTS)]
                      for build, _, r in runs])]
    shortest = {}
    for build, _, r in runs:
        for name, found in r["invariants"].items():
            for problem, seen in found.get("problems", {}).items():
                shortest.setdefault((build, name, problem), seen["path"])
    lines += [f"- {build}, {name}, {problem}: `{' -> '.join(path)}`"
              for (build, name, problem), path in shortest.items()]
    return "\n".join(lines)


def races(report: dict) -> str:
    rows, crashes, outside = [], [], []
    for build, entry in _builds_in(report, "races"):
        for pair, r in entry["races"].items():
            if "trials" not in r:
                rows.append([build, entry["ref"], pair, r["result"], "-", "-", "-", "-"])
                continue
            rows.append([build, entry["ref"], pair, r["trials"], r["disallowed"],
                         r["responses_503"], r["responses_other_5xx"],
                         "; ".join(f"{n} x {o}" for o, n in r["outcomes"].items())])
            if build == "final" and r["disallowed"]:
                outside.append(f"{r['disallowed']} of {r['trials']} trials of \"{pair}\"")
        crash = entry["crash_during_accept"]
        kinds = [r["database"] for r in crash["results"]]
        crashes.append([build, entry["ref"], crash["points"], kinds.count("old state"),
                        kinds.count("new state"), crash["mixed"],
                        sum(k.startswith("did not exit") for k in kinds)])
    lines = ["### Two simultaneous requests", "",
             "\"not allowed\" counts trials whose responses and stored state are not in the "
             "table fixed before the first run (`experiments/custody/race_worker.py`).", "",
             *_table(["build", "commit", "pair", "trials", "not allowed", "503", "other 5xx",
                      "outcomes"], rows)]
    if outside:
        lines += [f"**The final build had outcomes outside the allowed set: {', '.join(outside)}. "
                  "H3 (no violation) does not hold without this qualification.** See "
                  "`experiments/DEVIATIONS.md`.", ""]
    lines += ["### Exit at each point between writes during accept", "",
              *_table(["build", "commit", "points", "old state", "new state", "mixed",
                       "did not exit as planned"], crashes)]
    return "\n".join(lines)


def model(report: dict) -> str:
    rows = []
    for run in report.values():
        found = run.get("report")
        if not found:
            rows.append(["-", f"no report, exit code {run.get('returncode')}", *["-"] * 5])
            continue
        broken = ", ".join(f"{k} ({v})" for k, v in found["violations"].items() if v)
        rows.append([found["tasks"], "yes" if found["complete"] else "NO, time limit",
                     found["states"], found["transitions_tried"], found["transitions_accepted"],
                     broken or "none found", found["seconds"]])
    return "\n".join(_table(["tasks at most", "complete", "states", "transitions tried",
                             "accepted", "violations of I1 to I7", "seconds"], rows))


TABLES = {"builds": builds, "races": races, "model": model}
