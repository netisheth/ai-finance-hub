# Ask My Cards live demo

Mike and Sara are planning a trip abroad. Which card can they use without a foreign transaction fee? What happens if their flight is delayed? In **4 minutes 5 seconds**, show how to check one answer against an issuer document, then show when the same system declines to answer.

## Before recording

From a configured project folder on `review/four-card-hub`, run

```bash
python scripts/check_demo_setup.py --live
python -m streamlit run app/app.py
```

The setup check runs offline. Follow the [live setup guide](../README.md#enable-live-questions) if anything is missing. Keep the existing Pinecone index when it already matches the nine issuer files.

1. In **Overview**, confirm the sample household spent **$6,765.39** in November 2026. Open **Ask my cards** and keep **All 4 cards** selected.
2. Rehearse the two [benchmark questions](../evals/golden_set.yaml) below. Open a numbered source, check the page and use **Clear chat**. Return to **Overview**.
3. Copy the second question. Open the [visuals below](#screen-visuals) in a second tab, starting at the first diagram. If you have the recording guide, pages 9–11 contain three widescreen slides. Keep the speaker notes on your phone.
4. Wait about a minute after rehearsal to reduce rate-limit delays. Capture the app and visuals in one window with the microphone on. Hide notifications, other tabs, private files, terminals and keys.

| Prompt | What to look for |
| --- | --- |
| Q04 · Which card has no foreign transaction fee? | Search scope, the two cited cards and the agreement excerpt behind Citi’s rate |
| Q20 · What trip delay coverage does the Citi Double Cash have? | A Citi-only search and an explanation that the saved documents cannot verify coverage |

## Timed walkthrough

The quoted lines are suggested narration. Describe the live answer as it appears. Passage numbers and wording can vary. Introduce the diagrams and scores as saved examples from December 18, 2026.

### 0:00–0:35 · Start with the trip

Open November 2026 on **Overview**. Click **Shopping**, show the 12-month chart and breakdown in **Explore**, then return to **Overview**. Click **Ask my cards**. Under **All 4 cards**, select **Which card has no foreign transaction fee?**

> Mike and Sara are going abroad. Which card should they pack? And if their flight is delayed, what will that card cover?

> I’m Neti. I built AI Finance Hub for a household with four cards. I can explore November spending by merchant, card or person. For the fine print, I built Ask My Cards.

> Let’s check the foreign transaction fee.

### 0:35–1:05 · Follow one citation

Point to **Search scope** and **Cited**. Click the citation next to Citi’s rate. Show its document, page and excerpt in **View sources**. In the saved response, `[5]` opens the Citi agreement on page 5.

> All four cards were in scope. This answer cites two. In the saved terms, Amex Gold has no foreign transaction fee. Citi charges three percent on a purchase in a foreign currency, after conversion to dollars.

> I can click that number to check the exact wording. The saved Chase and Discover documents leave their fees unresolved.

### 1:05–1:50 · Trace the first answer

Close **View sources** and leave **All 4 cards** selected. Paste **What trip delay coverage does the Citi Double Cash have?** and click **Send**. While it runs, switch to the [question-to-answer diagram](#screen-visuals) for the saved fee example.

> While Citi loads, let’s trace the saved fee answer. I indexed nine issuer documents, keeping the card, file and page with each passage.

> One search looks for matching words. The other looks for similar meaning. I combine their rankings and rerank twenty candidates.

> The top match passed my cutoff. Claude saw five passages and cited four. The app checks that every citation number points to a real passage. I can open each one to see whether it actually supports the claim.

### 1:50–2:30 · Know when to stop

Return to **My wallet**. Show the selector, the narrower **Search scope** and the refusal. The score comes from the saved trace. Pause if the reply is still loading.

> Even with all four cards selected, naming Citi Double Cash limited both searches to Citi. It keeps a Chase benefit from answering a Citi question.

> In my saved run, the best match scored 0.41, below my cutoff of 0.45. The system stopped before generation.

> The documents don’t establish coverage. I’d check with Citi before relying on it.

### 2:30–3:20 · Test the system

Show the [evaluation results](#two-runs-of-v4) and the [comparison example](#the-missing-card). Point to the Amex passage counts before and after reranking.

> I used Claude Code for the notebooks and Streamlit integration. I used Codex in ChatGPT to refine the wallet and add local tracing, an evaluation script and a review notebook.

> I reran the original twenty questions on version four. The judge found every claim supported in fourteen of seventeen answers, down from fifteen. All three required refusals passed.

> I tested twenty-four more cases separately. One trip delay comparison had ten Amex passages before reranking and zero afterward. Only Chase reached the model.

### 3:20–4:05 · Check the judge

Show [the calculation](#the-judge-and-the-calculation). Point to the two inputs and the $7.20 result. Return to **My wallet** for the final line. Pause on the answer and stop recording.

> Then I found a problem with my evaluator. I asked what fee Citi would charge on a purchase that converted to two hundred and forty dollars. The app applied three percent and got seven dollars and twenty cents.

> The support judge flagged the purchase amount. It saw the fee rule and the answer. It never saw my question, which supplied the amount.

> I kept the original scores. Next I’d give the judge the question and check product coverage before answering comparisons.

> Mike and Sara can now check the fee and see when to call the issuer.

## Screen visuals

[![Q04 starts with four eligible cards, merges two search rankings and sends five passages to the model. Four cited excerpts come from Amex and Citi. Q20 stops below the cutoff.](images/ask-answer-path.png)](images/ask-answer-path.png)

In Q04, the top score was **0.790**. The answer used Amex `[1]`, `[2]` and `[4]` plus Citi `[5]`. The wallet preserved the numbers and hid uncited passage `[3]`. In Q20 the top score was **0.406**, below **0.45**. The app skipped generation. [Follow each citation back to its page](architecture.md#follow-a-citation-back-to-the-page).

### Two runs of v4

The [saved v4 experiment](ask-my-cards.md#results-from-the-saved-v4-run) and recheck both found **32 of 44** reference quotes. Fully supported answers went from **15/17 to 14/17**. The [24 additional checks](../evals/extended_checks.yaml) use different questions. X12 received 5/5 for correctness and lacked a usable claim grade, leaving 17 answers with a support grade.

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

Pause for the retry or trim the wait. A connection or configuration error cannot demonstrate an evidence-based refusal. Fix the issue and record again if possible. If the service remains unavailable, explicitly introduce a replay of the saved [fee answer](images/four-cards/ask-fee.png) and [Citi refusal](images/four-cards/ask-decline.png). Describe the actual result on screen.

## Check the take

Verify the microphone, both prompts, the legible page excerpt, the explanation of AI coding tools and a running time under five minutes. Check that reviewers can open the report, recording and code on the correct branch. Keep raw traces and credentials private.

To inspect the evidence after recording, [enable local tracing](ask-my-cards.md#trace-a-question-locally) **before** submitting a question. Recording is off by default. The [evaluation script](../scripts/evaluate_cards.py) and [Step 8 notebook](../notebooks/learn/step8_evaluate.ipynb) can review a saved trace without repeating the live search.
