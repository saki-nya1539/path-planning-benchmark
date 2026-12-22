"""RRT* (asymptotically optimal RRT) with k-nearest neighbours."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from pathbench.grid_map import Cell, GridMap, Point
from pathbench.planners import register
from pathbench.planners.base import PlanResult
from pathbench.planners.rrt import RRT


@dataclass
class Tree:
    """Search tree built by :meth:`RRTStar._build_tree` (exposed for tests)."""

    nodes: np.ndarray  # (n, 2) positions; only the first ``size`` rows are used
    cost: np.ndarray  # (n,) path length from the start along the tree
    parents: list[int]  # parent index per node, -1 for the root
    children: list[list[int]]  # child indices per node
    size: int = 1
    goal_links: list[tuple[int, float]] = field(default_factory=list)  # (node, dist to goal)
    first_solution_iter: int | None = None
    iterations: int = 0
    rewire_count: int = 0  # how many times a node got a new parent


@register
class RRTStar(RRT):
    """RRT with *choose parent* and *rewire* over k-nearest neighbours.

    Node positions are generated exactly as in :class:`RRT` (same samples, same
    nearest node, same steering), so with the same seed both trees contain the
    same points; RRT* only picks cheaper parents. Neighbours are the
    ``k = ceil(2e * log(n))`` nodes closest to the new node, limited to
    ``rewire_radius``. After the first path to the goal is found the search runs
    ``extra_iter`` more iterations, keeping the cheapest goal connection.
    """

    name = "rrt_star"

    def __init__(
        self,
        step_size: float = 1.0,
        goal_sample_rate: float = 0.1,
        max_iter: int = 20000,
        seed: int = 0,
        rewire_radius: float = 3.0,
        extra_iter: int = 500,
    ) -> None:
        super().__init__(step_size, goal_sample_rate, max_iter, seed)
        self.rewire_radius = rewire_radius
        self.extra_iter = extra_iter

    def plan(self, grid: GridMap, start: Cell, goal: Cell) -> PlanResult:
        if not (grid.is_free(start) and grid.is_free(goal)):
            return PlanResult(success=False)
        start_p: Point = (float(start[0]), float(start[1]))
        goal_p: Point = (float(goal[0]), float(goal[1]))
        if start_p == goal_p:
            return PlanResult(True, [start_p], 0)

        tree = self._build_tree(grid, start_p, goal_p)
        if not tree.goal_links:
            return PlanResult(success=False, expanded=tree.iterations)
        idx, d = min(tree.goal_links, key=lambda link: tree.cost[link[0]] + link[1])
        path = self._extract_path(tree.nodes, tree.parents, idx)
        if d > 0.0:  # the goal itself is not a tree node unless steered onto exactly
            path.append(goal_p)
        return PlanResult(True, path, tree.iterations)

    # ------------------------------------------------------------------ tree
    def _build_tree(self, grid: GridMap, start_p: Point, goal_p: Point) -> Tree:
        rng = np.random.default_rng(self.seed)
        capacity = self.max_iter + self.extra_iter + 1
        tree = Tree(
            nodes=np.empty((capacity, 2)),
            cost=np.empty(capacity),
            parents=[-1],
            children=[[]],
        )
        tree.nodes[0] = start_p
        tree.cost[0] = 0.0

        it = 0
        while True:
            if tree.first_solution_iter is None:
                if it >= self.max_iter:
                    break
            elif it >= tree.first_solution_iter + self.extra_iter:
                break
            it += 1

            sample = self._sample(grid, rng, goal_p)
            near = self._nearest(tree.nodes[: tree.size], sample)
            near_p = self._point(tree.nodes[near])
            new = self._steer(near_p, sample)
            if new == near_p:  # would duplicate an existing node
                continue
            if not grid.segment_free(near_p, new):
                continue

            neighbours = self._near(tree, new, near)
            parent, new_cost = self._choose_parent(grid, tree, neighbours, near, new)
            new_idx = self._add_node(tree, new, parent, new_cost)
            self._rewire(grid, tree, neighbours, new_idx)

            if new == goal_p:
                tree.goal_links.append((new_idx, 0.0))
            elif self._dist(new, goal_p) <= self.step_size and grid.segment_free(new, goal_p):
                tree.goal_links.append((new_idx, self._dist(new, goal_p)))
            if tree.goal_links and tree.first_solution_iter is None:
                tree.first_solution_iter = it

        tree.iterations = it
        return tree

    def _near(self, tree: Tree, p: Point, nearest: int) -> np.ndarray:
        """Up to k nodes closest to ``p`` within ``rewire_radius``; always includes ``nearest``."""
        n = tree.size
        k = max(1, math.ceil(2 * math.e * math.log(n)))
        d2 = np.sum((tree.nodes[:n] - np.asarray(p)) ** 2, axis=1)
        idx = np.argpartition(d2, k - 1)[:k] if k < n else np.arange(n)
        idx = idx[d2[idx] <= self.rewire_radius**2]
        if nearest not in idx:  # its edge to p is already known to be free
            idx = np.append(idx, nearest)
        return np.sort(idx)

    def _choose_parent(
        self, grid: GridMap, tree: Tree, neighbours: np.ndarray, nearest: int, p: Point
    ) -> tuple[int, float]:
        """Cheapest collision-free parent; candidates are checked from cheapest up."""
        costs = [tree.cost[i] + self._dist(self._point(tree.nodes[i]), p) for i in neighbours]
        for j in sorted(range(len(costs)), key=costs.__getitem__):
            i = int(neighbours[j])
            if i == nearest or grid.segment_free(self._point(tree.nodes[i]), p):
                return i, costs[j]
        raise AssertionError("unreachable: nearest is always a valid parent")

    @staticmethod
    def _add_node(tree: Tree, p: Point, parent: int, cost: float) -> int:
        i = tree.size
        tree.nodes[i] = p
        tree.cost[i] = cost
        tree.parents.append(parent)
        tree.children.append([])
        tree.children[parent].append(i)
        tree.size += 1
        return i

    def _rewire(self, grid: GridMap, tree: Tree, neighbours: np.ndarray, new: int) -> None:
        """Re-parent neighbours that become cheaper through ``new``."""
        new_p = self._point(tree.nodes[new])
        for i in neighbours:
            i = int(i)
            if i == tree.parents[new]:
                continue
            nb_p = self._point(tree.nodes[i])
            via_new = tree.cost[new] + self._dist(new_p, nb_p)
            if via_new >= tree.cost[i] or not grid.segment_free(new_p, nb_p):
                continue
            tree.children[tree.parents[i]].remove(i)
            tree.parents[i] = new
            tree.children[new].append(i)
            tree.cost[i] = via_new
            tree.rewire_count += 1
            self._update_descendants(tree, i)

    def _update_descendants(self, tree: Tree, root: int) -> None:
        """Recompute the cost of every node below ``root`` from its parent's cost."""
        stack = [root]
        while stack:
            u = stack.pop()
            u_p = self._point(tree.nodes[u])
            for c in tree.children[u]:
                tree.cost[c] = tree.cost[u] + self._dist(u_p, self._point(tree.nodes[c]))
                stack.append(c)
