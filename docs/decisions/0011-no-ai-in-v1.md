# 0011. No AI or model-based features in version 1

- Status: Accepted (Neti)
- Date: 2026-12-11
- Source: [dashboard-design.md](../dashboard-design.md), "Design principles and data needs"

## Decision
- All insights, alerts and recaps are rule-based and template-driven (see 0002).
- No natural-language Q&A, no ML categorization or anomaly models, no LLM-written summaries in the prototype.

## Consequences
Every number is explainable ("How we found this"); no API keys, cost or nondeterminism. AI features can be revisited after the prototype.
