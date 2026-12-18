# AI Finance Hub architecture

The app answers two kinds of question. **“What did we spend?”** uses the household ledger.
**“What does this card cover?”** uses issuer documents. Both views refer to the same four
products, but each has its own evidence and calculation path.

[![Two paths through AI Finance Hub. Python and the browser compute household spending. A separate search over issuer documents returns cited card terms or declines to answer.](images/finance-hub-architecture.png)](images/finance-hub-architecture.svg)

[Open the scalable diagram](images/finance-hub-architecture.svg) or [read the RAG experiments](ask-my-cards.md)

## One purchase, two questions

In **Opportunities**, Mike and Sara can inspect 24 kids’ purchases totaling **$24,094** on Amex Gold
from December 2025 through November 2026. At the demo rates, that spending earns $240.94 at 1%
or $481.88 at 2%. The $240.94 difference is an estimate for the same purchases. The check on the
arithmetic is the list of 24 charges in **Explore**.

A follow-up question about **how Citi Double Cash earns its second 1%** belongs in **My wallet**.
The app can send the question and the selected product to Ask My Cards. The answer must cite
issuer terms. It cannot establish whether Mike paid the balance. Full payment is an assumption
in the comparison, and the spending rows stay out of retrieval and generation.

## Application components

| Responsibility | Code | How it works |
| --- | --- | --- |
| Streamlit host | [app.py](../app/app.py) | Serves one bundled browser component, caches the synthetic household and routes new question events. |
| Four-card household | [household.py](../app/household.py) | Validates card identities and transaction rows, converts dollars to integer cents and computes yearly reward estimates and fees. |
| Browser interface | [app/client](../app/client/) | HTML, CSS and JavaScript render Overview, Explore, Opportunities and My wallet. Filtering, charts and transaction detail use the same set of rows. |
| Question handling | [ask_ui.py](../app/ask_ui.py) | Checks question length and card selection, maps the selected product to its corpus name and returns a cited answer, a refusal or an error. |
| RAG configuration | [ask_backend.py](../app/ask_backend.py) | Loads the cached search resources and calls the v4 retrieval and answer functions. |
| Shared RAG code | [lab.py](../notebooks/learn/lab.py) | Implements document preparation, search, prompt construction, generation and citation checks. The experiments use these same functions. |

### Spending and rewards

The [four-card generator](../scripts/generate_four_cards.py) derives household H4 from the synthetic
H2 family. It maps the products to the four covered by the issuer corpus, updates membership fees
and drops balance payments to avoid counting purchases twice. The [two CSVs](../data/sample/four_cards/)
hold 2,003 rows across 24 months and four cards. No bank connection is required.

The monthly total adds purchases, fees and interest, with refunds recorded as negative amounts.
For November 2026, the four card totals sum to $6,765.39 across 73 rows. The annual rewards view
uses a separate, labeled 12-month period. It applies the demo rates to purchases and refunds,
rounds once per card and deducts that card’s annual fee. It does not infer an actual points balance,
quarterly activation or redeemed credits. The [household tests](../tests/validate_four_cards.py)
check the totals, product mappings and reconciliation to the source rows.

The [browser rules](../app/client/findings.js) keep each finding with the transactions behind
it. They compare specific merchants in this demo, including Netflix, Spotify, GEICO and daycare.
Two recurring charges can indicate separate accounts, so the overlap estimate assumes that
the smaller payment could stop. A price increase instead measures **added cost**. Adding the
two would overstate what the household could save.

### Document preparation

The [issuer manifest](../data/corpus/sources.yaml) records document sources. The evaluated
snapshot used eight PDFs and a Markdown file containing calendar footnotes. The notebooks built
the Pinecone index ahead of time. On first use, the app reads the local files, reconstructs the
BM25 index and connects to the existing Pinecone index `ask-my-cards`, namespace `learn`.

For documents of at least three pages, the cleaner removes lines repeated on at least half the
pages. Each page becomes chunks of up to 1,200 characters with 150 characters of overlap.
The evaluated snapshot produced 425 chunks carrying card, document and page metadata.
If the issuer files change, rebuild the vector index from the same snapshot so local and remote
chunk IDs agree. A change to the demo ledger alone requires no reindexing.

### What happens when someone asks a question

1. **Scope the search.** A selected card takes priority. Otherwise, the backend looks for a single
   named product using whole-word matches. With no unique match it searches across all four cards.
   Each question stands alone, even when earlier turns are visible.
2. **Retrieve two ranked lists.** BM25 looks for matching terms in the local chunks.
   Voyage `voyage-4` embeds the question for vector search in Pinecone. Each path returns up
   to 20 matches and applies the same product filter when one is set.
3. **Merge and rerank.** Reciprocal rank fusion combines ranks by chunk ID with a rank constant
   of 60. The best 20 candidates go to Voyage `rerank-2.5`, which selects up to five passages.
4. **Decide whether to generate.** If the best score is below 0.45, the backend declines before
   calling the answer model. Otherwise, prompt v2 gives the model the question and numbered
   evidence through OpenRouter. It permits a partial answer that identifies missing evidence.
5. **Validate citations.** The interface withholds rejected drafts and distinguishes insufficient
   evidence from missing or invalid citations. Each reply shows the effective search scope.
   Accepted answers list the cards cited and link to the corresponding documents, pages and excerpts.
   The evaluation trace retains the original outcome and reason.

The citation check tests whether the numbers refer to retrieved passages. Whether the passage
actually supports a claim is a separate question, measured in the [saved evaluation](../evals/results/lab_report.md).
The judge runs during evaluation. [Step 5](../notebooks/learn/step5_answer.ipynb) demonstrates
LangGraph, while Streamlit calls the Python functions directly.

## What leaves the app

The browser receives the synthetic household for local interaction. A question event carries
the typed question, the card selection and a request ID. The model workflow does not attach
the transaction ledger, dashboard filters or chat history. Text entered into the question box
does go to external services, so keep account identifiers and private financial details out of it.

The server keeps provider keys in its environment. Voyage processes the query and reranking
candidates, Pinecone stores issuer vectors and metadata, and the answer model receives the
selected passages and question. A missing file, provider error or setup problem is distinct
from a refusal. The spending views remain usable without the issuer files or provider keys.

## Running and checking both interfaces

Run these commands from the repository root after [installing the app dependencies](../README.md).

```bash
python scripts/generate_four_cards.py --check
python tests/validate_four_cards.py
streamlit run app/app.py
```

The first two checks run without provider credentials. With Node installed, run
`node tests/validate_opportunities.js` to check how the findings respond to changed or
missing charges. For the live assistant, see the
[notebook setup](../notebooks/README.md) and [testing guide](testing.md).

The original dashboard remains available with `streamlit run app/classic.py`.
It uses the H1–H3 sample households, sidebar filters and Plotly views. The original
pandas modules for insights, rewards, recurring expenses and findings remain available
for their regression tests. Its earlier [design decisions](decisions/README.md)
explain how that implementation evolved.
