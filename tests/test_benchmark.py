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
