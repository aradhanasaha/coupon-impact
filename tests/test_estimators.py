import numpy as np
import pytest

from estimators import balance, bootstrap, did, late, match, pair_did


def test_did_by_hand():
    before, after = [10, 20, 10, 20], [15, 27, 12, 21]
    # sent changes: +5, +7; twin changes: +2, +1; mean gap = (3 + 6) / 2
    assert did(before, after, [0, 1], [2, 3]) == 4.5
    assert list(pair_did(before, after, [0, 1], [2, 3])) == [3, 6]


def test_late_by_hand():
    assert late(2.0, 0.25) == 8.0


@pytest.fixture
def groups():
    rng = np.random.default_rng(0)
    sent = rng.random(400) < 0.3
    return rng.normal(sent * 0.8, 1), sent


def test_match_never_reuses_and_respects_limit(groups):
    score, sent = groups
    left, right, dist = match(score, sent, 0.1)
    assert len(left) > 50
    assert len(set(left)) == len(left) and len(set(right)) == len(right)
    assert sent[left].all() and not sent[right].any()
    assert np.allclose(np.abs(score[left] - score[right]), dist)
    assert dist.max() <= 0.1 * score.std(ddof=1)


def test_match_drops_units_without_a_twin():
    left, right, _ = match([0.0, 0.01, 9.0], [True, False, True], 0.1)
    assert list(left) == [0] and list(right) == [1]


def test_balance_zero_for_identical_groups():
    X = np.array([[1.0], [2.0], [1.0], [2.0]])
    assert balance(X, [0, 1], [2, 3])[0] == 0


def test_bootstrap_is_repeatable_and_brackets_estimate():
    d = np.random.default_rng(1).normal(3, 5, 300)
    used = np.arange(300) % 5 == 0
    a, b = bootstrap(d, used, seed=4), bootstrap(d, used, seed=4)
    assert a == b
    est, low, high = a["itt"]
    assert low < est < high
    assert a["late"][0] == pytest.approx(est / 0.2)


def test_known_effect_recovered_under_random_assignment():
    rng, estimates = np.random.default_rng(2), []
    for _ in range(300):
        level = rng.gamma(2, 20, 600)
        before, after = level + rng.normal(0, 5, 600), level + rng.normal(0, 5, 600)
        sent = rng.random(600) < 0.3
        left, right, _ = match(before, sent, 0.1)
        estimates.append(did(before, after + 6 * sent, left, right))
    assert abs(np.mean(estimates) - 6) < 3 * np.std(estimates) / np.sqrt(300)
