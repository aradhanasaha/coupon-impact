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
    assert dollars(r.loc[("naive", "spend", "campaign weeks")].value) in text
    assert dollars(r.loc[("ITT", "spend, capped", "campaign weeks")].value) in text
    assert dollars(r.loc[("ITT, earlier campaigns excluded only", "spend", "campaign weeks")].value) in text


def test_readme_reports_every_failed_check():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    checks = pd.read_csv(ROOT / "results" / "checks.csv")
    assert text.count("**Fail**") == (checks.result == "FAIL").sum()
    assert text.count("| Pass |") == (checks.result == "pass").sum()
