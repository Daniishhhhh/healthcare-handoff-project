"""Simultaneous requests from two server processes, then crashes during accept.

    python -m experiments.custody.races [--trials 200] [--final-ref REF]
        [--builds original stabilised final]

Each build is a `git archive` of its commit. race_worker.py starts two uvicorn processes on
one file-based SQLite database, releases each pair of requests together, and judges the
responses and the stored state against its table of allowed outcomes. The crash test starts
one process per named point and exits there.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from experiments.custody import common


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--trials", type=int, default=200)
    parser.add_argument("--final-ref", default="HEAD")
    parser.add_argument("--builds", nargs="+", default=list(common.BUILDS), choices=common.BUILDS)
    parser.add_argument("--out", type=Path, default=common.RESULTS / "custody_races.json")
    args = parser.parse_args(argv)

    refs = common.refs(args.final_ref)
    report = json.loads(args.out.read_text(encoding="utf-8")) if args.out.exists() else {}
    with tempfile.TemporaryDirectory(prefix="races-", ignore_cleanup_errors=True) as tmp:
        for build in args.builds:
            ref = refs[build]
            not_ready = common.final_not_ready(ref) if build == "final" else None
            if not_ready:
                report[build] = {"ref": common.sha(ref), "result": "not run: " + not_ready}
                print(build, report[build]["result"])
                continue
            root = common.extract(build, ref, Path(tmp) / build)
            work = Path(tmp) / f"{build}-work"
            work.mkdir()
            out = work / "report.json"
            env = common.child_env(root, f"sqlite:///{(work / 'import.db').as_posix()}")
            subprocess.run(
                [sys.executable, str(common.HERE / "race_worker.py"), build, str(root),
                 str(args.trials), str(out), str(work)], cwd=root, env=env, check=True)
            run = json.loads(out.read_text(encoding="utf-8"))
            report[build] = {"ref": common.sha(ref), **run}
            for pair, r in run["races"].items():
                if "trials" not in r:
                    print(build, pair, r["result"])
                    continue
                print(build, pair, f"trials={r['trials']} not_allowed={r['disallowed']}",
                      f"503={r['responses_503']} other_5xx={r['responses_other_5xx']}",
                      f"overlapped={r['trials_where_requests_overlapped']}")
                for outcome, count in r["outcomes"].items():
                    print(f"    {count} x {outcome}")
            crash = run["crash_during_accept"]
            print(build, "crash during accept:", f"points={crash['points']} mixed={crash['mixed']}")
            for r in crash["results"]:
                print(f"    {r['point']}. {r['name']}: {r['database']}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
