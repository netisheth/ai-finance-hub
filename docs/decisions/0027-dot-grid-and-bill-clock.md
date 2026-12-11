# 0027. Recurring: month-by-month dot grid and a bill clock

Date: 2026-12-11
Status: Accepted (replaces the swimlanes of 0024 and the "coming up" bar chart of 0020)

## Context
The swimlanes were hard to read: bars, gaps, diamonds and colours all had to be decoded together. A bar per charge for the next 30 days showed amounts but not the shape of the month. Mock-ups of seven options were shown to Neti, who picked 1B (dot grid, with the price rise on hover) and 2D (bill clock).

## Decision
- **Dot grid** ("Every subscription and bill, month by month"):
  - One row per plan, grouped as subscriptions, bills and utilities, insurance, then kids, care and other, biggest first in each group. One column per month of data.
  - A dot is drawn for each month a plan charged, coloured by card. Two smaller dots in a month mean it was billed on two cards. A square is an annual charge. An empty cell means no charge.
  - An orange ring marks a price rise. The hover gives the amount and card, and for a change, "Price up: $16.99 → $19.99 (+$3.00, +$36 a year)".
  - The reason for each flag is written at the right of its row. The selected period is shaded, and a line marks each January.
  - A click opens the plan's price history and next charge, as before.
- **Bill clock** ("Coming up"):
  - The next 30 days run clockwise from the top. Each bubble is one expected charge: its area is the amount and its colour is the card. An amber ring marks an annual renewal. Charges on the same day stack inward.
  - The 30-day total sits in the middle, with "Biggest this month" and the first-week total beside it. The annual-renewals note is unchanged.
  - A click opens that plan's price history.
- **Card colours** move off amber, which already means renewals and duplicates. The palette is now blue, violet, cyan, pink, slate and grey (`ui.CARD_COLORS` and `ui.CARD_TINTS`), the same on every page.

## Consequences
All plans and months fit on one screen. The exact size of a price rise is in the hover and in the "Price rises" card. Clock dates are approximate by position, so the list beside the clock carries exact dates for the biggest charges. Tests and click checks pass.

## Follow-up, same day (Neti's last round)
- **Dot grid:** the "How to read this chart" note is gone; the caption names every mark instead. Months are numbered (1 to 12), with the year under each January.
- **Coming up:** beside the clock, a scrolling list of every expected charge by date. It replaces "Biggest this month, + 11 smaller".
- **Subscriptions table:** flag pills at the top (Price up, Promo ended, Duplicate, Overlap, New, Still using?, Not flagged, Ended), each with its count. Pick several to combine them. A selected row still opens the plan in the grid.
- **Fees:** the month-by-month bar chart is gone. Fees are a handful of one-off charges, so a monthly chart was mostly empty bars. The card now shows a headline, how much was avoidable (late fees, interest, foreign fees), a split bar only when there is more than one fee type, and every fee listed with date, type, card and amount.
- **Home to-do list** (ADR 0022 amended): group pills at the top (All, Price rises to challenge, Duplicates and overlaps, Better card for the purchase, Fees and interest, New plans to check), each with its count and $ a year. New plans add to the count but not to the dollars, since they are costs rather than savings, so "All" matches the headline tile. The list scrolls in place instead of a "Show N more" expander.
