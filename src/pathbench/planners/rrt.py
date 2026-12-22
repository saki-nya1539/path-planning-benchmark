"""RRT (Rapidly-exploring Random Tree) in continuous coordinates."""

from __future__ import annotations

import numpy as np

from pathbench.grid_map import Cell, GridMap, Point
from pathbench.planners import register
from pathbench.planners.base import Planner, PlanResult


@register
class RRT(Planner):
    """Grows a tree from the start towards random free samples until it reaches the goal.

    The tree is stored as an ``(n, 2)`` array of node positions plus a parent index
    per node (``-1`` for the root). Subclasses such as RRT* reuse the helper methods.
    """

    name = "rrt"
    randomized = True

    def __init__(
        self,
        step_size: float = 1.0,
        goal_sample_rate: float = 0.1,
        max_iter: int = 20000,
        seed: int = 0,
    ) -> None:
        self.step_size = step_size
        self.goal_sample_rate = goal_sample_rate
        self.max_iter = max_iter
        self.seed = seed

    def plan(self, grid: GridMap, start: Cell, goal: Cell) -> PlanResult:
        if not (grid.is_free(start) and grid.is_free(goal)):
            return PlanResult(success=False)
        start_p: Point = (float(start[0]), float(start[1]))
        goal_p: Point = (float(goal[0]), float(goal[1]))
        if start_p == goal_p:
            return PlanResult(True, [start_p], 0)

        rng = np.random.default_rng(self.seed)
        nodes = np.empty((self.max_iter + 2, 2))
        nodes[0] = start_p
        parents = [-1]
        n = 1

        for it in range(1, self.max_iter + 1):
            sample = self._sample(grid, rng, goal_p)
            near = self._nearest(nodes[:n], sample)
            new = self._steer(self._point(nodes[near]), sample)
            if not grid.segment_free(self._point(nodes[near]), new):
                continue
            nodes[n] = new
            parents.append(near)
            n += 1

            if new == goal_p:  # steered straight onto the goal
                return PlanResult(True, self._extract_path(nodes[:n], parents, n - 1), it)
            if self._dist(new, goal_p) <= self.step_size and grid.segment_free(new, goal_p):
                nodes[n] = goal_p
                parents.append(n - 1)
                n += 1
                return PlanResult(True, self._extract_path(nodes[:n], parents, n - 1), it)

        return PlanResult(success=False, expanded=self.max_iter)

    # ---------------------------------------------------------------- helpers
    def _sample(self, grid: GridMap, rng: np.random.Generator, goal: Point) -> Point:
        if rng.random() < self.goal_sample_rate:
            return goal
        return grid.sample_free(rng)

    @staticmethod
    def _nearest(nodes: np.ndarray, p: Point) -> int:
        """Index of the node closest to ``p`` (brute force over all nodes)."""
        d2 = np.sum((nodes - np.asarray(p)) ** 2, axis=1)
        return int(np.argmin(d2))

    def _steer(self, src: Point, dst: Point) -> Point:
        """Move from ``src`` towards ``dst`` by at most ``step_size``."""
        d = self._dist(src, dst)
        if d <= self.step_size:
            return dst
        t = self.step_size / d
        return (src[0] + (dst[0] - src[0]) * t, src[1] + (dst[1] - src[1]) * t)

    @staticmethod
    def _extract_path(nodes: np.ndarray, parents: list[int], idx: int) -> list[Point]:
        """Follow parent links from node ``idx`` back to the root; return root ... idx."""
        path = []
        while idx != -1:
            path.append(RRT._point(nodes[idx]))
            idx = parents[idx]
        path.reverse()
        return path

    @staticmethod
    def _dist(a: Point, b: Point) -> float:
        return float(np.hypot(b[0] - a[0], b[1] - a[1]))

    @staticmethod
    def _point(row: np.ndarray) -> Point:
        return float(row[0]), float(row[1])
