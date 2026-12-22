import csv

import pytest

from pathbench import benchmark, planners
from pathbench.metrics import path_length
from pathbench.scenarios import default_scenarios


def test_main_runs_without_error(capsys, tmp_path):
    out = tmp_path / "r.csv"
    benchmark.main(["--csv", str(out)])
    captured = capsys.readouterr().out
    if planners.available():
        assert out.exists()
        assert out.read_text().startswith("planner,")
    else:
        assert "No planners registered" in captured


def test_stats_columns_are_filled_only_for_planners_that_report_them(tmp_path):
    rows = benchmark.run(["astar", "prm"])
    for r in rows:
        if r["planner"] == "prm":
            assert r["build_ms"] is not None and r["query_ms"] is not None
        else:
            assert r["build_ms"] is None and r["query_ms"] is None
    out = tmp_path / "r.csv"
    benchmark.main(["--planners", "astar,prm", "--csv", str(out)])
    header, first = out.read_text().splitlines()[:2]
    assert header.endswith(",build_ms,query_ms,smooth_ms")
    assert first.startswith("astar,") and first.endswith(",,,")  # blank for A*


# ------------------------------------------------------------ multi-seed trials
def _row(success, length=None, turning=None, time_ms=10.0, expanded=1, planner="p", scenario="s"):
    return {
        "planner": planner,
        "scenario": scenario,
        "success": success,
        "length": length,
        "turning_rad": turning,
        "time_ms": time_ms,
        "expanded": expanded,
    }


def test_summarize_mean_std_median_and_rate():
    rows = [
        _row(True, 1.0, 0.0, time_ms=10.0, expanded=1),
        _row(True, 2.0, 0.0, time_ms=20.0, expanded=2),
        _row(True, 3.0, 3.0, time_ms=60.0, expanded=3),
    ]
    (s,) = benchmark.summarize(rows)
    assert s["trials"] == 3 and s["success_rate"] == 1.0
    assert s["length_mean"] == 2.0 and s["length_std"] == 1.0  # sample std (ddof=1)
    assert s["turning_rad_mean"] == 1.0 and s["turning_rad_std"] == pytest.approx(3**0.5, abs=1e-3)
    assert s["time_ms_mean"] == 30.0
    assert s["time_ms_std"] == pytest.approx(700**0.5, abs=1e-3)
    assert s["time_ms_median"] == 20.0
    assert s["expanded_mean"] == 2.0


def test_summarize_uses_successful_trials_for_path_metrics():
    rows = [
        _row(True, 4.0, 1.0, time_ms=10.0),
        _row(False, time_ms=30.0),
        _row(False, time_ms=50.0),
    ]
    (s,) = benchmark.summarize(rows)
    assert s["success_rate"] == pytest.approx(1 / 3, abs=1e-3)
    assert s["length_mean"] == 4.0 and s["turning_rad_mean"] == 1.0
    assert s["length_std"] is None and s["turning_rad_std"] is None  # one success only
    assert s["time_ms_mean"] == 30.0  # time uses every trial, failed ones included


def test_summarize_with_no_success_or_single_trial():
    (none_ok,) = benchmark.summarize([_row(False), _row(False)])
    assert none_ok["success_rate"] == 0.0
    assert none_ok["length_mean"] is None and none_ok["length_std"] is None
    assert none_ok["turning_rad_mean"] is None and none_ok["turning_rad_std"] is None
    assert none_ok["time_ms_mean"] == 10.0 and none_ok["time_ms_std"] == 0.0

    (single,) = benchmark.summarize([_row(True, 5.0, 0.5)])
    assert single["length_mean"] == 5.0 and single["length_std"] is None
    assert single["time_ms_std"] is None


def test_summarize_groups_by_planner_and_scenario_in_order():
    rows = [_row(True, 1.0, 0.0, planner="b"), _row(True, 1.0, 0.0, planner="a")]
    rows += [_row(True, 3.0, 0.0, planner="b"), _row(True, 1.0, 0.0, planner="b", scenario="t")]
    out = benchmark.summarize(rows)
    assert [(s["planner"], s["scenario"], s["trials"]) for s in out] == [
        ("b", "s", 2),
        ("a", "s", 1),
        ("b", "t", 1),
    ]


def _open_scenario():
    return [s for s in default_scenarios() if s.name == "open"]


def test_only_randomized_planners_get_a_new_seed_per_trial():
    assert {n: planners.REGISTRY[n].randomized for n in planners.available()} == {
        "astar": False,
        "astar+shortcut": False,
        "dijkstra": False,
        "prm": True,
        "prm+shortcut": True,
        "rrt": True,
        "rrt+shortcut": True,
        "rrt_star": True,
        "rrt_star+shortcut": True,
    }
    rows = benchmark.run(scenarios=_open_scenario(), trials=3, seed_start=5)
    sc = _open_scenario()[0]
    for name in planners.available():
        rs = [r for r in rows if r["planner"] == name]
        assert [r["trial"] for r in rs] == [0, 1, 2]
        if planners.REGISTRY[name].randomized:
            assert [r["seed"] for r in rs] == [5, 6, 7]
            for r in rs:  # each trial really used its seed
                expected = planners.create(name, seed=r["seed"]).plan(sc.grid, sc.start, sc.goal)
                assert r["expanded"] == expected.expanded
            assert len({(r["length"], r["expanded"]) for r in rs}) > 1
        else:
            assert [r["seed"] for r in rs] == [None, None, None]
            assert len({(r["length"], r["turning_rad"], r["expanded"]) for r in rs}) == 1


def test_single_trial_matches_default_planners():
    """trials=1 reproduces the previous run(): every planner with its default settings."""
    scenarios = [s for s in default_scenarios() if s.name in ("open", "wall_with_gap")]
    rows = benchmark.run(scenarios=scenarios)
    assert len(rows) == len(planners.available()) * 2
    for r in rows:
        sc = next(s for s in scenarios if s.name == r["scenario"])
        expected = planners.create(r["planner"]).plan(sc.grid, sc.start, sc.goal)
        assert r["trial"] == 0 and r["success"] == expected.success
        assert r["expanded"] == expected.expanded
        assert r["length"] == round(path_length(expected.path), 3)


def test_cli_trials_with_filters(capsys, tmp_path):
    raw, summary = tmp_path / "raw.csv", tmp_path / "summary.csv"
    benchmark.main(
        ["--trials", "2", "--planners", "astar,rrt", "--scenarios", "open"]
        + ["--seed-start", "3", "--csv", str(raw), "--summary-csv", str(summary)]
    )
    out = capsys.readouterr().out
    assert out.splitlines()[0].split()[:4] == ["planner", "scenario", "trials", "success_rate"]
    with open(raw, newline="") as fh:
        raw_rows = list(csv.DictReader(fh))
    assert [(r["planner"], r["trial"], r["seed"]) for r in raw_rows] == [
        ("astar", "0", ""),
        ("astar", "1", ""),
        ("rrt", "0", "3"),
        ("rrt", "1", "4"),
    ]
    with open(summary, newline="") as fh:
        sum_rows = list(csv.DictReader(fh))
    assert [(r["planner"], r["scenario"], r["trials"]) for r in sum_rows] == [
        ("astar", "open", "2"),
        ("rrt", "open", "2"),
    ]


def test_cli_rejects_unknown_names(capsys):
    with pytest.raises(SystemExit):
        benchmark.main(["--planners", "astar,nope"])
    assert "unknown planner: nope" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        benchmark.main(["--scenarios", "moon"])
