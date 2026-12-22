"""Planners followed by shortcut smoothing, registered as ``<name>+shortcut``."""

from __future__ import annotations

import time

from pathbench.grid_map import Cell, GridMap
from pathbench.metrics import path_length
from pathbench.planners import register
from pathbench.planners.astar import AStar
from pathbench.planners.base import Planner, PlanResult
from pathbench.planners.prm import PRM
from pathbench.planners.rrt import RRT
from pathbench.planners.rrt_star import RRTStar
from pathbench.smoothing import shortcut


class Smoothed(Planner):
    """Runs the wrapped planner, then :func:`~pathbench.smoothing.shortcut` on its path.

    Constructor arguments (``seed`` etc.) go to the wrapped planner unchanged.
    ``expanded`` is the wrapped planner's; ``stats`` keeps the wrapped planner's
    entries and adds ``smooth_ms`` and ``raw_length`` (length before smoothing)
    when a path was found.
    """

    wraps: type[Planner]  # set by smoothed()

    def __init__(self, **kwargs) -> None:
        self.inner = self.wraps(**kwargs)

    def plan(self, grid: GridMap, start: Cell, goal: Cell) -> PlanResult:
        result = self.inner.plan(grid, start, goal)
        if not result.success:
            return result
        t0 = time.perf_counter()
        path = shortcut(result.path, grid)
        smooth_ms = (time.perf_counter() - t0) * 1000
        stats = {**result.stats, "smooth_ms": smooth_ms, "raw_length": path_length(result.path)}
        return PlanResult(True, path, result.expanded, stats)


def smoothed(base: type[Planner]) -> type[Planner]:
    """Create and register the ``<base.name>+shortcut`` planner class."""
    cls = type(
        f"{base.__name__}Shortcut",
        (Smoothed,),
        {"name": f"{base.name}+shortcut", "randomized": base.randomized, "wraps": base},
    )
    return register(cls)


# Imported directly (not looked up in REGISTRY) so this works whatever the import order.
for _base in (AStar, RRT, RRTStar, PRM):
    smoothed(_base)
