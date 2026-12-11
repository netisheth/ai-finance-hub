# 0022. One findings list with a money-leaks total

- Status: Accepted (Neti)
- Date: 2026-12-11
- Resolves: the open question in [0013 Differentiators](0013-differentiators.md) about how to lead with savings
- Amends: [0019 Card rewards page](0019-card-rewards-page.md) (card switches now also appear on Home)

## Context
Insights showed in a feed on Overview, card switches only on Card rewards, and price rises again on
Recurring and fees. Each had its own dismiss state, and nothing added up what was worth acting on.

## Decision
- **One findings model, `app/findings.py`,** built on the unchanged rule engines (`insights.py` and
  `rewards.py`). It splits findings into two lists:
  - **To-dos:** ongoing costs worth acting on. Each has a yearly dollar value, and the list is ranked by it.
    - Price rises and ended promos: "Price rises to challenge".
    - Duplicate and overlapping subscriptions: "Duplicates and overlaps".
    - Card switches worth at least $10 a year: "Better card for the purchase".
    - Late fees, interest and foreign transaction fees: "Fees and interest".
    - New subscriptions.
  - **One-off checks:** double charges, suspicious or unusual charges, spikes, creep and category movers.
- **Money-leaks headline:** Home leads with "Up to $X a year to win back", the sum of the to-dos with a
  stacked bar by leak type. It is labelled as worth a call, not guaranteed savings.
- **Card switches** use the same id as the Card rewards page (`rw|household|mode|category|card|plan card`),
  so Mark OK hides a switch in both places. Card optimization still uses only cards the household holds
  ([0014](0014-card-optimization-existing-cards.md)).
- **Each to-do item** has Show me, Mark OK and a How? popover with the rule.

## Consequences
- `tests/validate_findings.py` checks, for all three households:
  - every finding lands in exactly one list;
  - to-dos are ranked by yearly value;
  - switch ids are unique and match the rewards page format;
  - the $10 threshold and held cards only;
  - the leaks total and its display order;
  - the young family's known totals (price rises $3,263, duplicates $547).
- For the young family the headline is $4,452 a year. The mock-up showed $4,286 because it used a
  shorter card-switch window.
