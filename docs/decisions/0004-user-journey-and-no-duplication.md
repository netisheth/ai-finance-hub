# 0004. User journey, one home per question, tooltips everywhere

- Status: Accepted (design principle set by Neti); amended by [0021](0021-three-views-one-selection.md): Home, Explore, Bills and cards
- Date: 2026-12-11
- Source: [dashboard-design.md](../dashboard-design.md), sections "User journey" and "Visual catalog"

## Decision
- Every visual must be intentional: it answers one named question directly, readable without hovering.
- Pages follow a journey: Check in (tiles) → Get pointed (insights) → Understand the shape (trend, treemap, grid) → Explore (Spending) → Find repeat/hidden costs (Recurring and fees) → Verify and act (Transactions). Filters carry over at every step.
- One primary home per question; other appearances must show a different level of detail, never the same numbers again.
- Every chart mark has a tooltip with context (amount, share, change vs. usual, top contributor); insight cards explain "how we found this".
