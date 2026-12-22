"""Dijkstra's algorithm on the 8-connected grid."""

from __future__ import annotations

from pathbench.grid_map import Cell
from pathbench.planners import register
from pathbench.planners.astar import AStar


@register
class Dijkstra(AStar):
    """A* with a zero heuristic: expands nodes in order of cost from the start.

    Finds the same optimal path length as A*, but without goal guidance it
    usually expands more nodes.
    """

    name = "dijkstra"

    def __init__(self) -> None:
        super().__init__(heuristic_weight=0.0)

    def heuristic(self, a: Cell, b: Cell) -> float:
        return 0.0
