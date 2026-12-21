"""A* search on the 8-connected grid."""

from __future__ import annotations

import heapq
import itertools

from pathbench.grid_map import SQRT2, Cell, GridMap
from pathbench.planners import register
from pathbench.planners.base import Planner, PlanResult


def octile(a: Cell, b: Cell) -> float:
    """Exact shortest distance on an empty 8-connected grid (admissible)."""
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    return (dx + dy) + (SQRT2 - 2.0) * min(dx, dy)


@register
class AStar(Planner):
    name = "astar"

    def __init__(self, heuristic_weight: float = 1.0) -> None:
        # weight 1.0 = optimal A*, 0.0 = Dijkstra, >1.0 = weighted A* (faster, not optimal)
        self.w = heuristic_weight

    def heuristic(self, a: Cell, b: Cell) -> float:
        return self.w * octile(a, b)

    def plan(self, grid: GridMap, start: Cell, goal: Cell) -> PlanResult:
        if not (grid.is_free(start) and grid.is_free(goal)):
            return PlanResult(success=False)

        tie = itertools.count()  # breaks ties in FIFO order
        open_heap: list[tuple[float, int, Cell]] = [(self.heuristic(start, goal), next(tie), start)]
        g: dict[Cell, float] = {start: 0.0}
        parent: dict[Cell, Cell] = {}
        closed: set[Cell] = set()
        expanded = 0

        while open_heap:
            _, _, cur = heapq.heappop(open_heap)
            if cur in closed:
                continue  # stale entry
            closed.add(cur)
            expanded += 1
            if cur == goal:
                return PlanResult(True, self._reconstruct(parent, goal), expanded)
            for nxt, cost in grid.neighbors(cur):
                if nxt in closed:
                    continue
                new_g = g[cur] + cost
                if new_g < g.get(nxt, float("inf")):
                    g[nxt] = new_g
                    parent[nxt] = cur
                    f = new_g + self.heuristic(nxt, goal)
                    heapq.heappush(open_heap, (f, next(tie), nxt))

        return PlanResult(success=False, expanded=expanded)

    @staticmethod
    def _reconstruct(parent: dict[Cell, Cell], goal: Cell) -> list[tuple[float, float]]:
        path = [goal]
        while path[-1] in parent:
            path.append(parent[path[-1]])
        return [(float(x), float(y)) for x, y in reversed(path)]
