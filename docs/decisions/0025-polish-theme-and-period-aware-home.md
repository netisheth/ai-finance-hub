# 0025. Polish: one theme, a period-aware Home, clearer charge charts

Date: 2026-12-11
Status: Accepted (extends 0003, 0021, 0022, 0024)

## Context
Neti's review of the redesign found:
- content touching the left edge of the selection bar;
- swimlane colours that were too dark;
- a "what changed" chart that always compared the last two months while the filter said 3 or 12 months;
- uneven labels and captions from page to page;
- a dull look;
- a "one dot per charge" chart that was hard to read for subscriptions;
- seven or eight small trend charts where one chart would do.

## Decision
- **Theme.** A cool grey page (#f4f6f9) with white cards (`ui.card()`: 14px corners, a soft shadow, 20–24px padding). The same headline tiles (`ui.tile`) on Home, Recurring and Card rewards. Navy text and slate captions. Orange means "spent more" and teal means "spent less" everywhere (`ui.UP`, `ui.DOWN`). Category lines use `ui.CAT_COLORS`.
- **Same top on every page.** `ui.page_header(title, subtitle, v)` shows the page title, the question the page answers, the period and the data date.
- **Home goes from big to small.**
  - Four headline tiles: spent, change vs. the period before, to win back, recurring.
  - Then *what changed* and *where you could save* (with the three biggest items).
  - Then the latest month's pace and the one-off checks.
  - Then the full-width to-do list in two columns.
- **The bridge follows the period.** It compares the selected period with the same number of months just before it. When the data does not reach back that far, it says so and suggests a shorter period. The pace chart is labelled "Latest month" and says how to see another month.
- **Swimlanes.** Light card tints, group headings (Subscriptions, Bills and utilities, Insurance, Kids, care and other) and diamond markers at price changes. A "How to read this chart" expander explains the chart with live examples.
- **Explore trends.** One line chart with a colour per category and a label at each line's end. The legend can hide a line or isolate one. A click selects a category, and a selected category stays bold while the rest fade (this keeps eight lines readable). A selected category is always drawn, even when it is outside the top 8.
- **Explore charges.** The card has two views, "Subscriptions and bills" and "One-off purchases", and opens on whichever makes up most of the selection.
  - Subscriptions and bills: one row per merchant, with the price written on the row, orange from a price rise onward, usage-based bills shown as a range, and the period total with "on 2 cards" for duplicates.
  - One-off purchases: dots on a log scale, with the top 5 merchants coloured and the three largest charges named.

## Consequences
Every page reads in the same order: header, headline numbers, then charts from overview to detail. Tests and click checks pass unchanged. On Home the bridge is now the first chart (index 0 in UI tests).
