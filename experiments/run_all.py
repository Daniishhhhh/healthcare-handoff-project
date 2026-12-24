"""Run every experiment and collect the results.

    python -m experiments.run_all [--only e1,e3,model,builds,races] [--dev] [--out DIR]

WARNING: without --dev or --only, this runs E1 on the benchmark: the official run.

At most 3 processes at a time. Each job writes <name>.json to the results folder, and
RESULTS.md is rebuilt from whatever is there, so --only keeps the other sections.
"""

import argparse
import json
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from experiments.stats import MASTER_SEED, ROOT, meta

LIMIT = 3
RESULTS = ROOT / "experiments" / "results"
SECTIONS = (
    ("e1", "E1. Fault benchmark"), ("e3", "E3. Receiver check"),
    ("model", "E2. Model exploration of app/domain/custody.py"),
    ("builds", "E2. The same harness on three builds"),
    ("races", "E2. Simultaneous requests and crashes"))
# processes each job may have alive: E1 has the original-rules worker, races starts servers
WEIGHTS = {"e1": 2, "e3": 1, "model": 1, "builds": 3, "races": 3}
SCRIPTS = {"builds": "experiments.custody.compare_builds", "races": "experiments.custody.races"}
TIMEOUT = 900


def command(module: str, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run([sys.executable, "-m", module, *args], cwd=ROOT,
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(module, -1, "", f"timed out after {TIMEOUT} s")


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


def run_job(name: str, out: Path, dev: bool) -> str:
    began = time.perf_counter()
    target = out / f"{name}.json"
    if name in ("e1", "e3"):
        module = "experiments.benchmark.score" if name == "e1" else "experiments.receiver.e3"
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
            body = parsed(command(SCRIPTS[name]))
            done_code = body["returncode"]
        done = subprocess.CompletedProcess(name, done_code)
        target.write_text(json.dumps({"meta": meta(MASTER_SEED), **body}, indent=1),
                          encoding="utf-8")
    status = "ok" if done.returncode == 0 else f"FAILED ({done.returncode})"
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


def section(name: str, out: Path) -> str:
    path = out / f"{name}.json"
    if not path.exists():
        return "Not run."
    data = json.loads(path.read_text(encoding="utf-8"))
    info = data.get("meta", {})
    head = (f"Commit {info.get('commit')}"
            f"{' with uncommitted changes' if info.get('uncommitted_changes') else ''}, "
            f"seed {info.get('seed')}, {info.get('date_utc')} UTC, Python {info.get('python')}.")
    if data.get("returncode"):
        body = "**FAILED.**\n\n```\n" + "\n".join(data.get("errors", [])) + "\n```"
    elif name == "e1":
        from experiments.benchmark.score import markdown
        body = markdown(data).split("\n", 2)[2]
    elif name == "e3":
        from experiments.receiver.e3 import markdown
        body = markdown(data).split("\n", 2)[2]
    else:
        shown = data.get("report", data.get("output"))
        body = "```json\n" + json.dumps(shown, indent=1) + "\n```"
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
