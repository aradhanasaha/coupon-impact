"""Profit scenarios and the size of a random test. Assumptions are listed in decisions.md."""
import numpy as np
import pandas as pd

from checks import table, weekly
from estimators import bootstrap

MARGINS, SEND_COSTS = [0.10, 0.15, 0.25, 0.35], [0.0, 0.5, 1.0]
BASE_MARGIN, BASE_SEND = 0.25, 0.5
WEEKS = 7


def discounts(con):
    """Average campaign 8 discount per user, by who pays, with low and high cases.

    base: average over users whose discounts can be traced, applied to every user
    low:  untraced users cost nothing
    high: every coupon discount a user got on days they redeemed, whatever the campaign
    """
    traced = """
        SELECT household_id, sum(coupon_disc) AS maker, sum(coupon_match_disc) AS store
        FROM (
            SELECT DISTINCT t.household_id, t.basket_id, t.product_id, t.coupon_disc, t.coupon_match_disc
            FROM coupon_redemptions r
            JOIN coupons c USING (campaign_id, coupon_upc)
            JOIN transactions t ON t.household_id = r.household_id AND t.product_id = c.product_id
                AND t.trip_date = r.redemption_date::DATE
            WHERE r.campaign_id = '8' AND t.coupon_disc > 0
        ) GROUP BY 1"""
    any_coupon = """
        SELECT d.household_id, coalesce(sum(t.coupon_disc), 0) AS maker, coalesce(sum(t.coupon_match_disc), 0) AS store
        FROM (SELECT DISTINCT household_id, redemption_date::DATE AS day FROM coupon_redemptions
              WHERE campaign_id = '8') d
        LEFT JOIN transactions t ON t.household_id = d.household_id AND t.trip_date = d.day
        GROUP BY 1"""
    a, b = con.execute(traced).df(), con.execute(any_coupon).df()
    cases = {"low": a[["maker", "store"]].sum() / len(b), "base": a[["maker", "store"]].mean(),
             "high": b[["maker", "store"]].mean()}
    rows = [dict(case=k, store=v["store"], platform=v["maker"] + v["store"], traced_users=len(a), users=len(b))
            for k, v in cases.items()]
    return pd.DataFrame(rows).set_index("case")


def profit_per_household(effect, used, margin, discount, send_cost, weeks=WEEKS):
    """m x weekly effect x weeks - p x d - k. Works on averages or on one value per pair."""
    return margin * weeks * effect - used * discount - send_cost


def scenarios(effect, used, costs):
    """Every margin, sending cost, view and discount case. Effect and usage are resampled together."""
    rows = []
    for margin in MARGINS:
        for send in SEND_COSTS:
            for view in ["store", "platform"]:
                for case in costs.index:
                    value, low, high = bootstrap(
                        profit_per_household(effect, used, margin, costs.loc[case, view], send))["itt"]
                    verdict = "send again" if low > 0 else "stop" if high < 0 else "not settled"
                    rows.append(dict(margin=margin, send_cost=send, view=view, discount_case=case,
                                     profit=value, low=low, high=high, verdict=verdict))
    return pd.DataFrame(rows)


def break_even(share_used, discount, margin=BASE_MARGIN, send_cost=BASE_SEND):
    """Weekly extra spend per household sent at which profit is zero."""
    return (share_used * discount + send_cost) / (margin * WEEKS)


def households_per_group(gap, sd):
    """Two equal groups, 5% two-sided test, 80% power."""
    return int(np.ceil(2 * ((1.959964 + 0.841621) * sd / gap) ** 2))


def change_sd(con):
    """Spread of the before-to-campaign change in weekly spend, across all households sent campaign 8."""
    f = table(con).query("sent")
    y = weekly(con, f.household_id)
    return (y.loc[:, 15:21].mean(axis=1) - y.loc[:, 1:14].mean(axis=1)).std()


def sizes(sd, even):
    rows = [dict(question="Any extra spend, if the true effect is $1", gap=1.0)]
    rows += [dict(question=f"A profit, if the true effect is ${e}", gap=e - even) for e in (1, 2, 3)]
    return pd.DataFrame(rows).assign(households_per_group=lambda d: [households_per_group(g, sd) for g in d.gap])
