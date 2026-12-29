"""The README's numbers must match the generated results."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def dollars(v):
    return f"{'-' if v < 0 else ''}${abs(v):.2f}"


def test_readme_matches_results():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    r = pd.read_csv(ROOT / "results" / "results.csv").set_index(["estimate", "outcome", "period"])
    for key in [("ITT", "spend", "campaign weeks"), ("ITT", "spend", "follow-up"),
                ("ITT", "covered products", "campaign weeks"), ("LATE", "spend", "campaign weeks")]:
        row = r.loc[key]
        assert f"| {dollars(row.value)} | {dollars(row.low)} to {dollars(row.high)} |" in text, key
    main, covered = r.loc[("ITT", "spend", "campaign weeks")], r.loc[("ITT", "covered products", "campaign weeks")]
    assert f"Of the {dollars(main.value)}, only {dollars(covered.value)} came from" in text
    assert dollars(r.loc[("naive", "spend", "campaign weeks")].value) in text
    assert dollars(r.loc[("ITT", "spend, capped", "campaign weeks")].value) in text
    assert dollars(r.loc[("ITT, earlier campaigns excluded only", "spend", "campaign weeks")].value) in text


def test_readme_reports_every_failed_check():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    checks = pd.read_csv(ROOT / "results" / "checks.csv")
    assert text.count("**Fail**") == (checks.result == "FAIL").sum()
    assert text.count("| Pass |") == (checks.result == "pass").sum()
    assert text.count("| Info |") == (checks.result == "info").sum()
    for row in checks[checks.result == "info"].itertuples():
        found = row.detail.split(" ")[0].lstrip("+")
        assert f"| {row.check} | Info | Finds {found} where the truth is $0 |" in text, row.check
    fake = checks.set_index("check").detail["Fake campaign date"].split(" ")[0].lstrip("+")
    assert f"| Fake campaign date | **Fail** | Finds {fake} a week" in text


def test_readme_profit_matches_results():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    s = pd.read_csv(ROOT / "results" / "profit.csv")
    base = s[(s.margin == 0.25) & (s.send_cost == 0.5) & (s.discount_case == "base")]
    assert len(base) == 2
    for row in base.itertuples():
        assert f"| {dollars(row.profit)} | {dollars(row.low)} to {dollars(row.high)} |" in text, row.view
    assert f"All {(s.verdict == 'not settled').sum()} combinations" in text
    size = pd.read_csv(ROOT / "results" / "test_size.csv").households_per_group[1]
    assert f"about {round(size, -2):,} households" in text
