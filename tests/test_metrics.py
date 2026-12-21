import math

import pytest

from pathbench.metrics import max_turn, path_length, total_turning


def test_length():
    assert path_length([(0, 0), (3, 4)]) == pytest.approx(5.0)
    assert path_length([(0, 0)]) == 0.0
    assert path_length([]) == 0.0


def test_straight_path_has_no_turning():
    assert total_turning([(0, 0), (1, 0), (2, 0), (5, 0)]) == 0.0


def test_right_angle():
    path = [(0, 0), (1, 0), (1, 1)]
    assert total_turning(path) == pytest.approx(math.pi / 2)
    assert max_turn(path) == pytest.approx(math.pi / 2)


def test_zigzag_accumulates():
    path = [(0, 0), (1, 1), (2, 0), (3, 1)]
    assert total_turning(path) == pytest.approx(math.pi)
