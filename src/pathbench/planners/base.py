"""Common interface that every planner implements."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from pathbench.grid_map import Cell, GridMap, Point


@dataclass
class PlanResult:
    success: bool
    path: list[Point] = field(default_factory=list)  # start ... goal, empty on failure
    expanded: int = 0  # nodes expanded (graph search) or samples drawn (sampling)
    stats: dict[str, float] = field(default_factory=dict)  # optional extra measurements


class Planner(ABC):
    """Base class. Subclasses set ``name`` and implement :meth:`plan`.

    Contract (checked by ``tests/test_planner_contract.py``):
    * on success ``path[0] == start`` and ``path[-1] == goal`` (as points)
    * every consecutive pair of points is ``grid.segment_free``
    * if the goal is unreachable, return ``PlanResult(success=False)``
    * sampling planners take a ``seed`` so results are reproducible
    """

    name: str = "base"
    # True if results depend on a ``seed`` constructor argument (sampling planners).
    # The benchmark passes a different seed per trial only to these planners.
    randomized: bool = False

    @abstractmethod
    def plan(self, grid: GridMap, start: Cell, goal: Cell) -> PlanResult: ...
