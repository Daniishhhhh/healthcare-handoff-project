"""Run every experiment and collect the results.

    python -m experiments.run_all [--only e1,e1_ablation,e1_revised,e3,restart,unread,model,builds,races] [--dev] [--out DIR]

WARNING: without --dev or --only, this runs E1 on the benchmark: the official run.

At most 3 working processes at a time; a parent that only waits for its child is not
counted. Each job writes <name>.json to the results folder, and
RESULTS.md is rebuilt from whatever is there, so --only keeps the other sections.
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from experiments.custody.tables import TABLES
from experiments.stats import MASTER_SEED, ROOT, git, meta

LIMIT = 3
RESULTS = ROOT / "experiments" / "results"
SECTIONS = (
    ("e1", "E1. Fault benchmark"), ("e1_ablation", "E1, exploratory: each rule's contribution"),
    ("e1_revised", "E1 again: the changed gate on new cases"),
    ("e3", "E3. Receiver check"),
    ("restart", "Exploratory: guess and restart at every miss"),
    ("unread", "Exploratory: passing without opening the handoff"),
    ("model", "E2. Model exploration of app/domain/custody.py"),
    ("builds", "E2. The same harness on three builds"),
    ("races", "E2. Simultaneous requests and crashes"))
# working processes of each job: E1 has the original-rules worker; races runs two servers and
# the worker that calls them; builds is given the whole limit because it is heavy
WEIGHTS = {"e1": 2, "e1_ablation": 2, "e1_revised": 2, "e3": 1, "restart": 1, "unread": 3,
           "model": 1, "builds": 3, "races": 3}
WRITERS = {"e1": "experiments.benchmark.score", "e3": "experiments.receiver.e3",
           "e1_ablation": "experiments.benchmark.ablation",
           "e1_revised": "experiments.benchmark.revised",
           "restart": "experiments.receiver.restart",
           "unread": "experiments.receiver.unread"}  # these write <name>.json themselves
SCRIPTS = {"builds": "experiments.custody.compare_builds", "races": "experiments.custody.races"}
FILES = {"builds": "custody_builds", "races": "custody_races"}  # other jobs: <name>.json
# The limits of the official searches: build, task bounds, states, seconds per bound.
SEARCHES = (("original", (1, 2), 2000, 240), ("stabilised", (1, 2), 8000, 900),
            ("final", (1,), 30000, 780), ("final", (2,), 30000, 480))
TRIALS = 200  # per pair of simultaneous requests
# The part of the app that a section's numbers depend on. E1 and its ablation are missing on
# purpose: they score the gate of a fixed commit.
DEPENDS_ON = {
    "e1_revised": ("app/domain/gate.py", "app/domain/types.py"),
    "e3": ("app/domain",), "restart": ("app/domain",), "unread": ("app",),
    "model": ("app/domain/custody.py", "app/domain/text.py", "app/domain/types.py"),
    "builds": ("app",), "races": ("app",)}
TIMEOUT = 900
# one call of compare_builds searches one SEARCHES entry, at most 2 x 900 s plus extraction
TIMEOUTS = {"experiments.receiver.unread": 3600,
            "experiments.custody.explore_model": 3600,  # 2 tasks runs without a time limit
            "experiments.custody.compare_builds": 2400, "experiments.custody.races": 3600}


def kill_tree(process: subprocess.Popen) -> None:
    """Stop a job we started, with its workers and servers."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.kill()


def command(module: str, *args: str) -> subprocess.CompletedProcess:
    limit = TIMEOUTS.get(module, TIMEOUT)
    process = subprocess.Popen(
        [sys.executable, "-m", module, *args], cwd=ROOT, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
        start_new_session=os.name != "nt")
    try:
        out, err = process.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        kill_tree(process)
        out, err = process.communicate()
        return subprocess.CompletedProcess(module, -1, out, f"{err}\ntimed out after {limit} s")
    except BaseException:
        kill_tree(process)
        raise
    return subprocess.CompletedProcess(module, process.returncode, out, err)


def parsed(done: subprocess.CompletedProcess) -> dict:
    """A script's JSON output, or the end of what it printed."""
    result = {"returncode": done.returncode}
    try:
        result["report"] = json.loads(done.stdout)
    except ValueError:
        result["output"] = done.stdout.splitlines()[-60:]
    if done.returncode:
        result["errors"] = done.stderr.splitlines()[-30:]
    return result


def script_report(module: str, *args: str) -> dict:
    """compare_builds and races write JSON to --out and print only a summary.

    The file is new every time: both scripts merge into an existing one, which would pass
    an earlier run's builds off as this run's.
    """
    with tempfile.TemporaryDirectory(prefix="run-all-") as tmp:
        target = Path(tmp) / "report.json"
        done = command(module, *args, "--out", str(target))
        result = {"returncode": done.returncode}
        try:
            result["report"] = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            result["returncode"] = done.returncode or 1
            result["errors"] = ["the script wrote no readable JSON"]
    if result["returncode"]:
        result["output"] = done.stdout.splitlines()[-60:]
        result["errors"] = result.get("errors", []) + done.stderr.splitlines()[-30:]
    return result


def builds_report() -> dict:
    """compare_builds once per entry of SEARCHES, since the limits differ, merged into one."""
    merged = {"returncode": 0, "report": {}}
    for build, tasks, states, limit in SEARCHES:
        part = script_report(SCRIPTS["builds"], "--builds", build,
                             "--tasks", *map(str, tasks),
                             "--max-states", str(states), "--time-limit", str(limit))
        merged["returncode"] = merged["returncode"] or part["returncode"]
        for key in ("errors", "output"):
            if key in part:
                merged[key] = merged.get(key, []) + part[key]
        for name, entry in part.get("report", {}).items():
            if name != build and name in merged["report"]:
                continue
            old = merged["report"].get(name, {})
            if "runs" in old and "runs" in entry:
                entry = {**entry, "runs": old["runs"] + entry["runs"]}
            merged["report"][name] = entry
    return merged


def not_run(report) -> list:
    """The builds a script says it left out."""
    if not isinstance(report, dict):
        return []
    return [f"{build}: {part['result']}" for build, part in report.items()
            if isinstance(part, dict) and str(part.get("result", "")).startswith("not run")]


def run_job(name: str, out: Path, dev: bool) -> str:
    began = time.perf_counter()
    target = out / f"{FILES.get(name, name)}.json"
    if name in ("e1_ablation", "e1_revised") and dev:
        return f"{name}: skipped, it runs the real rules on the benchmark"
    if name in WRITERS:
        module = WRITERS[name]
        args = ["--out", str(out)] + (["--dev"] if dev and name == "e1" else [])
        done = command(module, *args)
        if done.returncode:  # no stale result may pass for this run's
            target.write_text(json.dumps({"meta": meta(MASTER_SEED), **parsed(done)}, indent=1),
                              encoding="utf-8")
    else:
        if name == "model":
            runs = {"tasks_2": parsed(command("experiments.custody.explore_model",
                                              "--tasks", "2")),
                    "tasks_3": parsed(command("experiments.custody.explore_model",
                                              "--tasks", "3", "--time-limit", "300"))}
            for run in runs.values():
                report = run.get("report", {})
                if not any(report.get("violations", {}).values()):
                    report.pop("examples", None)
            done_code = max(abs(r["returncode"]) for r in runs.values())
            body = {"returncode": done_code, "report": runs}
        elif not (ROOT / (SCRIPTS[name].replace(".", "/") + ".py")).exists():
            return f"{name}: script not present, skipped"
        else:
            body = (builds_report() if name == "builds"
                    else script_report(SCRIPTS[name], "--trials", str(TRIALS)))
            done_code = body["returncode"]
        done = subprocess.CompletedProcess(name, done_code)
        target.write_text(json.dumps({"meta": meta(MASTER_SEED), **body}, indent=1),
                          encoding="utf-8")
    status = "ok" if done.returncode == 0 else f"FAILED ({done.returncode})"
    if name in SCRIPTS and done.returncode == 0 and not_run(body["report"]):
        status = "PARTLY NOT RUN (" + "; ".join(not_run(body["report"])) + ")"
    return f"{name}: {status} in {time.perf_counter() - began:.0f} s"


def run_jobs(names: list, job, limit: int = LIMIT) -> list:
    """job(name) for each, never more than `limit` processes by weight."""
    free = [limit]
    changed = threading.Condition()

    def weighted(name):
        weight = min(WEIGHTS[name], limit)
        with changed:
            changed.wait_for(lambda: free[0] >= weight)
            free[0] -= weight
        try:
            return job(name)
        except Exception as error:  # one failure must not lose the others
            return f"{name}: FAILED ({type(error).__name__}: {error})"
        finally:
            with changed:
                free[0] += weight
                changed.notify_all()

    with ThreadPoolExecutor(max_workers=limit) as pool:
        return list(pool.map(weighted, names))


def changed_since(commit: str, paths: tuple) -> list:
    """The files under `paths` that differ from `commit`. Empty if git cannot tell."""
    try:
        return git("diff", "--name-only", commit, "--", *paths).splitlines()
    except (subprocess.CalledProcessError, OSError):
        return []


def section(name: str, out: Path) -> str:
    path = out / f"{FILES.get(name, name)}.json"
    if not path.exists():
        return "Not run."
    data = json.loads(path.read_text(encoding="utf-8"))
    info = data.get("meta")
    if info is None and name in SCRIPTS:  # the file the script itself wrote
        data = {"report": data}
        head = (f"From `{path.name}`, written by the script itself: it records no date or seed. "
                "The commit of each build is in the tables.")
    else:
        info = info or {}
        head = (f"Commit {info.get('commit')}"
                f"{' with uncommitted changes' if info.get('uncommitted_changes') else ''}, "
                f"seed {info.get('seed')}, {info.get('date_utc')} UTC, "
                f"Python {info.get('python')}.")
    final = (data.get("report") or {}).get("final") if name in SCRIPTS else None
    commit = final.get("ref") if final else (info or {}).get("commit")
    changed = changed_since(commit, DEPENDS_ON[name]) if name in DEPENDS_ON and commit else []
    if changed:
        head += (f"\n\n**Measured at commit {commit[:7]}, before later changes to "
                 f"{', '.join(changed)}.**")
    if data.get("returncode"):
        body = "**FAILED.**\n\n```\n" + "\n".join(data.get("errors", [])) + "\n```"
    elif name == "e1":
        from experiments.benchmark.score import markdown
        body = markdown(data).split("\n", 2)[2]
    elif name == "e1_ablation":
        from experiments.benchmark.ablation import markdown
        body = markdown(data).split("\n", 2)[2]
    elif name == "e1_revised":
        from experiments.benchmark.revised import markdown
        body = markdown(data).split("\n", 2)[2]
    elif name == "e3":
        from experiments.receiver.e3 import markdown
        body = markdown(data).split("\n", 2)[2]
    elif name == "restart":
        from experiments.receiver.restart import markdown
        body = markdown(data).split("\n", 2)[2]
    elif name == "unread":
        from experiments.receiver.unread import markdown
        body = markdown(data).split("\n", 2)[2]
    else:
        report = data.get("report", {})
        missing = "".join(f"**Build {line}**\n\n" for line in not_run(report))
        body = missing + TABLES[name](report)
    return f"{head}\n\n{body}"


def write_results(out: Path) -> Path:
    info = meta(MASTER_SEED)
    lines = ["# Results", "",
             f"Written by `python -m experiments.run_all`. Commit {info['commit']}, master seed "
             f"{MASTER_SEED}, {info['date_utc']} UTC, Python {info['python']}. Each section "
             "states the commit, seed and date of its own run.", "",
             "Synthetic data and simulated receivers: they show how the mechanism behaves, not "
             "that clinicians understand more or that patients are safer. "
             "Clarifications of the protocol are in `experiments/DEVIATIONS.md`.", ""]
    for name, title in SECTIONS:
        lines += [f"## {title}", "", section(name, out), ""]
    path = out / "RESULTS.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", help="comma separated: " + ",".join(WEIGHTS))
    parser.add_argument("--dev", action="store_true", help="E1 with stub gates, other seed")
    parser.add_argument("--out", type=Path, help="default: experiments/results")
    args = parser.parse_args(argv)
    names = args.only.split(",") if args.only else list(WEIGHTS)
    unknown = set(names) - set(WEIGHTS)
    if unknown:
        parser.error(f"unknown: {', '.join(sorted(unknown))}")
    # a development run never lands among the real results by accident
    out = (args.out or (Path(tempfile.gettempdir()) / "handoff-dev" if args.dev else RESULTS))
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    messages = run_jobs(names, lambda name: run_job(name, out, args.dev))
    print("\n".join(messages))
    print(write_results(out))
    return 1 if any("FAILED" in m for m in messages) else 0


if __name__ == "__main__":
    sys.exit(main())
