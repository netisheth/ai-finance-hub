# 0009. Planted scenarios with an answer key

- **Date:** 2026-12-11
- **Status:** Accepted

## Decision
The generator plants known scenarios (duplicate subscriptions, price creep, promo expiry, trial
conversion, forgotten subscriptions, fees, double charges, spikes, suspicious charges, lifestyle
creep) and writes them to `data/sample/answer_key.csv` with dates, merchants and cards.
The generator is seeded so output is identical on every run.

## Why
Every dashboard insight can be tested against a known right answer, and changes to the
generator are reviewable as diffs.
