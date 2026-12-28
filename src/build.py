"""Build the analysis tables in DuckDB and check their counts against the PRD.

By default nothing after 7 May 2017 is written. `--unlock` adds spend up to
6 August 2017, and only works once decisions.md is committed and unchanged.
"""
import argparse
import subprocess
from pathlib import Path

import duckdb
import pyreadr

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
LOCKED_THROUGH = "2017-05-07"
UNLOCKED_THROUGH = "2017-08-06"
SMALL = ["campaigns", "campaign_descriptions", "coupon_redemptions", "coupons", "products", "demographics"]


def db_path(unlocked):
    return ROOT / "data" / ("full.duckdb" if unlocked else "locked.duckdb")


def assert_decisions_committed():
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)

    committed = git("cat-file", "-e", "HEAD:./decisions.md").returncode == 0
    unchanged = git("diff", "--quiet", "HEAD", "--", "decisions.md").returncode == 0
    if not (committed and unchanged):
        raise SystemExit("Refusing to open post-campaign spend: commit decisions.md first.")


def features(con, first=1, mid=7, last=14):
    sql = (ROOT / "sql" / "household_features.sql").read_text()
    return con.execute(sql, {"first": first, "mid": mid, "last": last}).df()


def load(name, ext="rda"):
    return next(iter(pyreadr.read_r(str(RAW / f"{name}.{ext}")).values()))


def build(unlocked=False):
    if unlocked:
        assert_decisions_committed()
    through = UNLOCKED_THROUGH if unlocked else LOCKED_THROUGH

    raw = load("transactions", "rds")
    # The file stores UTC; the store's calendar is New York time.
    raw["trip_date"] = (
        raw["transaction_timestamp"].dt.tz_localize("UTC").dt.tz_convert("America/New_York")
        .dt.tz_localize(None).dt.normalize()
    )
    path = db_path(unlocked)
    path.unlink(missing_ok=True)
    con = duckdb.connect(str(path))
    con.register("raw", raw)
    con.execute("CREATE TABLE households AS SELECT DISTINCT household_id FROM raw ORDER BY 1")
    con.execute(
        "CREATE TABLE transactions AS SELECT * REPLACE (trip_date::DATE AS trip_date) FROM raw "
        "WHERE trip_date <= $through::DATE", {"through": through})
    for name in SMALL:
        frame = load(name)
        for col in frame.select_dtypes("category"):
            frame[col] = frame[col].astype(str)
        con.register("frame", frame)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM frame")
        con.unregister("frame")
    con.execute((ROOT / "sql" / "household_week.sql").read_text(), {"through": through})
    con.execute((ROOT / "sql" / "campaign_status.sql").read_text())
    con.register("feature_frame", features(con))
    con.execute("CREATE TABLE household_features AS SELECT * FROM feature_frame")
    check(con, len(raw))
    return con


def check(con, n_raw):
    one = lambda q: con.execute(q).fetchone()[0]
    clean = "SELECT count(*) FROM campaign_status WHERE clean AND "
    weeks = one("SELECT count(DISTINCT week_start) FROM household_week")
    checks = [
        ("transactions", n_raw, 1_469_307),
        ("households", one("SELECT count(*) FROM households"), 2_469),
        ("campaign sends", one("SELECT count(*) FROM campaigns"), 6_589),
        ("campaigns", one("SELECT count(*) FROM campaign_descriptions"), 27),
        ("redemptions", one("SELECT count(*) FROM coupon_redemptions"), 2_102),
        ("coupon products", one("SELECT count(*) FROM coupons"), 116_204),
        ("clean, sent", one(clean + "sent"), 462),
        ("clean, not sent", one(clean + "NOT sent"), 1_209),
        ("clean, used", one(clean + "used"), None),
        ("used but not sent", one("SELECT count(*) FROM campaign_status WHERE used AND NOT sent"), 0),
        ("household-week rows", one("SELECT count(*) FROM household_week"), 2_469 * weeks),
    ]
    bad = []
    for name, got, want in checks:
        ok = want is None or got == want
        bad += [] if ok else [name]
        print(f"{name:22}{got:>12,}  {'' if want is None else 'ok' if ok else f'EXPECTED {want:,}'}")
    if bad:
        raise SystemExit("Counts do not match the PRD: " + ", ".join(bad))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--unlock", action="store_true", help="include spend after 7 May 2017")
    build(p.parse_args().unlock).close()
