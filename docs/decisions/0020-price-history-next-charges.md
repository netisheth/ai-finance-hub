# 0020. Subscription price history and next-charge dates

- Status: Accepted (Neti); amended by [0024](0024-bills-cards-year-visuals.md): the panel opens under the swimlanes, with Show me
- Date: 2026-12-11
- Builds on: [0002 Rule-based insights](0002-rule-based-insights.md), [0011 No AI in v1](0011-no-ai-in-v1.md)
- Amends: [0018 Click rules](0018-click-rules.md) (the subscription table row)

## Context
The Recurring and fees page already had a sparkline of monthly totals, which made annual plans look like
spikes, and a "next charge" worked out as last charge plus 30 days or one year. Neti asked for proper
price history and next-charge dates (the Phase 2 nice-to-haves).

## Decision
- **Rules live in `app/recurring_calc.py`**, which is pure pandas with no Streamlit.
- **What counts as a price change:**
  - A step of at least 50¢, either way, between consecutive charges on the same card.
  - This is history rather than an alert, so it is looser than the insight engine's "price up" rule
    ($1.99 and 5%). For example, the daycare rise from $1,525 to $1,600 (+4.9%) still shows.
  - Usage-based bills (electricity, water, pharmacy) show their range instead.
- **How the next charge is estimated:**
  - Each card's median gap between charges sets monthly or annual billing.
  - The billing day is the plan's most common day of the month.
  - A plan whose last charge is more than 1.5 periods old gets no next date, so it counts as ended.
    This also handles seasonal plans, such as summer camp in December.
  - A service billed on two cards gets one next charge for each card.
- **Changes to the page:**
  - A "Coming up in the next 30 days" panel. It shows the total due, a bar for each expected charge
    by date (annual renewals in amber; hover only), and the next three annual renewals. Any renewal
    within 14 days is flagged ⚑, so there's time to decide.
  - The table gains a "Price change" column, such as "$22.99 → $24.99 in Feb 2025, +9%". Its sparkline
    now plots every charge on the latest card instead of monthly totals.
  - Clicking a table row now opens a price-history panel below the table instead of going straight
    to Transactions. The panel has:
    - a step line for each card, with each change labelled;
    - a dotted line to the next estimated charge;
    - a "View transactions" button, which keeps the drill-through.
- **Timing:** "Next 30 days" starts the day after the selected date range ends, which for the
  default range is the end of the data (Nov 30, 2026).

## Consequences
- `tests/validate_recurring.py` checks that:
  - every planted price rise and ended promo in the answer key is found as a price change;
  - usage-based bills show no changes;
  - next dates fall inside one billing period after the data;
  - stopped and seasonal plans get none;
  - the duplicate Netflix gives two upcoming charges.
- `validate_insights.py` (37/37) and `validate_rewards.py` still pass.
- The Status column ("Active" or "Ended") now follows the next-charge rule per card.
