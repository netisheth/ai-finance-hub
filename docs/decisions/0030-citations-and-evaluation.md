# 0030 · Scope, citations and local evaluation

**Implemented on main · December 18, 2026**

## Context

A user asked which card avoids a foreign transaction fee. The answer mentioned two cards, yet the wallet contained four. It was hard to tell whether the other cards had been searched.

## Decision

Show the effective **Search scope**, the distinct cards under **Cited** and a numbered excerpt for each cited passage. Keep the source numbers assigned in the prompt. A user can move from a claim directly to the relevant document, page and excerpt.

In [decision 0028](0028-ask-my-cards-rag.md), the refusal string belongs to the internal prompt. The wallet explains missing evidence or unverified citations in plain language. A configuration or provider failure has its own message. Streamlit uses the shared Python functions directly. LangGraph illustrates the flow in Step 5.

Keep raw rankings in [opt-in local traces](../ask-my-cards.md#trace-a-question-locally). Record each stage during the actual request. The wallet makes no judge calls. Use the script or Step 8 notebook to review a trace offline or run a newly graded question separately.

## Consequences

The original v4 benchmark stays reproducible against its saved snapshot. The [December 18 runs](../../evals/README.md) use the same settings and separate question sets. The published table omits raw prompts, issuer passages and generated answers. Recording is off by default. Clearing the chat does not remove local trace files.
