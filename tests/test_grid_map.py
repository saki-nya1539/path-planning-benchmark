import numpy as np
import pytest

from pathbench.grid_map import SQRT2, GridMap
from pathbench.scenarios import default_scenarios


def _segment_free_reference(grid, p, q, step=0.1):
    """The original pure-Python segment_free, kept to check the vectorized version."""
    dist = float(np.hypot(q[0] - p[0], q[1] - p[1]))
    n = max(1, int(np.ceil(dist / step)))
    for t in np.linspace(0.0, 1.0, n + 1):
        pt = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        if not grid.is_free_point(pt):
            return False
    return True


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


def _random_segments(grid, n, seed):
    """Long and short segments, some leaving the map, some snapped to cell borders."""
    rng = np.random.default_rng(seed)
    lo, hi_x, hi_y = -3.0, grid.width + 2.0, grid.height + 2.0
    segs = []
    for i in range(n):
        p = np.array([rng.uniform(lo, hi_x), rng.uniform(lo, hi_y)])
        if i % 2:  # short segment, usually inside the map
            q = p + rng.uniform(-3.0, 3.0, size=2)
        else:  # long segment anywhere, often crossing the map edge
            q = np.array([rng.uniform(lo, hi_x), rng.uniform(lo, hi_y)])
        if i % 5 == 0:  # put both ends exactly on cell borders (k + 0.5)
            p, q = np.floor(p) + 0.5, np.floor(q) + 0.5
        segs.append(((float(p[0]), float(p[1])), (float(q[0]), float(q[1]))))
    return segs


def test_segment_free_matches_reference_on_random_segments():
    grid = next(s.grid for s in default_scenarios(seed=0) if s.name == "random_25pct")
    segs = _random_segments(grid, 10_000, seed=0)
    new = [grid.segment_free(p, q) for p, q in segs]
    old = [_segment_free_reference(grid, p, q) for p, q in segs]
    mismatches = [s for s, a, b in zip(segs, new, old) if a != b]
    assert not mismatches, f"{len(mismatches)} mismatches, e.g. {mismatches[:3]}"
    # the sample must exercise both outcomes, or the comparison proves little
    assert 0.1 < sum(new) / len(new) < 0.9


@pytest.mark.parametrize("step", [0.05, 0.37, 1.0, 2.5])
def test_segment_free_matches_reference_for_other_steps(step):
    grid = next(s.grid for s in default_scenarios(seed=0) if s.name == "random_25pct")
    for p, q in _random_segments(grid, 500, seed=1):
        assert grid.segment_free(p, q, step) == _segment_free_reference(grid, p, q, step)


@pytest.mark.parametrize(
    "point, expected",
    [
        ((0.0, 0.0), True),  # free cell
        ((1.0, 1.0), False),  # obstacle cell
        ((0.3, -0.2), True),  # off-centre but still inside cell (0, 0)
        ((5.0, 5.0), False),  # outside the map
    ],
)
def test_segment_free_zero_length(small, point, expected):
    assert small.segment_free(point, point) is expected
    assert _segment_free_reference(small, point, point) is expected


@pytest.mark.parametrize(
    "p, q, expected",
    [
        # x = 0.5 is the border between columns 0 and 1; it belongs to column 1,
        # so this vertical line passes through the obstacle at (1, 1)
        ((0.5, 0.0), (0.5, 2.0), False),
        # x = -0.5 is the left edge of column 0: still inside the map
        ((-0.5, 0.0), (-0.5, 2.0), True),
        # y = 2.5 is the bottom edge of row 2 and belongs to row 3 (outside)
        ((0.0, 2.5), (2.0, 2.5), False),
        # y = 1.5 belongs to row 2, which is free
        ((0.0, 1.5), (2.0, 1.5), True),
        # diagonal through the corner point (0.5, 0.5) of the obstacle cell
        ((-0.5, -0.5), (0.5, 0.5), False),
    ],
)
def test_segment_free_on_cell_borders(small, p, q, expected):
    assert small.segment_free(p, q) is expected
    assert _segment_free_reference(small, p, q) is expected


def _edge_values(size):
    """Coordinates on, just inside and just outside both map edges (-0.5 and size - 0.5)."""
    vals = []
    for edge in (-0.5, size - 0.5):
        vals += [edge, float(np.nextafter(edge, -np.inf)), float(np.nextafter(edge, np.inf))]
    return vals


def _edge_segments(width, height):
    xs, ys = _edge_values(width), _edge_values(height)
    mid_x, mid_y = (width - 1) / 2, (height - 1) / 2
    segs = []
    for x in xs:
        for y in ys:
            corner = (x, y)
            segs.append((corner, corner))  # zero length, on the edge
            segs.append((corner, (mid_x, mid_y)))  # edge -> inside
            segs.append(((mid_x, mid_y), corner))  # inside -> edge
        for y in (0.0, mid_y, height - 1.0):
            segs.append(((x, y), (x, y + 0.7)))  # running along a vertical edge
    for y in ys:
        for x in (0.0, mid_x, width - 1.0):
            segs.append(((x, y), (x + 0.7, y)))  # running along a horizontal edge
    for a in (-2.0, -0.6):  # entering / leaving / crossing through the map
        b = width - 1 - a
        segs += [
            ((a, mid_y), (mid_x, mid_y)),
            ((mid_x, mid_y), (b, mid_y)),
            ((a, mid_y), (b, mid_y)),
        ]
        segs += [((mid_x, a), (mid_x, mid_y)), ((mid_x, mid_y), (mid_x, b))]
    return segs


@pytest.mark.parametrize("width, height", [(3, 3), (5, 2)])
def test_segment_free_on_map_edges_matches_reference(width, height):
    grid = GridMap.from_strings(["." * width] * height)
    segs = _edge_segments(width, height)
    results = [grid.segment_free(p, q) for p, q in segs]
    mismatches = [
        (p, q) for (p, q), r in zip(segs, results) if r != _segment_free_reference(grid, p, q)
    ]
    assert not mismatches, f"{len(mismatches)} mismatches, e.g. {mismatches[:3]}"
    assert any(results) and not all(results)


@pytest.mark.parametrize(
    "x, expected",
    [
        (-0.5, True),  # left edge belongs to column 0
        (float(np.nextafter(-0.5, -np.inf)), False),  # 1 ulp outside
        (float(np.nextafter(-0.5, np.inf)), True),  # 1 ulp inside
        (2.5, False),  # right edge belongs to column 3 (outside a 3-wide map)
        (float(np.nextafter(2.5, -np.inf)), True),  # 1 ulp inside
    ],
)
def test_segment_free_left_and_right_edges(x, expected):
    grid = GridMap.from_strings(["..."] * 3)
    assert grid.segment_free((x, 0.0), (x, 2.0)) is expected
    assert _segment_free_reference(grid, (x, 0.0), (x, 2.0)) is expected


@pytest.mark.parametrize("p, q", [((-1.0, 1.0), (1.0, 1.0)), ((1.0, 1.0), (3.2, 1.0))])
def test_segment_entering_or_leaving_map_is_not_free(p, q):
    grid = GridMap.from_strings(["..."] * 3)
    assert grid.segment_free(p, q) is False
    assert grid.segment_free(q, p) is False
