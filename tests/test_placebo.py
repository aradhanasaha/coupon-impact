import duckdb
import numpy as np
import pandas as pd
import pytest

from checks import placebo


def make_con(sent_bonus=0.0):
    """500 households whose spending shifts for good in week 8; the shift decides who is sent."""
    rng = np.random.default_rng(0)
    n, weeks = 500, np.arange(1, 22)
    shift = rng.normal(0, 10, n)
    spend = 50 + rng.normal(0, 5, (n, 1)) + shift[:, None] * (weeks >= 8) + rng.normal(0, 3, (n, 21))
    sent = rng.random(n) < 1 / (1 + np.exp(1 - shift / 10))
    spend[np.ix_(sent, weeks >= 15)] += sent_bonus
    ids = [f"h{i:03}" for i in range(n)]
    hw = pd.DataFrame({
        "household_id": np.repeat(ids, 21), "week_no": np.tile(weeks, n), "spend": spend.ravel(),
        "trips": rng.integers(0, 4, n * 21),
        "last_trip": np.tile(pd.Timestamp("2017-01-30") + pd.to_timedelta(weeks * 7 - 1, unit="D"), n)
        - pd.to_timedelta(rng.integers(0, 7, n * 21), unit="D"),
    })
    status = pd.DataFrame({"household_id": ids, "sent": sent, "used": False, "clean": True})
    con = duckdb.connect()
    con.register("hw", hw)
    con.register("st", status)
    con.execute("CREATE TABLE household_week AS SELECT * REPLACE (last_trip::DATE AS last_trip) FROM hw")
    con.execute("CREATE TABLE campaign_status AS SELECT * FROM st")
    return con


def test_main_recipe_near_zero_while_fake_date_recipe_is_not():
    con = make_con()
    main, fake = placebo(con, "main", runs=30, n=60), placebo(con, "fake date", runs=30, n=60)
    assert abs(main["mean"]) < 1
    assert fake["mean"] > 3


def test_placebo_is_repeatable_and_ignores_households_really_sent():
    plain = placebo(make_con(), "main", runs=5, n=60)
    assert plain == placebo(make_con(), "main", runs=5, n=60)
    assert plain["mean"] == pytest.approx(placebo(make_con(sent_bonus=1000), "main", runs=5, n=60)["mean"])
