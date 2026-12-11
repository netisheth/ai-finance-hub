# 0005. Prototype on sample data, no bank connections

- **Date:** 2026-12-11
- **Status:** Accepted

## Context
The goal is to prove the dashboard is useful before dealing with bank integrations, security,
and data cleaning.

## Decision
Build the prototype entirely on generated sample data. No bank, aggregator, or financial
institution connections. Card rewards, points and offers are out of scope for this phase.

## Consequences
- Fast iteration, no credentials or personal data involved.
- Real-world messiness (merchant name variants, categorization) is deferred to a later pipeline phase.
