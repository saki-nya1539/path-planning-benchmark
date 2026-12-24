# Benchmark results

| File | Contents |
|---|---|
| `summary.csv` | Aggregates per planner × scenario (success rate; mean and std of length and turning_rad; mean, std and median of time_ms; mean of expanded) |
| `raw.csv` | Raw result of every single trial (including `trial`, `seed`, `build_ms` / `query_ms` / `smooth_ms`) |

The bar charts in `docs/images/` are made from `summary.csv` (`python -m pathbench.plot`).

## Conditions

| Item | Value |
|---|---|
| Date | 2026-12-22 |
| Command | `python -m pathbench.benchmark --trials 30 --summary-csv docs/results/summary.csv --csv docs/results/raw.csv` |
| Trials | 30 (seeds 0–29 for the randomized planners; A* / Dijkstra are also run the same number of times) |
| Planners | astar, astar+shortcut, dijkstra, prm, prm+shortcut, rrt, rrt+shortcut, rrt_star, rrt_star+shortcut (all with default parameters) |
| Python | 3.14.0 (numpy 2.5.5) |
| OS | Windows 11 |
| CPU | 13th Gen Intel Core i5-1335U (10 cores / 12 threads) |
| How it was run | A single benchmark process, with no parallel runs (took 129 s) |

### Why the measurement was repeated
The same command was run three times and the third run was adopted. During the first and second runs, background activity temporarily slowed the PC down, and only some planners' times became much larger.

- Run 1: only for rrt_star+shortcut on corridors, trials 7–23, the time per iteration became about 2.5×
- Run 2: the times of astar / astar+shortcut were about 2× those of the other runs

Run 3 passed both of the following checks.

- For each pair without and with smoothing, the difference in median time_ms minus the median smooth_ms is within 15% of the unsmoothed median + 2 ms
- No row deviates by 30% or more from both of the other two runs

The columns other than time (success, length, turning_rad, expanded) were exactly the same in all three runs.

Path length, success rate and expanded are the same in any environment for the same seed.
time_ms (and build_ms / query_ms / smooth_ms) changes with the state of the PC, so compare only values measured under the same conditions.
