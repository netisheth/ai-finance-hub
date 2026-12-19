# Ask My Cards on Streamlit

**[Open the public demo](https://ask-my-cards.streamlit.app/)** and select **My wallet → Ask my cards**. Type a question about card terms for a **Live** answer or choose a **Saved example**. No visitor sign-in or API keys are needed. Leave out personal and account details.

You can make **5 live attempts per session**. All visitors share **10 attempts per day**, resetting at midnight UTC. After either [limit](#how-the-limits-work), the dashboard and **15 saved examples** still work.

## Try the demo locally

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

## Enable live questions on the same app

The public app runs `demo/streamlit_app.py` on `demo/streamlit-public` with Python 3.12. Empty secrets give a working demo with 15 saved examples. Live questions use the same v4 pipeline as the local project.

1. In [OpenRouter Keys](https://openrouter.ai/settings/keys), create a separate standard key in the workspace that holds the credits. Name it `ask-my-cards-demo`, set a **$5 credit limit** and choose **Monthly**. For a one-time trial, choose **N/A** for the reset instead. Keep auto top-up off for a prepaid trial. Leave the key private.
2. Create a dedicated [Upstash Redis](https://console.upstash.com/) database with eviction disabled. Copy the **REST URL** and the **read/write REST token**. The app uses INCR and EXPIRE in one REST transaction. Leave the counter intact across restarts.
3. Check the nine issuer documents in your configured course checkout. The [manifest](../data/corpus/sources.yaml) lists two Chase files from a cardholder account. Only proceed if all passages are appropriate to quote publicly. The app can surface any indexed text. The helper checks that the existing Pinecone index matches the reviewed local files.
4. Use a Voyage key with access to `voyage-4` and `rerank-2.5`, plus a Pinecone key that can read the `ask-my-cards` index in the correct project. Prefer separate restricted keys. The helper can also use those two keys from the course environment if you choose. It always asks for a new OpenRouter key.

### On a Mac with the course environment

Run these commands from the existing project root in Terminal. The second command creates a separate checkout. If it already exists and is at the right commit, skip that command. Run the helper from the **original** folder so it can use the local issuer files and Python environment.

```bash
git fetch origin demo/streamlit-public
git worktree add --detach ../ai-finance-hub-live FETCH_HEAD
.venv/bin/python ../ai-finance-hub-live/demo/prepare_live.py --copy
```

Type `YES` in uppercase to confirm the document review. The helper checks the key budget, reserves one daily slot and tries a billable Amex question. If it gets a cited answer, it replaces the Mac clipboard with the private TOML block. Paste it in **Streamlit Community Cloud → My apps → Ask My Cards → Settings → Secrets**, preserving any unrelated settings, then save. Clear the clipboard afterwards. Never paste the block into a chat, repository or issue. The helper does not write a secrets file.

Open **My wallet → Ask my cards** and type a new question such as “Does Chase require a full day of delay before coverage can apply?” Check the **Live** label and expand the citation, or check the explanation if evidence is insufficient. The suggestions always open saved examples. Set `enable_live = false` in Secrets and save to turn off live access.

### Manual configuration

Install `demo/requirements.txt` and the local notebook dependencies. Run `python app/demo_live.py` from a checkout containing the reviewed files. It prints only their fingerprint. Put the following block in Streamlit Secrets or a local, ignored `.streamlit/secrets.toml`. Fill the values and set both flags to true after review.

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
daily_limit = 10
```

## How the limits work

- **Session.** The wallet shows up to 5 live attempts. Switching cards or clearing chat leaves the count unchanged. A new session has its own counter and still draws from the shared daily allowance.
- **Daily.** Upstash Redis reserves up to 10 live attempts across all visitors. The counter uses the UTC date, so the shared allowance resets at midnight UTC. The setup test uses one slot. Once reserved, an attempt counts even if a provider fails or the documents cannot answer the question.
- **When a limit is reached.** The wallet hides the question box after the fifth session attempt. If the shared allowance runs out first, the next live request shows the daily limit message. The dashboard, saved examples and citations stay available. Saved examples bypass the quota and make no provider calls.
- **Provider costs.** Live search stops if Redis or the OpenRouter budget check is unavailable. Use a dedicated key. The app checks for remaining credit and a monthly or one-time limit of $5 or less. Requests already in flight may exceed that limit. Responses are capped at 600 output tokens. Voyage, Pinecone and Redis have separate quotas and pricing.
- A visitor can ask up to 300 characters at a time. The app screens common identifiers, but cannot recognize every type of personal data. Live questions go to external AI services. Visitors should use hypothetical questions only. The app sends no transaction history, account data or prior conversation automatically. Redis receives a dated key and numeric commands only.
- Only fixed examples are shared. Free-text questions and replies are never cached for other visitors. The browser shows up to 12 turns. The live adapter checks 425 records in Pinecone’s existing `ask-my-cards` index, namespace `learn`, against the approved fingerprint before building the in-memory BM25 index. It uses the original v4 retrieval, prompt and citation checks with bounded provider timeouts and generation length.

## Offline checks

Run from the project root with the [demo requirements](requirements.txt) installed. The tests simulate the external providers. No API keys are needed.

```bash
python -m unittest discover -s tests -p 'validate_demo_*.py' -v
python tests/validate_four_cards.py
python tests/validate_ask_ui.py
```

For a browser check, start the examples-only preview first. With Playwright and Chromium installed, run `python tests/smoke_public.py`. Set `DEMO_PORT=8502` if using the second checkout above. It exercises all 15 suggestions, citations, refusals and four benefit shortcuts at desktop and phone widths. Set `SMOKE_DIR=demo` to refresh the two wallet screenshots.
