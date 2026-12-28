import numpy as np
import pytest

from profit import break_even, households_per_group, profit_per_household


def test_profit_by_hand():
    # 25% of $2 x 7 weeks = $3.50, less 10% of users x $2, less $0.50
    assert profit_per_household(2.0, 0.1, 0.25, 2.0, 0.5) == pytest.approx(2.80)


def test_average_of_pairs_equals_profit_of_averages():
    effect, used = np.array([4.0, -1.0, 3.0]), np.array([1, 0, 0])
    per_pair = profit_per_household(effect, used, 0.25, 2.0, 0.5)
    assert per_pair.mean() == pytest.approx(profit_per_household(2.0, 1 / 3, 0.25, 2.0, 0.5))


def test_break_even_gives_zero_profit():
    assert profit_per_household(break_even(0.1, 2.0), 0.1, 0.25, 2.0, 0.5) == pytest.approx(0)


def test_sample_size_by_hand():
    # textbook: 2 x (1.96 + 0.84)^2 x sd^2 / gap^2 = 15.7 per group at gap = sd
    assert households_per_group(1, 1) == 16
    assert households_per_group(0.5, 1) == 63
