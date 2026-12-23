"""Streamlit app: compare path planners interactively.

Run locally::

    pip install -e ".[plot,app]"
    streamlit run app.py
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from pathbench import planners
from pathbench.grid_map import GridMap
from pathbench.metrics import path_length, total_turning
from pathbench.plot import (
    BAR_ORDER,
    METRICS,
    base_of,
    draw_metric_bars,
    draw_paths,
    read_summary,
    smoothing_legend_handles,
)
from pathbench.scenarios import Scenario, default_scenarios

ROOT = Path(__file__).parent
SUMMARY_CSV = ROOT / "docs" / "results" / "summary.csv"
RESULTS_README = ROOT / "docs" / "results" / "README.md"
MAP_SIZE = 30
RANDOM = "random"
DEFAULT_PLANNERS = ["astar", "rrt", "rrt_star", "prm"]
# Which constructor arguments each algorithm takes (the +shortcut wrappers pass them on).
PARAMS_BY_BASE = {
    "astar": [],
    "dijkstra": [],
    "rrt": ["step_size", "max_iter", "seed"],
    "rrt_star": ["step_size", "max_iter", "extra_iter", "seed"],
    "prm": ["n_samples", "k", "seed"],
}
STANDARD_SCENARIOS = [s.name for s in default_scenarios()]


@st.cache_data(show_spinner=False)
def make_scenario(name: str, obstacle_ratio: float = 0.25, map_seed: int = 0) -> Scenario:
    """A standard scenario, or a random map that is guaranteed to be solvable."""
    if name != RANDOM:
        return next(s for s in default_scenarios() if s.name == name)
    start, goal = (1, 1), (MAP_SIZE - 2, MAP_SIZE - 2)
    grid = GridMap.random(MAP_SIZE, MAP_SIZE, obstacle_ratio, map_seed, start, goal)
    return Scenario(f"random ({obstacle_ratio:.0%}, map seed {map_seed})", grid, start, goal)


def planner_kwargs(name: str, params: dict) -> dict:
    return {p: params[p] for p in PARAMS_BY_BASE[base_of(name)]}


def run_planners(scenario: Scenario, names: list[str], params: dict) -> tuple[dict, list[dict]]:
    """Plan with every selected planner; return the results and one table row each."""
    results, rows = {}, []
    for name in names:
        planner = planners.create(name, **planner_kwargs(name, params))
        t0 = time.perf_counter()
        result = planner.plan(scenario.grid, scenario.start, scenario.goal)
        elapsed = (time.perf_counter() - t0) * 1000
        results[name] = result
        rows.append(
            {
                "planner": name,
                "success": result.success,
                "length": round(path_length(result.path), 3) if result.success else None,
                "turning_rad": round(total_turning(result.path), 3) if result.success else None,
                "expanded": result.expanded,
                "time_ms": round(elapsed, 2),
                **{k: round(float(v), 2) for k, v in result.stats.items()},
            }
        )
    return results, rows


# ------------------------------------------------------------------ sidebar
def sidebar() -> tuple[str, float, int, list[str], dict, bool]:
    st.sidebar.header("Map")
    scenario = st.sidebar.selectbox(
        "Scenario", STANDARD_SCENARIOS + [RANDOM], index=1, key="scenario"
    )
    ratio, map_seed = 0.25, 0
    if scenario == RANDOM:
        ratio = st.sidebar.slider("Obstacle ratio", 0.0, 0.35, 0.25, 0.01, key="ratio")
        map_seed = int(st.sidebar.number_input("Map seed", 0, 10_000, 0, key="map_seed"))

    st.sidebar.header("Planners")
    names = st.sidebar.multiselect(
        "Planners", planners.available(), default=DEFAULT_PLANNERS, key="planners"
    )
    seed = int(st.sidebar.number_input("Planner seed (RRT, RRT*, PRM)", 0, 10_000, 0, key="seed"))
    with st.sidebar.expander("Parameters"):
        params = {
            "seed": seed,
            "step_size": st.slider("step_size (RRT, RRT*)", 0.5, 3.0, 1.0, 0.1, key="step_size"),
            "max_iter": st.slider("max_iter (RRT, RRT*)", 500, 20_000, 20_000, 500, key="max_iter"),
            "extra_iter": st.slider("extra_iter (RRT*)", 0, 2_000, 500, 100, key="extra_iter"),
            "n_samples": st.slider("n_samples (PRM)", 100, 2_000, 500, 100, key="n_samples"),
            "k": st.slider("k (PRM)", 3, 20, 10, 1, key="k"),
        }
    run = st.sidebar.button("Run", type="primary", key="run", disabled=not names)
    return scenario, ratio, map_seed, names, params, run


# --------------------------------------------------------------------- tabs
def show_paths(scenario, results, title: str) -> None:
    """Draw the map and paths in a column, so the figure does not fill a wide screen."""
    col, _ = st.columns([3, 2])
    fig, ax = plt.subplots(figsize=(7.5, 6))
    draw_paths(ax, scenario, results, title)
    col.pyplot(fig)
    plt.close(fig)


def playground(scenario_name: str, ratio: float, map_seed: int, names, params, run) -> None:
    try:
        scenario = make_scenario(scenario_name, ratio, map_seed)
    except RuntimeError as e:  # GridMap.random could not find a solvable map
        st.error(f"Could not generate a solvable map: {e}. Try a lower obstacle ratio.")
        return

    if run:
        with st.spinner(f"Planning with {len(names)} planner(s)..."):
            results, rows = run_planners(scenario, names, params)
        st.session_state["last_run"] = {
            "scenario": scenario,
            "results": results,
            "rows": rows,
            "settings": {"scenario": scenario.name, "planners": names, **params},
        }

    last = st.session_state.get("last_run")
    if last is None:
        st.info("Choose a map and planners in the sidebar, then press **Run**.")
        show_paths(scenario, {}, f"{scenario.name} (not planned yet)")
        return

    show_paths(last["scenario"], last["results"], last["scenario"].name)
    st.subheader("Metrics")
    st.dataframe(pd.DataFrame(last["rows"]), hide_index=True)
    total = sum(r["time_ms"] for r in last["rows"]) / 1000
    st.caption(f"Total planning time: {total:.2f} s")
    with st.expander("Settings used for this run"):
        st.json(last["settings"])


def benchmark_results() -> None:
    if not SUMMARY_CSV.exists():
        st.warning(f"{SUMMARY_CSV.relative_to(ROOT)} not found.")
        return
    summary = read_summary(SUMMARY_CSV)
    scenarios = list(dict.fromkeys(r["scenario"] for r in summary))
    scenario = st.selectbox("Scenario", scenarios, key="bench_scenario")
    names = [n for n in BAR_ORDER if any(r["planner"] == n for r in summary)]

    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    for ax, metric in zip(axes.flat, METRICS):
        draw_metric_bars(ax, summary, metric, names, scenario)
        ax.set_title(metric)
        ax.set_ylabel(METRICS[metric][2])
    fig.legend(handles=smoothing_legend_handles(), loc="upper right", ncols=2, frameon=False)
    trials = next(r["trials"] for r in summary if r["scenario"] == scenario)
    fig.suptitle(f"{scenario}: {trials}-trial summary", x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    col, _ = st.columns([4, 1])
    col.pyplot(fig)
    plt.close(fig)

    table = pd.DataFrame([r for r in summary if r["scenario"] == scenario])
    st.dataframe(table, hide_index=True)
    if RESULTS_README.exists():
        with st.expander("Measurement conditions (docs/results/README.md)", expanded=False):
            st.markdown(RESULTS_README.read_text(encoding="utf-8"))


def main() -> None:
    st.set_page_config(page_title="pathbench", layout="wide")
    st.title("pathbench: path planner comparison")
    settings = sidebar()
    tab_play, tab_bench = st.tabs(["Planner playground", "Benchmark results"])
    with tab_play:
        playground(*settings)
    with tab_bench:
        benchmark_results()


main()
