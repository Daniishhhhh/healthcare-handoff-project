"""Secrets, passwords and patient data must not reach logs or callers."""

import logging
import os
import secrets
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.auth import routes as auth_routes
from app.main import app
from app.models.patient import Patient
from app.models.user import RoleEnum, User
from app.repositories.patient_repo import PatientRepository
from app.repositories.user_repo import UserRepository
from tests import helpers

ROOT = Path(__file__).resolve().parents[1]


# README.md told people to use this one until 24 December 2026. It stays in the git history.
OLD_README_KEY = "your_super_secret_key_change_in_production"


def readme_keys():
    """Every literal SECRET_KEY the repository tells people to use, or once did."""
    keys = [("the old README.md", OLD_README_KEY)]
    for name in ("README.md", ".env.example"):
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("SECRET_KEY="):
                keys.append((name, line.strip().split("=", 1)[1]))
    return keys


def run_app(tmp_path, code, **env):
    values = {k: v for k, v in os.environ.items() if k not in ("SECRET_KEY", "DEBUG", "DATABASE_URL")}
    values.update(
        DATABASE_URL=f"sqlite:///{(tmp_path / 'prod.db').as_posix()}", BCRYPT_ROUNDS="4",
        PYTHONIOENCODING="utf-8", PYTHONPATH=str(ROOT), **env,
    )
    return subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path, env=values, capture_output=True, text=True,
        encoding="utf-8", timeout=100,
    )


@pytest.mark.parametrize("name,key", readme_keys())
def test_documented_secret_key_is_refused_outside_development(tmp_path, name, key):
    out = run_app(tmp_path, "from app.config import settings; print('STARTED WITH', settings.secret_key)",
                  SECRET_KEY=key, DEBUG="False")
    print(name, len(key), out.returncode, out.stdout, out.stderr[-300:])
    assert out.returncode != 0 or key not in out.stdout


FORGE = r'''
import os, json
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from jose import jwt
from app.db.base import Base
from app.db.database import engine
from app.main import app
from app import seed
Base.metadata.create_all(engine)
os.environ["SEED_ADMIN_PASSWORD"] = "RealAdminPass1!"
assert seed.main(["admin", "--email", "boss@example.com"]) == 0
c = TestClient(app)
r = c.post("/auth/signup", json={"email": "evil@example.com", "password": "EvilEvilPass1!"})
evil = r.json()["id"]
t = c.post("/auth/login", json={"email": "evil@example.com", "password": "EvilEvilPass1!"}).json()["access_token"]
me = {"Authorization": "Bearer " + t}
admin = [u for u in c.get("/users", headers=me).json()["items"] if u["role"] == "admin"][0]
# offline: the attacker knows only the key once printed in README.md
forged = jwt.encode({"sub": admin["id"], "exp": datetime.utcnow() + timedelta(hours=1)}, os.environ["README_KEY"], algorithm="HS256")
p = c.patch("/users/" + evil, json={"role": "admin"}, headers={"Authorization": "Bearer " + forged})
print("RESULT", p.status_code, json.dumps(p.json()))
print("ME", json.dumps(c.get("/auth/me", headers=me).json()))
'''


@pytest.mark.parametrize("debug", ["False", "True"])
def test_intern_cannot_forge_an_admin_token_with_the_readme_key(tmp_path, debug):
    out = run_app(tmp_path, FORGE, SECRET_KEY=OLD_README_KEY, README_KEY=OLD_README_KEY, DEBUG=debug)
    print(out.stdout if debug == "False" else [l for l in out.stdout.splitlines() if l.startswith(("RESULT", "ME"))])
    assert '"role": "admin"' not in out.stdout


def _late_insert(monkeypatch, repo, method, make_row, sessions):
    """After the duplicate check says 'free', another worker commits the same key."""
    real = getattr(repo, method)
    done = []

    def lookup(self, value):
        found = real(self, value)
        if found is None and not done:
            done.append(1)
            with sessions() as other:
                other.add(make_row(value, other))
                other.commit()
        return found

    monkeypatch.setattr(repo, method, lookup)


def test_signup_race_keeps_the_password_hash_out_of_the_log(file_client, file_sessions, monkeypatch, caplog):
    _late_insert(monkeypatch, UserRepository, "find_by_email",
                 lambda email, db: User(id="other", email=email, hashed_password="x", role=RoleEnum.INTERN),
                 file_sessions)
    with caplog.at_level(logging.INFO):
        r = file_client.post("/auth/signup", json={"email": "dup@example.com", "password": helpers.PASSWORD})
    print("STATUS", r.status_code, r.text)
    print("LOG", caplog.text[:900])
    assert "$2b$" not in caplog.text


def test_signup_race_is_a_409(file_client, file_sessions, monkeypatch):
    _late_insert(monkeypatch, UserRepository, "find_by_email",
                 lambda email, db: User(id="other", email=email, hashed_password="x", role=RoleEnum.INTERN),
                 file_sessions)
    r = file_client.post("/auth/signup", json={"email": "dup@example.com", "password": helpers.PASSWORD})
    assert r.status_code == 409, r.text


def test_patient_race_keeps_patient_data_out_of_the_log(file_client, file_sessions, monkeypatch, caplog):
    uid, doctor = helpers.user(file_client, "d@example.com")
    _late_insert(monkeypatch, PatientRepository, "find_by_mrn",
                 lambda mrn, db: Patient(id="other", mrn=mrn, name="n", created_by=uid), file_sessions)
    with caplog.at_level(logging.INFO):
        r = file_client.post("/patients", headers=doctor,
                             json={"mrn": "MRN-RACE", "name": "Synthetic Zebra", "date_of_birth": "1951-02-03"})
    print("STATUS", r.status_code, r.text)
    print("LOG", caplog.text[:900])
    assert "Synthetic Zebra" not in caplog.text


def test_unpatched_concurrent_signups_never_log_a_hash(file_client, file_sessions, monkeypatch, caplog):
    """No simulated insert: two event loops, like two workers, sign up the same address together."""
    gate = threading.Barrier(2, timeout=5)
    real = auth_routes.hash_password

    def hash_together(password):
        try:
            gate.wait()  # only timing: hashing takes ~250 ms at the default cost anyway
        except threading.BrokenBarrierError:
            pass
        return real(password)

    monkeypatch.setattr(auth_routes, "hash_password", hash_together)
    results = []

    def go():
        with TestClient(app, raise_server_exceptions=False) as c:
            results.append(c.post("/auth/signup", json={"email": "two@example.com", "password": helpers.PASSWORD}))

    with caplog.at_level(logging.INFO):
        threads = [threading.Thread(target=go) for _ in range(2)]
        [t.start() for t in threads]
        [t.join() for t in threads]
    print(sorted((r.status_code, r.text) for r in results))
    assert "$2b$" not in caplog.text


DEBUG_RUN = r'''
from fastapi.testclient import TestClient
from app.db.base import Base
from app.db.database import engine, SessionLocal
from app.main import app
from app.models.user import User, RoleEnum
Base.metadata.create_all(engine)
print("=== START")
c = TestClient(app, raise_server_exceptions=False)
u = {"email": "dbg@example.com", "password": "DebugDebug1!"}
print("signup", c.post("/auth/signup", json=u).status_code)
with SessionLocal() as db:
    db.query(User).update({"role": RoleEnum.DOCTOR}); db.commit()
h = {"Authorization": "Bearer " + c.post("/auth/login", json=u).json()["access_token"]}
print("patient", c.post("/patients", headers=h, json={"mrn": "MRN-DBG", "name": "Synthetic Giraffe"}).status_code)
from app.api.v1 import users
def crash(*args, **kwargs):
    raise RuntimeError("forced")
users.UserSummary = crash
r = c.get("/users", headers=h)
print("RESPONSE", r.status_code, r.headers.get("content-type"), "TRACEBACK" if "Traceback" in r.text else "no traceback", r.text[:300])
'''


@pytest.mark.parametrize("debug", ["True", "False"])
@pytest.mark.parametrize("needle", ["$2b$", "Synthetic Giraffe"])
def test_debug_does_not_log_hashes_or_patients(tmp_path, debug, needle):
    out = run_app(tmp_path, DEBUG_RUN, SECRET_KEY=secrets.token_urlsafe(32), DEBUG=debug)
    text = out.stdout + out.stderr
    assert "patient 201" in text, text[-1500:]
    print([line[:260] for line in text.splitlines() if needle in line][:3])
    assert needle not in text


@pytest.mark.parametrize("debug", ["True", "False"])
def test_a_crash_does_not_send_a_traceback(tmp_path, debug):
    out = run_app(tmp_path, DEBUG_RUN, SECRET_KEY=secrets.token_urlsafe(32), DEBUG=debug)
    line = [l for l in (out.stdout).splitlines() if l.startswith("RESPONSE")]
    print(line)
    assert line and "TRACEBACK" not in line[0]
