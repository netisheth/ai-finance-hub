# Why did subscriptions double in November?

Mike and Sara see two Netflix charges. Are they paying twice, and does that explain the jump in subscription spending? Follow along in the [public Streamlit demo](https://ask-my-cards.streamlit.app/) or [run the dashboard locally](../README.md#run-locally).

## 1. Find both charges

Start on **Overview** in **November 2026**. Household spending fell by **$2,437.65** from October, but an individual category can still rise.

Under **Worth reviewing**, select **Two Netflix charges**. In **Opportunities**, choose **View 2 charges**. Explore opens on just the two payments behind the estimate.

[![Two Netflix payments in November, $17.99 on Sara’s Discover and $24.99 on Mike’s Chase](images/four-cards/charge-review.png)](images/four-cards/charge-review.png)

Open either row to check the date, cardholder and last four digits. Mike paid **$24.99** on November 13 and Sara paid **$17.99** on November 26. Select **Done** to return to the **$42.98** total.

## 2. Identify what changed

Select **Explore all subscriptions**. The selection expands to **10 transactions** totaling **$270.91**. Click **Oct** on the chart to see **$131.91**, then **Nov** to return. Choose **Show 5 more** to see every merchant.

[![November subscriptions by merchant, with Amazon Prime accounting for the $139 increase](images/four-cards/subscriptions.png)](images/four-cards/subscriptions.png)

Under **Merchant**, choose **Netflix**. The comparison now reads **Same as Oct 2026**. Select **Netflix** again to clear that filter. The **$139 Amazon Prime** charge accounts for the entire increase. The two Netflix payments are a separate question.

## 3. Decide what to check

Go to **Opportunities** and select **Two Netflix charges**. The **$215.88** estimate assumes the household can drop the smaller monthly payment of **$17.99** for a year at unchanged prices. Check who uses each account. If both are needed, the potential saving is zero.

Select **Two Spotify plans** for a different kind of overlap. Mike pays **$19.99** for Family and Sara pays **$12.99** for Individual. If Family already covers Sara, dropping Individual would save **$155.88** over a year.

**Mark reviewed** updates the checklist. Neither subscription changes. To revisit a decision, select the item and choose **Undo review**.

## Why use Explore for this?

In [test X23](../evals/extended_checks.yaml), the wallet declined “How much did Sara pay for Netflix in November 2026?” Its sources cover card terms. The transaction row above gives the answer. For a question the wallet can answer, [check a grocery bonus](examples.md#which-grocery-bonus-applies-at-a-warehouse-club).
