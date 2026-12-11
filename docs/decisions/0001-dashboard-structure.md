# 0001. Dashboard structure: one Overview plus three drill-down pages

- Status: Accepted (Neti, 2026-12-11); superseded in part by [0021](0021-three-views-one-selection.md): three views replace the Overview-first layout
- Date: 2026-12-11
- Source: [dashboard-design.md](../dashboard-design.md)

## Context
Households need a one-glance answer to "how much, more or less than usual, where, which card, anything wrong?" across several cards and family members, plus a way to reach the evidence behind each number.

## Decision
- Four pages: Overview, Spending, Recurring and fees, Transactions.
- Overview = 4 headline tiles, 24-month trend, "Where it went" treemap, card x member heatmap grid, insight feed.
- One sticky global filter bar (date range, member, card, category, household switcher) drives every page.
- Clicking any mark adds a filter (cross-filtering); every number drills through to the filtered Transactions table.
- Filter state is kept in the URL.

## Consequences
- Phase 1 delivers Overview, Spending and Transactions; Phase 2 adds Recurring and fees; Phase 3 fills the insight feed.
- The card x member grid is the differentiator vs. Monarch, Copilot and Rocket Money.
