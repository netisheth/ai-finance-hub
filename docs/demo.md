# Ask My Cards demo

Mike and Sara are planning a trip abroad. The app can verify a foreign transaction fee and show why a trip-delay question needs a call to the issuer. This walkthrough takes about **3 minutes 45 seconds**, leaving room for the live searches.

## Prepare the recording

1. From the project root, launch `streamlit run app/app.py` in your configured environment. Live answers require the issuer files, the existing Pinecone index and the three API keys described in the [setup guide](../README.md). The rest of the dashboard works independently.
2. On **Overview**, confirm November 2026 shows **$6,765.39**. Click **Ask my cards**. In **My wallet**, select **All 4 cards**, try the first question and expand a source. Use **Clear chat**, then return to **Overview**.
3. Open the [saved version comparison](../evals/results/lab_report.md) in another tab. Keep the five version rows visible. If you have the recording guide, you can show its results graphic instead.
4. Copy the second question so you can paste it during the recording. Wait about a minute after rehearsal to reduce the chance of a rate-limit delay. Record only the app and results window plus your microphone. Keep personal tabs, notifications, files and keys out of view.

## Use the evaluated questions

1. Which card has no foreign transaction fee?
2. What trip delay coverage does the Citi Double Cash have?

The quotes below are a suggested voiceover. Describe what the application actually returns, including any differences from the saved run.

## 0:00 – 0:55  Start with a trip

Show $6,765.39 for November 2026 on **Overview**. Click **Ask my cards**. In **My wallet**, keep **All 4 cards** and choose the foreign fee question.

> Mike and Sara are going abroad. Which card can they use without a foreign transaction fee? And if their flight gets delayed, what does their card cover?

> I’m Neti. I built Ask My Cards inside AI Finance Hub. The app adds up sample transactions on four cards to get this November total. For questions about the fine print, it searches nine issuer documents.

> I combine keyword and vector search, rerank the results and give the model the five highest-ranked passages.

First question  /  Which card has no foreign transaction fee?

## 0:55 – 1:35  Show the evidence

Point to **Search scope** and **Cited** above the answer. Click a citation to open **View sources** at the matching page and excerpt.

> According to the saved terms, Amex Gold has no foreign transaction fee. Citi lists a three percent fee.

> All four cards were in scope. The answer cites two of them. I can check the document, page and exact wording behind each claim.

> The saved Chase and Discover documents leave this fee unanswered. That gap matters when I’m deciding which card to pack.

If the live response differs, read what it actually says. Describe any missing evidence without guessing.

## 1:35 – 2:15  Test a refusal

Collapse the sources. Keep **All 4 cards** selected. Paste the next question into the chat box and click **Send**.  What trip delay coverage does the Citi Double Cash have?

> One of the other cards has a guide that mentions trip delays. I could find exactly the right words in the wrong card’s guide.

> Naming Citi limits the search to Citi’s documents. In the saved test run, the best match scored 0.41. That was below the 0.45 cutoff, so the system stopped before asking the model to write an answer.

> The saved documents don’t establish coverage. I’d check with the issuer.

Point to the Citi-only search scope and pause on the message that coverage could not be verified. A setup or network error is different. If a call fails, fix it and start a fresh take.

## 2:15 – 2:55  Explain the build

Open the saved version comparison in your second tab. Keep the table visible while you explain the experiment.

> I used Claude Code to help build the notebooks and connect the pipeline to Streamlit. I used Codex to redesign the interface around one four-card household, keeping the same retrieval and answer code.

> One bug surprised me. “Purchase” contains the letters in “Chase”. That sent some questions to the wrong card. Matching whole words fixed it.

> I tested twenty questions. Seventeen had exact proof quotes so I could check what reached the model. The other three should be declined.

## 2:55 – 3:45  Explain the decision

Point to v4 and v5. Return to the chat for the final paragraph.

> Version four answered all seventeen answerable questions and declined the other three. A separate model judged ninety-seven percent of individual claims supported. The stricter test was whether every claim in an answer was supported. Fifteen of seventeen answers passed.

> In version five, I searched each card separately and used up to eight passages. That found more of the evidence, but fully supported answers fell from eighty-eight to fifty-nine percent. I kept version four.

> Now Mike and Sara can check the fee themselves and see when they still need to call the issuer.

Pause on the conversation, then stop. Trim silent waits if needed.

## Check the take

Watch the recording once. Make sure both questions, a legible source excerpt and the explanation of AI coding tools are present. If the answer differs from the test run, describe the live evidence. A connection error does not demonstrate a refusal. Pause and resolve it before trying again. Trim long silences to stay inside five minutes.

The two prompts are q04 and q20 in the [golden set](../evals/golden_set.yaml). The saved v4 run judged q04 fully supported and declined q20. The [version table](../evals/results/lab_summary.csv) reports claim support and fully supported answers separately. The results describe the earlier evaluation run over the same question-answering pipeline.
