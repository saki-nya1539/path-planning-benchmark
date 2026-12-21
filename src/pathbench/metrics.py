"""Path quality metrics."""

from __future__ import annotations

import math

from pathbench.grid_map import Point


def path_length(path: list[Point]) -> float:
    return sum(math.dist(a, b) for a, b in zip(path, path[1:]))


def _headings(path: list[Point]) -> list[float]:
    return [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(path, path[1:]) if a != b]


def total_turning(path: list[Point]) -> float:
    """Sum of absolute heading changes in radians (0 = perfectly straight).

    Lower means smoother.
    """
    h = _headings(path)
    total = 0.0
    for a, b in zip(h, h[1:]):
        d = (b - a + math.pi) % (2 * math.pi) - math.pi
        total += abs(d)
    return total


def max_turn(path: list[Point]) -> float:
    """Largest single heading change in radians."""
    h = _headings(path)
    return max(
        (abs((b - a + math.pi) % (2 * math.pi) - math.pi) for a, b in zip(h, h[1:])),
        default=0.0,
    )
