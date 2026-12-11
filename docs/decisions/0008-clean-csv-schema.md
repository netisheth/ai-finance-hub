# 0008. One clean, pre-categorized CSV schema

- **Date:** 2026-12-11
- **Status:** Accepted

## Decision
One CSV per household (plus a stacked file), all with identical columns. Merchants are already
normalized and every row already has a category and subcategory. See `docs/sample-data.md`.

Conventions:
- Positive amount = money out; negative = refund or card payment.
- Card payments are separate rows (`transaction_type = payment`) and are never counted as spend.
- Fees and interest are their own rows in `Fees & Interest`.

## Why
No time spent on cleaning or consolidation during the prototype. The schema is close to what a
future import pipeline would output, so the dashboard won't need to change much later.
