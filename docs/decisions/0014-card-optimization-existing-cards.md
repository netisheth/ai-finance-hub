# 0014. Card optimization with existing cards only (later phase)

- Status: Accepted (Neti); committed as Phase 4 (see 0016); built as the Card rewards page (see 0019)
- Date: 2026-12-11
- Source: [dashboard-design.md](../dashboard-design.md), "Phases and priorities"

## Context
Households often put a category on a card that earns less than another card they already hold (e.g. groceries on a Chase card while an Amex Gold is in the family).

## Decision
- Later phase: for each purchase, compare rewards earned vs. the best card the household already holds; show a "best card per category" table, a yearly "value missed" total and per-category insight cards.
- Strictly existing cards only. The app never recommends, markets or links to new cards.
- One editable reward-rules file per card: earn rates by category, caps, rotating quarterly categories, annual fee.
- Points valued at a stated, editable rough cents-per-point value.
- Apply caps and rotating-category activation; weigh each card's annual fee against the value it delivers.
- Rule-based only (consistent with 0011).
