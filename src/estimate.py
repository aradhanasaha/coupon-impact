"""Campaign 8 estimates, following decisions.md."""
import numpy as np
import pandas as pd

from checks import match_households, table, weekly
from estimators import bootstrap, pair_did

PERIODS = {"campaign weeks": (15, 21), "follow-up": (22, 27), "all 13 weeks": (15, 27)}


def mean_over(y, first, last):
    return y.loc[:, first:last].mean(axis=1).to_numpy()


def naive(con, draws=5000, seed=0):
    """Users minus everyone else, campaign weeks only. Shown because it misleads."""
    f = table(con)
    y, used = mean_over(weekly(con, f.household_id), 15, 21), f.used.to_numpy()
    a, b, rng = y[used], y[~used], np.random.default_rng(seed)
    boot = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(draws)]
    return (a.mean() - b.mean(), *np.percentile(boot, [2.5, 97.5])), len(a)


def cap(y):
    low, high = np.percentile(y.to_numpy(), [1, 99])
    return y.clip(low, high)


def estimate(con):
    """Returns (results table, matched pairs, balance, weekly averages of matched groups)."""
    rows = []

    def add(estimate, outcome, period, triple, n):
        rows.append(dict(campaign=8, group="all", estimate=estimate, outcome=outcome, period=period,
                         value=triple[0], low=triple[1], high=triple[2], n=n))

    triple, n = naive(con)
    add("naive", "spend", "campaign weeks", triple, n)

    def run(rule):
        f = table(con)
        f = f[f[rule]].reset_index(drop=True)
        return f, *match_households(f, f.sent.to_numpy())

    f, left, right, dist, smd = run("clean")
    used = f.used.to_numpy()[left]
    spend = weekly(con, f.household_id)
    outcomes = {"spend": spend, "covered products": weekly(con, f.household_id, "eligible_spend"),
                "spend, capped": cap(spend)}
    for outcome, y in outcomes.items():
        for period, (a, b) in PERIODS.items():
            effect = pair_did(mean_over(y, 1, 14), mean_over(y, a, b), left, right)
            out = bootstrap(effect, used)
            add("ITT", outcome, period, out["itt"], len(left))
            if outcome != "spend, capped" and period == "campaign weeks":
                add("LATE", outcome, period, out["late"], int(used.sum()))

    f2, l2, r2, _, _ = run("clean_earlier")
    y2 = weekly(con, f2.household_id)
    effect = pair_did(mean_over(y2, 1, 14), mean_over(y2, 15, 21), l2, r2)
    add("ITT, earlier campaigns excluded only", "spend", "campaign weeks", bootstrap(effect)["itt"], len(l2))

    ids = f.household_id.to_numpy()
    pairs = pd.DataFrame({"sent_id": ids[left], "twin_id": ids[right], "score_distance": dist, "sent_used": used})
    lines = pd.DataFrame({"sent": spend.to_numpy()[left].mean(0), "twin": spend.to_numpy()[right].mean(0)},
                         index=spend.columns)
    return pd.DataFrame(rows), pairs, smd, lines
