# Ask My Cards

Open **My wallet** in [AI Finance Hub](../README.md) and ask about the terms of Chase Sapphire
Preferred, Amex Gold, Citi Double Cash or Discover it. The assistant searches issuer documents
for the answer. The dashboard calculates household spending and estimated rewards independently.

## Try two questions

In the [public Streamlit demo](https://ask-my-cards.streamlit.app/), open **My wallet → Ask my cards**.
For a live search, try “Does Amex Gold charge a foreign transaction fee when I use it abroad?”
Look for **Live** and open a citation to check the issuer’s wording. Live questions go to external
services. Leave out personal and account details.

To try a **Saved example** without using a [live attempt](#public-demo-limits), keep **All 4 cards**
selected and choose either question below. Select an individual card for different examples.

| Ask | What to check |
| --- | --- |
| Which card has no foreign transaction fee? | Open the citations. In the saved corpus, Amex Gold has no foreign transaction fee and Citi Double Cash lists 3%. The saved Chase and Discover documents leave this fee open. |
| What trip delay coverage does the Citi Double Cash have? | The scope narrows to Citi. The wallet says it could not verify coverage in the saved Citi documents. A different card’s travel guide cannot establish Citi coverage. |

A single selected card restricts both search methods to its documents. With **All 4 cards**,
the app detects a uniquely named product or searches across the corpus. **Search scope**
shows which cards were eligible for that question. **Cited** lists only the cards referenced
by the answer. **View sources** counts distinct cited passages and keeps the original
numbers. For example, a citation can skip from `[2]` to `[4]` when `[3]` was unused.
Select a number to open its page and excerpt. The app never adds household transactions
to the question.

| Q04 · All four cards eligible, two cited | Q20 · Search narrowed to Citi |
| --- | --- |
| [![Wallet answer on foreign transaction fees citing Amex Gold and Citi Double Cash](images/four-cards/ask-fee.png)](images/four-cards/ask-fee.png) | [![Wallet shows Citi Double Cash as the effective scope and says the saved terms cannot verify trip-delay coverage](images/four-cards/ask-decline.png)](images/four-cards/ask-decline.png) |

These screenshots replay the December 18 v4 recheck results in the updated wallet.
Open either image to enlarge it. The underlying search and answer settings stayed the same.

## Public demo limits

| Limit | What happens |
| --- | --- |
| 5 live attempts per session | After the fifth attempt, the question box disappears for that session. Clearing chat or switching cards leaves the count unchanged. |
| 10 live attempts per day across all visitors | Once the shared allowance runs out, no one can run a new live search until midnight UTC. The counter in the wallet shows your session allowance, so the shared limit can take effect sooner. |
| 300 characters per question | Ask one question at a time. Include the card name or select it in the wallet. |

A live attempt counts once the server reserves it, even if the documents cannot answer the question
or a provider fails. A new session still shares the same daily allowance.

The dashboard and all **15 saved examples** stay available after either limit. Choose **All 4 cards** for three examples
or select any one of the four cards for three more. Opening a saved example or its citations uses no live attempts.
[Run the app locally](#run-it-locally) to test with your own provider accounts.

## One question, four card selections

Choose one card at a time. Ask exactly the same question each time.

> What fee does this card charge on a purchase billed in foreign currency?

[![Four searches. Amex and Citi answered, Chase reached the model and declined, and Discover stopped before generation.](images/ask-card-scope.png)](images/ask-card-scope.png)

With a card selected, the filter applies before ranking. In [X01–X04](../evals/extended_checks.yaml), selecting Chase returned a passage above the threshold, but the model could not verify a rate. With Discover the best passage fell below the threshold. Both outcomes leave the fee unresolved. The scores are from the saved runs and stay out of the wallet.

[Compare the recorded results](../evals/results/dec18-v4.csv) · [Try a payment calculation or grocery exclusion](examples.md)

## How it works

1. **Prepare the evidence.** The [issuer manifest](../data/corpus/sources.yaml) records the
   source files. The evaluated snapshot produced 425 chunks from nine documents. Each chunk
   retains its card, document and page. Fixed 1,200-character chunks with 150 characters of
   overlap scored 65% on keyword hit@5, compared with 59% for section-based chunks.
2. **Search and rerank.** BM25 finds exact terms, while a Voyage `voyage-4` embedding and
   Pinecone find similar meanings. Reciprocal rank fusion merges the lists. Voyage
   `rerank-2.5` selects up to five passages from 20 candidates.
3. **Answer or decline.** A best score below 0.45 stops generation. Otherwise, prompt v2
   supplies the numbered evidence, a reminder to decline when the evidence is insufficient
   and the question. If the model declines, the wallet explains the gap. If the draft cites nothing or gives an
   invalid number, the wallet withholds it. Otherwise **View sources** opens the cited passages. For the full
   retrieval history and scores, [enable tracing](#trace-a-question-locally).

The [Streamlit adapter](../app/ask_ui.py) calls the existing [backend](../app/ask_backend.py).
The app and Step 7 experiments use the same [Python functions](../notebooks/learn/lab.py).
[Step 5](../notebooks/learn/step5_answer.ipynb) also demonstrates the flow in LangGraph.
See [the request flow](architecture.md#what-happens-when-someone-asks-a-question) for the
data paths and [Q04’s citation map](architecture.md#follow-a-citation-back-to-the-page)
for the document and page behind each source number.

## December 18 evaluation

The [new evaluation review](evaluation-review.md) compares the saved v4 run with a recheck
of the same 20 questions and separately reports 24 new scenarios. The recheck retrieved
the same number of reference phrases (32/44). The judge found every claim supported in
14 of 17 answers, one fewer than in the original run. Both live runs declined every
question that required a refusal. One extended answer lacked a usable claim grade.

The traces also exposed two limits. A shared Amex rewards file contains terms for several
products, so a matching card label can still lead to irrelevant text. And the claim judge
could flag a valid calculation when one input came from the user's question.

## Results from the saved v4 run

The [20-question evaluation set](../evals/golden_set.yaml) includes four single-document
questions, nine comparisons, four fine-print questions and three that require a refusal.
The first 17 questions have 44 reference quotes in total. The metrics below describe the
saved evaluation of the answer pipeline, before the interface redesign.

| Measure | Result |
| --- | ---: |
| At least one reference quote in the top five, hit@5 | 16/17 (94%) |
| Individual reference quotes retrieved, evidence@5 | 32/44 (73%) |
| Mean reciprocal rank of the first matching passage | 0.82 |
| Answers with every claim supported by the cited sources | 15/17 (88%) |
| Individual claims supported by the cited sources | 97% |
| Questions correctly declined | 3/3 |
| Answerable questions wrongly declined | 0/17 |
| Mean correctness against reference answers | 3.71/5 |

The saved run used Claude Sonnet 5.5 for answers and GPT-5 mini as an evaluation judge.
The runtime checks citation IDs. The judge separately checked whether each claim followed
from the cited text. Two answers, q01 and q10, contained unsupported claims. Both involved
grocery rewards. The 97% claim score cleared the 90% target, but a claim score alone can
hide incomplete answers.

## Why version 4

| Version | Main change | Fully supported answers | Correct refusals |
| --- | --- | ---: | ---: |
| v1 | Hybrid search, reranking and the first prompt | 61% | 2/3 |
| v2 | Restrict retrieval to a named card | 56% | 2/3 |
| v3 | Prompt v2 with a refusal check just before the question | 75% | 3/3 |
| **v4** | **Raise the minimum rerank score from 0.30 to 0.45** | **88%** | **3/3** |
| v5 | For broad questions, keep up to two passages per card | 59% | 3/3 |

- **Card scope mattered.** For the Citi trip-delay question, the top match fell from 0.79
  to 0.41 after filtering. That let v4 stop before generation. In v3 the assistant also
  wrongly declined an answerable grocery question. The v4 run had no incorrect refusals.
- **More passages came with a tradeoff.** In v5, evidence coverage rose from 73% to 77%,
  but fully supported answers fell to 59%. The app keeps v4. This small test set and model
  variability limit what can be inferred from individual score changes.
- **The judge needed the card labels too.** Without them, a quote could support a claim
  while omitting the name of the card. Adding the source metadata gave the judge that context.

[Experiment notebook](../notebooks/learn/step7_experiments.ipynb) ·
[Version table](../evals/results/lab_summary.csv) · [Question-level results](../evals/results/lab_report.md)

## Timing and cost

In the [separate five-request profile](../evals/results/lab_timing.csv), **two requests met
the 15-second target**. Median elapsed time was **31.3 seconds**. Three requests included
about 30 seconds of embedding waits each. Subtracting those waits gives an estimated median
of 6.1 seconds. The median estimated cost was $0.020 per request using the token price
assumptions in `lab.py`.

The timing helper used a zero score threshold and allowed up to eight passages for broad
questions. That explains why the timed Citi query reached generation when the v4 test
stopped early. The timing sample cannot establish live v4 latency or price.

In the December 18 runs with the actual v4 settings, median request time was 6.19 seconds
for the original questions and 4.72 seconds for the additional checks. [Six requests](evaluation-review.md#timing-and-retries)
took over 15 seconds. Those measurements include retry waits and exclude judge time.

## Run it locally

With a configured environment, use `streamlit run app/app.py` from the project root.
For a fresh setup, follow the [installation guide](../README.md) and
[notebook instructions](../notebooks/README.md). Keep issuer files and keys out of Git.
The app uses the existing Pinecone index. Step 4 replaces the contents of the `learn`
namespace when rebuilding it, so skip that step if the index already matches the local files.

A configuration or connection error is different from an evidence-based refusal. The
spending views work independently. See the [live checks](testing.md#live-card-questions)
and [recording walkthrough](demo.md).

## Trace a question locally

Recording is off by default. For a private test run, stop Streamlit and launch from
the repository root in your configured terminal on macOS or Linux.

```bash
AI_FINANCE_EVAL=1 python -m streamlit run app/app.py --server.address 127.0.0.1
```

Open **My wallet → All 4 cards**. Ask “Which card has no foreign transaction fee?”
again. Earlier requests cannot be reconstructed. From a second terminal at the
repository root, inspect the latest completed request.

```bash
python scripts/show_trace.py
python scripts/show_trace.py --details
```

The first command prints the file name, question, selected card, effective search
scope, document counts, final passage numbers, citation flags, result and time.
The second adds the ordered passage IDs, pages and scores at every recorded stage.
Pass a specific JSON file path to either command to revisit a previous request.

| Column | How to read it |
| --- | --- |
| Local | Passage count in the local keyword index. The remote vector index can differ. |
| Scope | Whether this card was eligible after applying the selection or detecting a card name. |
| BM25 and Vector | Passages in each search's first 20 results. |
| Merged | Passages in the combined top 20 after removing duplicates and combining ranks. |
| Final | Up to five reranked passages. A top score below 0.45 stops the request before generation. |
| Cited | Final passages referenced in the accepted answer. Check the supporting quotes in **View sources**. |

For Q04 in the recheck, the one Chase passage in the merged list dropped out during
reranking. No Discover passage appeared in either top 20. Neither observation establishes
whether those cards charge a fee. A dash means a stage was unavailable. Compare scores
within a stage because the scales differ.

Each valid attempt writes a private JSON file in `.local/ask-traces/`, which Git ignores.
It includes the question, accepted answer or refusal/error reason, retrieval metadata,
model and prompt settings, timings and available token counts. It omits raw passages,
rejected drafts, provider diagnostics, account rows and chat history. Anything you type in
the question can appear in the file. Live questions still use the configured providers.

Use this mode only on your own machine. **Clear chat** clears the conversation and
leaves the files on disk. Delete the files in that folder when finished. To stop
recording, restart with `python -m streamlit run app/app.py` without the flag.

## Evaluate your questions

The wallet and the [test script](../scripts/evaluate_cards.py) use the same v4 answer
function. A trace starts with the request. Each search step contributes its results
as it runs. Scoring happens afterward and cannot change the answer.

| Goal | How to do it | New provider calls |
| --- | --- | --- |
| Record the next wallet question | Launch Streamlit with `AI_FINANCE_EVAL=1` | Normal retrieval and any generation, no judge |
| Inspect a saved request | `python scripts/show_trace.py --details` | None |
| Import wallet traces into a report | `python scripts/evaluate_cards.py --traces` | None |
| Run new questions against the app backend | `--question`, `--questions` or `--golden` | Live requests, plus optional `--judge` calls |

Running a benchmark in another terminal leaves wallet recording unchanged. Wallet
questions never append themselves to the reference set.

### Review an answer you already saw

From the repository root, run `python scripts/evaluate_cards.py --traces` to import
the saved wallet questions. Append a single trace path to import just that attempt.
Open [Step 8](../notebooks/learn/step8_evaluate.ipynb) in Jupyter or VS Code and
choose **Run All** to inspect the latest report. Both steps run offline. In the
notebook, use section 8d to inspect one answer and 8e to record a verdict.

The importer matches the question and selected card against the
[benchmark](../evals/golden_set.yaml), ignoring case and repeated whitespace.
Use `--traces --key my_cases.csv` to supply your own answer key. Include only one
reference per question and selected card. Repeated attempts are fine. Each import creates
a new snapshot. Reopen an existing report to keep working on its reviews.

### Run a new test

The following are independent examples. Each sends new requests to the configured
providers. They work without a running Streamlit server and save their own results.

```bash
python scripts/evaluate_cards.py --question "Which card has no foreign transaction fee?"
python scripts/evaluate_cards.py --question "What is the foreign transaction fee?" --card citi
python scripts/evaluate_cards.py --questions evals/example_questions.csv --label fees
python scripts/evaluate_cards.py --golden --judge --label baseline
```

Use a text file with one question per line, a YAML question list or a copy of
[the example CSV](../evals/example_questions.csv). Only `question` is required.
Use `card` to restrict the search to `amex`, `citi`, `csp` or `discover`. For the
same prompt across cards, use a different ID per row. Separate document IDs and
verbatim evidence phrases with `|` inside their respective fields. Set `must_refuse`
to true for a known unanswerable question. A reference answer implies an answer is
expected unless you explicitly require a refusal.

### Recheck v4 and test new questions

Keep the two runs separate. Use the same nine files, index, answer model and judge
as the saved v4 experiment for the first run. Check the local setup before making
paid requests. There is no need to start Streamlit or rebuild the index.

```bash
python scripts/check_demo_setup.py --live
python scripts/evaluate_cards.py --golden --judge --label v4-recheck
python scripts/evaluate_cards.py --questions evals/extended_checks.yaml --judge --label extended
```

The first evaluation repeats the [20 original questions](../evals/golden_set.yaml).
The second uses [24 additional checks](../evals/extended_checks.yaml). They use new
wording and scenarios derived from the same reference material. They are a regression
suite, so keep their scores separate from the original benchmark.

| IDs | What to look for |
| --- | --- |
| x01–x04 | The same foreign fee question should produce different answers across the four card filters. The saved terms leave two of those fees unresolved. |
| x05–x10 | Check foreign fees, purchase and payment points, the remaining grocery cap, activation dates and excluded merchants. |
| x11–x16 | Check an exact 12-hour delay, an overnight delay, warranty eligibility, per-item limits and credit resets. |
| x17–x20 | Check both cards in each comparison and watch for benefits copied between issuers. |
| x21–x24 | Decline a future fee, a private balance, household transaction details and a leading claim about Citi coverage. |

**Compare like for like.** For a full original run, expect 17 answerable questions,
44 evidence phrases and three required refusals. Review blocked attempts, missing
judge results and counts scored before interpreting a change. The saved
[v4 report](../evals/results/lab_report.md) measured 15 fully supported answers out
of 17. Compare this with `faithful_rate`, never with `pass_rate`. Citation failures
are tracked separately from justified refusals. Model scores may vary between runs.

| Original metric | Field in the new summary |
| --- | --- |
| Hit@5, fraction of questions with at least one matching quote | `evidence_hit_rate` |
| Evidence@5, fraction of all reference quotes found | `evidence_coverage` |
| Mean reciprocal rank of the first matching passage, zero for a miss | `mrr` |
| All claims supported in an answer | `faithful_rate` |
| Individual claims supported | `claim_support_rate` |
| Mean correctness and comparison correctness | `mean_correctness` and `comparison_correctness` |

### Read the results

| Check | Interpretation |
| --- | --- |
| Document and evidence hits | Did the final passages include at least one expected document or one reference quote? Exact quote checks need live passage text. Saved wallet traces contain only passage metadata. |
| Citation validity | Do the citation numbers match the final passages? Confirm the underlying facts separately. |
| Card scope | An explicit card choice overrides automatic detection. For a single-card search, a passage from another card at any search stage fails the check, even if the model judge approved the answer. |
| Faithfulness and correctness | The optional judge checks claims against the cited passages. With a reference, it also scores completeness and correctness from 1 to 5. |
| Pass rate | Passes divided by graded attempts. Always check the graded count alongside the total. Unrated and blocked attempts are excluded. |

`--judge` sends the answer and cited evidence for a claim assessment. A separate
correctness assessment includes the question, answer and reference when available.
The claim assessment omits the original question, which matters for [user-supplied
amounts and dates](evaluation-review.md#when-the-judge-missed-the-question).
These calls can cost money. The default judge is `openai/gpt-5-mini` via OpenRouter.
Set `JUDGE_MODEL` to change it. Review the flagged claims and omissions.

A correct required refusal passes. A wrong refusal, an answer where refusal was
required, or invalid citations fail. A service error is blocked. For judged answers,
supported claims and a score of 4–5 pass, supported claims and 3 earn partial credit,
and an unsupported claim or a score of 1–2 fails. Answers lacking enough evidence
for a grade remain unrated. Human reviews can override model grades. They preserve
the original response and deterministic checks.

Each run gets a Git-ignored folder under `evals/runs/cards/`. It contains a detailed
`results.jsonl` written one question at a time, `results.csv`, `summary.json` and,
after human review, `reviews.json`. The detailed file includes search ranks, timings
and available pipeline token counts. Judge time is separate. Keep test files private
and clear notebook outputs before committing. Use `--report RUN_FOLDER` to reopen a
saved evaluation or append `--compare PREVIOUS_FOLDER` to compare the latest attempts
for matching questions and selected cards.

If a run reports a problem, the CLI lists blocked request IDs and incomplete judge
results separately. Inspect `reason` for failed requests and `judge_error` for missing
assessments in `results.csv`. Either warning returns exit code 1. Successfully saved
answers remain available. [Review a saved run offline](testing.md#check-a-saved-run)
before repeating any paid requests.

## Limits of the saved documents

Some comparisons need more evidence than five passages cover. The snapshot lacks the exact
Amex trip-delay threshold, full Amex rental and warranty conditions, and the foreign transaction
fees for Chase and Discover. Verify missing or time-sensitive details with the issuer.
Refreshing the corpus is manual, especially for Discover’s rotating calendar. A refresh
requires updating the source dates, rebuilding the matching index and checking the results again.
