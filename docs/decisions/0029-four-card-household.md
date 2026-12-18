# 0029 · One four-card demo household

**December 18, 2026 · Implemented on main**

## Context

The first dashboard illustrated three households. Each held only one of the four products covered by the issuer corpus. A user could see one wallet on the dashboard and a different set of cards when asking a question.

## Decision

Use one synthetic household, H4, on Overview, Explore, Opportunities and My wallet. Derive its spending from H2, map the four products to the existing issuer documents and replace the membership fee rows. Retain the [original households](../../data/sample/) and [classic entry point](../../app/classic.py).

Use the same transaction rows for totals, filters and the charges behind each finding. Label the annual estimate separately from the selected month. The benefit highlights are short, fixed prompts for exploration. Only the **Ask** action requests a document-grounded answer.

Keep [decision 0028](0028-ask-my-cards-rag.md) in force. Pass the question and optional card through the UI adapter. Keep the corpus, index, retrieval settings, prompts, refusals and citation checks fixed. Preserve the 20-question benchmark and score the 24 additional checks separately. The chat displays prior turns in browser memory. The model handles each turn independently.

## Consequences

- The wallet and document collection refer to the same products. Changing a transaction or an illustrative reward multiplier requires no index rebuild.
- The dashboard can run without credentials. Testing a live answer still requires the local issuer snapshot, matching index and provider access.
- The [assumptions](../../data/sample/four_cards/README.md) simplify eligibility and redemption value. No reward estimate proves an actual credit or account balance.
- The [test guide](../testing.md) separates household arithmetic, offline question handling and live evidence checks.
