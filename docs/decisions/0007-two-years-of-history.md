# 0007. Two years of history

- **Date:** 2026-12-11
- **Status:** Accepted (extendable)

## Options considered
1 year, 2 years, 5 years.

## Decision
2 years: Dec 1 2024 to Nov 30 2026.

## Why
- Enables year-over-year comparison and shows seasonality twice, which 1 year cannot.
- Shows annual charges (Prime, annual fees, insurance renewals) recurring, so they can be detected.
- 5 years adds little for a prototype and real card statement exports rarely go back that far.
- The generator can extend the range later by changing `START`/`END`.
