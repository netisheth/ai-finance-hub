# 0002. Insights are rule-based and computed in the app

- Status: Accepted (Neti, 2026-12-11)
- Date: 2026-12-11
- Source: [dashboard-design.md](../dashboard-design.md), section "Insights the sample data supports"

## Context
The prototype runs on sample CSVs only, with no pipeline. Users need explainable alerts (duplicates, price creep, trials, fees, double charges, spikes).

## Decision
- Detection uses simple, transparent rules with paired absolute and percentage thresholds (e.g. price creep = rise over $1.99 and over 5%, the threshold Rocket Money uses).
- Baselines use the trailing 6-month median; anomalies use median + 3 median deviations.
- Derived fields (merchant_normalized, service_group, baseline, flags) are computed in the app at load time; the CSV keeps only raw columns.
- The insight feed shows at most 5 cards, ranked by dollar impact.

## Consequences
- No ML or database needed for the prototype; thresholds are tuned against the planted scenarios.
- The sample data should include a fee_type (or fee subcategory) and consistent merchant names.
