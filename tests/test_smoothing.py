import pytest

from pathbench import planners
from pathbench.grid_map import GridMap
from pathbench.metrics import path_length, total_turning
from pathbench.planners.astar import AStar
from pathbench.planners.rrt import RRT
from pathbench.scenarios import default_scenarios
from pathbench.smoothing import shortcut

SCENARIOS = default_scenarios(seed=0)
BASE_PLANNERS = ["astar", "dijkstra", "prm", "rrt", "rrt_star"]
CASES = [(p, s) for p in BASE_PLANNERS for s in SCENARIOS]


@pytest.fixture(scope="module")
def paths():
    """Plan every (planner, scenario) once and share the raw paths between tests."""
    out = {}
    for name, sc in CASES:
        result = planners.create(name).plan(sc.grid, sc.start, sc.goal)
        assert result.success, f"{name} failed on {sc.name}"
        out[(name, sc.name)] = result.path
    return out


def _ids(case):
    return f"{case[0]}-{case[1].name}"


@pytest.mark.parametrize("case", CASES, ids=_ids)
def test_never_longer_and_keeps_ends(paths, case):
    name, sc = case
    raw = paths[(name, sc.name)]
    smooth = shortcut(raw, sc.grid)
    assert path_length(smooth) <= path_length(raw) + 1e-9
    assert smooth[0] == raw[0] and smooth[-1] == raw[-1]


@pytest.mark.parametrize("case", CASES, ids=_ids)
def test_every_segment_is_free(paths, case):
    name, sc = case
    smooth = shortcut(paths[(name, sc.name)], sc.grid)
    for a, b in zip(smooth, smooth[1:]):
        assert sc.grid.segment_free(a, b), f"segment {a}->{b} hits an obstacle"


@pytest.mark.parametrize("case", CASES, ids=_ids)
def test_is_idempotent(paths, case):
    name, sc = case
    once = shortcut(paths[(name, sc.name)], sc.grid)
    assert shortcut(once, sc.grid) == once


def test_result_is_a_subsequence_of_the_input(paths):
    for (name, sc_name), raw in paths.items():
        grid = next(s.grid for s in SCENARIOS if s.name == sc_name)
        it = iter(raw)
        assert all(p in it for p in shortcut(raw, grid)), f"{name} on {sc_name}"


def test_astar_on_open_map_becomes_one_straight_line():
    sc = next(s for s in SCENARIOS if s.name == "open")
    raw = AStar().plan(sc.grid, sc.start, sc.goal).path
    assert len(raw) > 2
    smooth = shortcut(raw, sc.grid)
    assert smooth == [raw[0], raw[-1]]
    assert total_turning(smooth) == 0.0


def test_shortcut_goes_around_an_obstacle():
    grid = GridMap.from_strings(
        [
            ".....",
            ".###.",
            ".....",
        ]
    )
    raw = AStar().plan(grid, (0, 1), (4, 1)).path
    smooth = shortcut(raw, grid)
    # the wall blocks the direct line, so the corners of the detour must remain
    assert len(smooth) > 2
    assert path_length(smooth) <= path_length(raw) + 1e-9


@pytest.mark.parametrize("path", [[], [(0.0, 0.0)], [(0.0, 0.0), (2.0, 0.0)]])
def test_short_paths_are_returned_unchanged(path):
    grid = GridMap.from_strings(["..."])
    result = shortcut(path, grid)
    assert result == path
    assert result is not path  # a copy, so callers can modify it safely


# ------------------------------------------------------------------- wrappers
@pytest.mark.parametrize("base", ["astar", "rrt", "rrt_star", "prm"])
def test_wrappers_are_registered_and_inherit_randomized(base):
    cls = planners.REGISTRY[f"{base}+shortcut"]
    assert cls.wraps is planners.REGISTRY[base]
    assert cls.randomized == planners.REGISTRY[base].randomized


def test_wrapper_passes_parameters_and_keeps_stats():
    sc = next(s for s in SCENARIOS if s.name == "wall_with_gap")
    inner = planners.create("prm", seed=3).plan(sc.grid, sc.start, sc.goal)
    wrapped = planners.create("prm+shortcut", seed=3).plan(sc.grid, sc.start, sc.goal)
    assert inner.success and wrapped.success
    assert wrapped.path == shortcut(inner.path, sc.grid)
    assert wrapped.expanded == inner.expanded
    assert {"build_ms", "query_ms", "n_edges", "smooth_ms", "raw_length"} <= set(wrapped.stats)
    assert wrapped.stats["n_edges"] == inner.stats["n_edges"]
    assert wrapped.stats["raw_length"] == pytest.approx(path_length(inner.path))
    assert wrapped.stats["smooth_ms"] >= 0


def test_wrapper_passes_rrt_parameters():
    sc = next(s for s in SCENARIOS if s.name == "open")
    a = planners.create("rrt+shortcut", seed=4, step_size=1.5).plan(sc.grid, sc.start, sc.goal)
    b = RRT(seed=4, step_size=1.5).plan(sc.grid, sc.start, sc.goal)
    assert a.path == shortcut(b.path, sc.grid)
    assert set(a.stats) == {"smooth_ms", "raw_length"}


def test_wrapper_returns_failure_unchanged():
    grid = GridMap.from_strings(["..#..", "..#..", "..#.."])
    result = planners.create("rrt+shortcut", max_iter=50).plan(grid, (0, 0), (4, 2))
    assert not result.success and result.path == [] and result.expanded == 50
