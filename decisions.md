# Decisions fixed before seeing results

Written on 28 December 2026, before any spending after 7 May 2017 was opened. `src/build.py --unlock` refuses to run until this file is committed.

## Definitions

| Term | Definition |
| --- | --- |
| Campaign | Campaign 8, Type A, 8 May to 25 June 2017 |
| Sent | Household is listed for campaign 8 |
| Used | Household redeemed at least one campaign 8 coupon |
| Before | 30 January to 7 May 2017 (14 weeks) |
| After (main) | 8 May to 25 June 2017, the 7 campaign weeks |
| Follow-up | 26 June to 6 August 2017 (6 weeks). The PRD said 7 August, which is 43 days |
| Main outcome | Weekly spend per household, `sales_value + coupon_match_disc`; $0 in weeks with no purchase |
| Second outcome | The same, for products covered by any campaign 8 coupon. The data does not show which 16 coupons each household received |
| Clean | No other campaign active between 30 January and 25 June 2017 |
| Dates | New York time, in weeks starting on Monday |

The PRD's group table matches UTC dates exactly, so it is slightly off: evening trips fell on the next day. In New York time the clean groups are regular 226 sent / 118 not sent, slipping 84 / 127, occasional 152 / 964.

## Matching recipe

- Logistic regression on weekly spend, trips, active weeks, trend, days since last trip and log weekly spend
- Nearest neighbour on the log-odds, highest score first, no reuse, within 0.1 standard deviations
- 350 of 462 clean sent households are matched

The PRD's five traits and 0.2 limit left spend 0.22 to 0.24 standard deviations apart, which fails its own 0.1 rule. The PRD's remedy is to add a trait or tighten the match. Among versions that pass on every trait, this one adds one trait and keeps the most pairs. It was chosen on balance alone, before the fake-date check was run. It does not reproduce the PRD's trial figure of 342 pairs.

## Estimates to report

- **ITT:** mean over pairs of (sent household's change) minus (twin's change)
- **LATE:** ITT divided by the share of matched sent households that used a coupon
- **Ranges:** 95%, from 5,000 resamples of matched pairs, seed 0
- **Naive answer:** campaign-weeks spend of users minus everyone else, across all 2,469 households
- **Also:** follow-up, all 13 weeks, covered products, spend capped at the 1st and 99th percentiles, and a version excluding only campaigns that started before 8 May

## Method checks, using data to 7 May only

| Check | Pass rule | Result |
| --- | --- | --- |
| Overlap | More than half of sent households have a twin | Pass, 350 of 462 |
| Balance | Every trait within 0.1 standard deviations | Pass, worst 0.086 |
| Parallel trends | 95% range for the slope of the gap includes zero | Pass, but partly guaranteed because trend is matched on |
| Fake date | 95% range includes zero | **Fail: +$5.92 a week, range $2.02 to $9.71** |
| Planted $6, random groups | Average within 2 simulation errors | **Fail: $6.16, simulation error $0.06** |
| Planted $6, realistic targeting | Average within 2 simulation errors | **Fail: $5.32, simulation error $0.08** |

With random groups and no matching, a planted $6 comes back as $6.00, so the arithmetic is right. The bias comes from who is compared with whom.

The likely cause is that the store chose households using recent shopping. Of clean households that shopped in weeks 1 to 7, 15.1% of unsent ones bought nothing in weeks 8 to 14, against 1.5% of sent ones.

The PRD's original recipe gives +$3.51 (-$0.17 to $6.91) on the fake date, which would just pass. It is not used because it fails balance.

## What may be claimed

The fake-date check failed, so **the campaign 8 estimate will not be called causal, whatever it shows**. It is reported beside the $5.92 bias. The bias is not subtracted to make a corrected estimate, because the main match uses 14 weeks rather than 7 and its own bias is unknown.

## Added later: profit assumptions

Written on 28 December 2026, **after** the campaign 8 effect was known. Nothing above this heading was changed.

- **Margin:** 25% in the base case. This is an assumption with no source yet; 10%, 15% and 35% are also shown
- **Sending cost:** $0.50 per household in the base case, the middle of the PRD's $0, $0.50 and $1
- **Discount per user:** the average over users whose discounts can be traced (98 of 158), applied to every user. The low case counts untraced users as $0. The high case counts every coupon discount on days a campaign 8 coupon was used
- **Views:** the store pays only its match; a platform pays the whole discount
- **Period:** the 7 campaign weeks
- **Test size:** 80% power, 5% two-sided test, two equal groups, using the spread in spending change across all 1,076 households sent campaign 8
- **Not done:** customer groups and repeat campaigns, because they would use the method that failed the fake-date check

## Added later: why the fake-date check was unfair

Written on 29 December 2026, **after** all the results were known. Nothing above this heading was changed.

- **The result stands.** The fake-date check failed under the rule set in advance, at $5.92 a week, and is still reported as a fail
- **Why it was probably unfair.** It matches on weeks 1 to 7 and tests weeks 8 to 14. The store probably chose households after seeing weeks 8 to 14, so being sent the campaign partly depends on the spending being tested. The check can then fail even if the main recipe is sound, because the main recipe matches on all 14 weeks
- **The extra check.** It uses only the 1,209 clean households that were not sent campaign 8, so the true effect is $0. In each of 500 runs, 250 of them are drawn as pretend-sent, favouring households that looked likely to be sent on their weeks 1 to 14 traits. The seed is 1
- **What it found.** The main recipe averages -$0.42 a week. The fake-date recipe averages +$9.46 on the same draws
- **No pass or fail.** Trial numbers were seen before this check was written, so any pass rule would have been chosen after seeing the answer. It is labelled "info"
- **What it does not cover.** It only copies targeting on traits we can see. The store may have used something else
- **Likely, not confirmed.** That the store used recent shopping is an inference from the data. Nothing in the source says how households were chosen

The original rule still applies: **the campaign 8 estimate is not called causal**. This section replaces the reading above that $5.92 measures the bias of the main estimate. It does not replace the result.
