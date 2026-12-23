"""Draw path overlays and metric bar charts.

Usage::

    python -m pathbench.plot                                   # all figures -> docs/images/
    python -m pathbench.plot --summary docs/results/summary.csv --out docs/images
    python -m pathbench.plot --planners astar,rrt_star --scenarios corridors

Requires matplotlib (``pip install -e ".[plot]"``). Paths are planned on the spot
with each planner's default settings (seed 0); bar charts are read from a summary
CSV written by ``python -m pathbench.benchmark --summary-csv``.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no display needed (CI, servers)

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from pathbench import planners  # noqa: E402
from pathbench.planners.base import PlanResult  # noqa: E402
from pathbench.scenarios import Scenario, default_scenarios  # noqa: E402

BASE_PLANNERS = ["astar", "dijkstra", "rrt", "rrt_star", "prm"]
SMOOTHED_SUFFIX = "+shortcut"
# One colour per algorithm in every figure; the smoothed variant reuses it with a hatch.
COLORS = {
    "astar": "#1f77b4",
    "dijkstra": "#ff7f0e",
    "rrt": "#2ca02c",
    "rrt_star": "#d62728",
    "prm": "#9467bd",
}
SMOOTHED_HATCH = "///"
# Bar order: each algorithm next to its smoothed variant.
BAR_ORDER = [
    "astar",
    "astar+shortcut",
    "dijkstra",
    "rrt",
    "rrt+shortcut",
    "rrt_star",
    "rrt_star+shortcut",
    "prm",
    "prm+shortcut",
]
METRICS = {  # metric -> (summary column, error column, y label, log scale)
    "success_rate": ("success_rate", None, "success rate", False),
    "length": ("length_mean", "length_std", "path length (mean ± std)", False),
    "turning_rad": ("turning_rad_mean", None, "turning_rad (mean)", False),
    "time_ms": ("time_ms_median", None, "time_ms (median, log scale)", True),
}


# Every label in the figures is English, so the output does not depend on installed fonts.
FAILED_LABEL = "failed"


def base_of(name: str) -> str:
    return name.removesuffix(SMOOTHED_SUFFIX)


def _check_names(given: list[str] | None, allowed: list[str], what: str) -> list[str]:
    if given is None:
        return list(allowed)
    unknown = [g for g in given if g not in allowed]
    if unknown or not given:
        raise ValueError(
            f"unknown {what}: {', '.join(unknown) or '(empty)'}; choose from {', '.join(allowed)}"
        )
    return list(given)


# ------------------------------------------------------------------ paths
def draw_paths(
    ax: Axes, scenario: Scenario, results: dict[str, PlanResult], title: str | None = None
) -> None:
    """Draw the map, start, goal and each planner's path (``{name: result}``) on ``ax``."""
    grid = scenario.grid
    ax.imshow(
        grid.occupancy,
        cmap="Greys",
        vmin=0,
        vmax=1.6,  # obstacles dark grey, free cells white
        origin="upper",
        extent=(-0.5, grid.width - 0.5, grid.height - 0.5, -0.5),
        interpolation="nearest",
    )
    for name, result in results.items():
        color = COLORS[base_of(name)]
        if result.success:
            xs, ys = zip(*result.path)
            ax.plot(xs, ys, color=color, linewidth=2, alpha=0.85, label=name)
        else:
            ax.plot(
                [], [], color=color, linewidth=2, linestyle=":", label=f"{name} ({FAILED_LABEL})"
            )
    ax.plot(*scenario.start, marker="o", color="black", markersize=10, linestyle="", label="start")
    ax.plot(*scenario.goal, marker="*", color="black", markersize=15, linestyle="", label="goal")
    if title:
        ax.set_title(title)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_aspect("equal")
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False)


def plot_paths(scenario: Scenario, names: list[str], out_file: Path, title: str) -> Path:
    """Plan with each planner's defaults (seed 0) and save the overlay to ``out_file``."""
    results = {
        name: planners.create(name).plan(scenario.grid, scenario.start, scenario.goal)
        for name in names
    }
    fig, ax = plt.subplots(figsize=(7.5, 6))
    draw_paths(ax, scenario, results, title)
    fig.savefig(out_file, dpi=110, bbox_inches="tight")
    plt.close(fig)
    return out_file


# ------------------------------------------------------------------- bars
def read_summary(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(
            f"summary CSV not found: {path} "
            "(create it with: python -m pathbench.benchmark --trials 30 --summary-csv ...)"
        )
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def _num(value: str | None) -> float | None:
    return float(value) if value not in (None, "") else None


def draw_metric_bars(
    ax: Axes, summary: list[dict], metric: str, names: list[str], scenario: str
) -> None:
    """Draw one bar per planner for ``metric`` on ``scenario`` (rows from a summary CSV)."""
    column, err_column, _, log = METRICS[metric]
    by_key = {(r["planner"], r["scenario"]): r for r in summary}
    for i, name in enumerate(names):
        row = by_key.get((name, scenario))
        value = _num(row[column]) if row else None
        if value is None:  # planner not in the CSV, or no successful trial
            ax.text(i, 0, "n/a", ha="center", va="bottom", fontsize=7, rotation=90)
            continue
        if value == 0:  # a zero-height bar is invisible; say so instead of looking missing
            ax.text(i, 0, "0", ha="center", va="bottom", fontsize=7)
        err = _num(row[err_column]) if err_column else None
        ax.bar(
            i,
            value,
            yerr=err,
            capsize=3 if err else 0,
            color=COLORS[base_of(name)],
            edgecolor="black" if name.endswith(SMOOTHED_SUFFIX) else COLORS[base_of(name)],
            hatch=SMOOTHED_HATCH if name.endswith(SMOOTHED_SUFFIX) else None,
            linewidth=0.6,
        )
    ax.set_title(scenario)
    ax.set_xticks(range(len(names)), names, rotation=60, ha="right", fontsize=8)
    if log:
        ax.set_yscale("log")
    if metric == "success_rate":
        ax.set_ylim(0, 1.05)
    ax.grid(axis="y", alpha=0.3)


def smoothing_legend_handles() -> list[Patch]:
    """Legend entries explaining the hatch used for ``+shortcut`` bars."""
    return [
        Patch(facecolor="white", edgecolor="black", label="no smoothing"),
        Patch(facecolor="white", edgecolor="black", hatch=SMOOTHED_HATCH, label="+shortcut"),
    ]


def plot_metric(
    summary: list[dict], metric: str, names: list[str], scenarios: list[str], out_file: Path
) -> Path:
    """One subplot per scenario, one bar per planner."""
    fig, axes = plt.subplots(1, len(scenarios), figsize=(3.6 * len(scenarios), 4.2), squeeze=False)
    for ax, sc in zip(axes[0], scenarios):
        draw_metric_bars(ax, summary, metric, names, sc)
    axes[0][0].set_ylabel(METRICS[metric][2])
    fig.legend(handles=smoothing_legend_handles(), loc="upper right", ncols=2, frameon=False)
    fig.suptitle(metric, x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_file, dpi=110)
    plt.close(fig)
    return out_file


# ------------------------------------------------------------------- main
def make_figures(
    summary_path: Path,
    out_dir: Path,
    planner_names: list[str] | None = None,
    scenario_names: list[str] | None = None,
) -> list[Path]:
    """Write every figure into ``out_dir`` and return the file paths."""
    all_scenarios = default_scenarios()
    names = _check_names(planner_names, planners.available(), "planner")
    sc_names = _check_names(scenario_names, [s.name for s in all_scenarios], "scenario")
    summary = read_summary(summary_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw = [n for n in BASE_PLANNERS if n in names]
    smoothed = [n for n in BASE_PLANNERS if n + SMOOTHED_SUFFIX in names]
    files = []
    for sc in all_scenarios:
        if sc.name not in sc_names:
            continue
        if raw:
            title = f"{sc.name}: paths (seed 0)"
            files.append(plot_paths(sc, raw, out_dir / f"paths_{sc.name}.png", title))
        if smoothed:
            title = f"{sc.name}: paths with shortcut smoothing (seed 0)"
            out = out_dir / f"paths_{sc.name}_shortcut.png"
            files.append(plot_paths(sc, [n + SMOOTHED_SUFFIX for n in smoothed], out, title))
    bar_names = [n for n in BAR_ORDER if n in names]
    for metric in METRICS:
        out = out_dir / f"bars_{metric}.png"
        files.append(plot_metric(summary, metric, bar_names, sc_names, out))
    return files


def _split(value: str | None) -> list[str] | None:
    return None if value is None else [v.strip() for v in value.split(",") if v.strip()]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--summary", default="docs/results/summary.csv", help="summary CSV")
    parser.add_argument("--out", default="docs/images", help="output folder for PNG files")
    parser.add_argument("--planners", help="comma-separated planner names (default: all)")
    parser.add_argument("--scenarios", help="comma-separated scenario names (default: all)")
    args = parser.parse_args(argv)
    try:
        files = make_figures(
            Path(args.summary), Path(args.out), _split(args.planners), _split(args.scenarios)
        )
    except (ValueError, FileNotFoundError) as e:
        parser.error(str(e))
    for f in files:
        print(f"wrote {f}")


if __name__ == "__main__":
    main()
