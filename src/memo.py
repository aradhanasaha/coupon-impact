"""Write memo.pdf. Every number comes from the results files."""
import contextlib
import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
INK, MUTED, RULE = colors.HexColor("#191919"), colors.HexColor("#666666"), colors.HexColor("#d9d9d9")
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK, spaceAfter=6)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=12, textColor=MUTED)
TITLE = ParagraphStyle("title", parent=BODY, fontName="Helvetica-Bold", fontSize=18, leading=22, spaceAfter=3)
HEAD = ParagraphStyle("head", parent=BODY, fontName="Helvetica-Bold", fontSize=12, leading=15, spaceBefore=8, spaceAfter=4)
LEAD = ParagraphStyle("lead", parent=BODY, fontSize=11.5, leading=16.5, spaceBefore=6, spaceAfter=8)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=9, leading=12, spaceAfter=0)


def usd(v):
    return f"{'-' if v < 0 else ''}${abs(v):,.2f}"


def span(row, value="value"):
    return f"{usd(row[value])} ({usd(row['low'])} to {usd(row['high'])})"


def grid(rows, widths):
    cells = [[Paragraph(f"<b>{c}</b>" if i == 0 else c, CELL) for c in row] for i, row in enumerate(rows)]
    t = Table(cells, colWidths=[w * mm for w in widths], hAlign="LEFT")
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def picture(name, width):
    img = Image(f"results/{name}")  # relative, so the PDF is the same on every machine
    img.drawHeight, img.drawWidth = img.imageHeight * width * mm / img.imageWidth, width * mm
    img.hAlign = "LEFT"
    return img


def write():
    with contextlib.chdir(ROOT):
        _write()


def _write():
    r = pd.read_csv(OUT / "results.csv").set_index(["estimate", "outcome", "period"])
    checks = pd.read_csv(OUT / "checks.csv").set_index("check")
    s = pd.read_csv(OUT / "profit.csv")
    size = pd.read_csv(OUT / "test_size.csv")
    k = json.loads((OUT / "profit_inputs.json").read_text())
    itt, naive = r.loc[("ITT", "spend", "campaign weeks")], r.loc[("naive", "spend", "campaign weeks")]
    base = s[(s.margin == 0.25) & (s.send_cost == 0.5)].set_index(["view", "discount_case"])
    store, platform = base.loc[("store", "base")], base.loc[("platform", "base")]
    unsettled = (s.verdict == "not settled").sum()
    assert unsettled == len(s) and itt.low < 0 < itt.high, "The memo's wording no longer fits the results"
    n = [f"{round(v, -2):,}" for v in size.households_per_group]
    mail = round(size.households_per_group[1] * (0.5 + k["share_used"] * k["platform_discount"]), -3)

    def found(check):
        return checks.loc[check, "detail"].split(" ")[0].lstrip("+")

    covered = r.loc[("ITT", "covered products", "campaign weeks")]
    P = lambda text, style=BODY: Paragraph(text, style)
    story = [
        P("Should we send the coupon campaign again?", TITLE),
        P("Decision memo, 29 December 2026. Based on campaign 8, sent by a US grocery store from 8 May to 25 June 2017.", SMALL),
        P(f"<b>Do not send it widely yet. Run a random test first.</b> Our best estimate is a profit of "
          f"{usd(platform.profit)} per household sent, but the plausible range runs from a loss of "
          f"{usd(-platform.low)} to a profit of {usd(platform.high)}. One of our checks also failed, though "
          "it was probably unfair.", LEAD),
        P("Coupon users were already better customers", HEAD),
        P(f"Households that used a coupon spent {usd(naive.value)} a week more than everyone else. That comparison "
          "misleads, because the store sent coupons to customers who already spent more. We instead paired "
          f"{int(itt.n)} households sent the campaign with similar households that were not, and compared how their "
          f"spending changed. The gap falls to <b>{usd(itt.value)} a week</b>, and it could be zero."),
        picture("answer.png", 160),
        P("The last row is a check that failed. We pretended the campaign began seven weeks early, when the right answer "
          f"is zero, and still found {found('Fake campaign date')} a week. The check was probably unfair: the store likely "
          "chose households after seeing the weeks it tests. Page 2 explains.", SMALL),
        P("Does it pay?", HEAD),
        P(f"It is not clear. We assume a 25% margin and $0.50 to reach each household. "
          f"About {k['share_used']:.0%} of the matched households used a coupon, each receiving about "
          f"{usd(k['platform_discount'])} off. On those figures the campaign breaks even at "
          f"<b>{usd(k['break_even'])} of extra spend a week</b> per household sent. "
          "The result is too uncertain to say whether it cleared that bar."),
        picture("profit.png", 160),
        P("Sending cost $0.50 per household, with the sender paying the full discount.", SMALL),
        grid([["Who pays the discount", "Cost per user", "Profit per household sent (95% range)"],
              ["Store pays only its own match", usd(k["store_discount"]), span(store, "profit")],
              ["Platform pays all of it", usd(k["platform_discount"]), span(platform, "profit")]], [60, 30, 80]),
        Spacer(1, 6),
        P(f"We tried {len(s)} combinations of margin, sending cost, discount cost and who pays. "
          "All of them could be a profit or a loss."),
        P("Who should get the next one?", HEAD),
        P("We cannot say yet. We did not compare customer groups, because smaller groups would be less certain still "
          "and could be affected by hidden targeting too. The test below can answer this if customer groups are set in advance."),
        P("What could make this wrong", HEAD),
        P("<b>The failed check.</b> It matched households on weeks 1 to 7 and tested them on weeks 8 to 14. The store "
          "probably chose households after seeing weeks 8 to 14, so some were picked for the very spending being tested. "
          "We then tried both methods on households that were never sent the campaign, where the true effect is zero. "
          f"Our main method found {found('No real effect, main recipe')} a week, close to zero. The failed check's method "
          f"found {found('No real effect, fake-date recipe')}."),
        P("<b>Hidden targeting.</b> That only covers traits we can see. The store may have used something else to choose "
          "households, and we have not confirmed how it chose."),
        P(f"<b>Little of the gain is on coupon products.</b> Of the {usd(itt.value)} a week, only {usd(covered.value)} came "
          "from products the coupons covered."),
        P(f"<b>Missing best customers.</b> {k['unmatched']} of {k['clean_sent']} households had no good match. They spent "
          f"{usd(k['unmatched_spend'])} a week before the campaign, against {usd(k['matched_spend'])} for those matched, "
          "so this says little about the heaviest shoppers."),
        P(f"<b>Assumed costs.</b> The margin and sending cost are assumptions, not store figures. Discounts could be "
          f"traced for only {k['traced_users']} of {k['users']} coupon users."),
        P("Next step: a random test", HEAD),
        P("Choose at random who is sent the campaign and compare average spending. That removes the targeting problem. "
          "The size depends on how small an effect matters:"),
        grid([["What the test would show", "Households in each group"],
              *[[q, f"about {v}"] for q, v in zip(size.question, n)]], [110, 50]),
        Spacer(1, 6),
        P(f"<b>We suggest about {n[1]} per group.</b> It has an 80% chance of showing a profit even if the campaign adds only $1 a week, "
          f"and would cost roughly ${mail:,.0f} in sending and discounts. If that is too large, {n[2]} per group "
          "is enough only if the true effect is $2 or more."),
        P("Test sizes assume 80% power and a 5% two-sided test. Full method and checks are in the project README.", SMALL),
    ]
    doc = SimpleDocTemplate("memo.pdf", pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=16 * mm,
                            bottomMargin=14 * mm, title="Should we send the coupon campaign again?", author="", invariant=1)
    doc.build(story)
    if doc.page != 2:
        raise SystemExit(f"memo.pdf should be 2 pages, got {doc.page}")
