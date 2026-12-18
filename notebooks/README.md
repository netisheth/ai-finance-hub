# Ask My Cards notebooks

Ask My Cards is a RAG assistant that answers questions about four credit cards (Chase Sapphire Preferred,
Amex Gold, Citi Double Cash, Discover it) from the issuers' own terms, with citations, and refuses when the
documents don't say. Each notebook in `learn/` builds one step of the pipeline. Read them in order.

| Notebook | What it does | Needs keys |
| --- | --- | --- |
| `learn/step1_read.ipynb` | Read the PDFs page by page and spot noise lines | No |
| `learn/step2_chunk.ipynb` | Cut pages into labelled 1,200-character chunks; fixed vs structure-aware | No |
| `learn/step3_keyword_search.ipynb` | BM25 keyword search and the first hit@5 score | No |
| `learn/step4_meaning_search.ipynb` | Voyage embeddings, Pinecone, hybrid search (RRF) and rerank | Voyage, Pinecone |
| `learn/step5_answer.ipynb` | Answer with citations or refuse; the same flow as a LangGraph graph | + OpenRouter |
| `learn/step6_test.ipynb` | Score the 20 golden questions: retrieval, refusals, faithfulness, correctness | All three |
| `learn/step7_experiments.ipynb` | Compare versions v1 to v5 side by side, with latency and cost | All three |
| [Step 8](learn/step8_evaluate.ipynb) | Test new questions, inspect wallet traces, grade answers and compare runs | Only for live runs |

`learn/lab.py` contains the shared pipeline. For an already configured app,
go straight to [Step 8](learn/step8_evaluate.ipynb). It opens offline. You can
review results without repeating the earlier steps or rebuilding the index.
See the [evaluation commands](../docs/ask-my-cards.md#evaluate-your-questions).

## Run them

**Keep a matching index in place.** Step 4 rebuilds the `learn` namespace in `ask-my-cards`. For a working app, skip the rebuild and use [Step 8](learn/step8_evaluate.ipynb) for new tests. The [44 saved results](../evals/README.md) are available without credentials.

1. Put the issuer documents in `data/corpus/raw/` (see `data/corpus/sources.yaml`; the documents are not
   committed because they belong to the issuers).
2. Copy `.env.example` to `.env` and fill in `VOYAGE_API_KEY`, `PINECONE_API_KEY` and `OPENROUTER_API_KEY`.
   `.env` is git-ignored.
3. `pip install -r notebooks/requirements.txt`
4. Run the notebooks in order. Steps 1 to 3 run without keys.

The original runs encountered Voyage rate limits. Steps 4, 6 and 7 pause and save their progress so a run can resume.

The final results (v1 to v5 side by side, per-question grid, latency and cost) are in
[`evals/results/`](../evals/results/). The write-up is in [docs/ask-my-cards.md](../docs/ask-my-cards.md).
