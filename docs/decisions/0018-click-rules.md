# 0018. One click rule across the dashboard

- Status: Accepted (Neti); amended by [0020](0020-price-history-next-charges.md): a subscription table row opens its price history, with a View transactions button; amended by [0021](0021-three-views-one-selection.md): on Explore every click changes the selection, and drills open in place
- Date: 2026-12-11
- Builds on: [0015 Prototype stack: Streamlit + Plotly](0015-streamlit-plotly-prototype.md) (replaces its treemap workaround)

## Context
Clicking a chart did different things in different places. The "Where it went" treemap could not be
clicked at all (Streamlit does not receive treemap clicks), so picking Groceries there did not update
the card × member grid. A month clicked on the trend changed only the tiles. Nothing said whether a
click filters, opens transactions or does nothing.

## Decision
- **Two kinds of click, never mixed in one chart.**
  - *Filter* charts change the filter bar, so every chart on every page updates: "Where it went"
    bars (Category), the card × member grid (Card + Member), the Spending category trends (Category)
    and the monthly trend (a month focus, Overview only).
  - *Drill* charts open the matching rows on Transactions: top merchants (Spending, and the Overview
    merchants for one picked category) and "Where the recurring money goes".
  - Everything else is hover only (Sankey, spending calendar, fees by month), and its caption says so.
- **Click again to clear.** A filter click toggles: clicking the picked bar, cell or chart again
  removes it. A **Clear filters** button appears in the filter bar whenever a member, card or
  category filter or a clicked month is active.
- **A filter chart does not filter itself.** It ignores its own filter, keeps every value on show and
  highlights the pick (blue outline, others faded), so you can see the context and click again.
- **Month focus.** Clicking a month on the Overview trend looks at that month across the page (tiles,
  categories, grid and "Needs a look"); a banner names it with a "Back to <range>" button.
- **Treemap replaced by ranked bars** with the same colour meaning (change vs. the previous period of
  the same length), because bars can be clicked and are easier to compare.
- **Trend legend**: blue = the month the tiles describe (the latest month unless one is clicked),
  dark grey = in the date range, light grey = outside it, black line = 6-month average,
  dashes = same month last year.

## Consequences
- Chart selection keys include the current filters (`ui.sel_key`), so a stale Plotly selection never
  re-applies after the filters change.
- Plotly quirk: a per-bar `marker.opacity` list combined with bar labels stops the click from
  registering as a selection, so faded bars use rgba colours instead.
- Below 1200px wide, the Overview's "Needs a look" column moves under the charts, and long card names
  wrap onto two lines in the grid.
