"""The three charts, drawn from saved results."""
import matplotlib.dates

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
    "axes.titlesize": 12, "axes.titleweight": "bold", "savefig.dpi": 160, "savefig.bbox": "tight",
})


def money(v):
    return f"{'-' if v < 0 else '+'}${abs(v):.2f}"


def targeting(f):
    """Pre-campaign weekly spend for every household, sent and unsent."""
    edges = [-np.inf, 0, 10, 25, 50, 100, np.inf]
    names = ["$0", "Up to $10", "$10-25", "$25-50", "$50-100", "Over $100"]
    band = pd.cut(f.spend, edges, labels=names)
    share = pd.crosstab(band, f.sent, normalize="columns").reindex(names) * 100
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(names))
    for shift, sent, color, label in [(-0.2, True, BLUE, "Sent campaign 8"), (0.2, False, ORANGE, "Not sent")]:
        bars = ax.bar(x + shift, share[sent], 0.37, color=color, label=f"{label} (n={int((f.sent == sent).sum()):,})")
        ax.bar_label(bars, fmt="%.0f%%", padding=2, color=INK, fontsize=9)
    ax.set_xticks(x, names)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Average weekly spend, 30 January to 7 May 2017")
    ax.set_title("Coupons went to households that already spent more", pad=28)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncols=2)
    return fig


def answer(rows):
    """Dot and range for each (label, value, low, high), on one dollar axis."""
    fig, ax = plt.subplots(figsize=(8, 2.9))
    y = np.arange(len(rows))[::-1]
    for yi, (_, value, low, high) in zip(y, rows):
        ax.plot([low, high], [yi, yi], color=BLUE, lw=2, solid_capstyle="round")
        ax.plot(value, yi, "o", color=BLUE, ms=9, mec="white", mew=2)
        ax.text(high + 1.5, yi, f"{money(value)}  ({money(low)} to {money(high)})", va="center")
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_yticks(y, [r[0] for r in rows])
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlim(-6, 95)
    ax.set_xticks([0, 20, 40, 60], ["$0", "$20", "$40", "$60"])
    ax.set_xlabel("Extra spend per household per week, with 95% range")
    ax.set_title("Most of the apparent coupon effect disappears", pad=12)
    return fig


def weekly_lines(lines):
    """Average weekly spend of matched sent households and their twins."""
    fig, ax = plt.subplots(figsize=(8, 4))
    dates = pd.Timestamp("2017-01-30") + pd.to_timedelta((lines.index - 1) * 7, unit="D")
    ax.axvspan(pd.Timestamp("2017-05-08"), pd.Timestamp("2017-06-25"), color="#f2f2f2", lw=0)
    for col, color, label in [("sent", BLUE, "Sent"), ("twin", ORANGE, "Twin, not sent")]:
        ax.plot(dates, lines[col], color=color, lw=2, label=label)
    top = lines.to_numpy().max() * 1.2
    ax.set_ylim(0, top)
    ax.text(pd.Timestamp("2017-05-10"), top * 0.95, "Campaign 8", color=MUTED, va="top")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter("${x:.0f}")
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
    ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator())
    ax.set_title("Average weekly spend, matched households", pad=28)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncols=2)
    return fig


def profit_by_margin(s):
    """Base-case profit and range at each margin; the chosen margin is drawn darker."""
    fig, ax = plt.subplots(figsize=(8, 2.9))
    y = np.arange(len(s))[::-1]
    for yi, r in zip(y, s.itertuples()):
        base = r.margin == 0.25
        color = BLUE if base else "#8fbcf0"
        ax.plot([r.low, r.high], [yi, yi], color=color, lw=2, solid_capstyle="round")
        ax.plot(r.profit, yi, "o", color=color, ms=9, mec="white", mew=2)
        ax.text(r.high + 0.4, yi, f"{money(r.profit)}  ({money(r.low)} to {money(r.high)})", va="center",
                fontweight="bold" if base else "normal")
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_yticks(y, [f"{r.margin:.0%} margin" for r in s.itertuples()])
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.6, len(s) - 0.4)
    ax.set_xlim(-6, 20)
    ax.set_xticks([-5, 0, 5, 10], ["-$5", "$0", "$5", "$10"])
    ax.set_xlabel("Profit per household sent over the 7-week campaign, with 95% range")
    ax.set_title("At every margin, the campaign could make or lose money", pad=12)
    return fig
