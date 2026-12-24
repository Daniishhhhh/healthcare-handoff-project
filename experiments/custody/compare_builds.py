"""The same abstract actions through the HTTP routes of three builds.

    python -m experiments.custody.compare_builds [--final-ref REF] [--tasks 1 2]
        [--max-states N] [--time-limit SECONDS] [--builds original stabilised final]

Each build is a `git archive` of its commit in a temporary folder, explored breadth-first by
worker.py in its own process against an in-memory SQLite database. Two paths are merged
when they reach the same abstract state: status, whether the content passes the gate, active
users, per task the owner and whether it is completed, and in the final build also the
proposal, decision, responsible user and receiver check, with the failed and freely restarted
checks of the current content. Merging is an assumption of this
harness, not a proof that the builds cannot tell the merged states apart.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from experiments.custody import common


def run_build(build: str, ref: str, tmp: Path, tasks: int, max_states: int, limit: float) -> dict:
    root = tmp / build
    if not root.exists():
        common.extract(build, ref, root)
    out = tmp / f"{build}-{tasks}.json"
    throwaway = f"sqlite:///{(tmp / (build + '-import.db')).as_posix()}"
    subprocess.run(
        [sys.executable, str(common.HERE / "worker.py"), build, str(root), str(tasks),
         str(max_states), str(limit), str(out)],
        cwd=root, env=common.child_env(root, throwaway), check=True)
    return json.loads(out.read_text(encoding="utf-8"))


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--final-ref", default="HEAD")
    parser.add_argument("--builds", nargs="+", default=list(common.BUILDS), choices=common.BUILDS)
    parser.add_argument("--tasks", nargs="+", type=int, default=[1, 2])
    parser.add_argument("--max-states", type=int, default=2000)
    parser.add_argument("--time-limit", type=float, default=150,
                        help="seconds per build and task bound")
    parser.add_argument("--out", type=Path, default=common.RESULTS / "custody_builds.json")
    args = parser.parse_args(argv)

    refs = common.refs(args.final_ref)
    report = json.loads(args.out.read_text(encoding="utf-8")) if args.out.exists() else {}
    with tempfile.TemporaryDirectory(prefix="custody-", ignore_cleanup_errors=True) as tmp:
        for build in args.builds:
            ref = refs[build]
            not_ready = common.final_not_ready(ref) if build == "final" else None
            if not_ready:
                report[build] = {"ref": common.sha(ref), "result": "not run: " + not_ready}
                print(build, report[build]["result"])
                continue
            runs = []
            for tasks in args.tasks:
                run = run_build(build, ref, Path(tmp), tasks, args.max_states, args.time_limit)
                runs.append(run)
                print(build, f"tasks<={tasks}", f"states={run['states']}",
                      f"transitions={run['transitions_tried']}", f"complete={run['complete']}",
                      f"seconds={run['seconds']}", f"5xx={sum(e['count'] for e in run['server_errors_5xx'].values())}")
                for inv, v in run["invariants"].items():
                    print(f"  {inv}: {v['result']}")
                    for problem, found in v.get("problems", {}).items():
                        print(f"    {found['count']} x {problem}: {' -> '.join(found['path'])}")
            report[build] = {"ref": common.sha(ref), "runs": runs}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
