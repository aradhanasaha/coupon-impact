"""Rebuild every table, number, chart and notebook: python run.py"""
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import duckdb
import matplotlib

matplotlib.use("Agg")
import pandas as pd

import build
import charts
import checks
import download
from estimate import estimate

OUT = ROOT / "results"


def build_tables(unlocked):
    build.build(unlocked).close()


def connect(unlocked):
    return duckdb.connect(str(build.db_path(unlocked)), read_only=True)


def planted(targeted):
    return checks.planted(connect(False), 6.0, targeted)


def before_checks():
    con = connect(False)
    f = checks.table(con).query("clean").reset_index(drop=True)
    left, right, _, smd = checks.match_households(f, f.sent.to_numpy())
    return {"sent": int(f.sent.sum()), "pairs": len(left), "smd": smd.abs().max(),
            "slope": checks.pretrend(checks.weekly(con, f.household_id), left, right),
            "fake": checks.fake_date(con)}


def campaign():
    return estimate(connect(True))


def spans_zero(t):
    return bool(t[1] <= 0 <= t[2])


def text(t):
    return f"{charts.money(t[0])} ({charts.money(t[1])} to {charts.money(t[2])})"


def check_table(b, plants, results):
    def pick(name, outcome):
        r = results[(results.estimate == name) & (results.outcome == outcome) & (results.period == "campaign weeks")]
        return tuple(r[["value", "low", "high"]].iloc[0])

    main, capped = pick("ITT", "spend"), pick("ITT", "spend, capped")
    earlier = pick("ITT, earlier campaigns excluded only", "spend")
    rows = [
        ("Overlap", b["pairs"] > b["sent"] / 2, f"{b['pairs']} of {b['sent']} sent households have a twin"),
        ("Balance", b["smd"] <= 0.1, f"worst trait {b['smd']:.3f} standard deviations apart"),
        ("Parallel trends", spans_zero(b["slope"]), f"gap changes by {text(b['slope'])} each week"),
        ("Fake campaign date", spans_zero(b["fake"]["range"]), text(b["fake"]["range"])),
    ]
    for label, p in zip(["random groups", "realistic targeting"], plants):
        rows.append((f"Planted effect, {label}", abs(p["mean"] - p["planted"]) <= 2 * p["mc_se"],
                     f"${p['planted']:.2f} planted, ${p['mean']:.2f} found (simulation error ${p['mc_se']:.2f}, "
                     f"range covered the truth {p['coverage']:.0%} of the time)"))
    rows += [
        ("Outliers", spans_zero(capped) == spans_zero(main), text(capped)),
        ("Clean rule", spans_zero(earlier) == spans_zero(main), text(earlier)),
    ]
    return pd.DataFrame([(n, "pass" if ok else "FAIL", d) for n, ok, d in rows], columns=["check", "result", "detail"])


def notebook(name):
    subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
                    "--log-level=ERROR", str(ROOT / "notebooks" / name)], check=True)


def main():
    OUT.mkdir(exist_ok=True)
    download.main()
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(build_tables, [False, True]))
        jobs = [pool.submit(planted, False), pool.submit(planted, True), pool.submit(before_checks),
                pool.submit(campaign)]
        random, targeted, before, (results, pairs, _, lines) = [j.result() for j in jobs]

    results.round(4).to_csv(OUT / "results.csv", index=False)
    pairs.round(6).to_csv(OUT / "matched_pairs.csv", index=False)
    lines.round(4).to_csv(OUT / "weekly.csv")
    table = check_table(before, [random, targeted], results)
    table.to_csv(OUT / "checks.csv", index=False)

    row = lambda i: tuple(results.loc[i, ["value", "low", "high"]])
    charts.answer([("Users vs everyone else", *row(0)), ("Sent vs matched twin", *row(1)),
                   ("Fake date (truth is $0)", *before["fake"]["range"])]).savefig(OUT / "answer.png")
    charts.weekly_lines(lines).savefig(OUT / "weekly.png")
    charts.targeting(checks.table(connect(False))).savefig(OUT / "targeting.png")
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(notebook, ["01_explore.ipynb", "02_estimate.ipynb"]))
    print(results.round(2).to_string(), table.to_string(), sep="\n\n")


if __name__ == "__main__":
    main()
