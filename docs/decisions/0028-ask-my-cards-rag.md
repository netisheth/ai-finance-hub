# 0028. Ask My Cards: a cited Q&A assistant over card documents

- Status: Accepted
- Date: 2026-12-16
- Amends: [0011](0011-no-ai-in-v1.md) (no AI in version 1)
- Design and results: [ask-my-cards.md](../ask-my-cards.md)

## Context
The roadmap lists "AI, carefully: a plain-English question box, on top of the rules, never instead of them".
Card rewards (0019) already answer "which card should this purchase go on" with rules. What the dashboard
cannot answer is what the card documents say: coverage, exclusions, what counts as a category, fees.

## Decision
- Add Ask My Cards, a retrieval-augmented assistant that answers only from issuer documents and cites the
  page. If the documents do not support an answer, it says "Not in the documents."
- Spending numbers stay rule-based. The assistant does not compute rewards or read transactions.
- Stack: BM25 + Pinecone hybrid search, Voyage embeddings (voyage-4) and reranking (rerank-2.5), an LLM
  through OpenRouter (Claude Sonnet 5.5 answers, GPT-5 mini judges), LangChain for the model calls and
  LangGraph for the answer flow. Keys live in `.env`, never in the repository.
- The settings come from measured experiments, not defaults: prompt v2, a card filter, and a minimum rerank
  score of 0.45 (v4 in `notebooks/learn/step7_experiments.ipynb`).
- Issuer documents are not committed; `data/corpus/sources.yaml` records where each came from and when.

## Consequences
The app now has API keys, cost (about 2 cents an answer) and nondeterminism, but only on the Ask page.
Every other page still runs offline. Answers can go stale when issuers change terms, so the manifest keeps
each document's date. A 20-question golden set measures retrieval and faithfulness before any change ships.
