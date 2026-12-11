# 0010. Spending only, no income view (for now)

- Status: Accepted (Neti)
- Date: 2026-12-11
- Source: [dashboard-design.md](../dashboard-design.md), "Design principles and data needs"

## Context
Only credit card transactions are in scope. Checking and savings accounts (paychecks, mortgage, rent, transfers) are not connected, so income vs. total expenses cannot be shown accurately.

## Decision
- The dashboard covers card spending only. No income, cash-flow or savings-rate views.
- Card payments are excluded from spend; refunds net against their category; fees are their own category.

## Future option
Let a household optionally type in a monthly income, to show card spend as a share of income. Revisit when CSV upload or bank linking is in scope.
