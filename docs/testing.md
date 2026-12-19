# Testing

Run the commands from the project root with the [project environment](../README.md) active.

## Four-card app

The offline checks need no running server, issuer files or API keys. The last command
uses Node.js with its built-in libraries.

```bash
python scripts/check_demo_setup.py
python scripts/generate_four_cards.py --check
python tests/validate_four_cards.py
python tests/validate_ask_ui.py
python tests/validate_trace.py
python tests/validate_evaluations.py
node tests/validate_opportunities.js
```

- The setup check flags missing dependencies and warns about any missing chat configuration.
- The generator compares the checked-in [four-card sample](../data/sample/four_cards/) with a
  fresh copy derived from the original young family. `--check` leaves the files untouched.
- The household tests check card identities, transaction counts, spending totals, refunds,
  fees, reward rates and the charges behind the estimates.
- The wallet tests simulate retrieval and generation. They check the card scope, exclusion
  of transaction data, citation handling, refusals and errors.
- The trace tests compare the same request with and without recording, verify rankings
  and citation numbers, and check failures using simulated providers and temporary files.
- The evaluation tests check offline imports, grading, custom questions, evidence matching,
  missing grades, manual overrides and comparisons. They also verify that an incomplete
  judge response and a blocked question produce distinct warnings. Install PyYAML from
  the notebook requirements to load the answer key.
- The JavaScript checks match each of the five opportunities to its charges and test how
  the results change when the input transactions change.

### Check the interface

With the app running and the [screenshot tools](#screenshots) installed, run
`python tests/smoke_navigation.py`. The browser test uses the real Streamlit frame
at laptop and phone widths. It checks wheel and keyboard scrolling, transaction
paging, all five View charges links, and the last row in Compare card benefits.
It makes no model calls. Set `APP_URL` or `CHROME_PATH` as for screenshots below.

Run `python tests/smoke_explore.py` to check the category trend, the three
breakdowns, the transaction list, empty results and the route from a review
to its charges. In November 2026, Shopping should show $1,155.60 across 21
transactions. Select Amazon.com to see $704.07 across 16 transactions.
Switch to Subscriptions and expand **Show 5 more**. The gap between the monthly
comparison and the chart should stay the same when you expand or collapse the list.

Run `python tests/smoke_wallet.py` for the Ask My Cards interface. At 1366, 390 and
320 pixels wide, the browser supplies simulated replies to test card selection, duplicate
replies, refusals, retries and clearing the conversation. It checks that **View sources**
is visible before a long answer, repeated card names collapse into one label, and a
citation opens the original passage even when the numbering skips an uncited source.
The [live checks](#live-card-questions) below exercise retrieval.

Navigation testing also checks that **Other categories** keeps the same category set across
the prior period, the 12 bars, and month selections. The four largest categories
are excluded based on the period when the filter was applied. Clear and reapply
the filter to use a different period as the reference.

Start the app with `streamlit run app/app.py`. Try these steps on a laptop and at phone width.

1. Open **Overview** for November 2026. Confirm **$6,765.39** in spending. In **Explore**,
   check for 73 transactions before filtering. Select a card, then clear the filter.
2. Open **Opportunities → Rewards on kids’ expenses → View 24 charges**. The 24 purchases
   total $24,094. **Back to review** should return to the comparison. The illustrative
   difference between 1% and 2% is $240.94.
3. Open **My wallet** and confirm all four cards appear. Change the month. Spending should
   update while the annual rewards comparison stays on December 2025 through November 2026.

## Public demo check

1. In the [Streamlit demo](https://ask-my-cards.streamlit.app/), open **My wallet → Ask my cards**. Select a saved example and open a citation. The live count should stay the same.
2. To test live access, type a question that differs from the suggestions, such as “Does Amex Gold charge a foreign transaction fee when I use it abroad?” A successful answer shows **Live**, a source and one fewer attempt. This check uses a shared attempt and can incur provider charges.
3. Use the [offline tests](https://github.com/netisheth/ai-finance-hub/blob/demo/streamlit-public/demo/README.md#offline-checks) to check quota enforcement without exhausting the [public limits](ask-my-cards.md#public-demo-limits). After either limit, the dashboard and saved examples should still work.

## Live card questions

After [setting up Ask My Cards](ask-my-cards.md#run-it-locally), run
`python scripts/check_demo_setup.py --live` to require the local chat prerequisites.
This check makes no network calls. Verify the live index and provider access separately
by asking the following questions in **My wallet**. Each question stands on its own.

| Select | Ask | What the saved documents support |
| --- | --- | --- |
| All 4 cards | Which card has no foreign transaction fee? | Amex Gold has none. Citi Double Cash charges 3% on foreign-currency purchases. The saved terms leave Chase and Discover unresolved. |
| Citi Double Cash | What is the foreign transaction fee? | 3% after conversion to U.S. dollars. Only Citi sources should appear. |
| All 4 cards | I forgot to activate Discover's 5% categories until mid-quarter. Do my earlier purchases earn 5%? | No. Earlier purchases earn 1%. The bonus starts on activation in this case. |
| All 4 cards | What trip delay coverage does the Citi Double Cash have? | Search scope should show Citi Double Cash. The wallet should say it could not verify coverage in the saved Citi documents. It should never attribute Chase or Amex coverage to Citi. |

To capture these checks automatically, [enable local tracing](ask-my-cards.md#trace-a-question-locally)
before asking. Keep human verdicts alongside the corresponding trace file names.
For the [20 reference questions](../evals/golden_set.yaml), select **All 4 cards**.
Open **View sources** and check each claim against the cited card, page and passage.
Use the local trace to review retrieved passages, scores, citations, timing and the
original refusal reason. Note the question ID and any missing or unsupported claims. Keep test
notes local. Count a provider or setup error as blocked and a withheld draft with bad
citations as a citation failure. Neither is a successful evidence-based refusal.

### Check a saved run

Use the folder printed at the end of the run. From the repository root, replace
`RUN_DIRECTORY` below with that folder's name to reopen the report offline.

```bash
python scripts/evaluate_cards.py --report "evals/runs/cards/RUN_DIRECTORY"
```

The [evaluation notebook](../notebooks/learn/step8_evaluate.ipynb) can also open that
directory. Read the totals and the affected IDs before deciding what needs another test.

| Observation | Check |
| --- | --- |
| Request blocked | Inspect `reason` and the last recorded stage. A setup, retrieval or generation failure can leave no answer to grade. |
| Judge result missing or incomplete | Inspect `judge_error`, `correctness` and `faithful` independently. In the December 18 extended run, X12 scored 5/5 on correctness but lacked a claim review and remained unrated. |
| Claim flagged despite a high correctness score | Check the question for supplied amounts and dates. The claim judge sees only the answer and cited passages. |
| Scope check passes but answer discusses another product | Check the section heading on the cited page, particularly in shared rewards documents. |

The CLI exits with status 1 for either a blocked request or a judge error. A saved
answer remains available for inspection. Keep manual verdicts in the run’s local
`reviews.json`. The [December 18 review](evaluation-review.md) reports the original
automated grades and records analysis separately.

## Screenshots

Leave the four-card app running. In a second terminal, install the capture tools once,
then run the script to refresh the desktop and mobile images in [four-cards](images/four-cards/).

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/take_screenshots.py
```

The script uses `http://localhost:8501` by default and makes no model calls.
Set `APP_URL` to change the server address or `CHROME_PATH` to use an installed browser.
It captures the four screens and selected mobile layouts. For the additional [gallery](images/four-cards/README.md) images, follow [the Netflix walkthrough](user-journey.md). Capture **View 2 charges**, then **Explore all subscriptions → Show 5 more** at 1440 pixels wide. The wallet answer screenshots replay the saved Q04 and Q20 outcomes. They need a separate recording or replay. The standard script does not issue live questions.

For the [classic screenshots](images/screenshots/), run `streamlit run app/classic.py`
instead and point `python scripts/classic_screenshots.py` at that server. Set `ONLY=07`
to retake only classic shots starting with `07`. [Earlier designs](images/archive/) are
retained for reference.

## Classic dashboard tests

The original three households contain deliberately planted problems, including duplicate
subscriptions and price increases. The tests compare the rules with the
[answer key](../data/sample/answer_key.csv) described in
[decision 0009](decisions/0009-planted-scenarios-answer-key.md).
Run these four checks independently of the new household.

```bash
python tests/validate_insights.py
python tests/validate_findings.py
python tests/validate_recurring.py
python tests/validate_rewards.py
```

| Script | Checks | Recorded on Dec 11, 2026 |
| --- | --- | --- |
| `validate_insights.py` | Every insight rule against the answer key, for all three households. It also lists the extra findings that are not in the answer key, so they can be reviewed by eye. | 37 of 37 planted problems found (the 38th, seasonal kids' spending, is a pattern, not an alert) |
| `validate_findings.py` | Every finding lands in one list. Tasks rank by annual savings, switches use held cards and save at least $10, and totals reconcile. The young family shows $3,263 in price increases and $547 in duplicates. | 33 checks pass |
| `validate_recurring.py` | Price rises are found at the right month, usage-based bills (electricity, water) are not called price rises, next charges fall in the right window, stopped plans get no next charge, and a duplicate Netflix shows two upcoming charges | 15 checks pass |
| `validate_rewards.py` | Recommendations use held cards and match or improve on actual rewards. Fees and payments earn nothing. Refunds reverse rewards. Own-cards mode preserves the holder. The 6% grocery and Discover rotating caps apply, with warehouse clubs excluded from supermarkets. | 31 checks pass |

The original page checks included opening a category from a chart, inspecting price
history and selecting a card category. These were one-off browser checks. See the
[classic roadmap](roadmap.md) for the original testing plans.

### Rebuilding the sample data

`python scripts/generate_sample_data.py` rewrites the original samples with a fixed seed.
After changes, rerun the four classic tests and update the answer key if a planted problem
moved. Then run `python scripts/generate_four_cards.py --check`. If the young family
changed intentionally, regenerate the four-card files with `python scripts/generate_four_cards.py`
and repeat the four-card checks.
