import pytest

from pathbench.grid_map import GridMap
from pathbench.planners.rrt import RRT
from pathbench.scenarios import default_scenarios

SCENARIOS = default_scenarios(seed=0)


def _plan(scenario, **kwargs):
    return RRT(**kwargs).plan(scenario.grid, scenario.start, scenario.goal)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_same_seed_gives_same_path(scenario):
    a = _plan(scenario, seed=42)
    b = _plan(scenario, seed=42)
    assert a.success
    assert a.path == b.path
    assert a.expanded == b.expanded


def test_planner_is_reusable():
    """Calling plan() twice on the same instance must not depend on earlier calls."""
    scenario = SCENARIOS[0]
    planner = RRT(seed=3)
    first = planner.plan(scenario.grid, scenario.start, scenario.goal)
    second = planner.plan(scenario.grid, scenario.start, scenario.goal)
    assert first.path == second.path


def test_different_seed_can_change_path():
    changed = [s.name for s in SCENARIOS if _plan(s, seed=0).path != _plan(s, seed=1).path]
    assert changed, "seed 0 and seed 1 gave identical paths on every scenario"


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_every_segment_is_collision_free(scenario):
    result = _plan(scenario)
    assert result.success
    for a, b in zip(result.path, result.path[1:]):
        assert scenario.grid.segment_free(a, b), f"segment {a}->{b} hits an obstacle"


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_ends_exactly_at_goal_without_duplicates(scenario):
    path = _plan(scenario).path
    assert path[0] == (float(scenario.start[0]), float(scenario.start[1]))
    assert path[-1] == (float(scenario.goal[0]), float(scenario.goal[1]))
    assert all(a != b for a, b in zip(path, path[1:]))


def test_steps_are_at_most_step_size():
    scenario = SCENARIOS[0]
    planner = RRT(step_size=1.5)
    path = planner.plan(scenario.grid, scenario.start, scenario.goal).path
    for a, b in zip(path, path[1:]):
        assert RRT._dist(a, b) <= 1.5 + 1e-9


def test_start_equals_goal():
    grid = GridMap.from_strings(["..."])
    result = RRT().plan(grid, (1, 0), (1, 0))
    assert result.success and result.path == [(1.0, 0.0)]


def test_unreachable_stops_at_max_iter():
    grid = GridMap.from_strings(["..#..", "..#..", "..#.."])
    result = RRT(max_iter=200).plan(grid, (0, 0), (4, 2))
    assert not result.success
    assert result.path == []
    assert result.expanded == 200
