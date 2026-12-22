import pytest

pytest.importorskip("matplotlib")  # optional dependency: pip install -e ".[viz]"

from pathbench import benchmark, plot  # noqa: E402
from pathbench.grid_map import GridMap  # noqa: E402
from pathbench.scenarios import Scenario, default_scenarios  # noqa: E402


@pytest.fixture
def summary_csv(tmp_path):
    """A small summary CSV: A* and A*+shortcut on the open map, 2 trials."""
    scenarios = [s for s in default_scenarios() if s.name == "open"]
    rows = benchmark.run(["astar", "astar+shortcut"], scenarios, trials=2)
    path = tmp_path / "summary.csv"
    benchmark._write_csv(str(path), benchmark.summarize(rows), benchmark.SUMMARY_COLUMNS)
    return path


def test_figures_are_written(summary_csv, tmp_path):
    out = tmp_path / "images"
    files = plot.make_figures(summary_csv, out, ["astar", "astar+shortcut"], ["open"])
    names = sorted(f.name for f in files)
    assert names == [
        "bars_length.png",
        "bars_success_rate.png",
        "bars_time_ms.png",
        "bars_turning_rad.png",
        "paths_open.png",
        "paths_open_shortcut.png",
    ]
    for f in files:
        assert f.parent == out and f.stat().st_size > 1000
        assert f.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_cli_writes_figures(summary_csv, tmp_path, capsys):
    out = tmp_path / "cli"
    plot.main(["--summary", str(summary_csv), "--out", str(out)] + ["--planners", "astar"])
    assert (out / "paths_open.png").exists()
    assert not (out / "paths_open_shortcut.png").exists()  # no smoothed planner requested
    assert "wrote" in capsys.readouterr().out


@pytest.mark.parametrize(
    "args, message",
    [
        (["--planners", "astar,nope"], "unknown planner: nope"),
        (["--scenarios", "moon"], "unknown scenario: moon"),
        (["--summary", "does/not/exist.csv"], "summary CSV not found"),
    ],
)
def test_bad_arguments_give_clear_errors(args, message, tmp_path, capsys):
    with pytest.raises(SystemExit):
        plot.main(args + ["--out", str(tmp_path)])
    assert message in capsys.readouterr().err


def test_failed_planner_is_marked_in_legend(tmp_path, monkeypatch):
    grid = GridMap.from_strings(["..#..", "..#..", "..#.."])
    scenario = Scenario("blocked", grid, (0, 0), (4, 2))
    figures = []
    monkeypatch.setattr(plot.plt, "close", figures.append)  # keep the figure to inspect it
    plot.plot_paths(scenario, ["astar"], tmp_path / "p.png", "failed", "blocked")
    labels = [t.get_text() for t in figures[0].axes[0].get_legend().get_texts()]
    assert "astar (failed)" in labels


def test_missing_values_are_drawn_as_na(tmp_path):
    summary = [
        {"planner": "prm", "scenario": "open", "length_mean": "", "length_std": ""},
        {"planner": "astar", "scenario": "open", "length_mean": "38.2", "length_std": "0.0"},
    ]
    out = plot.plot_metric(summary, "length", ["astar", "prm"], ["open"], tmp_path / "b.png")
    assert out.stat().st_size > 1000


def test_colors_are_shared_by_smoothed_variants():
    assert plot.COLORS[plot.base_of("rrt_star+shortcut")] == plot.COLORS["rrt_star"]
    assert set(plot.COLORS) == set(plot.BASE_PLANNERS)
