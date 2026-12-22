"""Planner registry.

To add an algorithm: create ``planners/<name>.py`` with a ``Planner`` subclass,
decorate it with ``@register``, and import the module at the bottom of this file.
It is then picked up automatically by the contract tests and the benchmark.
"""

from __future__ import annotations

from pathbench.planners.base import Planner, PlanResult

REGISTRY: dict[str, type[Planner]] = {}


def register(cls: type[Planner]) -> type[Planner]:
    if cls.name in REGISTRY:
        raise ValueError(f"planner {cls.name!r} is already registered")
    REGISTRY[cls.name] = cls
    return cls


def available() -> list[str]:
    return sorted(REGISTRY)


def create(name: str, **kwargs) -> Planner:
    return REGISTRY[name](**kwargs)


__all__ = ["Planner", "PlanResult", "REGISTRY", "register", "available", "create"]

# --- planner modules (each new algorithm adds one import line here) ---
import pathbench.planners.astar  # noqa: E402,F401
import pathbench.planners.dijkstra  # noqa: E402,F401
import pathbench.planners.prm  # noqa: E402,F401
import pathbench.planners.rrt  # noqa: E402,F401
import pathbench.planners.rrt_star  # noqa: E402,F401
import pathbench.planners.smoothed  # noqa: E402,F401
