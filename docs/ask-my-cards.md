# Ask My Cards

**A cited Q&A assistant over the issuers' own card terms.** Ask about rewards, fees or benefits for four
cards (Chase Sapphire Preferred, Amex Gold, Citi Double Cash, Discover it). Every fact cites the document and
page it came from. When the documents don't answer, it says "Not in the documents."

This is the Week 2 project (RAG) of the AI Finance Hub. It lives in the app as the **Ask my cards** page and
in [`notebooks/learn/`](../notebooks/README.md), with one notebook per pipeline step.

## Results (final version, v4)

| Measure | Result | Target |
| --- | --- | --- |
| Proof found in the top 5 (hit@5) | 94% | |
| Answers with every claim supported by a cited source | 88% | |
| Claims supported by a cited source | 97% | at least 90% |
| Must-refuse questions refused | 3 of 3 | 3 of 3 |
| Answerable questions wrongly refused | 0 | 0 |
| Time per answer | about 6 s (1 to 13 s) | under 15 s |
| Cost per answer | about $0.02 | |

Scored on a 20-question golden set ([`evals/golden_set.yaml`](../evals/golden_set.yaml)): 4 single-document,
9 comparison, 4 fine-print and 3 must-refuse questions, each with a reference answer and exact proof quotes.
The full results are in [`evals/results/`](../evals/results/).

## How it works

```
Build once:  9 issuer docs ─► read + clean ─► chunk (1,200 chars, 150 overlap) ─► embed (voyage-4) ─► Pinecone + BM25

Each question:
  question ─► card filter ─► hybrid search ─► merge (RRF) ─► rerank ─► score check ─► generate ─► citation check ─► answer
              (1 card named:  (BM25 top 20 +    (k = 60)     (rerank-2.5,  (best score   (Claude       (every [n]
               search only it)  Pinecone top 20)               top 5)        ≥ 0.45?)      Sonnet 5.5)   valid?)
                                                                                 │             │             │
                                                                                 └────── "Not in the documents." ──┘
```

- **Corpus:** 9 documents, 425 chunks. The issuer documents are not committed because they belong to the
  issuers. [`data/corpus/sources.yaml`](../data/corpus/sources.yaml) lists each file, where it came from and
  its date.
- **Cleaning:** lines that repeat on at least half of a document's pages (headers, footers, URLs) are dropped.
- **Chunking:** fixed chunks scored slightly better than structure-aware ones (keyword hit@5 65% vs 59%) and
  are simpler. Each chunk keeps its card, document and page, which become the citation.
- **Hybrid search:** keyword search finds exact terms ("$325", "Costco"), and meaning search finds paraphrases
  ("broken phone" for purchase protection). Rerank orders the merged list.
- **Three refusal checks:** weak evidence (before the model is called), the model's own refusal, and missing
  or invalid citations.
- **Prompt (v2):** rules first, then the sources in `<context>` tags (best first, each labelled with its card,
  document and page), then a refusal check, with the question last. The text is in
  [`notebooks/learn/lab.py`](../notebooks/learn/lab.py).
- **Judge:** a different model family (GPT-5 mini) splits each answer into claims and checks each one against
  the cited sources.

## What was tried

Each version changes one thing ([`step7_experiments.ipynb`](../notebooks/learn/step7_experiments.ipynb)).

| Version | Change | Fully supported | Must-refuse | Outcome |
| --- | --- | --- | --- | --- |
| v1 | Hybrid search + rerank, first prompt | 61% | 2 of 3 | Q19 (future fee) hedged instead of refusing |
| v2 | Card filter for one-card questions | 56% | 2 of 3 | Q20's top score fell from 0.79 to 0.41 |
| v3 | Prompt v2 (slide-11 order, refusal check last) | 75% | 3 of 3 | Fixed Q19, but wrongly refused q01 |
| **v4** | **Minimum rerank score 0.45** | **88%** | **3 of 3** | **Q20 refused before the model; no wrong refusals. Final** |
| v5 | Per-card search, 8 chunks (2 per card) | 59% | 3 of 3 | Evidence 0.73 to 0.77, but answers padded; not kept |

What the numbers say:

- **Framing beats volume.** Retrieval barely moved (hit@5 0.94 throughout). The gains came from how the
  evidence was presented and when the system refused. Giving the model more chunks (v5) made answers worse.
- **Rerank scores alone can't decide refusals.** Answerable questions scored 0.58 to 0.76 and must-refuse
  ones 0.61 to 0.79. A cutoff only works after the card filter removes other cards' text.
- **Check the judge.** The first judge marked correct claims as unsupported, because cleaned chunks no longer
  named the card. Labelling each source with its card fixed it. Re-scoring the same answers moves the scores
  by about 0.05, so smaller gaps are noise.

## Known gaps

- **Not in the corpus:** Amex trip delay hours, the Chase and Discover foreign transaction fees, and the Amex
  warranty and rental car terms. The right answer to those is partial.
- **Comparison questions are the weakest** (correctness 3.7 of 5). With 5 chunks for 4 cards, a card can be
  missed, and the Amex Membership Rewards table (about 20 Amex cards) can crowd out the Gold card's own terms.
- **Freshness is manual:** re-download a document, update its date in `sources.yaml` and re-run Step 4. The
  Discover 5% calendar changes every quarter.
- **Skipped on purpose:** agentic RAG and GraphRAG. The questions are one-shot lookups over a small, fixed
  corpus, so neither had a job to do.

## Run it

See [`notebooks/README.md`](../notebooks/README.md). In short: put the documents in `data/corpus/raw/`, copy
`.env.example` to `.env` and add the Voyage, Pinecone and OpenRouter keys, then
`pip install -r notebooks/requirements.txt` and run the notebooks in order. Once Step 4 has filled Pinecone,
the app's **Ask my cards** page works too. Without the keys, that page says what is missing, and the rest of
the app runs as before.
