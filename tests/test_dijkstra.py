import pytest

from pathbench.metrics import path_length
from pathbench.planners.astar import AStar
from pathbench.planners.dijkstra import Dijkstra
from pathbench.scenarios import default_scenarios

SCENARIOS = default_scenarios(seed=0)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_same_length_as_astar(scenario):
    d = Dijkstra().plan(scenario.grid, scenario.start, scenario.goal)
    a = AStar().plan(scenario.grid, scenario.start, scenario.goal)
    assert d.success and a.success
    assert path_length(d.path) == pytest.approx(path_length(a.path))


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_expands_at_least_as_many_as_astar(scenario):
    d = Dijkstra().plan(scenario.grid, scenario.start, scenario.goal)
    a = AStar().plan(scenario.grid, scenario.start, scenario.goal)
    assert d.expanded >= a.expanded


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_matches_astar_with_zero_weight(scenario):
    d = Dijkstra().plan(scenario.grid, scenario.start, scenario.goal)
    z = AStar(heuristic_weight=0.0).plan(scenario.grid, scenario.start, scenario.goal)
    assert d.path == z.path
    assert d.expanded == z.expanded
