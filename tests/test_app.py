from pathlib import Path

import pytest

pytest.importorskip("streamlit")  # optional dependency: pip install -e ".[plot,app]"
pytest.importorskip("matplotlib")

from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def metrics_table(at):
    """The metrics table in the "Planner playground" tab (None before Run)."""
    tables = at.tabs[0].dataframe
    return tables[0].value if len(tables) else None


def summary_table(at):
    """The summary table in the "Benchmark results" tab."""
    return at.tabs[1].dataframe[0].value


@pytest.fixture
def app():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    return at


def test_starts_without_error(app):
    assert app.title[0].value.startswith("pathbench")
    assert [t.label for t in app.tabs] == ["Planner playground", "Benchmark results"]
    assert app.button(key="run").label == "Run"
    assert metrics_table(app) is None  # nothing planned yet


def test_run_shows_metrics_table(app):
    app.selectbox(key="scenario").set_value("open")
    app.multiselect(key="planners").set_value(["astar", "rrt+shortcut", "prm"])
    app.button(key="run").click().run()
    assert not app.exception, app.exception
    table = metrics_table(app)
    assert list(table["planner"]) == ["astar", "rrt+shortcut", "prm"]
    assert table["success"].all()
    assert {"length", "turning_rad", "expanded", "time_ms", "smooth_ms", "build_ms"} <= set(
        table.columns
    )


def test_parameters_reach_the_planners(app):
    app.selectbox(key="scenario").set_value("open")
    app.multiselect(key="planners").set_value(["prm"])
    app.slider(key="n_samples").set_value(200)
    app.button(key="run").click().run()
    table = metrics_table(app)
    settings = app.json[0].value
    assert '"n_samples": 200' in settings
    assert table["n_edges"].iloc[0] <= 202 * 10


def test_random_map_options(app):
    app.selectbox(key="scenario").set_value("random").run()
    assert app.slider(key="ratio").value == 0.25
    app.slider(key="ratio").set_value(0.1)
    app.number_input(key="map_seed").set_value(3)
    app.multiselect(key="planners").set_value(["astar"])
    app.button(key="run").click().run()
    assert not app.exception, app.exception
    table = metrics_table(app)
    assert bool(table["success"].iloc[0])


def test_benchmark_tab_shows_summary_table(app):
    table = summary_table(app)
    assert set(table["scenario"]) == {"open"}  # first scenario in the CSV
    assert len(table) == 9  # 9 planners for the selected scenario
    app.selectbox(key="bench_scenario").set_value("corridors").run()
    table = summary_table(app)
    assert set(table["scenario"]) == {"corridors"}
