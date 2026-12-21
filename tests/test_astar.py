import pytest

from pathbench.grid_map import SQRT2, GridMap
from pathbench.metrics import path_length
from pathbench.planners.astar import AStar, octile


def test_octile():
    assert octile((0, 0), (3, 0)) == pytest.approx(3.0)
    assert octile((0, 0), (2, 2)) == pytest.approx(2 * SQRT2)
    assert octile((0, 0), (3, 1)) == pytest.approx(2 + SQRT2)


def test_straight_line_on_empty_map():
    grid = GridMap.from_strings(["....."] * 3)
    result = AStar().plan(grid, (0, 1), (4, 1))
    assert result.success
    assert result.path == [(float(x), 1.0) for x in range(5)]


def test_optimal_length_around_wall():
    grid = GridMap.from_strings(
        [
            ".....",
            ".###.",
            ".....",
        ]
    )
    result = AStar().plan(grid, (0, 1), (4, 1))
    # Diagonals next to the wall are forbidden (no corner cutting),
    # so the optimum is up 1, right 4, down 1 = 6.
    assert path_length(result.path) == pytest.approx(6.0)


def test_start_equals_goal():
    grid = GridMap.from_strings(["..."])
    result = AStar().plan(grid, (1, 0), (1, 0))
    assert result.success and result.path == [(1.0, 0.0)]


def test_blocked_start_fails():
    grid = GridMap.from_strings(["#.."])
    assert not AStar().plan(grid, (0, 0), (2, 0)).success


def test_heuristic_reduces_expansions():
    grid = GridMap.from_strings(["." * 20] * 20)
    a = AStar().plan(grid, (0, 0), (19, 19))
    d = AStar(heuristic_weight=0.0).plan(grid, (0, 0), (19, 19))
    assert path_length(a.path) == pytest.approx(path_length(d.path))
    assert a.expanded < d.expanded
