"""The three builds and how to get a clean copy of each."""

import io
import os
import secrets
import subprocess
import sys
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RESULTS = REPO / "experiments" / "results"

ORIGINAL = "d631086"
# The last commit of receiver-verified without migration 0002.
STABILISED = "cefacd9"
BUILDS = ("original", "stabilised", "final")
# The original kept its backend in a subfolder; app/ at the top of that commit is a stub.
SUBFOLDER = {"original": "healthcare-handoff-backend"}
# new for every run, since the app refuses a key that is written down; one per process, so
# that the servers race_worker.py starts accept the tokens it makes
SECRET_KEY = secrets.token_urlsafe(48)


def git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(REPO), *args], check=True,
                          capture_output=True).stdout


def refs(final_ref: str = "HEAD") -> dict:
    return {"original": ORIGINAL, "stabilised": STABILISED, "final": final_ref}


def sha(ref: str) -> str:
    return git("rev-parse", "--short", ref).decode().strip()


def final_not_ready(ref: str):
    """Why `ref` cannot be the final build, or None. It needs migration 0002 and the routes."""
    files = git("ls-tree", "-r", "--name-only", ref).decode().split()
    if not any(f.startswith("migrations/versions/") and "0002" in f for f in files):
        return f"{sha(ref)} has no migration 0002"
    routes = b"".join(git("show", f"{ref}:{f}") for f in files
                      if f.startswith("app/api/") and f.endswith(".py"))
    missing = [r for r in ("/checks", "/decision", "/reassign", "/return") if r.encode() not in routes]
    return f"{sha(ref)} has no route for {', '.join(missing)}" if missing else None


def extract(build: str, ref: str, into: Path) -> Path:
    """`git archive` of one commit into an empty folder."""
    into.mkdir(parents=True)
    spec = f"{ref}:{SUBFOLDER[build]}" if build in SUBFOLDER else ref
    with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", spec))) as tar:
        tar.extractall(into, filter="data")
    return into


def child_env(root: Path, database_url: str) -> dict:
    """Environment of a process that runs one build. Set before any app module is read."""
    env = dict(os.environ)
    env.update(
        DATABASE_URL=database_url,
        SECRET_KEY=SECRET_KEY,
        BCRYPT_ROUNDS="4",
        JWT_EXPIRY_HOURS="24",
        DEBUG="False",
        LOG_LEVEL="CRITICAL",
        PYTHONPATH=str(root),
        PYTHONDONTWRITEBYTECODE="1",
    )
    return env


def use_build(root: str) -> None:
    """Called inside a child: import `app` from the extracted folder and nowhere else."""
    sys.path.insert(0, root)
    import app
    found = Path(app.__file__).resolve()
    if Path(root).resolve() not in found.parents:
        raise RuntimeError(f"imported app from {found}, not from {root}")
