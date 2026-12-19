# Worked examples

[Open the Streamlit demo](https://ask-my-cards.streamlit.app/) in **November 2026**. Try the custom questions below in **My wallet → Ask my cards**. The [live limits](ask-my-cards.md#public-demo-limits) are 5 attempts per session and 10 per day across all visitors. If you reach either limit, you can still explore spending, open all 15 saved examples or [run live search locally](ask-my-cards.md#run-it-locally).

Follow each calculation back to the [sample transactions](../data/sample/four_cards/transactions.csv) or check a benefit against the [saved issuer documents](ask-my-cards.md#limits-of-the-saved-documents). The expected answers come from the [extended checks](../evals/extended_checks.yaml). Live wording and citation numbers can vary.

## Which merchant explains the drop in Shopping?

Select **Overview → Shopping**. Explore shows **$1,155.60** across **21 transactions**, down **$321.69** from October’s **$1,477.29**.

[![Explore showing Shopping with the monthly trend, merchant breakdown and matching transactions](images/four-cards/explore.png)](images/four-cards/explore.png)

Select **Amazon.com** under **Merchant**. It has the largest total at **$704.07** across 16 transactions. Select it again to clear the filter. Now choose **Target**. Its four purchases total **$385.34**, down **$214.64** from October. That explains about two thirds of the drop in Shopping. Select **Target** again to restore all merchants.

Switch to **Cardholder** and choose **Sara**. Her **16 transactions** total **$880.71**. The merchant and cardholder filters both returned 16 rows, but they describe different purchases.

## What would change if the household used Citi?

Select **Opportunities → Rewards on kids’ expenses → View 24 charges**. The purchases on Sara’s Amex Gold total **$24,094** from December 2025 through November 2026.

| Same purchases | Assumed return | Estimated rewards |
| --- | ---: | ---: |
| Sara’s Amex Gold | 1% | $240.94 |
| Mike’s Citi Double Cash | 2% | $481.88 |
| **Possible difference** | **1 percentage point** | **$240.94** |

The comparison assumes access to both cards, eligible purchases, full payment, no extra fees and a value of 1¢ per point. [See how the estimate is calculated](../app/client/findings.js).

To test the payment assumption, open **My wallet → Ask my cards** with **All 4 cards** selected. Type the question from test X06.

> I charge $180 of eligible purchases to Citi Double Cash and later pay that full purchase balance. How many points do I get at each step?

**Search scope** narrows to Citi. The saved answer gives **180 points on purchase and 180 on eligible payment**, for **360 points** in total. Open the Citi terms on pages 3–4 to check how the Purchase Tracker limits the second award.

## Which grocery bonus applies at a warehouse club?

In **Explore**, select **Groceries** and choose **Costco**. Open Mike’s **$353.23** purchase on November 10. Its subcategory is **Warehouse Club**. Choose **Ask about this card**, then switch from Chase to **All 4 cards** before asking X17.

> Compare Amex Gold and Chase Sapphire Preferred on warehouse-club groceries. Does either ordinary supermarket or online-grocery bonus apply?

The search allowed all four cards. The saved answer cited two. Open **View sources** and check both exclusions.

- **Amex Gold** excludes warehouse clubs from the supermarket bonus. See the Gold terms on page 31.
- **Chase Sapphire Preferred** excludes wholesale clubs from the online grocery bonus. See the rewards terms on page 2.

## Does the annual estimate include statement credits?

Open **My wallet → Rewards vs. annual fees → Amex Gold**. The chart rounds to **$530**. The details show **$854.65** in estimated rewards less a **$325** fee, leaving **$529.65**. The calculation excludes credits.

To check a credit separately, close the details, select **All 4 cards** in **Ask my cards** and try X16.

> If I already used $50 of Amex Gold Resy credits by June 30, how much becomes available for July through December?

The saved Gold terms on page 6 allow **up to $50** for the second half of the year, subject to enrollment and eligible purchases. The terms establish the limit. They cannot tell us whether Sara enrolled or earned the credit.
