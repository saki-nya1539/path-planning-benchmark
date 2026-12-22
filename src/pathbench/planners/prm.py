"""PRM (Probabilistic Roadmap) with a k-nearest roadmap and A* query."""

from __future__ import annotations

import heapq
import itertools
import math
import time
from dataclasses import dataclass, field

import numpy as np

from pathbench.grid_map import Cell, GridMap, Point
from pathbench.planners import register
from pathbench.planners.base import Planner, PlanResult


@dataclass
class Roadmap:
    """Undirected roadmap built by :meth:`PRM._build_roadmap` (exposed for tests)."""

    nodes: list[Point]  # index 0 is the start, 1 is the goal, then the samples
    adj: list[list[tuple[int, float]]]  # neighbour index and edge length per node
    edges: list[tuple[int, int]] = field(default_factory=list)  # (i, j) with i < j

    START = 0
    GOAL = 1


@register
class PRM(Planner):
    """Sample free points, connect each to its k nearest neighbours, then search with A*.

    An edge is added only if the straight segment is free in *both* directions,
    because ``segment_free(a, b)`` and ``segment_free(b, a)`` sample slightly
    different floating-point points and a path may use the edge either way.
    """

    name = "prm"
    randomized = True

    def __init__(self, n_samples: int = 500, k: int = 10, seed: int = 0) -> None:
        self.n_samples = n_samples
        self.k = k
        self.seed = seed

    def plan(self, grid: GridMap, start: Cell, goal: Cell) -> PlanResult:
        if not (grid.is_free(start) and grid.is_free(goal)):
            return PlanResult(success=False)
        start_p: Point = (float(start[0]), float(start[1]))
        goal_p: Point = (float(goal[0]), float(goal[1]))
        if start_p == goal_p:
            return PlanResult(True, [start_p], 0)

        t0 = time.perf_counter()
        roadmap = self._build_roadmap(grid, start_p, goal_p)
        t1 = time.perf_counter()
        path, expanded = self._astar(roadmap)
        t2 = time.perf_counter()

        stats = {
            "build_ms": (t1 - t0) * 1000,
            "query_ms": (t2 - t1) * 1000,
            "n_edges": len(roadmap.edges),
        }
        if path is None:
            return PlanResult(success=False, expanded=expanded, stats=stats)
        return PlanResult(True, path, expanded, stats)

    # -------------------------------------------------------------- roadmap
    def _build_roadmap(self, grid: GridMap, start: Point, goal: Point) -> Roadmap:
        rng = np.random.default_rng(self.seed)
        nodes = [start, goal] + [grid.sample_free(rng) for _ in range(self.n_samples)]
        roadmap = Roadmap(nodes=nodes, adj=[[] for _ in nodes])
        pts = np.asarray(nodes)
        k = min(self.k, len(nodes) - 1)
        checked: set[tuple[int, int]] = set()
        for i in range(len(nodes)):
            d2 = np.sum((pts - pts[i]) ** 2, axis=1)
            d2[i] = np.inf  # never connect a node to itself
            nearest = np.argpartition(d2, k - 1)[:k]
            for j in sorted(nearest.tolist(), key=lambda j: (d2[j], j)):
                pair = (min(i, j), max(i, j))
                if pair in checked:
                    continue
                checked.add(pair)
                a, b = nodes[pair[0]], nodes[pair[1]]
                if grid.segment_free(a, b) and grid.segment_free(b, a):
                    length = math.dist(a, b)
                    roadmap.adj[pair[0]].append((pair[1], length))
                    roadmap.adj[pair[1]].append((pair[0], length))
                    roadmap.edges.append(pair)
        return roadmap

    # --------------------------------------------------------------- search
    @staticmethod
    def _astar(roadmap: Roadmap) -> tuple[list[Point] | None, int]:
        """A* from START to GOAL with the Euclidean heuristic; returns (path, expanded)."""
        nodes, goal = roadmap.nodes, Roadmap.GOAL
        tie = itertools.count()
        open_heap = [(math.dist(nodes[0], nodes[goal]), next(tie), Roadmap.START)]
        g = {Roadmap.START: 0.0}
        parent: dict[int, int] = {}
        closed: set[int] = set()
        expanded = 0
        while open_heap:
            _, _, cur = heapq.heappop(open_heap)
            if cur in closed:
                continue  # stale entry
            closed.add(cur)
            expanded += 1
            if cur == goal:
                path = [cur]
                while path[-1] in parent:
                    path.append(parent[path[-1]])
                return [nodes[i] for i in reversed(path)], expanded
            for nxt, length in roadmap.adj[cur]:
                if nxt in closed:
                    continue
                new_g = g[cur] + length
                if new_g < g.get(nxt, math.inf):
                    g[nxt] = new_g
                    parent[nxt] = cur
                    heapq.heappush(
                        open_heap, (new_g + math.dist(nodes[nxt], nodes[goal]), next(tie), nxt)
                    )
        return None, expanded
