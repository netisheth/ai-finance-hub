# 0003. Chart vocabulary: small fixed set, grey first

- Status: Accepted (Neti, 2026-12-11)
- Date: 2026-12-11
- Source: [dashboard-design.md](../dashboard-design.md), section "Visual catalog"

## Decision
- Allowed: KPI tiles with sparklines, bars, lines, treemap, heatmap grid, calendar heatmap, small multiples, one Sankey (cards to categories), tables.
- Avoided: pies/donuts over 5 slices, 3D, gauges, dual-axis charts.
- Neutral grey for normal data, one accent for selection, red only for "needs attention"; each category keeps one colour across pages.
- Every total shows a comparison (vs. usual / last month / same month last year), switchable by one toggle.

## Consequences
Consistent, fast-to-read pages; fewer chart components to build.
