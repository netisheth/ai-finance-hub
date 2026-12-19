# AI Finance Hub

**[Open the Streamlit demo](https://ask-my-cards.streamlit.app/)** and go to **My wallet → Ask my cards**. Type your own question about card terms or choose a saved example. No sign-in or API key is needed.

[Live question limits](docs/ask-my-cards.md#public-demo-limits) are **5 attempts per session** and **10 per day across all visitors**. The shared limit resets at midnight UTC. The dashboard and all **15 saved examples** remain available after either limit.

Mike and Sara spent **$6,765.39** across four cards in November. Their subscription spending more than doubled. Two Netflix charges stand out. Did either one cause the increase?

**AI Finance Hub** lets a household investigate spending and check the terms of the same cards. Explore shows the transactions behind each total. Ask My Cards looks up fees and benefits in issuer documents and cites the relevant pages.

[Run locally](#run-locally) · [Follow the household](docs/user-journey.md) · [See worked examples](docs/examples.md) · [Demo script](docs/demo.md) · [Review the evaluations](docs/evaluation-review.md)

[![November overview for Mike and Sara with spending, four cards, items to review and categories](docs/images/four-cards/overview.png)](docs/images/four-cards/overview.png)

## Start with the charges

| In the app | What to try |
| --- | --- |
| [Overview](docs/images/four-cards/overview.png) | Open **Two Netflix charges** under **Worth reviewing**. |
| [Opportunities](docs/images/four-cards/opportunities.png) | Choose **View 2 charges**. The $215.88 annual estimate assumes the smaller $17.99 plan could stop. Both subscriptions may be intentional. |
| [Explore](docs/images/four-cards/subscriptions.png) | Select **Explore all subscriptions**. November rose from $131.91 to $270.91. Netflix stayed at $42.98. A $139 Amazon Prime charge explains the increase. |
| [My wallet](docs/images/four-cards/wallet.png) | Compare the four cards and ask about a fee. Select a citation to check the card, document, page and excerpt. |

The [sample household](data/sample/four_cards/) contains 2,003 synthetic transactions over 24 months. Spending and estimated rewards use fixed rules. Annual estimates cover December 2025 through November 2026 even when the selected month changes. The app has no bank connection.

[Page guide](docs/pages.md) · [Mobile screenshots](docs/images/four-cards/README.md) · [More starting points](docs/overview.md)

## Ask My Cards

In **My wallet → Ask my cards**, keep **All 4 cards** selected and choose **“Which card has no foreign transaction fee?”** Open **View sources** to compare the Amex Gold terms on page 21 with the Citi Double Cash agreement on page 5. The saved terms leave Chase and Discover unresolved.

The screenshot below shows the original evaluation run. The demo’s saved examples are shorter, so citation numbers can differ. Look for **Live** on a new answer and **Saved example** on a replay.

[![Saved fee answer replayed in the four-card wallet with two cards cited and four source passages](docs/images/four-cards/wallet-fee.png)](docs/ask-my-cards.md#try-two-questions)

Next, select **“What trip delay coverage does the Citi Double Cash have?”** Naming Citi narrows both searches. The best match in the saved run scored 0.406, below the 0.45 cutoff. The app stopped before generation and suggested checking with the issuer.

Each question stands alone. A selected card takes priority over automatic detection. The assistant receives no transaction rows or earlier chat turns. Keep personal information out of the question box because live questions use external services.

[How a question becomes a citation](docs/architecture.md#what-happens-when-someone-asks-a-question) · [One question across four cards](docs/ask-my-cards.md#one-question-four-card-selections) · [Inspect a local trace](docs/ask-my-cards.md#trace-a-question-locally)

## What the tests found

Live questions use **v4**. In the [original experiments](evals/results/lab_report.md), v5 found more reference phrases but reduced the share of fully supported answers from 88% to 59%.

| December 18, 2026 | Passed / graded | Reference phrases in top five | Claims supported | Fully supported answers | Correct refusals |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original 20, rerun | 13/20 | 32/44 | 98.3% | 14/17 | 3/3 |
| 24 additional scenarios | 17/23 | 25/26 | 91.5% | 12/17 | 6/6 |

One additional answer lacked a usable claim grade. A correct refusal counts as a pass. An answer needs every claim supported and a correctness score of at least 4/5. In one comparison, reranking left the model with five passages from only one of the two requested cards.

[All 44 results](evals/results/dec18-v4.csv) · [How to read the scores](evals/) · [Failures and next experiments](docs/evaluation-review.md)

## Run locally

Use Python 3.12. On macOS or Linux, start from a new checkout with the commands below. A fresh dashboard works without API keys. If you already have the repository, start in its root and reuse your existing environment.

```bash
git clone https://github.com/netisheth/ai-finance-hub.git
cd ai-finance-hub
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r app/requirements.txt
python -m streamlit run app/app.py
```

Open [localhost:8501](http://localhost:8501). On Windows, activate the environment with `.venv\Scripts\Activate.ps1`.

### Enable live questions

These steps apply to a local installation. The [public demo](https://ask-my-cards.streamlit.app/) is ready to use.

If already configured, keep the current files, keys and index. Run `python scripts/check_demo_setup.py --live` to check local prerequisites. Try one live question to verify service access.

For a fresh setup, install the [notebook dependencies](notebooks/requirements.txt), supply the three keys in a local `.env` using [.env.example](.env.example), and place the [nine issuer files](app/issuer_files.py) in `data/corpus/raw/`. The [manifest](data/corpus/sources.yaml) lists the sources. Some came from a cardholder account, so a public checkout cannot reproduce the exact corpus on its own.

Follow [notebook steps 1–4](notebooks/README.md) only when preparing a new index. **Step 4 replaces the contents of the `learn` namespace in `ask-my-cards`.** Skip it if the existing index matches. [Step 8](notebooks/learn/step8_evaluate.ipynb) reviews saved runs offline.

[Testing and screenshots](docs/testing.md) · [Architecture](docs/architecture.md) · [Design decisions](docs/decisions/README.md) · [Limits and next steps](docs/roadmap.md)
