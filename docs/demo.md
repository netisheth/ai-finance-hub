# Ask My Cards live demo

Mike and Sara are traveling abroad with four cards. Use one question to verify a fee and another to show when to call the issuer. The six scenes take **4 minutes 5 seconds**, leaving 55 seconds for live waits and transitions.

## Follow along online

[Open the public Streamlit demo](https://ask-my-cards.streamlit.app/) and choose **My wallet → Ask my cards → All 4 cards**. Select the foreign transaction fee example, open a citation, then try the Citi trip delay example. Both are saved and work even when live questions run out.

For a live answer, type a different question and look for **Live**. The [public limits](ask-my-cards.md#public-demo-limits) are 5 attempts per session and 10 across all visitors per day. The shared allowance resets at midnight UTC. Use the local setup below to record a fresh search and inspect its trace.

## Before recording

Use the configured project folder on `main`. Run the offline setup check, then launch the app.

```bash
python scripts/check_demo_setup.py --live
python -m streamlit run app/app.py
```

1. Open [the local app](http://localhost:8501). Confirm **Overview** shows November 2026 and **$6,765.39**. Click **Ask my cards** and keep **All 4 cards** selected.
2. Rehearse both [benchmark questions](../evals/golden_set.yaml). Check a citation and the Citi response, then click **Clear chat** and return to **Overview**. A successful live question confirms service access. See the [setup guide](../README.md#enable-live-questions) if it fails.
3. Copy the second question. In a second tab, open slide 1 of the demo deck or use the [visuals below](#screen-visuals). Keep the script on your phone. Capture the window and microphone. Hide notifications, private tabs and keys. Allow a minute after rehearsal for rate limits.

| Prompt | What to look for |
| --- | --- |
| Q04 · Which card has no foreign transaction fee? | Search scope, the two cited cards and the agreement excerpt behind Citi’s rate |
| Q20 · What trip delay coverage does the Citi Double Cash have? | A Citi-only search and an explanation that the saved documents cannot verify coverage |

## Timed walkthrough

The quoted lines are suggested narration. Describe the live answer as it appears. Passage numbers and wording can vary. Introduce the diagrams and scores as saved examples from December 18, 2026.

### 0:00–0:30 · Which card to pack?

Start on **Overview**. Click **Ask my cards**. Leave **All 4 cards** selected. Click the first suggestion as you ask **Which card has no foreign transaction fee?**

> I’m Neti. I built AI Finance Hub for a household with four cards. Mike and Sara are going abroad. Which card has no foreign transaction fee?

> The dashboard uses sample transactions to explain their spending. For the fine print, Ask My Cards searches nine issuer documents.

### 0:30–1:05 · Follow one citation

Point to **Search scope** and **Cited**. Click the number next to Citi’s rate. Show its document, page and excerpt in **View sources**. In the saved response, `[5]` opens the Citi agreement on page 5.

> All four cards were eligible for search. This answer cites two. The saved terms show no foreign transaction fee for Amex Gold. Citi Double Cash charges three percent on foreign currency purchases after conversion to dollars.

> Here’s the exact line in Citi’s agreement. I’d still have to verify Chase and Discover separately.

### 1:05–1:45 · Trace the first answer

Collapse **View sources**. Keep **All 4 cards** selected. Paste **What trip delay coverage does the Citi Double Cash have?** and click **Send**. Switch to [slide 1](#screen-visuals) while the app searches.

> What if their flight is delayed? I’ll ask about Citi Double Cash.

> While that runs, here’s the saved fee example. One search matches words. Another matches meaning. I combine both lists and rerank twenty passages.

> The top score cleared my cutoff. Claude saw five numbered passages and cited four. The app checks the numbers. I can open the page to check the claim itself.

### 1:45–2:25 · Know when to stop

Return to **My wallet**. Show the unchanged selector, the Citi-only **Search scope** and the refusal. Quote the score as a saved result.

> Naming Citi Double Cash narrowed both searches to Citi. A Chase travel guide can’t tell me what Citi covers.

> In the saved run, the best match scored 0.41, below my cutoff of 0.45. The app stopped before generation. Coverage is still an open question for the issuer.

> Claude Code helped me build the notebooks and Streamlit app. Codex in ChatGPT helped me refine the wallet and add tracing and evaluation tools.

### 2:25–3:20 · Why I kept version four

Show slide 2. Point to the [version comparison and v4 recheck](#two-runs-of-v4). Use the [Amex passage counts](#the-missing-card) to explain the missed benefit.

> I tried five versions. Version five retrieved more reference quotes, yet fully supported answers fell from eighty-eight to fifty-nine percent. I kept version four.

> When I repeated the twenty questions, the judge found full support for fourteen of seventeen answers, down from fifteen. All three required refusals passed.

> Twenty-four additional tests exposed a gap. In one trip delay comparison, ten Amex passages entered reranking. Only Chase reached the model. The answer missed a qualification about Amex coverage.

### 3:20–4:05 · Check the judge

Show [slide 3](#the-judge-and-the-calculation). Point to the purchase amount, the rate and the result. Return to **My wallet** for the final line. Pause and stop recording.

> One test changed how I think about grading. I asked about a purchase that converted to two hundred and forty dollars. At three percent, the fee is seven dollars and twenty cents.

> The support judge flagged the calculation. It saw the answer and Citi’s fee rule. It never saw my question, which supplied the amount.

> I kept the scores. Next I’d give the judge the question and check for missing cards in comparisons.

> Mike and Sara can verify the fee and see when to call the issuer.

## Screen visuals

[![Q04 starts with four eligible cards, merges two search rankings and sends five passages to the model. Four cited excerpts come from Amex and Citi. Q20 stops below the cutoff.](images/ask-answer-path.png)](images/ask-answer-path.png)

In Q04, the top score was **0.790**. The answer used Amex `[1]`, `[2]` and `[4]` plus Citi `[5]`. The wallet preserved the numbers and hid uncited passage `[3]`. In Q20 the top score was **0.406**, below **0.45**. The app skipped generation. [Follow each citation back to its page](architecture.md#follow-a-citation-back-to-the-page).

### Two runs of v4

In the [original experiment](ask-my-cards.md#why-version-4), v5 increased reference quote coverage from 73% to 77%. Fully supported answers fell from 88% to 59%. I kept v4.

The saved v4 run and recheck both found **32 of 44** reference quotes. Fully supported answers went from **15/17 to 14/17**. The [24 additional checks](../evals/extended_checks.yaml) use different questions. X12 received 5/5 for correctness and lacked a usable claim grade, leaving 17 answers with a support grade.

[![The recheck passed 13 of 20 questions. The separate extended suite passed 17 of 23 graded questions, with one unrated.](images/ask-evaluation.png)](images/ask-evaluation.png)

### The missing card

[![In X20, ten Amex passages appeared among the 20 candidates. All five final passages came from Chase.](images/ask-comparison.png)](images/ask-comparison.png)

### The judge and the calculation

| X05 input | Source | Visible to the support judge |
| --- | --- | --- |
| $240 converted purchase | User’s question | The amount appeared in the answer. The judge never saw the question. |
| 3% fee | Citi agreement, page 5 | Yes, in the cited passage |
| **$7.20** | **$240 × 3%** | Yes, in the answer |

The answer earned **5/5 for correctness**. The support judge flagged the $240 amount because the issuer text did not supply it. The published grades stay unchanged. The [evaluation review](evaluation-review.md) explains how these checks differ.

## If a live request stalls

If the wallet shows **Chat unavailable**, choose **Try again**. A service error cannot demonstrate an evidence-based refusal. Fix the issue and record a fresh take. If the service remains unavailable, explicitly introduce a replay of the saved [fee answer](images/four-cards/ask-fee.png) and [Citi refusal](images/four-cards/ask-decline.png). Describe the actual result on screen.

## Check the take

Verify the microphone, both prompts, the legible page excerpt, the explanation of AI coding tools and a running time under five minutes. Check that reviewers can open the report, recording and [GitHub repository](https://github.com/netisheth/ai-finance-hub). Keep raw traces and credentials private.

To inspect the evidence after recording, [enable local tracing](ask-my-cards.md#trace-a-question-locally) **before** submitting a question. Recording is off by default. The [evaluation script](../scripts/evaluate_cards.py) and [Step 8 notebook](../notebooks/learn/step8_evaluate.ipynb) can review a saved trace without repeating the live search.
