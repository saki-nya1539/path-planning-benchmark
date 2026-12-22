"""Tests every registered planner must pass.

A new planner is tested automatically as soon as it is registered.

Sampling planners run with their default seed. PRM passes here on seed 0 by luck
rather than by design (it fails on some seeds); see the note in tests/test_prm.py
before treating a "prm" failure after a sampling-order change as a bug.
"""

import pytest

from pathbench import planners
from pathbench.grid_map import GridMap
from pathbench.scenarios import default_scenarios

NAMES = planners.available() or [
    pytest.param("none", marks=pytest.mark.skip(reason="no planners registered yet"))
]
SCENARIOS = default_scenarios(seed=0)
# Smoothing wrappers ("<name>+shortcut") return the wrapped planner's failure unchanged,
# and the wrapped planner is already in this list. Running them on the unreachable map
# would only repeat that (RRT* alone takes several seconds there), so they are skipped.
UNREACHABLE_NAMES = [
    n for n in planners.available() if getattr(planners.REGISTRY[n], "wraps", None) is None
] or NAMES


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_finds_valid_path(name, scenario):
    result = planners.create(name).plan(scenario.grid, scenario.start, scenario.goal)
    assert result.success, f"{name} failed on {scenario.name}"
    path = result.path
    assert tuple(path[0]) == pytest.approx(scenario.start)
    assert tuple(path[-1]) == pytest.approx(scenario.goal)
    for a, b in zip(path, path[1:]):
        assert scenario.grid.segment_free(a, b), f"segment {a}->{b} hits an obstacle"


@pytest.mark.parametrize("name", UNREACHABLE_NAMES)
def test_reports_failure_when_unreachable(name):
    grid = GridMap.from_strings(
        [
            "..#..",
            "..#..",
            "..#..",
        ]
    )
    result = planners.create(name).plan(grid, (0, 0), (4, 2))
    assert not result.success
    assert result.path == []
