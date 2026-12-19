# Try the portfolio demo locally

Start in the project folder with your existing dashboard environment active. Use this command on the demo branch.

```bash
python -m streamlit run demo/streamlit_app.py
```

If you want to keep your course checkout exactly where it is, run the following commands **instead** from that checkout. Use the same activated Python environment. Git creates a second folder alongside the first. No merge or branch switch is needed.

```bash
git fetch origin demo/streamlit-public
git worktree add --detach ../ai-finance-hub-demo FETCH_HEAD
cd ../ai-finance-hub-demo
python -m streamlit run demo/streamlit_app.py --server.port 8502
```

For a fresh Python 3.12 environment, install the dashboard with `python -m pip install -r app/requirements.txt` before starting the preview. The preview ignores the course app’s local provider keys. Keep using `app/app.py` for the course recording.

## Five-minute walkthrough

1. On **Overview**, confirm the November 2026 total of **$6,765.39**. Change the month, then return to November.
2. Open **Explore** and search for Netflix. Inspect the two subscriptions. The dashboard uses synthetic data, with no account login or statement upload.
3. Under **My wallet**, choose **All 4 cards** and try the foreign transaction fee question. Click each citation. It should open the Amex and Citi excerpts on pages 21 and 5.
4. Try the Citi trip delay question. The saved documents cannot establish coverage. Clear chat and select one of the four cards to see its own examples.
5. Check the same flow in a narrow browser window. The dashboard and examples work without an API account.

There are three suggestions in each of five views. **All 4 cards** compares the wallet, and each individual card has its own questions.

[![Saved example with two cited excerpts](wallet-1440.png)](wallet-390.png)

The buttons show **saved examples** curated from the December 2026 evaluation and notebook outputs. Some sources identify an evaluation question where the saved evidence lacked a page number. Examples never trigger a live search or display invented retrieval scores. The card terms are a historical snapshot and can change.

## Optional live questions

Streamlit Community Cloud uses branch `demo/streamlit-public`, entry point `demo/streamlit_app.py`, Python 3.12 and [the demo dependencies](requirements.txt). Leave Secrets empty for the public app. It uses only synthetic transactions and saved examples. Live questions require a separate setup.

1. Review all nine issuer documents for personal details and permission to display excerpts. Two Chase files in [the source manifest](../data/corpus/sources.yaml) came from a cardholder account. Anyone able to ask questions might see any part of the approved corpus. Leave live mode off if the collection is unsuitable.
2. In the configured course environment, run `python app/demo_live.py` from the demo checkout with the reviewed issuer files in its ignored `data/corpus/raw/` directory. This local check uses the notebook dependencies and prints a SHA-256 fingerprint. It does not upload files or rebuild the remote index. A new worktree does not include ignored files.
3. Use restricted provider keys and a dedicated Upstash Redis database. Choose provider-side spending limits where available. The counter needs INCR and EXPIRE in a REST transaction. Keep it available across restarts and do not evict or reset active daily keys.
4. For local live testing install `python -m pip install -r demo/live-requirements.txt` and use a private `.streamlit/secrets.toml` at the repository root. To enable live questions in a separate deployment, also install those dependencies there and use Streamlit Secrets. Fill the values below and set both flags to true only after review. Restart after changes. Never add secrets or source files to Git.

```toml
[public_demo]
enable_live = false
corpus_approved = false
corpus_sha256 = ""
voyage_api_key = ""
pinecone_api_key = ""
openrouter_api_key = ""
upstash_url = ""
upstash_token = ""
daily_limit = 25
```

Try one short question that differs from the suggestions. A live answer should display **Live**, a retrieval table and citations, or explain that the evidence is insufficient. A provider or quota outage shows an availability message and leaves the examples usable. Set `enable_live = false` and restart to disable live questions.

## How the limits work

- The server allows five live attempts per Streamlit session. Clearing chat and switching cards keep the count. Opening a new session can reset it. The shared limit still applies.
- By default, 25 live attempts are available across all sessions per UTC day. Redis increments the dated counter atomically before retrieval. Errors and refusals after reservation consume an attempt. A missing or unavailable counter blocks live calls. This is an attempt limit, not a guaranteed dollar budget. Redis traffic and model pricing can vary.
- A visitor can ask up to 300 characters at a time. The app screens common identifiers, but cannot recognize every type of personal data. Live questions go to external AI services. Visitors should use hypothetical questions only. The app sends no transaction history, account data or prior conversation automatically. Redis receives a dated key and numeric commands only.
- Only fixed examples are shared. Free-text questions and replies are never cached for other visitors. The browser shows up to 12 turns. The live adapter checks 425 records in Pinecone’s existing `ask-my-cards` index, namespace `learn`, against the approved fingerprint before building the in-memory BM25 index. It uses the original v4 retrieval, prompt and citation checks with bounded provider timeouts and generation length.

## Offline checks

Run from the project root with the [optional live requirements](live-requirements.txt) installed. The tests simulate the external providers. No API keys are needed.

```bash
python -m unittest discover -s tests -p 'validate_demo_*.py' -v
python tests/validate_four_cards.py
python tests/validate_ask_ui.py
```

For a browser check, start the examples-only preview first. With Playwright and Chromium installed, run `python tests/smoke_public.py`. Set `DEMO_PORT=8502` if using the second checkout above. It exercises all 15 suggestions, citations, refusals and four benefit shortcuts at desktop and phone widths. Set `SMOKE_DIR=demo` to refresh the two wallet screenshots.
