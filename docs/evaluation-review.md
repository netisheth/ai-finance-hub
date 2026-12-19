# Ask My Cards · Evaluation review

**December 18, 2026** · [Question to citation](architecture.md#what-happens-when-someone-asks-a-question) · [Reproduce the runs](ask-my-cards.md#recheck-v4-and-test-new-questions) · [Streamlit demo](https://ask-my-cards.streamlit.app/) · [Recording script](demo.md)

The recheck found **32 of the original 44 reference phrases**, matching the saved v4 run.
All nine questions requiring a refusal across the two new runs received one. Two problems
still matter for the product. The search can miss a card in a comparison, and the judge can
reject sound reasoning when a number or date comes from the person asking the question.

[![The 20-question recheck and 24 additional scenarios, including a fee calculation the claim judge flagged](images/ask-evaluation.png)](images/ask-evaluation.png)

[Inspect all 44 rows](../evals/results/dec18-v4.csv) · [Read the column guide](../evals/README.md) · [Compare one question across four cards](ask-my-cards.md#one-question-four-card-selections)

## Reading the results

The [original set](../evals/golden_set.yaml) covers 17 answerable questions and three
required refusals. The [extended set](../evals/extended_checks.yaml) uses the same document
collection with different questions, including card filters, spending caps, activation dates
and eligibility boundaries. Keep the sets separate when comparing versions.

| Metric | Saved v4 | v4 recheck | Extended |
| --- | ---: | ---: | ---: |
| Questions | 20 | 20 | 24 |
| At least one reference phrase in the top five | 16/17 | 16/17 | 18/18 |
| Reference phrases found in the top five | 32/44 | 32/44 | 25/26 |
| Mean reciprocal rank of the first match | 0.82 | 0.82 | 0.94 |
| Answers with every claim judged supported | 15/17 | 14/17 | 12/17 |
| Claims judged supported | 97% | 171/174 (98.3%) | 108/118 (91.5%) |
| Mean correctness out of 5 | 3.71 | 3.76 | 4.78 |
| Mean correctness on comparisons out of 5 | 3.67 | 3.89 | 4.50 |
| Required refusals handled correctly | 3/3 | 3/3 | 6/6 |
| Answerable questions declined | 0 | 0 | 0 |
| Pass / partial / fail / unrated | 13 / 1 / 6 / 0* | 13 / 2 / 5 / 0 | 17 / 1 / 5 / 1 |
| Blocked requests | — | 0 | 0 |

\* The saved experiment reported claim support, correctness and refusals. Applying today's
[grading rule](../scripts/card_metrics.py) to the [historical rows](../evals/results/lab_report.md)
reconstructs 13 passes. This estimate assumes no additional scope or citation violations.
Those checks were not reported separately in the historical table.

An answer passes when every claim has support and correctness reaches 4 or 5. A supported
answer scoring 3 is partial. Unsupported claims, scores of 1 or 2, wrong refusals, invalid
citations and card-filter violations fail. A correct required refusal passes. The two new
runs recorded zero invalid citation numbers and zero card-filter violations.

**X12 explains the denominator.** The judge rated the overnight-delay answer 5/5 for
correctness but returned no usable claim assessment. That leaves 18 correctness grades,
17 claim assessments and **17 passes among 23 graded questions**. The runner now names
[missing judge results separately from blocked requests](testing.md#check-a-saved-run).
All reported grades preserve the original automated results.

## Where the evidence went

X20 asked about trip-delay payouts on Amex Gold and Chase Sapphire Preferred. Both products
appeared in the candidate list. Every passage selected for the model described Chase.

[![X20 narrowed 10 Amex, 9 Chase and 1 Citi candidates to five Chase passages. The answer cited passages 1 and 3.](images/ask-comparison.png)](images/ask-comparison.png)

The answer gave the Chase limit and missed the reference's Amex secondary-coverage
qualification. The trace shows where Amex disappeared. It cannot establish whether the
earlier Amex candidates contained the relevant clause because the trace omits passage text.

| Case | What the trace or answer revealed |
| --- | --- |
| Q05 · Annual fee | Only two of five reference phrases matched. The answer covered Resy and the fee but omitted dining, Uber Cash and Dunkin’. All its claims passed the support check. Correctness was 2/5. |
| Q09 · Flight rewards and protections | Both tracked phrases matched, yet the final passages omitted Citi and Discover. The answer left out protections. A quote hit alone cannot establish a complete comparison. |
| Q11 · Electronics | Neither reference phrase matched. The answer discussed Business Gold and Business Platinum from a shared rewards document tagged Amex Gold. Q01 and Q10 also mentioned EveryDay products despite passing. |
| Q12 and Q14 · Grocery exclusions | Both final sets omitted Chase. The support judge also challenged a statement that Q12 was only partially answered and a broad summary in Q14. |
| Q16 · Paying with points | The answer scored 4/5. An unnecessary assertion about what an Amex page covered triggered a support failure. |
| Q17 · Authorized users | The answer referred to business checking and missed additional-card rules and fees. Only one of three reference phrases matched. |

The strict pass count on the original set held steady. Q01 and Q10 moved from fail to
pass. Q14 and Q16 moved from pass to fail. Q09 improved from fail to partial. Q05,
Q11 and Q12 failed both times. A single recheck cannot isolate the reason for every change.

## When the judge missed the question

X05 supplied a **$240** purchase. The cited terms gave a **3%** fee. The assistant
calculated **$7.20** and earned 5/5 for correctness. The claim judge rejected the
calculation because the issuer text did not contain the purchase amount.

The [two judge prompts](../notebooks/learn/lab.py) receive different inputs. The correctness
judge sees the question, reference and answer. The claim judge sees the answer and cited
passages. It has no way to confirm which assumptions the user supplied.

| Extended case | Flags tied to user input | Remaining issue |
| --- | ---: | --- |
| X02 · Merchant surcharge | 0 of 1 | Check the inference about how the merchant surcharge relates to the issuer fee. |
| X05 · Foreign fee | 1 of 1 | The arithmetic agrees with the reference. |
| X07 · Supermarket cap | 3 of 3 | The split was correct. The key also expected the points earned on the eligible portion. |
| X09 · Activation | 3 of 3 | The main conclusion used the dates in the question. The answer omitted the base rate and raised uncertainty about retroactive credit. |
| X14 · Item protection | 1 of 2 | The purchase amount came from the user. A second flag questioned an inference about a separate warranty limit. |

**Eight of the ten flags** involved user-provided facts. This warrants a controlled judge
experiment. It does not justify silently changing the pass count.

## Timing and retries

| Batch | Median request time | Under 15 seconds | Longest |
| --- | ---: | ---: | ---: |
| v4 recheck | 6.19 s | 19/20 | 30.9 s · Q20 |
| Extended | 4.72 s | 19/24 | 94.9 s · X22 |

All six slower requests spent at least 30 seconds in embedding or reranking. The run logs
show Voyage rate-limit retries. Request timings include those waits and exclude judge time.
These measurements describe a batch run. The [earlier timing profile](ask-my-cards.md#timing-and-cost)
used different settings.

## What to test next

1. **Keep v4 fixed for the demo.** Preserve the [original version comparison](../evals/results/lab_summary.csv).
   A previous attempt to add passages improved retrieval coverage but reduced answer support.
2. **Version the judge separately.** Give it the original question. Allow scenario inputs for
   calculations while requiring issuer evidence for rates, limits and eligibility. Test both
   legitimate assumptions and leading prompts such as X24.
3. **Check product and comparison coverage.** Validate the relevant section of shared terms
   and track whether each requested card and benefit survives reranking. Start with Q11 and X20.

Both live batches used the same nine document IDs, prompt v2, five passages from up to
20 candidates, a 0.45 cutoff, Claude Sonnet 5.5 for answers and GPT-5 mini for evaluation.
The review checked all 44 local JSONL rows against the CSV exports and reproduced both
summaries. The records include page and passage metadata. Verifying the underlying terms
independently requires the matching issuer files. Raw runs stay local.
