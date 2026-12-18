# What the current app can verify

[AI Finance Hub](../README.md) covers a single synthetic household and four cards. [Follow the household](user-journey.md) to check how a spending question becomes a list of transactions.

| Area | Supported today | Limit |
| --- | --- | --- |
| Spending | Posted purchases, fees and interest less refunds, grouped by month, merchant, card and person | The sample ends in November 2026. No bank connection or personal statement upload. |
| Opportunities | Five rule-based findings with links to the underlying charges | Two payments may be intentional. A price increase and potential savings measure different things. |
| Rewards | Annual estimates for the four cards, after fees | Eligibility, point value and full payment are assumptions. [See the calculation](../data/sample/four_cards/README.md). |
| Ask My Cards | Cited answers from a saved set of nine issuer documents | The evidence cannot establish a balance, future policy or a benefit absent from the available passages. |
| Evaluation | Optional local traces, original benchmark and separate scenario checks | A correct citation number alone cannot prove completeness or factual support. |

## What I would test next

1. **Product coverage.** Check the section title in shared documents and whether every requested card reaches the model. Compare Q11 and X20 before and after any change.
2. **Judge inputs.** Give a separately versioned claim judge the question. Check that it accepts a user-supplied amount in X05 while rejecting the leading premise in X24.
3. **Freshness and response time.** Check the Discover calendar each quarter and refresh related files and index together. Include retries when comparing request times with the 15-second goal.

These are proposed experiments. The [evaluation review](evaluation-review.md) explains the evidence behind each. The [decision log](decisions/README.md#original-dashboard) preserves the original three-household design.
