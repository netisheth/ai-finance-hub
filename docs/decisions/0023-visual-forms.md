# 0023. Visual forms for Home and Explore

- Status: Accepted (Neti)
- Date: 2026-12-11
- Builds on: [0021](0021-three-views-one-selection.md), [0022](0022-one-findings-list.md)

## Context
Neti asked for less reliance on plain bar charts and for visuals that each answer a question
better than a bar can.

## Decision
| Question | Visual | Where |
| --- | --- | --- |
| Is this month normal? | **Pace chart**: running total by day against the usual range (middle half of the prior 12 months), a dashed typical month and last month in grey | Home |
| What changed from last month? | **Bridge** (waterfall) from last month's total through the six biggest category changes to this month's | Home |
| What is worth acting on? | Money-leaks total with a stacked bar, then the ranked to-do list | Home |
| When? | **Time chart**: household total in grey with the selection in blue on top; click or drag to set the period | Explore |
| On what? | Category bars with a black tick for the prior period; a second click drills into merchants in place | Explore |
| Who and which card? | Member × card heatmap (kept from Overview) | Explore |
| How does each category move? | **Small multiples** with the usual range as a grey band | Explore |
| Which charges stand out? | **Strip plot** of every charge: date across, amount up, top five merchants coloured, refunds hollow | Explore |

- Charts stay on Plotly. Streamlit 1.68's built-in ECharts chart was considered and is kept as an option
  for later; it was not needed for these forms.
- Colour rules: blue is the selection, orange is up, teal is down, grey is context.
- The default page is served at `/` with an internal path of `start`, so that the old `/home` link can
  redirect instead of showing "Page not found".

## Consequences
- The Sankey, the spending calendar and the four headline tiles are gone.
- Every chart on Explore has a one-line caption saying what a click does.
