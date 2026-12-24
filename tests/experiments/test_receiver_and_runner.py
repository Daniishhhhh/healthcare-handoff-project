import json
from itertools import product

import pytest

from app.domain import receiver_check as rc
from experiments import run_all
from experiments.receiver import e3, restart
from experiments.stats import ROOT


@pytest.mark.parametrize("n, severity", product(e3.SIZES, e3.SEVERITIES))
def test_views_have_exactly_n_askable_facts(n, severity):
    for built in e3.build(5, n, severity, 25):
        assert len(rc.askable_facts(built["view"])) == n
        assert len(built["asked"]) == min(rc.budget(built["view"]), n)


def test_which_wrong_option_is_picked_changes_nothing():
    built = e3.build(5, 6, "UNSTABLE", 5)
    for h in built:
        state = h["state"]
        outcomes = set()
        for index in (0, -1):
            current, surfaced = state, 0
            question = rc.next_question(current)
            while question:
                wrong = [o.id for o in question.options if o.id != question.correct_option_id]
                current, _ = rc.answer(current, question.id, wrong[index])
                surfaced += not question.is_follow_up
                question = rc.next_question(current)
            outcomes.add((surfaced, rc.result(current).passed))
        assert len(outcomes) == 1


def test_simulation_agrees_with_the_formulas():
    built = e3.build(5, 6, "UNSTABLE", 600)
    for clustered in (False, True):
        s = e3.setting(built, 6, "UNSTABLE", 0.3, 0.25, clustered)
        for key in ("undetected_with_check", "undetected_without_check"):
            assert abs(s[key]["mean"] - s[key]["formula"]) < 4 * s[key]["se"]
        for row in s["read_back"]:
            assert abs(row["mean"] - row["formula"]) < 4 * row["se"]
        assert s["pass"]["rate"] == pytest.approx(s["pass"]["formula"], abs=0.08)


def test_exact_pass_rates_for_guessing():
    assert e3.exact_pass(2, 1.0, 0.25) == pytest.approx(1 / 16)
    assert e3.exact_pass(3, 1.0, 0.25) == pytest.approx(1 / 64)
    assert e3.exact_pass(4, 1.0, 0.25) == pytest.approx(13 / 256)


def test_break_even():
    row = next(r for r in e3.break_even() if (r["n"], r["budget"], r["g"]) == (10, 2, 0.25))
    assert row["t_star"] == pytest.approx(0.85)
    assert row["read_back_better_at"] == [0.1, 0.25, 0.5, 0.75] and row["check_better_at"] == [0.9]


def test_t_star_with_a_shown_line_that_may_be_ignored():
    for row in e3.break_even():
        assert e3.t_star(row["n"], row["b"], row["g"]) == pytest.approx(row["t_star"])
    for n, b, g, t, p in product(e3.SIZES, (2, 3), e3.CHANCES, e3.TICK_RATES, (0.05, 0.5)):
        with_check = p * (n - b) + p * b * g + p * b * (1 - g) * t  # s = t
        assert with_check - p * n * t >= -1e-12  # read-back is never worse
        star = e3.t_star(n, b, g, 0.5)
        at_star = p * (n - b) + p * b * g + p * b * (1 - g) * 0.5
        assert p * n * star == pytest.approx(at_star)


def test_the_committed_e3_result_renders_with_the_warning_about_s():
    data = json.loads((ROOT / "experiments" / "results" / "e3.json").read_text(encoding="utf-8"))
    text = e3.markdown(data)
    assert "read-back is never worse than our check at any setting" in text
    assert "written after a review" in text


def test_e3_is_deterministic_and_leaves_the_module_as_it_was():
    plain = rc.normalise

    def once():
        report = e3.e3(seed=7, handoffs=20)
        report.pop("meta")
        return report

    first = once()
    assert first == once()
    assert rc.normalise is plain
    assert e3.markdown({**first, "meta": {}})
    never = [c for c in first["cheating"] if c["strategy"] == "not_sure"]
    assert all(c["within_3_attempts"]["k"] == 0 for c in never)


def test_restarting_at_every_miss_under_the_old_and_present_rules(tmp_path):
    restart.main(["--out", str(tmp_path), "--handoffs", "60", "--seed", "5"])
    report = json.loads((tmp_path / "restart.json").read_text(encoding="utf-8"))
    rows = {(r["rules"], r["strategy"], r["n"]): r for r in report["rows"]}
    for n in e3.SIZES:
        old, now = rows["old", "guess", n], rows["present", "guess", n]
        assert old["b"] == 2
        shares = [old["passed_within"][str(k)]["rate"] for k in restart.CHECKS]
        assert shares == sorted(shares) and shares[-1] > 0.9  # free restarts: nearly always
        # present rules: three checks and no more, each passed with 1/16
        assert now["passed_within"]["100"] == now["passed_within"]["3"]
        assert now["passed_within"]["100"]["rate"] < 0.45
        assert old["failed_checks_on_record_mean"] < 0.5 < now["failed_checks_on_record_mean"]
    text = (tmp_path / "restart.md").read_text(encoding="utf-8")
    assert "not a reproduction" in text


def test_runner_never_exceeds_three_processes():
    import threading
    import time
    lock, alive, peak = threading.Lock(), [0], [0]

    def job(name):
        with lock:
            alive[0] += min(run_all.WEIGHTS[name], 3)
            peak[0] = max(peak[0], alive[0])
        time.sleep(0.05)
        with lock:
            alive[0] -= min(run_all.WEIGHTS[name], 3)
        return name

    assert run_all.run_jobs(list(run_all.WEIGHTS), job) == list(run_all.WEIGHTS)
    assert peak[0] <= 3


def test_results_keep_sections_that_were_not_rerun(tmp_path):
    (tmp_path / "model.json").write_text(json.dumps(
        {"meta": {"commit": "abc", "seed": 1}, "returncode": 0, "report": {"states": 5}}))
    text = run_all.write_results(tmp_path).read_text(encoding="utf-8")
    assert "Commit abc" in text and '"states": 5' in text and "Not run." in text


FAKE_SCRIPT = """import json, sys
from pathlib import Path
out = Path(sys.argv[sys.argv.index("--out") + 1])
assert not out.exists()
out.write_text(json.dumps({"original": {"runs": []},
                           "final": {"result": "not run: no migration 0002"}}))
print("a printed summary, not JSON")
"""


def fake_job(tmp_path, monkeypatch, source):
    if source is not None:
        (tmp_path / "fake_builds.py").write_text(source, encoding="utf-8")
    monkeypatch.setattr(run_all, "ROOT", tmp_path)
    monkeypatch.setattr(run_all, "SCRIPTS", {"builds": "fake_builds"})
    return run_all.run_job("builds", tmp_path, False)


def test_script_report_is_read_from_its_out_file(tmp_path, monkeypatch):
    message = fake_job(tmp_path, monkeypatch, FAKE_SCRIPT)
    assert "PARTLY NOT RUN" in message and "FAILED" not in message
    data = json.loads((tmp_path / "builds.json").read_text(encoding="utf-8"))
    assert data["report"]["original"] == {"runs": []} and data["meta"]["seed"]
    assert "**Build final: not run: no migration 0002**" in run_all.section("builds", tmp_path)


@pytest.mark.parametrize("source", ["raise SystemExit(3)", "print('wrote nothing')"])
def test_a_failing_script_is_reported(tmp_path, monkeypatch, source):
    assert "FAILED" in fake_job(tmp_path, monkeypatch, source)
    assert "**FAILED.**" in run_all.section("builds", tmp_path)


def test_an_absent_script_is_skipped(tmp_path, monkeypatch):
    assert "skipped" in fake_job(tmp_path, monkeypatch, None)
    assert not (tmp_path / "builds.json").exists()


def test_a_job_that_hangs_is_stopped(tmp_path, monkeypatch):
    (tmp_path / "hang.py").write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
    monkeypatch.setattr(run_all, "ROOT", tmp_path)
    monkeypatch.setattr(run_all, "TIMEOUTS", {"hang": 1})
    done = run_all.command("hang")
    assert done.returncode == -1 and "timed out after 1 s" in done.stderr
