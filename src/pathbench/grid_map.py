"""Occupancy grid map shared by every planner.

Conventions
-----------
* ``occupancy[y, x] == True`` means the cell is an obstacle.
* A cell ``(x, y)`` is a square centred on the point ``(x, y)``; it covers
  ``[x - 0.5, x + 0.5) x [y - 0.5, y + 0.5)``.
* Grid planners (A*, Dijkstra) move between cell centres. Sampling planners
  (RRT, RRT*, PRM) work in continuous coordinates and must use
  :meth:`GridMap.segment_free` for collision checks.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

Cell = tuple[int, int]
Point = tuple[float, float]

SQRT2 = float(np.sqrt(2.0))
_MOVES = [
    (1, 0, 1.0),
    (-1, 0, 1.0),
    (0, 1, 1.0),
    (0, -1, 1.0),
    (1, 1, SQRT2),
    (1, -1, SQRT2),
    (-1, 1, SQRT2),
    (-1, -1, SQRT2),
]


@dataclass
class GridMap:
    occupancy: np.ndarray

    def __post_init__(self) -> None:
        self.occupancy = np.asarray(self.occupancy, dtype=bool)
        if self.occupancy.ndim != 2:
            raise ValueError("occupancy must be a 2D array")

    # ------------------------------------------------------------------ basics
    @property
    def width(self) -> int:
        return int(self.occupancy.shape[1])

    @property
    def height(self) -> int:
        return int(self.occupancy.shape[0])

    def in_bounds(self, cell: Cell) -> bool:
        x, y = cell
        return 0 <= x < self.width and 0 <= y < self.height

    def is_free(self, cell: Cell) -> bool:
        return self.in_bounds(cell) and not bool(self.occupancy[cell[1], cell[0]])

    @staticmethod
    def to_cell(p: Point) -> Cell:
        return int(np.floor(p[0] + 0.5)), int(np.floor(p[1] + 0.5))

    def is_free_point(self, p: Point) -> bool:
        return self.is_free(self.to_cell(p))

    # ------------------------------------------------------------- grid moves
    def neighbors(self, cell: Cell, diagonal: bool = True) -> Iterator[tuple[Cell, float]]:
        """Free neighbours of ``cell`` and the move cost.

        Diagonal moves are allowed only when both adjacent orthogonal cells are
        free (no corner cutting), so every move is also ``segment_free``.
        """
        x, y = cell
        for dx, dy, cost in _MOVES if diagonal else _MOVES[:4]:
            nxt = (x + dx, y + dy)
            if not self.is_free(nxt):
                continue
            if dx and dy and not (self.is_free((x + dx, y)) and self.is_free((x, y + dy))):
                continue
            yield nxt, cost

    # -------------------------------------------------------- continuous space
    def segment_free(self, p: Point, q: Point, step: float = 0.1) -> bool:
        """True if the straight segment p-q does not touch an obstacle cell.

        Points are sampled every ``step`` along the segment (both ends included)
        and each one must lie in a free cell inside the map. All points are checked
        at once with numpy, with the same arithmetic as :meth:`to_cell`
        (cell = floor(v + 0.5)), so the result equals checking the points one by one.
        """
        dist = float(np.hypot(q[0] - p[0], q[1] - p[1]))
        n = max(1, int(np.ceil(dist / step)))
        t = np.linspace(0.0, 1.0, n + 1)
        # v + 0.5 for every sample point; the cell index is floor() of these
        fx = p[0] + (q[0] - p[0]) * t + 0.5
        fy = p[1] + (q[1] - p[1]) * t + 0.5
        # t is non-decreasing and floating-point rounding is monotonic, so each of
        # fx, fy is monotonic: its first and last elements bound all the others.
        # floor(v) is in [0, size) exactly when 0 <= v < size, so checking the two
        # ends of the computed arrays decides whether every point is inside the map.
        for f, size in ((fx, self.width), (fy, self.height)):
            if not (0.0 <= f[0] < size and 0.0 <= f[-1] < size):
                return False
        # All values are >= 0 here, where truncation toward zero equals floor().
        return not self.occupancy[fy.astype(np.intp), fx.astype(np.intp)].any()

    def sample_free(self, rng: np.random.Generator) -> Point:
        """Uniformly sample a continuous point inside a free cell."""
        while True:
            p = (
                float(rng.uniform(-0.5, self.width - 0.5)),
                float(rng.uniform(-0.5, self.height - 0.5)),
            )
            if self.is_free_point(p):
                return p

    def reachable(self, start: Cell, goal: Cell) -> bool:
        if not (self.is_free(start) and self.is_free(goal)):
            return False
        seen = {start}
        queue = deque([start])
        while queue:
            c = queue.popleft()
            if c == goal:
                return True
            for n, _ in self.neighbors(c):
                if n not in seen:
                    seen.add(n)
                    queue.append(n)
        return False

    # ------------------------------------------------------------ constructors
    @classmethod
    def from_strings(cls, rows: list[str]) -> GridMap:
        """Build a map from text. ``#`` is an obstacle, anything else is free.

        The first string is the row ``y = 0``.
        """
        return cls(np.array([[ch == "#" for ch in row] for row in rows], dtype=bool))

    @classmethod
    def random(
        cls,
        width: int,
        height: int,
        obstacle_ratio: float,
        seed: int,
        start: Cell,
        goal: Cell,
        max_tries: int = 100,
    ) -> GridMap:
        """Random map in which ``goal`` is guaranteed reachable from ``start``."""
        rng = np.random.default_rng(seed)
        for _ in range(max_tries):
            occ = rng.random((height, width)) < obstacle_ratio
            occ[start[1], start[0]] = False
            occ[goal[1], goal[0]] = False
            grid = cls(occ)
            if grid.reachable(start, goal):
                return grid
        raise RuntimeError("could not generate a solvable map; lower obstacle_ratio")
