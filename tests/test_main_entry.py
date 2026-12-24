"""Tests for the single entry point, main.py, using a fake API and dist folder."""

import contextlib
import os
import sqlite3
import subprocess
import sys
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import main


def fake_api() -> FastAPI:
    api = FastAPI()
    api.state.started = False

    @api.on_event("startup")
    def started():
        api.state.started = True

    @api.get("/ping")
    def ping():
        return {"pong": True}

    return api


@pytest.fixture
def dist(tmp_path):
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<!doctype html><title>fake app</title>")
    (folder / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("TOP SECRET")
    return folder


@pytest.fixture
def web_client(dist):
    with TestClient(main.create_server(fake_api(), dist)) as client:
        yield client


def test_importing_main_has_no_side_effects(tmp_path):
    code = (
        "import sys, main; "
        "assert 'app.main' not in sys.modules; "
        "assert 'app.db.database' not in sys.modules"
    )
    env = {**os.environ, "PYTHONPATH": str(main.ROOT), "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, check=True)
    assert list(tmp_path.iterdir()) == []


def test_api_is_mounted_under_api_and_gets_startup_events(dist):
    api = fake_api()
    with TestClient(main.create_server(api, dist)) as client:
        assert api.state.started
        assert client.get("/api/ping").json() == {"pong": True}


@pytest.mark.parametrize("path", ["/api", "/api/", "/api/nope", "/api/handoffs/1/nope"])
def test_unknown_api_path_is_json_404(web_client, path):
    response = web_client.get(path)
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/json"


@pytest.mark.parametrize("path", ["/", "/handoffs/abc-123", "/apifoo", "/index.html"])
def test_non_api_paths_serve_index(web_client, path):
    response = web_client.get(path)
    assert response.status_code == 200
    assert "fake app" in response.text
    assert response.headers["cache-control"] == "no-cache"


def test_assets_are_served_with_a_script_content_type(web_client):
    response = web_client.get("/assets/app.js")
    assert response.text == "console.log(1)"
    assert response.headers["content-type"].startswith("text/javascript")


@pytest.mark.parametrize("path", ["/assets", "/assets/", "/assets/missing-hash.js"])
def test_missing_asset_is_404_not_the_page(web_client, path):
    response = web_client.get(path)
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/json"


@pytest.mark.parametrize(
    "path",
    [
        "/%2e%2e/secret.txt",
        "/assets/%2e%2e/%2e%2e/secret.txt",
        "/%2e%2e%2fsecret.txt",
        "/..%5csecret.txt",
    ],
)
def test_static_fallback_does_not_leave_dist(web_client, path):
    assert "TOP SECRET" not in web_client.get(path).text


@pytest.mark.parametrize(
    "url_path",
    ["../secret.txt", "..\\secret.txt", "assets/../../secret.txt", "//host/share/x",
     "\\\\host\\share\\x", "a\0b"],
)
def test_resolve_static_rejects_escapes(dist, url_path):
    assert main.resolve_static(dist, url_path) is None


def test_resolve_static_rejects_absolute_paths(dist):
    secret = dist.parent / "secret.txt"
    assert main.resolve_static(dist, str(secret)) is None
    assert main.resolve_static(dist, secret.as_posix()) is None


def test_without_web_only_the_api_is_served(dist):
    with TestClient(main.create_server(fake_api(), dist, serve_web=False)) as client:
        assert client.get("/api/ping").status_code == 200
        assert client.get("/").status_code == 404


def test_missing_build_explains_itself(tmp_path):
    with TestClient(main.create_server(fake_api(), tmp_path / "none")) as client:
        response = client.get("/")
        assert response.status_code == 404
        assert "not built" in response.json()["message"]
        assert client.get("/api/ping").status_code == 200


def test_default_options():
    args = main.parse_args([])
    assert (args.host, args.port) == ("127.0.0.1", 8000)
    assert not (args.rebuild or args.no_web or args.demo)


def test_needs_build(tmp_path):
    (tmp_path / "src").mkdir()
    source = tmp_path / "src" / "a.ts"
    source.write_text("")
    assert main.needs_build(tmp_path)

    (tmp_path / "dist").mkdir()
    index = tmp_path / "dist" / "index.html"
    index.write_text("")
    os.utime(tmp_path / "src", (1000, 1000))
    os.utime(source, (1000, 1000))
    os.utime(index, (2000, 2000))
    assert not main.needs_build(tmp_path)

    os.utime(source, (3000, 3000))
    assert main.needs_build(tmp_path)


def test_build_without_npm_reports_and_carries_on(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(main.shutil, "which", lambda name: None)
    assert main.build_web(tmp_path) is False
    assert "npm was not found" in capsys.readouterr().out


@pytest.mark.parametrize(
    "installed, steps",
    [
        (None, ["ci", "run"]),  # no node_modules
        ("unfinished", ["ci", "run"]),  # npm never wrote its marker
        ("stale", ["ci", "run"]),  # package-lock.json changed since the install
        ("current", ["run"]),
    ],
)
def test_build_runs_npm(tmp_path, monkeypatch, installed, steps):
    lock = tmp_path / "package-lock.json"
    lock.write_text("{}")
    os.utime(lock, (2000, 2000))
    if installed:
        (tmp_path / "node_modules").mkdir()
    if installed in ("stale", "current"):
        marker = tmp_path / "node_modules" / ".package-lock.json"
        marker.write_text("{}")
        when = 1000 if installed == "stale" else 3000
        os.utime(marker, (when, when))
    ran = []
    monkeypatch.setattr(main.shutil, "which", lambda name: "/x/npm")
    monkeypatch.setattr(
        main.subprocess, "run",
        lambda command, **kwargs: ran.append(command[1]) or SimpleNamespace(returncode=0),
    )
    assert main.build_web(tmp_path) is True
    assert ran == steps


def test_failed_migration_stops_startup(monkeypatch):
    monkeypatch.setattr(main.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1))
    with pytest.raises(SystemExit, match="migration failed"):
        main.run_migrations()


def test_demo_without_seed_module_says_so(monkeypatch):
    monkeypatch.setattr(main.importlib.util, "find_spec", lambda name: None)
    with pytest.raises(SystemExit, match="app/seed.py"):
        main.seed_demo()


@pytest.mark.parametrize(
    "argv, expected",
    [
        ([], ["migrate", "build", "serve"]),
        (["--demo", "--no-web"], ["migrate", "demo", "serve"]),
    ],
)
def test_startup_order(monkeypatch, argv, expected):
    import uvicorn

    steps = []
    monkeypatch.chdir(main.ROOT)
    monkeypatch.setattr(main, "run_migrations", lambda: steps.append("migrate"))
    monkeypatch.setattr(main, "seed_demo", lambda: steps.append("demo"))
    monkeypatch.setattr(main, "build_web", lambda *a, **k: steps.append("build"))
    monkeypatch.setattr(main, "create_server", lambda **k: "server")
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: steps.append("serve"))
    main.main(argv)
    assert steps == expected


# --- a database from before Alembic ------------------------------------------

def database(tmp_path, monkeypatch, revision="0001"):
    from alembic import command
    from app.config import settings
    from tests.test_migrations import alembic_config

    path = tmp_path / "old.db"
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{path.as_posix()}")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    command.upgrade(alembic_config(), revision)
    return path


def change(path, *statements):
    with contextlib.closing(sqlite3.connect(path)) as connection, connection:
        for statement in statements:
            connection.execute(statement)


@pytest.mark.parametrize("record", ["DROP TABLE alembic_version", "DELETE FROM alembic_version"])
def test_a_database_without_a_revision_is_refused_and_left_alone(tmp_path, monkeypatch, record):
    path = database(tmp_path, monkeypatch)
    change(path, record)
    before = path.read_bytes()

    with pytest.raises(SystemExit, match="no Alembic revision") as stopped:
        main.run_migrations()

    assert "alembic stamp 0001" in str(stopped.value)
    assert path.read_bytes() == before


def test_stamping_is_not_offered_for_tables_without_versions(tmp_path, monkeypatch):
    path = database(tmp_path, monkeypatch)
    change(path, "DROP TABLE alembic_version", "ALTER TABLE handoffs DROP COLUMN version")

    with pytest.raises(SystemExit, match="new database") as stopped:
        main.run_migrations()

    assert "stamp" not in str(stopped.value)


def test_a_database_with_a_revision_is_upgraded(tmp_path, monkeypatch):
    path = database(tmp_path, monkeypatch)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")

    main.run_migrations()

    with contextlib.closing(sqlite3.connect(path)) as connection:
        assert connection.execute("SELECT version_num FROM alembic_version").fetchone() == ("0002",)


# --- --demo on a database that has the demo accounts -------------------------

def test_demo_carries_on_when_the_accounts_exist(monkeypatch, capsys):
    from app import seed

    monkeypatch.setattr(seed, "demo_accounts_exist", lambda: True)
    ran = []
    monkeypatch.setattr(main.runpy, "run_module", lambda *a, **k: ran.append(a))

    main.seed_demo()

    assert ran == []
    assert "already exist" in capsys.readouterr().out


def test_demo_still_stops_on_any_other_refusal(monkeypatch):
    from app import seed

    def refuse(*args, **kwargs):
        raise SystemExit(1)

    monkeypatch.setattr(seed, "demo_accounts_exist", lambda: False)
    monkeypatch.setattr(main.runpy, "run_module", refuse)
    with pytest.raises(SystemExit):
        main.seed_demo()


def test_the_accounts_are_seen_once_the_demo_has_run(db_engine, capsys):
    from app import seed

    assert seed.demo_accounts_exist(db_engine) is False
    assert seed.main(["demo"], engine=db_engine) == 0
    assert seed.demo_accounts_exist(db_engine) is True
