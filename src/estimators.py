"""Matching, difference-in-differences, effect per user, and bootstrap ranges."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

TRAITS = ["spend", "trips", "active_weeks", "trend", "days_since"]


def propensity(X, sent):
    """Chance of being sent the campaign, from a logistic regression on scaled traits."""
    model = make_pipeline(StandardScaler(), LogisticRegression(alpha=0, max_iter=1000))
    return model.fit(X, sent).predict_proba(X)[:, 1]


def logit(p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p))


def match(score, sent, caliper_sd=0.2):
    """Pair each sent unit with its nearest unused unsent unit.

    Goes from the highest score down, since those have the fewest candidates.
    Returns (sent positions, twin positions, distances). Unmatched units are dropped.
    """
    score, sent = np.asarray(score, float), np.asarray(sent, bool)
    limit = caliper_sd * score.std(ddof=1)
    treated, pool = np.flatnonzero(sent), np.flatnonzero(~sent)
    treated = treated[np.argsort(-score[treated], kind="stable")]
    pool_score = score[pool].copy()
    left, right, dist = [], [], []
    for i in treated:
        gap = np.abs(pool_score - score[i])
        j = gap.argmin()
        if gap[j] <= limit:
            left.append(i), right.append(pool[j]), dist.append(gap[j])
            pool_score[j] = np.inf  # each twin is used once
    return np.array(left, int), np.array(right, int), np.array(dist)


def balance(X, left, right):
    """Standardised mean difference per trait, scaled by the pooled spread of the matched groups."""
    a, b = np.asarray(X, float)[left], np.asarray(X, float)[right]
    return (a.mean(0) - b.mean(0)) / np.sqrt((a.var(0, ddof=1) + b.var(0, ddof=1)) / 2)


def pair_did(before, after, left, right):
    """Per-pair change in the sent household minus change in its twin."""
    change = np.asarray(after, float) - np.asarray(before, float)
    return change[left] - change[right]


def did(before, after, left, right):
    return pair_did(before, after, left, right).mean()


def late(itt, share_used):
    return itt / share_used


def bootstrap(pair_effects, used=None, draws=5000, seed=0):
    """95% ranges from resampling matched pairs. With `used`, also returns the effect per user."""
    d = np.asarray(pair_effects, float)
    pick = np.random.default_rng(seed).integers(0, len(d), (draws, len(d)))
    means = d[pick].mean(1)
    out = {"itt": (d.mean(), *np.percentile(means, [2.5, 97.5]))}
    if used is not None:
        u = np.asarray(used, float)
        out["late"] = (late(d.mean(), u.mean()), *np.percentile(late(means, u[pick].mean(1)), [2.5, 97.5]))
    return out
