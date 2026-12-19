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
| Optional local tracing | [eval_trace.py](../app/eval_trace.py) | Observes rankings, timings, citations and outcomes during a request. Recording wallet questions is off by default. |
| Evaluation | [evaluate_cards.py](../scripts/evaluate_cards.py) and [card_metrics.py](../scripts/card_metrics.py) | Run live questions, review recorded ones offline and calculate metrics. [Step 8](../notebooks/learn/step8_evaluate.ipynb) supports inspection, comparisons and human review. |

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

### Public Streamlit demo

The [public app](https://ask-my-cards.streamlit.app/) runs `demo/streamlit_app.py` on the [demo branch](https://github.com/netisheth/ai-finance-hub/blob/demo/streamlit-public/demo/README.md#how-the-limits-work).
It checks for a saved example that matches the question and card selection. A match returns one
of 15 saved replies without calling Redis or an AI provider.

The server accepts questions of up to 300 characters and allows 5 live attempts per session.
Upstash Redis reserves one of 10 shared attempts using a counter dated in UTC.
At midnight UTC, new requests use a new counter. Redis receives no question text. The server
checks the OpenRouter key’s budget before retrieval. If either check fails, it skips the live
search. A refusal or error after reservation still counts. The dashboard and saved examples
remain available. Read about the [public demo limits](ask-my-cards.md#public-demo-limits).

### What happens when someone asks a question

[![From the foreign fee question through hybrid retrieval, an evidence check and generation to citations in My wallet. The Citi delay example stops before generation.](images/ask-answer-path.png)](images/ask-answer-path.png)

1. **Receive a question.** Streamlit receives the text, selection and a request ID.
   Passive reruns do not resubmit that question. The adapter validates the input and maps the
   selection to a card in the document collection.
2. **Scope the search.** A selected card takes priority. Otherwise, the backend looks for a single
   named product using whole-word matches. With no unique match it searches across all four cards.
   Each question stands alone, even when earlier turns are visible.
3. **Retrieve two ranked lists.** BM25 looks for matching terms in the local chunks.
   Voyage `voyage-4` embeds the question for vector search in Pinecone. Each path returns up
   to 20 matches and applies the same product filter when one is set.
4. **Merge and rerank.** Reciprocal rank fusion gives each chunk `1 / (60 + rank)` for each
   list it appears in. The backend sums these contributions by chunk ID. Voyage `rerank-2.5`
   scores up to 20 candidates against the question and returns the top five or fewer.
5. **Check the evidence.** If there are no passages or the best score falls below 0.45,
   the backend declines before generation. For the Citi trip-delay question (Q20), the best
   score in the recheck was 0.406. The wallet showed the Citi scope and suggested checking
   with the issuer. A low score cannot establish whether a benefit exists.
6. **Generate from numbered sources.** Prompt v2 gives Claude Sonnet 5.5 via OpenRouter
   the system rules, passages in rank order with card, document and page attributes, a
   reminder to decline if evidence is insufficient, and finally the question. It asks the
   model to cite each fact, name the product and identify gaps in partial answers.
7. **Check the draft.** The backend recognizes an explicit refusal, rejects an answer with
   no citation numbers and withholds the whole draft if any number is out of range.
   The wallet distinguishes missing evidence, invalid citations and service errors.
8. **Show the evidence.** The [wallet](../app/client/wallet.js) displays the effective scope,
   the distinct cards cited and the number of cited passages above the answer. Selecting
   an inline citation opens **View sources** at the corresponding document, page and excerpt.
   The excerpt can be shorter than the passage sent to the model.

### Follow a citation back to the page

In the December 18 recheck, Q04 asked which card had no foreign transaction fee. All four
cards were eligible. The top five passages covered two of them. The model cited four
distinct passages, so the wallet showed **View sources (4)**.

| Passage ID in the prompt | Document | Page | Used in the answer |
| --- | --- | ---: | --- |
| `[1]` | Amex Gold card terms | 21 | Issuer fee and possible third-party fees |
| `[2]` | Amex Gold card terms | 2 | Fee table |
| `[3]` | Amex Gold card terms | 2 | No |
| `[4]` | Amex Gold card terms | 22 | Possible third-party fees |
| `[5]` | Citi Double Cash agreement | 5 | 3% of the amount after conversion to U.S. dollars |

Two chunks from page 2 have different IDs. The wallet retains the original numbers when
it hides uncited passages. The page number and citation number happen to match for Citi.

### How the question changes the path

| Question from the saved runs | What the app did | What the user can verify |
| --- | --- | --- |
| X23 · How much did Sara pay for Netflix in November? | The issuer search scored 0.325 and stopped. The chat never sees the ledger. | In [Explore](user-journey.md), the November 26 row shows $17.99. |
| X06 · What do I earn when I spend $180 on Citi Double Cash and pay the full eligible balance? | The card name narrowed both searches to Citi. The question supplied the amount and payment assumption. | [The answer](examples.md#what-would-change-if-the-household-used-citi) gave 180 points at purchase and 180 on payment. |
| Q18 · What is my current points balance? | The top score of 0.606 cleared the cutoff. The model declined after reading the passages. | Issuer rules cannot establish a personal balance. |
| X20 · Compare trip delay payouts on Amex Gold and Chase Sapphire Preferred. | No unique card name narrowed the search. Reranking kept five Chase passages. | The answer was incomplete. [Inspect where Amex dropped out](evaluation-review.md). |

Selecting a card overrides automatic detection. [Four runs of the same question](ask-my-cards.md#one-question-four-card-selections) show why a high match score alone cannot establish coverage.

### What gets recorded and graded

When [local tracing](ask-my-cards.md#trace-a-question-locally) is enabled, the adapter
starts a trace before the backend call. It records each stage as it runs and saves one file
on completion or failure. The live evaluation runner captures the same stages independently.
Neither recorder repeats a search. The wallet never runs the model judge.

| Check | Inputs | What it can establish |
| --- | --- | --- |
| Runtime citation validation | Draft citation numbers and number of final passages | Each reference points to an available passage. |
| Optional claim review | Answer and cited passages with card, document and page labels | Whether a separate model finds support in the cited text. The judge currently lacks the original question in this step. |
| Optional correctness review | Question, answer and reference answer | Whether the answer covers the expected facts, scored from 1 to 5. |

The [evaluation review](evaluation-review.md) shows why those checks can disagree.
[Step 5](../notebooks/learn/step5_answer.ipynb) demonstrates LangGraph. Streamlit calls
the Python functions directly.

## What leaves the app

The browser receives the synthetic household for local interaction. A question event carries
the typed question, the card selection and a request ID. The model workflow does not attach
the transaction ledger, dashboard filters or chat history. Text entered into the question box
does go to external services, so keep account identifiers and private financial details out of it.

The local app reads provider keys from its environment. The public app uses Streamlit Secrets. Voyage processes the query and reranking
candidates, Pinecone stores issuer vectors and metadata, and the answer model receives the
selected passages and question. A missing file, provider error or setup problem is distinct
from a refusal. The spending views remain usable without the issuer files or provider keys.
The optional live judge also uses OpenRouter. Offline trace imports make no provider calls.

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
