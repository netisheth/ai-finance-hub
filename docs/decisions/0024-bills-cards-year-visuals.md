# 0024. Visuals for Bills and cards, and the Year in review

- Status: Accepted (Neti)
- Date: 2026-12-11
- Builds on: [0021](0021-three-views-one-selection.md), [0023 Visual forms](0023-visual-forms.md)
- Amends: [0019 Card rewards page](0019-card-rewards-page.md) (the two missed-value bar charts),
  [0020 Price history](0020-price-history-next-charges.md) (where the price-history panel opens)

## Context
After the Home and Explore rebuild, the Bills and cards pages and the Year in review still used ranked
bars, tables and text. The proposal named a visual for each, and Neti approved building them.

## Decision
| Question | Visual | Where |
| --- | --- | --- |
| What repeats, on which card, and when did it change? | **Swimlanes**: one lane per merchant over the whole history. Bars are coloured by card, so a duplicate shows as two bars in one lane. Price changes are labelled ticks, and a bar that stops is an ended plan. Lanes are grouped by type, so overlaps sit together. | Recurring and fees |
| Which price rises cost the most? | **Dumbbell**: the price before the first rise against the price now, on a log scale, sorted by extra cost a year | Recurring and fees |
| Fees | A sentence ("$95 in fees, all of it the annual fee on Amex"). The chart shows only when fees reach $100 or there is more than one type of fee; otherwise it sits in an expander. | Recurring and fees |
| Which card fits each kind of spending? | **Card fit matrix**: categories × the family's cards. Each cell is the % back on these purchases before caps, a dot marks where the money went, and a ring marks the cap-aware best card. The row label says how much was missed. | Card rewards |
| How did our year go, day by day? | **Calendar heatmap** of daily spend, with colour capped at the 95th percentile | Year in review |
| Did the order of categories change? | **Bump chart** of the top 8 ranks on the 12 months up to each quarter end. Plain quarters would let annual bills reshuffle the order. | Year in review |
| Which categories moved vs. last year? | **Slope chart** on a log scale. Colour uses the same $250-and-15% test as the text. | Year in review |
| Who spent what? | A line per person by month, with the same month a year earlier dotted | Year in review |

- **Clicks follow ADR 0021:**
  - A lane, a dumbbell row or a table row opens that plan's price history right under the lanes,
    with "Show me" going to Explore. This replaces the jump to Transactions.
  - A fit-matrix row filters to its category.
  - A bump or slope line opens Explore on that category for the year.
  - The calendar and the per-person lines are hover only.
- **Card colours** avoid orange and teal, which mean up and down everywhere else.
- The Recurring merchant bar chart and Rewards' "missed by category" and "missed by card" bars are removed.
  The subscription table, the cheat sheet and the card scorecard stay as the detail lists.

## Consequences
- The engines are unchanged, so the four test scripts are unaffected. The fit matrix's rates come from the
  same rule files (`data/rewards/`). They are shown before caps; the ring counts caps, so a row can
  have two rings once a cap runs out (Amex's 6% on groceries stops at $6,000 a year).
- Playwright click checks: a lane opens the price history, a fit-matrix row adds the category, a bridge step
  and a bump line open Explore with the expected URL.
- Lesson: a chart callback must not use a lambda that reads a variable reused later in the script. The
  Year in review first shipped with two charts sharing `key`, so the first chart's clicks read the
  second's state.
