from pathbench import benchmark, planners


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
    benchmark.main(["--csv", str(out)])
    header, first = out.read_text().splitlines()[:2]
    assert header.endswith(",build_ms,query_ms")
    assert first.startswith("astar,") and first.endswith(",,")  # blank for A*
