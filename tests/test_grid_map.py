import pytest

from pathbench.grid_map import SQRT2, GridMap


@pytest.fixture
def small():
    return GridMap.from_strings(
        [
            "...",
            ".#.",
            "...",
        ]
    )


def test_size_and_free(small):
    assert (small.width, small.height) == (3, 3)
    assert small.is_free((0, 0))
    assert not small.is_free((1, 1))
    assert not small.is_free((3, 0))  # out of bounds
    assert not small.is_free((-1, 0))


def test_no_corner_cutting(small):
    moves = dict(small.neighbors((0, 0)))
    assert (1, 0) in moves and (0, 1) in moves
    assert (1, 1) not in moves  # obstacle
    grid = GridMap.from_strings(["..", "#."])
    assert (1, 1) not in dict(grid.neighbors((0, 0)))  # diagonal blocked by (0,1)


def test_diagonal_cost():
    grid = GridMap.from_strings(["..", ".."])
    assert dict(grid.neighbors((0, 0)))[(1, 1)] == pytest.approx(SQRT2)


def test_segment_free(small):
    assert small.segment_free((0, 0), (2, 0))
    assert not small.segment_free((0, 0), (2, 2))  # passes through (1,1)
    assert not small.segment_free((1, 0), (1, 2))


def test_reachable():
    blocked = GridMap.from_strings([".#.", ".#.", ".#."])
    assert not blocked.reachable((0, 0), (2, 2))
    assert blocked.reachable((0, 0), (0, 2))


def test_random_is_solvable_and_reproducible():
    a = GridMap.random(20, 20, 0.3, seed=1, start=(0, 0), goal=(19, 19))
    b = GridMap.random(20, 20, 0.3, seed=1, start=(0, 0), goal=(19, 19))
    assert a.reachable((0, 0), (19, 19))
    assert (a.occupancy == b.occupancy).all()
