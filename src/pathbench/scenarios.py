"""Standard maps used by the benchmark, so every planner sees the same problems."""

from __future__ import annotations

from dataclasses import dataclass

from pathbench.grid_map import Cell, GridMap


@dataclass(frozen=True)
class Scenario:
    name: str
    grid: GridMap
    start: Cell
    goal: Cell


def _wall_with_gap(size: int = 30) -> GridMap:
    rows = []
    for y in range(size):
        row = ["."] * size
        if y != size - 4:
            row[size // 2] = "#"
        rows.append("".join(row))
    return GridMap.from_strings(rows)


def _corridors(size: int = 30) -> GridMap:
    rows = [["."] * size for _ in range(size)]
    for i, x in enumerate(range(6, size - 3, 6)):
        gap_low = i % 2 == 0
        for y in range(size):
            if (gap_low and y > 2) or (not gap_low and y < size - 3):
                rows[y][x] = "#"
    return GridMap.from_strings(["".join(r) for r in rows])


def default_scenarios(seed: int = 0) -> list[Scenario]:
    size = 30
    start, goal = (1, 1), (size - 2, size - 2)
    return [
        Scenario("open", GridMap.from_strings(["." * size] * size), start, goal),
        Scenario("wall_with_gap", _wall_with_gap(size), start, goal),
        Scenario("corridors", _corridors(size), start, goal),
        Scenario(
            "random_25pct",
            GridMap.random(size, size, 0.25, seed=seed, start=start, goal=goal),
            start,
            goal,
        ),
    ]
