"""Run every registered planner on every scenario and collect metrics.

Usage::

    python -m pathbench.benchmark            # print table
    python -m pathbench.benchmark --csv out.csv
"""

from __future__ import annotations

import argparse
import csv
import time

from pathbench import planners
from pathbench.metrics import path_length, total_turning
from pathbench.scenarios import Scenario, default_scenarios

FIELDS = ["planner", "scenario", "success", "length", "turning_rad", "expanded", "time_ms"]
# Optional per-planner timings from PlanResult.stats; blank for planners that do not report them.
STATS_FIELDS = ["build_ms", "query_ms"]
COLUMNS = FIELDS + STATS_FIELDS


def run(
    planner_names: list[str] | None = None,
    scenarios: list[Scenario] | None = None,
) -> list[dict]:
    names = planner_names or planners.available()
    scenarios = scenarios or default_scenarios()
    rows = []
    for name in names:
        for sc in scenarios:
            planner = planners.create(name)
            t0 = time.perf_counter()
            result = planner.plan(sc.grid, sc.start, sc.goal)
            elapsed = (time.perf_counter() - t0) * 1000
            rows.append(
                {
                    "planner": name,
                    "scenario": sc.name,
                    "success": result.success,
                    "length": round(path_length(result.path), 3) if result.success else None,
                    "turning_rad": round(total_turning(result.path), 3) if result.success else None,
                    "expanded": result.expanded,
                    "time_ms": round(elapsed, 2),
                    **{
                        f: round(result.stats[f], 2) if f in result.stats else None
                        for f in STATS_FIELDS
                    },
                }
            )
    return rows


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", help="write results to this CSV file")
    args = parser.parse_args(argv)

    if not planners.available():
        print("No planners registered yet. Implement one (see CONTRIBUTING.md).")
        return
    rows = run()

    def cell(row: dict, f: str) -> str:
        return "" if f in STATS_FIELDS and row[f] is None else str(row[f])

    widths = {f: max(len(f), *(len(cell(r, f)) for r in rows)) for f in COLUMNS}
    print("  ".join(f.ljust(widths[f]) for f in COLUMNS).rstrip())
    for r in rows:
        print("  ".join(cell(r, f).ljust(widths[f]) for f in COLUMNS).rstrip())
    if args.csv:
        with open(args.csv, "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        print(f"wrote {args.csv}")


if __name__ == "__main__":
    main()
