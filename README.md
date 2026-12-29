# Did a grocery coupon campaign cause extra spending?

**This data cannot settle it.** Households sent the campaign spent $1.92 more a week than similar households that were not (95% range -$1.53 to $5.46). The range includes zero, so there may be no effect at all. One of our checks also failed. That check was probably unfair, but we still do not treat this as proof that the coupons caused anything. A random test is needed. The two-page [decision memo](memo.pdf) has the recommendation.

![Users against everyone else, sent against matched twin, and the fake-date check](results/answer.png)

Comparing coupon users with everyone else suggests $56.37 a week. That is misleading, because the store sent coupons to customers who already spent more. The last row of the chart is the failed check, explained under [Checks](#checks).

## What was compared

The data is [The Complete Journey](https://bradleyboehmke.github.io/completejourney/articles/completejourney.html): purchases by 2,469 households at a US grocery store in 2017. Campaign 8 ran from 8 May to 25 June.

Each household sent the campaign was paired with an unsent household that shopped in a similar way over the 14 weeks before. The estimate is how much more the sent household's weekly spend changed than its twin's. Households involved in other campaigns at the time were left out.

| Estimate, $ per household per week | Value | 95% range |
| --- | --- | --- |
| Effect of being sent the campaign | $1.92 | -$1.53 to $5.46 |
| The same, over the 6 weeks after it ended | $1.77 | -$2.54 to $6.08 |
| The same, on products the coupons covered | $0.33 | -$1.09 to $1.74 |
| Effect per household that used a coupon | $19.23 | -$16.10 to $56.25 |

The last row rests on only 35 coupon users.

## Checks

| Check | Result | Detail |
| --- | --- | --- |
| Overlap | Pass | 350 of 462 sent households have a twin |
| Balance | Pass | Worst trait is 0.086 standard deviations apart; the limit is 0.1 |
| Parallel trends | Pass | Weak evidence, because trend is used in the matching |
| Fake campaign date | **Fail** | Finds $5.92 a week ($2.02 to $9.71) before the campaign existed |
| Planted $6 effect, random groups | **Fail** | Finds $6.16, just outside simulation error |
| Planted $6 effect, realistic targeting | **Fail** | Finds $5.32 |
| Outliers | Pass | $1.41 with extreme spending capped; the range still includes zero |
| Clean rule | Pass | $0.65 when only earlier campaigns are excluded; the range still includes zero |
| No real effect, main recipe | Info | Finds -$0.42 where the truth is $0 |
| No real effect, fake-date recipe | Info | Finds $9.46 where the truth is $0 |

**The fake-date check failed, but it was probably unfair.** It matches households on weeks 1 to 7 and tests them on weeks 8 to 14. The store probably chose households after seeing weeks 8 to 14, so it picked some of them for the very spending being tested. The main estimate matches on all 14 weeks, so it does not have this problem.

The two "no real effect" rows look at this directly. They use only households that were never sent the campaign, and pretend that some were. On these, the main recipe finds close to $0, while the fake-date recipe finds a large false effect. They have no pass or fail, because we wrote them after seeing the results.

There are still good reasons for caution:

- This only covers targeting on traits we can see. The store may have used something else.
- The range still includes zero.
- Of the $1.92, only $0.33 came from products the coupons covered.
- That the store used recent shopping is likely, but not confirmed.

## Does it pay?

Not settled. With a 25% margin and $0.50 to reach each household, both assumptions, the estimated profit per household sent is:

| Who pays the discount | Profit | 95% range |
| --- | --- | --- |
| Store pays only its own match | $2.85 | -$3.20 to $9.05 |
| Platform pays all of it | $2.66 | -$3.38 to $8.85 |

All 72 combinations of margin, sending cost, discount cost and payer could be a profit or a loss. Showing a profit from a true effect of $1 a week would take a random test with about 34,400 households in each group.

## Limits

- 112 of the 462 sent households had no twin. They tend to be the heaviest shoppers, so the result says little about them.
- The store may have targeted on something this data does not show.
- Customer groups and other campaigns have not been analysed, because smaller groups would be even less certain and hidden targeting could affect them too.

## Rebuild it

Needs Python 3.14 and Git. On Windows:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py
.venv\Scripts\python -m pytest
```

`run.py` downloads the data and rebuilds every table, number, chart and notebook in about a minute. The definitions were committed in [decisions.md](decisions.md) before any spending after 7 May was opened.
