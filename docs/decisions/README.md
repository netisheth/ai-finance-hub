# Decision log

Short records of major product and design decisions (one file per decision, numbered).
Format: Status, Date, Context, Decision, Consequences. Later records can amend or replace earlier ones; each
file says which.

## Current application

[Decision 0028](0028-ask-my-cards-rag.md) introduced cited card questions.
[Decision 0029](0029-four-card-household.md) brings the same four products into the household dashboard.
[Decision 0030](0030-citations-and-evaluation.md) separates user-facing citations from opt-in evaluation traces.
See the [architecture](../architecture.md) for the two data paths.

## Original dashboard

Decisions 0001–0027 describe the classic dashboard in `app/classic.py`.

- **Scope:** a portfolio prototype on generated sample data, credit card spending only, no bank linking, no
  AI (0005, 0010, 0011, 0016).
- **Data:** three households, two years, one clean CSV schema, problems planted on purpose with an answer
  key to test against (0006-0009).
- **Insights:** plain rules computed in the app, each with its evidence and a "how we found this" note
  (0002), collected into one to-do list ranked by dollars a year and a money-leaks total (0022).
- **Structure:** three views (Home, Explore, Bills and cards) plus Reports, with one shared selection
  (0021). Filters live in a left sidebar; pages are in the top bar (0026).
- **Clicks:** on Explore every click narrows the selection and the transactions are the evidence; Home's
  "Show me" opens Explore (0021, which updates 0018).
- **Visuals:** a pace chart and bridge on Home (0023); a dot grid and a bill clock for bills (0027); a card
  fit matrix for rewards (0024); calendar, bump and slope charts for the year (0024). One theme and one
  palette everywhere (0025, 0026).
- **Cards:** compare only with cards the family already holds, using reward rules kept in CSV files, with
  a cap-aware estimate (0014, 0019).
- **Bills:** price history and next-charge dates for every plan (0020).
- **Recaps:** a printable month or year, written from templates (0012, 0017).
- **What sets it apart:** household first, duplicates across cards, and the true cost of each card (0013).

## By theme

| Theme | Records |
| --- | --- |
| Scope and stack | 0005, 0010, 0011, 0015, 0016 |
| Sample data | 0006, 0007, 0008, 0009 |
| Dashboard structure and journey | 0001, 0004, 0021, 0026 |
| Insights and findings | 0002, 0013, 0022 |
| Charts, clicks and look | 0003, 0018, 0023, 0024, 0025, 0027 |
| Bills and subscriptions | 0020, 0027 |
| Card rewards | 0014, 0019 |
| Recaps | 0012, 0017 |

## All records

| # | Decision | Status | Date |
| --- | --- | --- | --- |
| 0001 | [Dashboard structure: one Overview plus three drill-down pages](0001-dashboard-structure.md) | Accepted; replaced in part by 0021 | 2026-12-11 |
| 0002 | [Insights are rule-based and computed in the app, not stored in the CSV](0002-rule-based-insights.md) | Accepted | 2026-12-11 |
| 0003 | [Chart vocabulary: a small fixed set, grey first, colour for meaning](0003-chart-vocabulary.md) | Accepted | 2026-12-11 |
| 0004 | [User journey, one home per question, tooltips everywhere](0004-user-journey-and-no-duplication.md) | Accepted | 2026-12-11 |
| 0005 | [Prototype on sample data, no bank connections](0005-sample-data-only.md) | Accepted | 2026-12-11 |
| 0006 | [Three household profiles](0006-three-household-profiles.md) | Accepted | 2026-12-11 |
| 0007 | [Two years of history (Dec 2024 to Nov 2026)](0007-two-years-of-history.md) | Accepted | 2026-12-11 |
| 0008 | [One clean, pre-categorized CSV schema](0008-clean-csv-schema.md) | Accepted | 2026-12-11 |
| 0009 | [Planted scenarios with an answer key](0009-planted-scenarios-answer-key.md) | Accepted | 2026-12-11 |
| 0010 | [Spending only, no income view (for now)](0010-spending-only-no-income.md) | Accepted | 2026-12-11 |
| 0011 | [No AI or model-based features in version 1](0011-no-ai-in-v1.md) | Accepted | 2026-12-11 |
| 0012 | [Rule-based monthly family recap](0012-monthly-family-recap.md) | Accepted | 2026-12-11 |
| 0013 | [Differentiators vs. Monarch, Copilot and Rocket Money](0013-differentiators.md) | Accepted | 2026-12-11 |
| 0014 | [Card optimization with existing cards only](0014-card-optimization-existing-cards.md) | Accepted (built, see 0019) | 2026-12-11 |
| 0015 | [Prototype stack: Streamlit + Plotly, reading the CSVs directly](0015-streamlit-plotly-prototype.md) | Accepted | 2026-12-11 |
| 0016 | [Roadmap scope: portfolio prototype on sample data](0016-roadmap-scope.md) | Accepted | 2026-12-11 |
| 0017 | [Yearly recap ("year in review") next to the monthly recap](0017-yearly-recap.md) | Accepted | 2026-12-11 |
| 0018 | [One click rule across the dashboard](0018-click-rules.md) | Accepted; updated by 0021 | 2026-12-11 |
| 0019 | [Card rewards page: rules in data files, cap-aware best-card estimate](0019-card-rewards-page.md) | Accepted | 2026-12-11 |
| 0020 | [Subscription price history and next-charge dates](0020-price-history-next-charges.md) | Accepted | 2026-12-11 |
| 0021 | [Three views, one selection bar, and every click changes the selection](0021-three-views-one-selection.md) | Accepted; selection bar moved to the sidebar by 0026 | 2026-12-11 |
| 0022 | [One findings list with a money-leaks total](0022-one-findings-list.md) | Accepted | 2026-12-11 |
| 0023 | [Visual forms for Home and Explore](0023-visual-forms.md) | Accepted | 2026-12-11 |
| 0024 | [Visuals for Bills and cards, and the Year in review](0024-bills-cards-year-visuals.md) | Accepted; swimlanes replaced by 0027 | 2026-12-11 |
| 0025 | [Polish: one theme, a period-aware Home, clearer charge charts](0025-polish-theme-and-period-aware-home.md) | Accepted | 2026-12-11 |
| 0026 | [Filters in a left sidebar; one palette everywhere](0026-left-sidebar-and-one-palette.md) | Accepted | 2026-12-11 |
| 0027 | [Recurring: month-by-month dot grid and a bill clock](0027-dot-grid-and-bill-clock.md) | Accepted | 2026-12-11 |
| 0028 | [Ask My Cards: a cited Q&A assistant over card documents](0028-ask-my-cards-rag.md) | Accepted; amends 0011 | 2026-12-16 |
| 0029 | [One four-card demo household](0029-four-card-household.md) | Implemented on main | 2026-12-18 |
| 0030 | [Scope, citations and local evaluation](0030-citations-and-evaluation.md) | Implemented on main | 2026-12-18 |
