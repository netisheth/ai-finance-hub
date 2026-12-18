# AI Finance Hub

**See where the household spent money, review charges worth a second look and check the fine print on the same four cards.**

Mike and Sara spent **$6,765.39** in November. Their statement history shows two Netflix charges on different cards. Are both plans still needed? A second question comes up before a trip abroad. Which card charges a foreign transaction fee, and where does the issuer say so?

[![November overview for Mike and Sara with a monthly spending trend, four cards, review items and category totals](docs/images/four-cards/overview.png)](docs/images/four-cards/overview.png)

[Walkthrough](docs/demo.md) · [Architecture](docs/architecture.md) · [RAG experiments](docs/ask-my-cards.md) · [Evaluation review](docs/evaluation-review.md) · [Screenshots](docs/images/four-cards/)

## Walk through the household

| Screen | Try it | Phone |
| --- | --- | --- |
| [Overview](docs/images/four-cards/overview.png) | Compare November with October. Select a category to see its charges. | [View](docs/images/four-cards/phone-overview.png) |
| [Explore](docs/images/four-cards/explore.png) | Select Shopping. Compare 12 months, then group by merchant, card or cardholder. Select a row to see its transactions. | [View](docs/images/four-cards/phone-explore.png) |
| [Opportunities](docs/images/four-cards/opportunities.png) | Inspect the 24 purchases behind the estimate for kids’ expenses. | |
| [My wallet](docs/images/four-cards/wallet.png) | Check annual rewards after fees. Type a question about a benefit and follow its citations. | [View](docs/images/four-cards/phone-wallet.png) |

In November, **Shopping** fell $321.69 from October. Target accounted for $214.64 of that drop. Explore calculates the largest change in the same direction as the total, including groups that disappeared since the previous period. **View charges** opens the exact transactions behind a finding. Use **Back to review** to return or open the full category to investigate further.

The [synthetic household](data/sample/four_cards/) has 2,003 transactions over 24 months. Spending, recurring charges and rewards use explicit rules. For example, the same $24,094 of kids’ purchases at 1% and 2% produces an **estimated $240.94 difference**. That assumes eligible purchases, points worth 1¢ and full payment of the Citi balance. The comparison covers December 2025 through November 2026. Changing the dashboard month keeps that annual period fixed.

## Ask My Cards

Ask about Chase Sapphire Preferred, Amex Gold, Citi Double Cash or Discover it. Choose one card to restrict the search, or leave **All 4 cards** selected. In that mode, naming one product narrows the search automatically.

- **“Which card has no foreign transaction fee?”** Compare **Search scope** with the cards listed under **Cited**. Open **View sources** to read the supporting excerpts.
- **“What trip delay coverage does the Citi Double Cash have?”** In the saved run, the best Citi passage scored 0.41 against a 0.45 cutoff. The assistant declined to answer. Missing evidence does not establish that a benefit is absent.

[![Ask My Cards in the wallet, alongside annual reward estimates and fees](docs/images/four-cards/wallet.png)](docs/images/four-cards/wallet.png)

### Follow a citation

In the December 18 recheck, **all four cards** were eligible for the fee question. The [v4 pipeline](app/ask_backend.py) combined keyword and vector search across nine documents. Voyage reranked 20 candidates. The answer model saw five passages and cited four of them, covering Amex and Citi. Select `[5]` in that answer to see the Citi agreement excerpt from page 5. The saved terms leave Chase and Discover fees unresolved.

[![The foreign fee question moves from four eligible cards through search and reranking to a cited answer. Weak evidence stops generation on the Citi trip-delay question.](docs/images/ask-answer-path.png)](docs/architecture.md#what-happens-when-someone-asks-a-question)

The model receives no automatically attached transactions or chat history. Treat each question as independent. Questions and evidence use external services, so keep personal details out of the input. This demo uses synthetic data and has no bank connections.

[Compare both wallet replies](docs/ask-my-cards.md#try-two-questions) · [Explore the two data paths](docs/architecture.md) · [Inspect the request handler](app/ask_ui.py) · [See how the wallet displays sources](app/client/wallet.js)

## What the evaluation found

The app keeps **v4**. In the [original experiments](evals/results/lab_report.md), v5 searched each card separately and used up to eight passages. It found more reference quotes (77% vs. 73%), but the share of fully supported answers fell from 88% to 59%.

On December 18, 2026, I repeated the [20 original questions](evals/golden_set.yaml) with v4 and tested [24 additional scenarios](evals/extended_checks.yaml) separately. The dashboard, tracing and evaluation tools use the same answer pipeline.

| Measure | Saved v4 | v4 recheck | Extended checks |
| --- | ---: | ---: | ---: |
| Questions with a reference quote in the top five | 16/17 | 16/17 | 18/18 |
| Individual claims judged supported | 97% | 98.3% | 91.5% |
| Answers with every claim judged supported | 15/17 | 14/17 | 12/17 |
| Correct refusals | 3/3 | 3/3 | 6/6 |
| Incorrect refusals | 0 | 0 | 0 |
| Mean correctness out of 5 | 3.71 | 3.76 | 4.78 |

One extended answer lacked a claim grade. A separate issue emerged when the judge challenged a correct calculation because it never saw the purchase amount in the question. The assistant also missed evidence in some comparisons. In one case, all five final passages came from Chase even though the question asked about Chase and Amex.

[Read the evaluation review](docs/evaluation-review.md) for the actual questions, grading limits, response times and next experiments. The [historical version table](evals/results/lab_summary.csv) preserves the original results.

## Run locally

Use Python 3.12 from the project root. For a fresh environment on macOS or Linux, run the following commands. The dashboard, filters and estimates work without API keys.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r app/requirements.txt
python -m streamlit run app/app.py
```

Open [localhost:8501](http://localhost:8501). On Windows, activate with `.venv\Scripts\Activate.ps1`. The browser assets ship with the app. There is no frontend build step.

### Enable live questions

**Already configured for Week 2?** Keep the same environment, local files and Pinecone index. Run `python scripts/check_demo_setup.py --live` before launching. It checks local prerequisites offline. Try both questions above to confirm live access.

For a new installation, install `notebooks/requirements.txt` in the same environment. Supply `VOYAGE_API_KEY`, `PINECONE_API_KEY` and `OPENROUTER_API_KEY` via a local `.env` or environment variables. Use [.env.example](.env.example) as a template. Keep keys and issuer documents out of Git.

Place the [nine expected files](app/issuer_files.py) in `data/corpus/raw/`. The [manifest](data/corpus/sources.yaml) lists issuer sources and additional optional documents. For a fresh index, follow [notebook steps 1–4](notebooks/README.md) with the same snapshot. Step 4 replaces the `learn` namespace in `ask-my-cards`. Skip it if the existing index matches. Missing setup produces a configuration message when asking a question.

For local testing, [trace a question](docs/ask-my-cards.md#trace-a-question-locally) to see which documents appeared in each search, which passages reached the model and which it cited. Recording is off by default.

Run `python scripts/evaluate_cards.py --traces` to review recorded questions offline. Open
[Step 8](notebooks/learn/step8_evaluate.ipynb) for the scorecard, per-question evidence
and run comparisons. The [evaluation guide](docs/ask-my-cards.md#evaluate-your-questions)
also covers live questions, test files and the optional model judge. Run the
[24 additional checks](evals/extended_checks.yaml) separately from the
[original benchmark](docs/ask-my-cards.md#recheck-v4-and-test-new-questions).

### Try the portfolio preview

The separate [Streamlit preview](https://github.com/netisheth/ai-finance-hub/blob/demo/streamlit-public/demo/README.md) pairs the synthetic household with 15 saved examples. It runs without API keys. Its interface can differ from this build. For the live walkthrough and evaluation, use `app/app.py` on this branch.

## Verify the build

```bash
python scripts/generate_four_cards.py --check
python tests/validate_four_cards.py
python tests/validate_ask_ui.py
python tests/validate_trace.py
python tests/validate_evaluations.py
node tests/validate_opportunities.js
```

The wallet tests use simulated provider calls. Node.js is only needed for the JavaScript checks. See the [test guide](docs/testing.md) for the browser walkthrough, live checks and screenshot commands.

The [original dashboard](app/classic.py) and households H1–H3 remain available with `python -m streamlit run app/classic.py`. The [decision log](docs/decisions/README.md) explains the four-card consolidation. The [notebooks](notebooks/README.md) document how the RAG pipeline was built and evaluated.
