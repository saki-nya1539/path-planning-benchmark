"""Run the registered planners on the standard scenarios and collect metrics.

Usage::

    python -m pathbench.benchmark                       # one trial, raw table
    python -m pathbench.benchmark --csv out.csv
    python -m pathbench.benchmark --trials 30           # summary table (mean / std)
    python -m pathbench.benchmark --trials 30 --planners rrt,prm --scenarios corridors \\
        --csv raw.csv --summary-csv summary.csv

Trial ``i`` gives randomized planners (``Planner.randomized``) the seed
``seed_start + i``; deterministic planners run the same number of times so their
timing spread is measured too. The maps never change between trials.
"""

from __future__ import annotations

import argparse
import csv
import statistics
import time

from pathbench import planners
from pathbench.metrics import path_length, total_turning
from pathbench.scenarios import Scenario, default_scenarios

FIELDS = [
    "planner",
    "scenario",
    "trial",
    "seed",
    "success",
    "length",
    "turning_rad",
    "expanded",
    "time_ms",
]
# Optional per-planner timings from PlanResult.stats; blank for planners that do not report them.
STATS_FIELDS = ["build_ms", "query_ms", "smooth_ms"]
COLUMNS = FIELDS + STATS_FIELDS

SUMMARY_COLUMNS = [
    "planner",
    "scenario",
    "trials",
    "success_rate",
    "length_mean",
    "length_std",
    "turning_rad_mean",
    "turning_rad_std",
    "time_ms_mean",
    "time_ms_std",
    "time_ms_median",
    "expanded_mean",
]


def run(
    planner_names: list[str] | None = None,
    scenarios: list[Scenario] | None = None,
    trials: int = 1,
    seed_start: int = 0,
) -> list[dict]:
    """Run each planner ``trials`` times on each scenario; one row per run."""
    names = planner_names or planners.available()
    scenarios = scenarios or default_scenarios()
    rows = []
    for name in names:
        randomized = planners.REGISTRY[name].randomized
        for sc in scenarios:
            for trial in range(trials):
                seed = seed_start + trial if randomized else None
                planner = planners.create(name, seed=seed) if randomized else planners.create(name)
                t0 = time.perf_counter()
                result = planner.plan(sc.grid, sc.start, sc.goal)
                elapsed = (time.perf_counter() - t0) * 1000
                ok = result.success
                rows.append(
                    {
                        "planner": name,
                        "scenario": sc.name,
                        "trial": trial,
                        "seed": seed,
                        "success": ok,
                        "length": round(path_length(result.path), 3) if ok else None,
                        "turning_rad": round(total_turning(result.path), 3) if ok else None,
                        "expanded": result.expanded,
                        "time_ms": round(elapsed, 2),
                        **{
                            f: round(result.stats[f], 2) if f in result.stats else None
                            for f in STATS_FIELDS
                        },
                    }
                )
    return rows


def _mean(xs: list[float]) -> float | None:
    return round(statistics.fmean(xs), 3) if xs else None


def _std(xs: list[float]) -> float | None:
    """Sample standard deviation (ddof=1); None when there are fewer than two values."""
    return round(statistics.stdev(xs), 3) if len(xs) >= 2 else None


def summarize(rows: list[dict]) -> list[dict]:
    """Aggregate raw rows per (planner, scenario), in order of first appearance.

    Path metrics (length, turning_rad) use successful trials only; time and
    expanded use every trial. Missing values are ``None``.
    """
    groups: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        groups.setdefault((r["planner"], r["scenario"]), []).append(r)
    out = []
    for (planner, scenario), rs in groups.items():
        ok = [r for r in rs if r["success"]]
        lengths = [r["length"] for r in ok]
        turns = [r["turning_rad"] for r in ok]
        times = [r["time_ms"] for r in rs]
        out.append(
            {
                "planner": planner,
                "scenario": scenario,
                "trials": len(rs),
                "success_rate": round(len(ok) / len(rs), 3),
                "length_mean": _mean(lengths),
                "length_std": _std(lengths),
                "turning_rad_mean": _mean(turns),
                "turning_rad_std": _std(turns),
                "time_ms_mean": _mean(times),
                "time_ms_std": _std(times),
                "time_ms_median": round(statistics.median(times), 3),
                "expanded_mean": _mean([r["expanded"] for r in rs]),
            }
        )
    return out


# ---------------------------------------------------------------- command line
def _parse_list(value: str | None, allowed: list[str], what: str) -> list[str] | None:
    if value is None:
        return None
    items = [v.strip() for v in value.split(",") if v.strip()]
    unknown = [v for v in items if v not in allowed]
    if unknown or not items:
        bad = ", ".join(unknown) if unknown else repr(value)
        raise argparse.ArgumentTypeError(
            f"unknown {what}: {bad} (choose from {', '.join(allowed)})"
        )
    return items


def _print_table(rows: list[dict], columns: list[str]) -> None:
    def cell(row: dict, f: str) -> str:
        v = row[f]
        if v is None and f not in ("length", "turning_rad"):
            return ""  # blank for "not applicable"; failed path metrics keep showing None
        return str(v)

    widths = {f: max(len(f), *(len(cell(r, f)) for r in rows)) for f in columns}
    print("  ".join(f.ljust(widths[f]) for f in columns).rstrip())
    for r in rows:
        print("  ".join(cell(r, f).ljust(widths[f]) for f in columns).rstrip())


def _write_csv(path: str, rows: list[dict], columns: list[str]) -> None:
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {path}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--trials", type=int, default=1, help="runs per planner and scenario")
    parser.add_argument("--seed-start", type=int, default=0, help="seed of the first trial")
    parser.add_argument("--planners", help="comma-separated planner names (default: all)")
    parser.add_argument("--scenarios", help="comma-separated scenario names (default: all)")
    parser.add_argument("--csv", help="write raw per-trial results to this CSV file")
    parser.add_argument("--summary-csv", help="write per planner/scenario summary to this CSV")
    args = parser.parse_args(argv)

    if not planners.available():
        print("No planners registered yet. Implement one (see CONTRIBUTING.md).")
        return
    if args.trials < 1:
        parser.error("--trials must be at least 1")
    all_scenarios = default_scenarios()
    try:
        names = _parse_list(args.planners, planners.available(), "planner")
        sc_names = _parse_list(args.scenarios, [s.name for s in all_scenarios], "scenario")
    except argparse.ArgumentTypeError as e:
        parser.error(str(e))
    scenarios = [s for s in all_scenarios if sc_names is None or s.name in sc_names]

    rows = run(names, scenarios, trials=args.trials, seed_start=args.seed_start)
    summary = summarize(rows)
    if args.trials >= 2:
        _print_table(summary, SUMMARY_COLUMNS)
    else:
        _print_table(rows, COLUMNS)
    if args.csv:
        _write_csv(args.csv, rows, COLUMNS)
    if args.summary_csv:
        _write_csv(args.summary_csv, summary, SUMMARY_COLUMNS)


if __name__ == "__main__":
    main()
