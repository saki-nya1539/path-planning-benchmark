# path-planning-benchmark

[![CI](https://github.com/saki-nya1539/path-planning-benchmark/actions/workflows/ci.yml/badge.svg)](https://github.com/saki-nya1539/path-planning-benchmark/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)

A benchmark that runs A*, Dijkstra, RRT, RRT* and PRM on **the same maps under the same conditions** and compares path length, computation time and smoothness.

**English** | [日本語](README_ja.md)

![Paths on the corridors map (seed 0)](docs/images/paths_corridors.png)

## Key findings
All numbers come from [docs/results/summary.csv](docs/results/summary.csv) and [docs/results/raw.csv](docs/results/raw.csv) (30 trials per planner and map).

- **A\*+shortcut is the practical choice on these maps**: its median time is 0.31–8.78 ms, 32–228× faster than RRT\*, and its path is at most 3.7% longer than the shortest planner's (corridors).
- **RRT\* finds shorter paths than A\*** on the three maps with obstacles (5.8–12.2% shorter on average, in 89 of 90 trials), because A\* is optimal only among paths on the 8-connected grid.
- **The heuristic pays off only on open maps**: A\* expands 31.9× fewer nodes than Dijkstra on `open`, but only 1.08× fewer on `corridors`.
- **Shortcut smoothing helps RRT most**: it shortens RRT paths by 12.9–19.8%, but RRT\* paths by only 0.4–1.9%.
- **PRM (500 samples, k = 10) fails in narrow passages**: its success rate is 66.7% on `wall_with_gap` and 60.0% on `random_25pct`; the other planners succeed in every trial.

## Algorithms
| Algorithm | Type | Optimality | Completeness | Default parameters |
|---|---|---|---|---|
| A\* | Graph search on the 8-connected grid, octile heuristic | Optimal among grid paths (the heuristic is admissible) | Complete on the grid: finds a grid path whenever one exists | `heuristic_weight=1.0` |
| Dijkstra | Graph search on the 8-connected grid, no heuristic | Optimal among grid paths | Complete on the grid | — |
| RRT | Sampling: one tree grown in continuous space | Not optimal | Probabilistically complete (here capped at `max_iter`) | `step_size=1.0`, `goal_sample_rate=0.1`, `max_iter=20000` |
| RRT\* | RRT plus *choose parent* and *rewire* over k-nearest neighbours | Asymptotically optimal (only in the limit; here it stops `extra_iter` iterations after the first solution) | Probabilistically complete (capped at `max_iter`) | RRT's, plus `rewire_radius=3.0`, `k=⌈2e·ln n⌉`, `extra_iter=500` |
| PRM | Sampling: roadmap of free samples, each linked to its k nearest neighbours, queried with A\* | Shortest on the roadmap only | Probabilistically complete as `n_samples` → ∞ | `n_samples=500`, `k=10` |

Diagonal moves on the grid are allowed only when both adjacent orthogonal cells are free (no corner cutting). Randomized planners take a `seed`.

### Shortcut smoothing (post-processing)
`astar+shortcut`, `rrt+shortcut`, `rrt_star+shortcut` and `prm+shortcut` run the planner, then a greedy, deterministic shortcut ("string pulling", [`smoothing.py`](src/pathbench/smoothing.py)): from each point, jump to the farthest later point that a collision-free straight segment can reach. The result is never longer than the input (triangle inequality) and is a subsequence of the original points. Its time is included in `time_ms` and also recorded as `smooth_ms`.

## Experimental setup
- **Maps**: four 30×30 maps ([`scenarios.py`](src/pathbench/scenarios.py)), start (1, 1), goal (28, 28).
  - `open`: no obstacles
  - `wall_with_gap`: a wall in the middle with a one-cell gap
  - `corridors`: alternating walls that make a winding corridor
  - `random_25pct`: 25% random obstacles (reachability guaranteed)
- **Metrics**:

  | Metric | Meaning |
  |---|---|
  | `success` | Whether a path was found |
  | `length` | Path length (in cells) |
  | `turning_rad` | Sum of absolute heading changes in radians (lower is smoother) |
  | `expanded` | Expanded nodes / samples |
  | `time_ms` | Computation time of one `plan()` call (PRM includes building the roadmap) |

- **Trials**: 30 per planner and map. The maps are fixed (`random_25pct` is generated once); only the planner's seed changes (0–29 for RRT, RRT\* and PRM). A\* and Dijkstra are also run 30 times to measure the spread of their time.
- **Aggregation**: path metrics are averaged over successful trials only; time is taken over all trials. Standard deviations are sample standard deviations.
- **Environment**: Python 3.14.0 (numpy 2.5.5), Windows 11, 13th Gen Intel Core i5-1335U, a single benchmark process (no parallel runs). The command, date and the measurement procedure are in [docs/results/README.md](docs/results/README.md).

## Results
### Results tables (generated)
Generated from [docs/results/summary.csv](docs/results/summary.csv) with `python -m pathbench.report --update README.md README_ja.md`; a test fails if this block and the CSV disagree.

<!-- results:start -->

**Scenario: `open`**

| Planner | Success rate | Path length (mean ± std) | turning_rad (mean) | time_ms (median) |
|---|---:|---:|---:|---:|
| `astar` | 100.0% | 38.18 ± 0.00 | 0.00 | 0.30 |
| `astar+shortcut` | 100.0% | 38.18 ± 0.00 | 0.00 | 0.31 |
| `dijkstra` | 100.0% | 38.18 ± 0.00 | 0.00 | 6.25 |
| `prm` | 100.0% | 39.70 ± 0.55 | 5.37 | 86.6 |
| `prm+shortcut` | 100.0% | 38.18 ± 0.00 | 0.00 | 88.7 |
| `rrt` | 100.0% | 45.14 ± 1.86 | 23.64 | 3.77 |
| `rrt+shortcut` | 100.0% | 38.18 ± 0.00 | 0.00 | 3.83 |
| `rrt_star` | 100.0% | 38.94 ± 0.37 | 2.88 | 70.5 |
| `rrt_star+shortcut` | 100.0% | 38.18 ± 0.00 | 0.00 | 68.1 |

**Scenario: `wall_with_gap`**

| Planner | Success rate | Path length (mean ± std) | turning_rad (mean) | time_ms (median) |
|---|---:|---:|---:|---:|
| `astar` | 100.0% | 45.21 ± 0.00 | 4.71 | 2.48 |
| `astar+shortcut` | 100.0% | 42.32 ± 0.00 | 0.95 | 2.89 |
| `dijkstra` | 100.0% | 45.21 ± 0.00 | 3.93 | 4.26 |
| `prm` | 66.7% | 44.01 ± 0.91 | 6.22 | 84.3 |
| `prm+shortcut` | 66.7% | 42.38 ± 0.61 | 1.09 | 86.9 |
| `rrt` | 100.0% | 52.44 ± 2.88 | 28.23 | 12.6 |
| `rrt+shortcut` | 100.0% | 42.08 ± 0.21 | 0.93 | 12.4 |
| `rrt_star` | 100.0% | 42.58 ± 0.58 | 3.55 | 93.3 |
| `rrt_star+shortcut` | 100.0% | 41.96 ± 0.17 | 0.92 | 90.5 |

**Scenario: `corridors`**

| Planner | Success rate | Path length (mean ± std) | turning_rad (mean) | time_ms (median) |
|---|---:|---:|---:|---:|
| `astar` | 100.0% | 95.80 ± 0.00 | 17.28 | 4.42 |
| `astar+shortcut` | 100.0% | 91.20 ± 0.00 | 8.25 | 8.78 |
| `dijkstra` | 100.0% | 95.80 ± 0.00 | 13.35 | 4.14 |
| `prm` | 90.0% | 96.52 ± 2.11 | 18.73 | 91.8 |
| `prm+shortcut` | 90.0% | 92.30 ± 1.58 | 8.38 | 88.2 |
| `rrt` | 100.0% | 118.00 ± 3.79 | 81.83 | 172.8 |
| `rrt+shortcut` | 100.0% | 96.19 ± 1.73 | 8.83 | 176.3 |
| `rrt_star` | 100.0% | 88.31 ± 0.40 | 11.23 | 705.4 |
| `rrt_star+shortcut` | 100.0% | 87.97 ± 0.39 | 7.95 | 764.4 |

**Scenario: `random_25pct`**

| Planner | Success rate | Path length (mean ± std) | turning_rad (mean) | time_ms (median) |
|---|---:|---:|---:|---:|
| `astar` | 100.0% | 47.21 ± 0.00 | 25.13 | 1.48 |
| `astar+shortcut` | 100.0% | 41.75 ± 0.00 | 6.59 | 3.69 |
| `dijkstra` | 100.0% | 47.21 ± 0.00 | 23.56 | 3.90 |
| `prm` | 60.0% | 49.55 ± 4.15 | 17.07 | 77.1 |
| `prm+shortcut` | 60.0% | 47.35 ± 4.36 | 10.75 | 79.7 |
| `rrt` | 100.0% | 52.29 ± 4.27 | 34.09 | 52.1 |
| `rrt+shortcut` | 100.0% | 45.53 ± 3.05 | 9.77 | 56.5 |
| `rrt_star` | 100.0% | 41.48 ± 1.66 | 6.63 | 247.8 |
| `rrt_star+shortcut` | 100.0% | 41.27 ± 1.55 | 5.27 | 283.0 |

<!-- results:end -->

### Path overlays (seed 0)
Grey cells are obstacles, ● is the start and ★ the goal. Left: without smoothing; right: with shortcut smoothing.

| Map | Without smoothing | With smoothing (+shortcut) |
|---|---|---|
| corridors | ![corridors](docs/images/paths_corridors.png) | ![corridors shortcut](docs/images/paths_corridors_shortcut.png) |
| random_25pct | ![random_25pct](docs/images/paths_random_25pct.png) | ![random_25pct shortcut](docs/images/paths_random_25pct_shortcut.png) |

Paths on the other maps are in [docs/images/](docs/images/).

### Charts
Hatched bars are with smoothing (+shortcut). Each planner has the same colour in every chart.

| Path length (mean ± std) | time_ms (median, log scale) |
|---|---|
| ![path length](docs/images/bars_length.png) | ![time](docs/images/bars_time_ms.png) |

| Success rate | turning_rad (mean) |
|---|---|
| ![success rate](docs/images/bars_success_rate.png) | ![turning_rad](docs/images/bars_turning_rad.png) |

## Discussion
### 1. Effect of the heuristic
A\* and Dijkstra return paths of the same length on every map (both are optimal on the grid), but the number of expanded nodes differs a lot between maps.

| Map | A\* expanded | Dijkstra expanded | Dijkstra / A\* | time_ms median (A\* / Dijkstra) |
|---|---:|---:|---:|---|
| open | 28 | 893 | 31.9× | 0.30 / 6.25 |
| wall_with_gap | 317 | 617 | 1.9× | 2.48 / 4.26 |
| corridors | 610 | 660 | 1.08× | 4.42 / 4.14 |
| random_25pct | 230 | 680 | 3.0× | 1.48 / 3.90 |

On `open` the octile heuristic equals the true distance, so A\* walks straight to the goal. On `corridors` the walls force the path far away from the straight line, the heuristic underestimates the remaining cost by a lot, and A\* ends up expanding almost as many nodes as Dijkstra. Its median time there is about 0.3 ms longer than Dijkstra's (4.42 vs 4.14 ms), but that gap is smaller than the standard deviation of either planner's time (0.34 and 0.54 ms), so it may be measurement noise rather than the cost of computing the heuristic. The two planners break ties between equally short paths differently, so their `turning_rad` differs (17.28 vs 13.35 on `corridors`).

### 2. Grid vs continuous space
A\* is optimal only among paths made of 8-connected grid moves, which can only go in multiples of 45°. RRT\* moves in continuous space at any angle.

- On `open` the straight line from (1, 1) to (28, 28) is itself a diagonal grid path (38.18), so A\* is truly optimal and RRT\* is 2.0% longer (38.94); RRT\* was never shorter than A\* in the 30 trials.
- On the maps with obstacles RRT\* is shorter than A\*: 5.8% on `wall_with_gap` (30/30 trials), 7.8% on `corridors` (30/30) and 12.2% on `random_25pct` (29/30).

### 3. Effect of post-processing
| Map | A\* | A\*+shortcut | RRT\* | RRT\*+shortcut | time_ms median (A\*+shortcut / RRT\*) |
|---|---:|---:|---:|---:|---|
| open | 38.18 | 38.18 | 38.94 | 38.18 | 0.31 / 70.5 (228×) |
| wall_with_gap | 45.21 | 42.32 | 42.58 | 41.96 | 2.89 / 93.3 (32×) |
| corridors | 95.80 | 91.20 | 88.31 | 87.97 | 8.78 / 705.4 (80×) |
| random_25pct | 47.21 | 41.75 | 41.48 | 41.27 | 3.69 / 247.8 (67×) |

(Path length, mean of 30 trials.)

- Shortcut smoothing brings A\* close to RRT\*: A\*+shortcut is shorter than RRT\* on `open` and `wall_with_gap`, and at most 3.3% longer elsewhere, while being 32–228× faster.
- **Why RRT\* wins on `corridors`**: the shortcut can only keep points of the original path, and A\*'s points are cell centres. The best points for turning around the end of each wall are generally not cell centres, so A\*+shortcut keeps a slightly longer polyline (91.20 vs 88.31). RRT\* places and rewires its nodes in continuous space.
- Smoothing helps RRT the most (12.9–19.8% shorter), and RRT\* the least (0.4–1.9%), because rewiring has already straightened its path. RRT\*+shortcut is the shortest planner on `wall_with_gap`, `corridors` and `random_25pct`.
- Smoothing is cheap (median `smooth_ms` ≤ 4.49 ms), but not free compared with A\* itself: on `corridors` it takes 3.71 ms, almost doubling A\*'s median time (4.42 → 8.78 ms). A\* paths have one point per cell, and the shortcut checks segments from each point to the farthest ones first.

### 4. Narrow passages
PRM samples free space uniformly, so it rarely places samples inside a one-cell gap.

| Map | open | wall_with_gap | corridors | random_25pct |
|---|---:|---:|---:|---:|
| PRM success rate | 100.0% | 66.7% | 90.0% | 60.0% |
| Failed trials | 0/30 | 10/30 | 3/30 | 12/30 |

Adding samples does not solve this. Failures out of 30 seeds for other settings, from the [PR #19](https://github.com/saki-nya1539/path-planning-benchmark/pull/19) measurement (not part of the CSV files):

| n_samples / k | open | wall_with_gap | corridors | random_25pct |
|---|---:|---:|---:|---:|
| 500 / 10 (default) | 0 | 10 | 3 | 12 |
| 500 / 15 | 0 | 6 | 0 | 11 |
| 800 / 10 | 0 | 10 | 1 | 6 |
| 1000 / 10 | 0 | 7 | 1 | 6 |
| 1000 / 15 | 0 | 6 | 0 | 1 |
| 1500 / 10 | 0 | 7 | 0 | 3 |
| 1500 / 15 | 0 | 5 | 0 | 2 |
| 2000 / 15 | 0 | 3 | 0 | 0 |

Even with 4× the samples and k = 15, `wall_with_gap` still failed 3 of 30 times, while every roadmap build gets slower. RRT and RRT\* succeeded in all trials: the tree grows step by step from what it has already reached and is pulled towards the goal (`goal_sample_rate=0.1`). A sampler aimed at narrow passages (bridge test) is planned in [#18](https://github.com/saki-nya1539/path-planning-benchmark/issues/18). The defaults were kept and the failures recorded as a success rate instead of being hidden by tuning. Note that PRM's path metrics are averaged over successful trials only, i.e. over the easier seeds.

### 5. Variance and how time is measured
- **Mean vs median**: the time of RRT and RRT\* has a long right tail. On `random_25pct`, RRT\* has a mean of 346.2 ms but a median of 247.8 ms (std 274.5 ms, max 1259.4 ms). Part of this is real (some seeds need many more iterations), part is measurement noise.
- **Noise is visible even in the adopted run**: `rrt_star` and `rrt_star+shortcut` do exactly the same planning for each seed (the same `expanded` in every trial), and smoothing takes only 3.02 ms (median) on `corridors`. Yet their mean times are 739.3 and 1012.6 ms, and for seed 22 the times are 709 and 2327 ms. The medians (705.4 and 764.4 ms) are much closer. This README therefore compares times by the median.
- **Procedure**: the 30-trial benchmark was run three times and the third run was adopted ([PR #22](https://github.com/saki-nya1539/path-planning-benchmark/pull/22), [docs/results/README.md](docs/results/README.md)). It passed two checks: for each pair with and without smoothing, the difference in median `time_ms` minus the median `smooth_ms` is within 15% of the unsmoothed median + 2 ms; and no row deviates by 30% or more from both of the other runs. All non-time columns were identical in the three runs.
- Path length, success rate and `expanded` depend only on the seed; `time_ms` depends on the PC, so compare only times measured under the same conditions.

### Which planner to use
| Situation | Recommended | Why (from this benchmark) |
|---|---|---|
| Small 2D grid map, speed first | A\* | Median 0.30–4.42 ms, 100% success, deterministic |
| Short, smooth path, still fast | A\*+shortcut | Median ≤ 8.78 ms; at most 3.7% longer than the shortest planner |
| Shortest path, time is not critical | RRT\*+shortcut | Shortest on `wall_with_gap`, `corridors` and `random_25pct`; median 68–764 ms |
| Many queries on the same map | PRM, reusing the roadmap | Building takes most of the time (median 76–90 ms); the A\* query on the roadmap has a median of 0.44–0.92 ms. This benchmark rebuilds the roadmap for every query |
| Many narrow passages | A\*, RRT or RRT\* (not uniform-sampling PRM) | PRM succeeds only 60–67% on `wall_with_gap` and `random_25pct`; the others 100% |
| Continuous or high-dimensional space where a grid is impractical | RRT / RRT\* (+shortcut) | They need no grid. Not tested here: every map in this benchmark is a 2D grid |

## Limitations
- **Python implementation**: absolute times are much larger than in C++, and how much each planner benefits from numpy differs, so even the ratios between planners may change in another language.
- **Small maps**: only four 30×30 maps; the ranking may change on large maps.
- **One PC**: all times were measured on one laptop; see the noise described in the Discussion.
- **8-connected moves only**: A\* and Dijkstra do not use 4-connected or any-angle moves.
- **No robot motion constraints**: the robot is a point with no size, orientation, turning radius or dynamics; `turning_rad` is only a proxy for smoothness.

## Future work
- Find out why RRT is slow by profiling ([#15](https://github.com/saki-nya1539/path-planning-benchmark/issues/15)).
- Add a bridge-test sampler for PRM to handle narrow passages ([#18](https://github.com/saki-nya1539/path-planning-benchmark/issues/18)).
- Add an any-angle grid search such as Theta\*, which would compete with A\*+shortcut and RRT\* on `corridors`.
- Run on larger maps.
- Integrate the planners into a simulator for autonomous mobile robots.

## What I learned
- **Workflow**: after the initial scaffold, every change went through Issue → branch → PR → CI → Squash and merge, following [CONTRIBUTING.md](CONTRIBUTING.md) (the first PR was [PR #10](https://github.com/saki-nya1539/path-planning-benchmark/pull/10)). A ruleset on `main` requires a pull request, blocks force pushes and deletion, and requires the `lint`, `test (3.10)`, `test (3.11)` and `test (3.12)` checks; the `app` job also runs on every PR but is not a required check.
- **Measure before optimizing**: [#13](https://github.com/saki-nya1539/path-planning-benchmark/issues/13) assumed collision checking made RRT slow. Measurement showed that vectorizing it barely changed RRT's time (its segments are short), and helped only long segments (about 2.7× for length 10, from the [PR #16](https://github.com/saki-nya1539/path-planning-benchmark/pull/16) measurement). I kept the change for PRM and RRT\* and moved the RRT investigation to [#15](https://github.com/saki-nya1539/path-planning-benchmark/issues/15).
- **Check that the tests can catch mistakes**: I swapped in deliberately wrong implementations and confirmed that the tests reported mismatches ([PR #16](https://github.com/saki-nya1539/path-planning-benchmark/pull/16)), and checked that RRT\* rewiring really happens and keeps every stored cost correct ([PR #17](https://github.com/saki-nya1539/path-planning-benchmark/pull/17)).
- **Do not hide unfavourable results**: PRM failed in narrow passages with its defaults; I kept the defaults and recorded the failures as a success rate rather than tuning them away ([PR #19](https://github.com/saki-nya1539/path-planning-benchmark/pull/19)).
- **Design a fair comparison**: the maps stay fixed and only the planner's seed changes ([PR #20](https://github.com/saki-nya1539/path-planning-benchmark/pull/20)), and the shortcut is applied to A\* too, not only to the sampling planners ([PR #21](https://github.com/saki-nya1539/path-planning-benchmark/pull/21)).
- **Make measurements trustworthy**: I ran the benchmark three times and chose the run to publish with explicit checks ([PR #22](https://github.com/saki-nya1539/path-planning-benchmark/pull/22)).

## Usage
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
python -m pathbench.benchmark --csv results.csv
python -m pathbench.benchmark --trials 30 --summary-csv summary.csv   # mean and std

# Figures (needs matplotlib)
pip install -e ".[plot]"     # figures only; for the app too use ".[plot,app]" (= ".[viz]")
python -m pathbench.plot --summary docs/results/summary.csv --out docs/images

# Results tables in the READMEs
python -m pathbench.report --update README.md README_ja.md
```

## App
A Streamlit app to compare planners on a map of your choice on the spot, and to browse the results in [docs/results/summary.csv](docs/results/summary.csv) by map.

```bash
pip install -e ".[plot,app]"
streamlit run app.py          # opens http://localhost:8501 in the browser
```

- **Planner playground**: in the sidebar choose a map (one of the four standard maps, or `random` with an obstacle ratio and seed), planners (several allowed), a seed and parameters (Parameters), then press **Run** to see the path overlay and a metrics table. Nothing is computed until you press it.
- **Benchmark results**: only reads and shows the saved summary.csv; nothing is computed.

![Planner playground](docs/images/app_playground.png)

![Benchmark results](docs/images/app_benchmark.png)

## Project structure
```
src/pathbench/
  grid_map.py       # occupancy grid, neighbours, collision checks
  planners/
    base.py         # common Planner interface
    __init__.py     # registry (registered planners are tested and benchmarked automatically)
    smoothed.py     # <name>+shortcut wrappers
  metrics.py        # path length, smoothness
  smoothing.py      # shortcut smoothing
  scenarios.py      # standard maps for the comparison
  benchmark.py      # runs every planner on every map
  plot.py           # path overlays, metric bar charts
  report.py         # results tables for the READMEs
app.py              # Streamlit app
requirements.txt    # what the app needs to run (installs .[plot,app])
docs/results/       # 30-trial results (summary.csv, raw.csv) and how they were measured
docs/images/        # figures and app screenshots
tests/
  test_planner_contract.py   # tests shared by every planner
README.md, README_ja.md   # this README in English and Japanese
```

## Development
Issue → branch → PR → CI → merge. See [CONTRIBUTING.md](CONTRIBUTING.md) (in Japanese).
