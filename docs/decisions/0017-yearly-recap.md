# 0017. Yearly recap ("year in review") next to the monthly recap

- Status: Accepted (Neti)
- Date: 2026-12-11
- Builds on: [0012 Rule-based monthly family recap](0012-monthly-family-recap.md), [0011 No AI in v1](0011-no-ai-in-v1.md)

## Context
The monthly recap is the habit loop: a quick check-in on how this month went. People also want a
once-a-year look back, and a year in review shows the product well in a portfolio. Custom date
ranges were considered and rejected: "vs. usual" has no clear baseline for an arbitrary range, and
the Overview filters already cover ad hoc ranges.

## Decision
- The recap page gets a **Month / Year** toggle. No custom ranges.
- **Year** is a calendar year with at least 6 months of data. A partial year is labelled with its
  months (for example "2026 (Jan–Nov)").
- A year is compared with **the same months of the year before**, and only when that year has all
  of those months. The first year on record says it has nothing to compare with, instead of
  inventing a baseline.
- Contents, all fixed templates with numbers dropped in (no AI), household-wide and printable:
  1. Headline: total spend, cards, average month, change vs. last year, biggest category.
  2. Where it went: top 5 categories with share and change vs. last year.
  3. Biggest changes vs. last year: categories that moved at least $250 and 15% (up to 3 up, 2 down).
  4. Who spent what: one line per member, with change vs. last year.
  5. Subscriptions and bills: total recurring spend, new recurring charges, and price rises that
     happened during the year (same thresholds as the insight engine, ADR 0002).
  6. Fees and interest: total by type, vs. last year.
  7. Top 5 things from the year: one-off insights from that year, plus ongoing ones (duplicates,
     price rises, new subscriptions, creep) in every year they were costing money. Monthly
     category movers are left out.
- Downloadable as Markdown, like the monthly recap.

## Consequences
- Lives in `app/yearly_recap.py`; `app/views/recap.py` only adds the toggle, so the monthly
  template is unchanged.
- With the sample data (Dec 2024 to Nov 2026), 2025 is a "first year" recap and 2026 (Jan–Nov) is
  compared with Jan–Nov 2025.
