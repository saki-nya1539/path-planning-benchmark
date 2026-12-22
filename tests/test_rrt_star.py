import math

import numpy as np
import pytest

from pathbench.grid_map import GridMap
from pathbench.metrics import path_length
from pathbench.planners.rrt import RRT
from pathbench.planners.rrt_star import RRTStar, Tree
from pathbench.scenarios import default_scenarios

SCENARIOS = default_scenarios(seed=0)
BY_NAME = {s.name: s for s in SCENARIOS}


def _plan(scenario, **kwargs):
    return RRTStar(**kwargs).plan(scenario.grid, scenario.start, scenario.goal)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_same_seed_gives_same_path(scenario):
    a = _plan(scenario, seed=7)
    b = _plan(scenario, seed=7)
    assert a.success
    assert a.path == b.path
    assert a.expanded == b.expanded


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_first_solution_is_no_longer_than_rrt(scenario):
    star = _plan(scenario, extra_iter=0)
    rrt = RRT().plan(scenario.grid, scenario.start, scenario.goal)
    assert star.success and rrt.success
    assert star.expanded == rrt.expanded  # same samples, so the goal is reached at the same step
    assert path_length(star.path) <= path_length(rrt.path) + 1e-9


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_more_iterations_never_lengthen_the_path(scenario):
    lengths = [path_length(_plan(scenario, extra_iter=e).path) for e in (0, 500, 2000)]
    assert lengths[0] >= lengths[1] - 1e-9
    assert lengths[1] >= lengths[2] - 1e-9


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_every_segment_is_collision_free(scenario):
    result = _plan(scenario)
    for a, b in zip(result.path, result.path[1:]):
        assert scenario.grid.segment_free(a, b), f"segment {a}->{b} hits an obstacle"
    assert all(a != b for a, b in zip(result.path, result.path[1:]))


def _check_tree(tree: Tree):
    """Stored costs equal the real length along parent links; children mirror parents."""
    for i in range(tree.size):
        length, j = 0.0, i
        while tree.parents[j] != -1:
            length += math.dist(tree.nodes[j], tree.nodes[tree.parents[j]])
            j = tree.parents[j]
        assert j == 0, f"node {i} is not connected to the root"
        assert tree.cost[i] == pytest.approx(length, abs=1e-9), f"stale cost at node {i}"
    for i in range(tree.size):
        for c in tree.children[i]:
            assert tree.parents[c] == i
    assert sum(len(c) for c in tree.children[: tree.size]) == tree.size - 1


@pytest.mark.parametrize("name", ["wall_with_gap", "corridors", "random_25pct"])
def test_costs_stay_consistent_after_rewire(name):
    sc = BY_NAME[name]
    start = (float(sc.start[0]), float(sc.start[1]))
    goal = (float(sc.goal[0]), float(sc.goal[1]))
    tree = RRTStar(extra_iter=500)._build_tree(sc.grid, start, goal)
    assert tree.rewire_count > 0, "no rewiring happened, so the test checks nothing"
    _check_tree(tree)


def test_rewire_updates_descendants():
    # root (0,0) -> 1 (0,3) -> 2 (2,0) -> 3 (3,0): node 2 is reached by a detour.
    # A new node 4 at (1,0) next to the root is a shortcut to node 2; after rewiring,
    # node 3 (a descendant of 2) must get its cost lowered as well.
    grid = GridMap.from_strings(["....."] * 4)
    planner = RRTStar(rewire_radius=10.0)
    tree = Tree(nodes=np.empty((8, 2)), cost=np.empty(8), parents=[-1], children=[[]])
    tree.nodes[0], tree.cost[0] = (0.0, 0.0), 0.0
    planner._add_node(tree, (0.0, 3.0), 0, 3.0)
    planner._add_node(tree, (2.0, 0.0), 1, 3.0 + math.sqrt(13.0))
    planner._add_node(tree, (3.0, 0.0), 2, 4.0 + math.sqrt(13.0))
    new = planner._add_node(tree, (1.0, 0.0), 0, 1.0)

    planner._rewire(grid, tree, np.arange(new), new)

    assert tree.parents[2] == new
    assert tree.parents[1] == 0  # 1 + sqrt(10) via the new node is worse than 3
    assert tree.cost[2] == pytest.approx(2.0)
    assert tree.cost[3] == pytest.approx(3.0)
    assert tree.rewire_count == 1
    _check_tree(tree)


def test_start_equals_goal():
    grid = GridMap.from_strings(["..."])
    result = RRTStar().plan(grid, (1, 0), (1, 0))
    assert result.success and result.path == [(1.0, 0.0)]


def test_unreachable_stops_at_max_iter():
    grid = GridMap.from_strings(["..#..", "..#..", "..#.."])
    result = RRTStar(max_iter=300).plan(grid, (0, 0), (4, 2))
    assert not result.success and result.path == []
    assert result.expanded == 300
