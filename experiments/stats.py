"""Intervals and run metadata shared by the experiments."""

import math
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASTER_SEED = 20261224
Z95 = 1.959963984540054


def wilson(k: int, n: int, z: float = Z95):
    """95% Wilson score interval for k successes in n trials; None if n is 0."""
    if n == 0:
        return None
    if not 0 <= k <= n:
        raise ValueError("need 0 <= k <= n")
    p, z2 = k / n, z * z
    centre = p + z2 / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    scale = 1 + z2 / n
    low = 0.0 if k == 0 else (centre - half) / scale
    high = 1.0 if k == n else (centre + half) / scale
    return low, high


def rate(k: int, n: int) -> dict:
    """A proportion with its count and interval, as stored in the JSON reports."""
    interval = wilson(k, n)
    return {"k": k, "n": n, "rate": k / n if n else None,
            "low": interval[0] if interval else None, "high": interval[1] if interval else None}


def show(r: dict) -> str:
    if not r["n"]:
        return "- (0/0)"
    return f"{r['rate']:.3f} [{r['low']:.3f}, {r['high']:.3f}] ({r['k']}/{r['n']})"


def git(*args: str) -> str:
    """Output of a git command in this repository; raises if git or the history is missing."""
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True,
                          text=True).stdout.strip()


def meta(seed: int) -> dict:
    try:
        commit = git("rev-parse", "HEAD")
        dirty = bool(git("status", "--porcelain", "--", ".", ":(exclude)experiments/results"))
    except (OSError, subprocess.CalledProcessError):
        commit, dirty = "not available", None
    return {"commit": commit, "uncommitted_changes": dirty, "seed": seed,
            "date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "python": platform.python_version()}
