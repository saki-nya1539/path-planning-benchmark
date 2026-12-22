"""Tests for the PRM planner.

Note on seeds: with the default settings (n_samples=500, k=10) PRM is *probabilistic*
about narrow passages. Over seeds 0-29 it fails on wall_with_gap for 10 seeds and on
random_25pct for 12 seeds (see PR for #5). Seed 0, which the contract tests and the
tests below use, happens to succeed on every scenario. If a change that only alters
the order of sampling (e.g. a different number of rng calls) makes these tests or
tests/test_planner_contract.py fail for "prm", it is most likely an unlucky seed,
not a bug in PRM. Better narrow-passage sampling is tracked separately.
"""

import heapq
import math

import pytest

from pathbench.grid_map import GridMap
from pathbench.metrics import path_length
from pathbench.planners.prm import PRM, Roadmap
from pathbench.scenarios import default_scenarios

SCENARIOS = default_scenarios(seed=0)


def _points(scenario):
    s, g = scenario.start, scenario.goal
    return (float(s[0]), float(s[1])), (float(g[0]), float(g[1]))


def _dijkstra(roadmap: Roadmap) -> float:
    """Shortest START -> GOAL distance on the roadmap, computed independently of PRM."""
    dist = {Roadmap.START: 0.0}
    heap = [(0.0, Roadmap.START)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == Roadmap.GOAL:
            return d
        if d > dist[u]:
            continue
        for v, w in roadmap.adj[u]:
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                heapq.heappush(heap, (d + w, v))
    return math.inf


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_same_seed_gives_same_path(scenario):
    a = PRM().plan(scenario.grid, scenario.start, scenario.goal)
    b = PRM().plan(scenario.grid, scenario.start, scenario.goal)
    assert a.success
    assert a.path == b.path
    assert a.expanded == b.expanded


def test_planner_is_reusable():
    scenario = SCENARIOS[0]
    planner = PRM(seed=3)
    first = planner.plan(scenario.grid, scenario.start, scenario.goal)
    second = planner.plan(scenario.grid, scenario.start, scenario.goal)
    assert first.path == second.path


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_path_is_free_and_shortest_on_roadmap(scenario):
    result = PRM().plan(scenario.grid, scenario.start, scenario.goal)
    assert result.success
    for a, b in zip(result.path, result.path[1:]):
        assert scenario.grid.segment_free(a, b), f"segment {a}->{b} hits an obstacle"

    roadmap = PRM()._build_roadmap(scenario.grid, *_points(scenario))
    assert path_length(result.path) == pytest.approx(_dijkstra(roadmap), abs=1e-9)
    # every step of the path is a roadmap edge
    index = {p: i for i, p in enumerate(roadmap.nodes)}
    edges = set(roadmap.edges)
    for a, b in zip(result.path, result.path[1:]):
        i, j = index[a], index[b]
        assert (min(i, j), max(i, j)) in edges


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_roadmap_edges_are_unique_free_and_symmetric(scenario):
    roadmap = PRM()._build_roadmap(scenario.grid, *_points(scenario))
    assert len(roadmap.edges) == len(set(roadmap.edges)), "duplicate edge"
    for i, j in roadmap.edges:
        assert i < j
        a, b = roadmap.nodes[i], roadmap.nodes[j]
        assert scenario.grid.segment_free(a, b) and scenario.grid.segment_free(b, a)
    # adjacency lists hold exactly the edges, once in each direction
    assert sum(len(n) for n in roadmap.adj) == 2 * len(roadmap.edges)
    for i, neighbours in enumerate(roadmap.adj):
        for j, w in neighbours:
            assert (min(i, j), max(i, j)) in set(roadmap.edges)
            assert w == pytest.approx(math.dist(roadmap.nodes[i], roadmap.nodes[j]))


def test_each_node_tries_at_most_k_neighbours():
    scenario = SCENARIOS[0]  # open map: almost every candidate edge is free
    roadmap = PRM(n_samples=200, k=5)._build_roadmap(scenario.grid, *_points(scenario))
    assert len(roadmap.nodes) == 202
    assert len(roadmap.edges) <= 202 * 5


def test_stats_are_reported():
    scenario = SCENARIOS[0]
    result = PRM().plan(scenario.grid, scenario.start, scenario.goal)
    assert set(result.stats) == {"build_ms", "query_ms", "n_edges"}
    assert result.stats["build_ms"] > 0 and result.stats["query_ms"] >= 0
    roadmap = PRM()._build_roadmap(scenario.grid, *_points(scenario))
    assert result.stats["n_edges"] == len(roadmap.edges)


def test_unreachable_fails_fast_with_stats():
    grid = GridMap.from_strings(["..#..", "..#..", "..#.."])
    result = PRM().plan(grid, (0, 0), (4, 2))
    assert not result.success and result.path == []
    assert result.expanded > 0  # the start's component was searched
    assert set(result.stats) == {"build_ms", "query_ms", "n_edges"}


def test_start_equals_goal():
    grid = GridMap.from_strings(["..."])
    result = PRM().plan(grid, (1, 0), (1, 0))
    assert result.success and result.path == [(1.0, 0.0)]
