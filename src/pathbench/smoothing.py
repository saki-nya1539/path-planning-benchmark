"""Path post-processing."""

from __future__ import annotations

from pathbench.grid_map import GridMap, Point


def shortcut(path: list[Point], grid: GridMap) -> list[Point]:
    """Greedy shortcut smoothing ("string pulling"), deterministic.

    Starting at ``path[0]``, jump to the farthest later point that can be reached
    by one collision-free straight segment (checked from the end backwards), and
    repeat until the goal. Each jump replaces a sub-path by a straight line between
    its ends, so by the triangle inequality the result is never longer than the
    input. Start and goal are kept; the result is a subsequence of ``path``.

    Consecutive points of the input are accepted without a check: they are an
    edge of the original path, which the planner already made collision-free.
    """
    if len(path) <= 2:
        return list(path)
    out = [path[0]]
    i, last = 0, len(path) - 1
    while i < last:
        j = last
        while j > i + 1 and not grid.segment_free(path[i], path[j]):
            j -= 1
        out.append(path[j])
        i = j
    return out
