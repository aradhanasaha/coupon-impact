"""The locked matching recipe, and the checks run on it."""
import numpy as np
import pandas as pd

from build import features
from estimators import TRAITS, balance, bootstrap, logit, match, pair_did, propensity

MODEL_TRAITS = TRAITS + ["log_spend"]
CALIPER = 0.1


def table(con, first=1, mid=7, last=14):
    """Household features for a window of weeks, with campaign 8 status."""
    status = con.execute("SELECT * FROM campaign_status").df()
    f = features(con, first, mid, last).merge(status, on="household_id")
    f["log_spend"] = np.log1p(f["spend"])
    return f


def weekly(con, ids, column="spend"):
    """Household x week matrix, rows in the order of `ids`."""
    w = con.execute(f"SELECT household_id, week_no, {column} AS y FROM household_week WHERE week_no >= 1").df()
    return w.pivot(index="household_id", columns="week_no", values="y").loc[ids].astype(float)


def match_households(f, sent, caliper=CALIPER):
    score = logit(propensity(f[MODEL_TRAITS], sent))
    left, right, dist = match(score, sent, caliper)
    return left, right, dist, pd.Series(balance(f[MODEL_TRAITS], left, right), MODEL_TRAITS)


def fake_date(con, column="spend"):
    """Match on weeks 1-7, pretend the campaign ran in weeks 8-14."""
    f = table(con, 1, 3, 7).query("clean").reset_index(drop=True)
    y = weekly(con, f.household_id, column)
    left, right, _, smd = match_households(f, f.sent.to_numpy())
    effect = pair_did(y.loc[:, 1:7].mean(axis=1), y.loc[:, 8:14].mean(axis=1), left, right)
    return {"pairs": len(left), "range": bootstrap(effect)["itt"], "max_smd": smd.abs().max()}


def pretrend(y, left, right, last=14):
    """Slope of the weekly sent-minus-twin gap before the campaign, in $ per week per week."""
    gap = y.loc[:, 1:last].to_numpy()[left] - y.loc[:, 1:last].to_numpy()[right]
    x = np.arange(last) - (last - 1) / 2
    return bootstrap(gap @ x / (x @ x))["itt"]


def planted(con, amount, targeted, runs=500, n=350, seed=1):
    """Add a known effect to pretend-sent households drawn from those never sent campaign 8.

    targeted=True draws them with the real odds of being sent, as estimated from weeks 1-7.
    """
    f = table(con, 1, 3, 7).query("clean").reset_index(drop=True)
    p = propensity(f[MODEL_TRAITS], f.sent)
    keep = np.flatnonzero(~f.sent)
    f, odds = f.loc[keep].reset_index(drop=True), (p / (1 - p))[keep]
    y = weekly(con, f.household_id)
    before, after = y.loc[:, 1:7].mean(axis=1).to_numpy(), y.loc[:, 8:14].mean(axis=1).to_numpy()
    rng, rows = np.random.default_rng(seed), []
    for run in range(runs):
        fake = np.zeros(len(f), bool)
        fake[rng.choice(len(f), n, replace=False, p=odds / odds.sum() if targeted else None)] = True
        left, right, _, smd = match_households(f, fake)
        effect = pair_did(before, after + amount * fake, left, right)
        est, low, high = bootstrap(effect, draws=1000, seed=run)["itt"]
        rows.append((est, low, high, len(left), smd.abs().max()))
    r = pd.DataFrame(rows, columns=["est", "low", "high", "pairs", "max_smd"])
    return {
        "planted": amount, "mean": r.est.mean(), "mc_se": r.est.std() / np.sqrt(runs), "sd": r.est.std(),
        "coverage": ((r.low <= amount) & (r.high >= amount)).mean(), "pairs": r.pairs.mean(),
    }


# recipe: (weeks to match on, last week of their earlier half, weeks to measure)
PLACEBO_RECIPES = {"main": ((1, 14), 7, (15, 21)), "fake date": ((1, 7), 3, (8, 14))}


def placebo(con, recipe, runs=500, n=250, seed=1):
    """Run a recipe on clean households never sent campaign 8, so the true effect is $0.

    Pretend-sent households are drawn by their odds of being sent given weeks 1-14, which
    copies a store that saw all 14 weeks. The same seed gives both recipes the same draws.
    """
    (first, last), mid, (start, end) = PLACEBO_RECIPES[recipe]
    everyone = table(con).query("clean").reset_index(drop=True)
    p = propensity(everyone[MODEL_TRAITS], everyone.sent)
    keep = np.flatnonzero(~everyone.sent)
    odds = (p / (1 - p))[keep]
    ids = everyone.household_id.loc[keep]
    f = table(con, first, mid, last).set_index("household_id").loc[ids].reset_index()
    y = weekly(con, ids)
    before = y.loc[:, first:last].mean(axis=1).to_numpy()
    after = y.loc[:, start:end].mean(axis=1).to_numpy()
    rng, estimates = np.random.default_rng(seed), []
    for _ in range(runs):
        fake = np.zeros(len(f), bool)
        fake[rng.choice(len(f), n, replace=False, p=odds / odds.sum())] = True
        left, right, _, _ = match_households(f, fake)
        estimates.append(pair_did(before, after, left, right).mean())
    return {"mean": np.mean(estimates), "mc_se": np.std(estimates, ddof=1) / np.sqrt(runs), "runs": runs}
