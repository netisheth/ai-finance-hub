# AI Finance Hub

Mike and Sara have four cards between them. A grocery run lands on Mike’s Chase card, two Netflix plans land on different statements, and Sara wants to know what her Amex annual fee buys. Each question needs a different kind of evidence.

[Open the Streamlit demo](https://ask-my-cards.streamlit.app/) to explore **November 2026** spending. In **My wallet → Ask my cards**, ask a live question or pick one of 15 saved examples. The [public limits](ask-my-cards.md#public-demo-limits) are 5 live attempts per session and 10 per day across all visitors.

## Choose a starting point

| Question | Where to start | What to check |
| --- | --- | --- |
| Why did subscriptions double in November? | [Follow the two Netflix charges](user-journey.md) | Compare each merchant with October. The largest change comes from another service. |
| Which purchases explain the drop in Shopping? | [Try the Shopping breakdown](examples.md#which-merchant-explains-the-drop-in-shopping) | Separate the biggest merchant from the one whose total changed most. |
| Could the household earn more on daycare and other kids’ expenses? | [Compare the same 24 purchases](examples.md#what-would-change-if-the-household-used-citi) | Check the earning rate, point value and payment assumptions. |
| Do warehouse clubs qualify for a grocery bonus? | [Check the issuer terms](examples.md#which-grocery-bonus-applies-at-a-warehouse-club) | Look for an exclusion in each card’s own terms. |

## What the numbers represent

The [sample household](../data/sample/four_cards/) has 2,003 synthetic transactions from December 2024 through November 2026. The dashboard opens on the final month. Mike’s two cards account for **$2,362.19** and Sara’s for **$4,403.20**, bringing household spending to **$6,765.39**.

**Posted spending** includes purchases, fees and interest, less refunds. Card payments are excluded to avoid counting purchases twice. **Potential savings and rewards** depend on assumptions you can inspect alongside the charges. An overlap might be intentional, and a higher bill may reflect a change in coverage.

**Ask my cards** searches nine saved issuer documents. It can explain a benefit and show the passage behind it. It has no access to the household’s transactions, account balances or bank logins.

[Run the dashboard locally](../README.md#run-locally) without keys. For live questions on your own machine, [configure the local search](ask-my-cards.md#run-it-locally). See the [page guide](pages.md) for controls or the [architecture](architecture.md) for how the app handles spending and document questions.
