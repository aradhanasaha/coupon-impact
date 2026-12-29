"""Rebuild every table, number, chart and notebook: python run.py"""
import json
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
import memo
import profit
from estimate import estimate, mean_over
from estimators import pair_did

OUT = ROOT / "results"


def build_tables(unlocked):
    build.build(unlocked).close()


def connect(unlocked):
    return duckdb.connect(str(build.db_path(unlocked)), read_only=True)


def planted(targeted):
    return checks.planted(connect(False), 6.0, targeted)


def placebo(recipe):
    return checks.placebo(connect(True), recipe)


def before_checks():
    con = connect(False)
    f = checks.table(con).query("clean").reset_index(drop=True)
    left, right, _, smd = checks.match_households(f, f.sent.to_numpy())
    return {"sent": int(f.sent.sum()), "pairs": len(left), "smd": smd.abs().max(),
            "slope": checks.pretrend(checks.weekly(con, f.household_id), left, right),
            "fake": checks.fake_date(con)}


def campaign():
    return estimate(connect(True))


def money_side():
    """Profit scenarios, their inputs, and test sizes, on the same matched pairs."""
    con = connect(True)
    f = checks.table(con).query("clean").reset_index(drop=True)
    left, right, _, _ = checks.match_households(f, f.sent.to_numpy())
    y = checks.weekly(con, f.household_id)
    effect = pair_did(mean_over(y, 1, 14), mean_over(y, 15, 21), left, right)
    used = f.used.to_numpy()[left].astype(float)
    costs = profit.discounts(con)
    even = profit.break_even(used.mean(), costs.loc["base", "platform"])
    sent = f[f.sent]
    inputs = {
        "margin": profit.BASE_MARGIN, "send_cost": profit.BASE_SEND, "share_used": used.mean(),
        "store_discount": costs.loc["base", "store"], "platform_discount": costs.loc["base", "platform"],
        "break_even": even, "traced_users": int(costs.traced_users.iloc[0]), "users": int(costs.users.iloc[0]),
        "clean_sent": len(sent), "unmatched": len(sent) - len(left),
        "matched_spend": sent.spend.loc[left].mean(), "unmatched_spend": sent.spend.drop(left).mean(),
        "change_sd": profit.change_sd(con),
    }
    return profit.scenarios(effect, used, costs), costs, inputs, profit.sizes(inputs["change_sd"], even)


def spans_zero(t):
    return bool(t[1] <= 0 <= t[2])


def text(t):
    return f"{charts.money(t[0])} ({charts.money(t[1])} to {charts.money(t[2])})"


def check_table(b, plants, placebos, results):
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
    rows = [(n, "pass" if ok else "FAIL", d) for n, ok, d in rows]
    # No pass rule: trial numbers were seen before this check was written.
    info = [(f"No real effect, {recipe.replace(' ', '-')} recipe", "info",
             f"{charts.money(p['mean'])} found, truth is $0 (simulation error ${p['mc_se']:.2f}, {p['runs']} runs)")
            for recipe, p in placebos.items()]
    return pd.DataFrame(rows + info, columns=["check", "result", "detail"])


def notebook(name):
    subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
                    "--log-level=ERROR", str(ROOT / "notebooks" / name)], check=True)


def main():
    OUT.mkdir(exist_ok=True)
    download.main()
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(build_tables, [False, True]))
        jobs = [pool.submit(planted, False), pool.submit(planted, True), pool.submit(before_checks),
                pool.submit(campaign), pool.submit(money_side)]
        placebo_jobs = {recipe: pool.submit(placebo, recipe) for recipe in checks.PLACEBO_RECIPES}
        random, targeted, before, (results, pairs, _, lines), (cases, costs, inputs, sizes) = [
            j.result() for j in jobs]
        placebos = {recipe: j.result() for recipe, j in placebo_jobs.items()}

    results.round(4).to_csv(OUT / "results.csv", index=False)
    pairs.round(6).to_csv(OUT / "matched_pairs.csv", index=False)
    lines.round(4).to_csv(OUT / "weekly.csv")
    table = check_table(before, [random, targeted], placebos, results)
    table.to_csv(OUT / "checks.csv", index=False)

    cases.round(4).to_csv(OUT / "profit.csv", index=False)
    costs.round(4).to_csv(OUT / "discount_cost.csv")
    sizes.round(4).to_csv(OUT / "test_size.csv", index=False)
    inputs = {k: round(float(v), 4) if isinstance(v, float) else v for k, v in inputs.items()}
    (OUT / "profit_inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")

    row = lambda i: tuple(results.loc[i, ["value", "low", "high"]])
    charts.answer([("Users vs everyone else", *row(0)), ("Sent vs matched twin", *row(1)),
                   ("Fake date (truth is $0)", *before["fake"]["range"])]).savefig(OUT / "answer.png")
    charts.weekly_lines(lines).savefig(OUT / "weekly.png")
    charts.targeting(checks.table(connect(False))).savefig(OUT / "targeting.png")
    base = cases.query("send_cost == 0.5 and view == 'platform' and discount_case == 'base'")
    charts.profit_by_margin(base).savefig(OUT / "profit.png")
    memo.write()
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(notebook, ["01_explore.ipynb", "02_estimate.ipynb", "03_decision.ipynb"]))
    print(results.round(2).to_string(), table.to_string(), sep="\n\n")


if __name__ == "__main__":
    main()
