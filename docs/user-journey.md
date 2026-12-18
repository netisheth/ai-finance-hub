# User journey: a monthly check-in

> **Classic dashboard.** This walkthrough follows Sara in the original young family.
> See the [current four-card app](../README.md) or run the [classic app](../app/classic.py) with `streamlit run app/classic.py`.

This walks through one sitting, the way the dashboard is meant to be used. It follows **Sara**, from the
sample young family, on the first weekend of December 2026. The data runs to the end of November.

The order is always the same: **is it OK → what changed → what to do → the evidence**
([decision 0004](decisions/0004-user-journey-and-no-duplication.md), updated by
[0021](decisions/0021-three-views-one-selection.md)).

## 1. Open Home: did the month go OK?

![Home](images/screenshots/01-home-young-family.png)

The four tiles at the top give the big picture for the last 12 months:

- **$104,183 spent**, about $8,682 a month;
- **+4%** against the 12 months before;
- **$4,452 a year to win back** across 25 to-do items;
- **$3,148 a month** in recurring charges, 36% of all spending.

Lower down, the **pace chart** answers "is this month normal?". It draws November's running total day by day
over a grey band, the usual range. November closed **$2,219 below a typical month**, so there is nothing to
worry about there.

## 2. See what changed

The **bridge chart** ("What changed: spending rose $4,368; Travel moved most") starts at last period's total
and adds or takes away each category's change until it reaches this period's total. Orange steps mean more
spent, teal steps mean less. Travel fell $3,162, Transportation rose $3,028, Groceries rose $2,696.

Sara clicks the **Groceries** step. Explore opens with Groceries already picked.

## 3. Explore: where did it go, and who spent it?

![Explore filtered to Groceries](images/screenshots/05-explore-groceries.png)

Everything on Explore follows one rule: **every click narrows the selection, and the transactions table at
the bottom is the evidence.** The left sidebar always says what you are looking at ("Dec 2025 – Nov 2026,
Whole household, Groceries").

- The **time chart** shows Groceries in blue over the household total in grey. Clicking a month, or dragging
  across months, sets the period.
- The **category bars** show this period against a black tick for the one before. Clicking Groceries again
  would open its merchants in place.
- The **who and which card** grid shows the groceries split evenly between Mike's Chase card and Sara's Amex.
- The **charges** chart puts every grocery trip on a timeline. Costco trips are the biggest dots.

Sara notices that Mike buys groceries on his Chase card, which pays 1.5%, while his Citi Double Cash pays
2% on everything. (Her Amex pays 6% at supermarkets, but only on the first $6,000 a year, and she already
uses that up.) She will see this again on the to-do list as a card switch worth about $68 a year.

## 4. Back on Home: what should we do?

The **to-do list** ranks everything ongoing by dollars a year. Pills at the top split it into groups:
price rises (7), duplicates and overlaps (4), better card for the purchase (13), and new plans to check (1).

Each item has three buttons:

- **Show me** opens the charges behind it on Explore.
- **Mark OK** hides it everywhere for this session.
- **How?** shows the rule that found it.

The top items are:

1. **Little Sprouts Daycare up 10% since Sep 2025**: $1,800 a year. Worth asking about.
2. **GEICO Auto Insurance up 28% since Jun 2025**: $708 a year. Worth shopping around.
3. **Xfinity Internet up 55% since Mar 2025**: the promo ended, $360 a year. Worth a call.
4. **Netflix is billed on 2 cards**: $216 a year. Cancel one.

Next to the list, **One-off checks** shows single things to look at once: a travel spike, an unusual
$1,846 car repair, and categories that moved in November.

## 5. Bills and cards: the bills, and the right card

![Recurring and fees](images/screenshots/06-recurring-and-fees.png)

**Recurring and fees** shows every subscription and bill as a row of dots, one per month, coloured by card.
Netflix has two dots a month (two cards). An orange ring marks a price rise. The **bill clock** shows the
$2,888 due in the next 30 days, and the list beside it gives exact dates. The **subscriptions table** has pills
to show only price rises, duplicates, overlaps and so on.

![Card rewards](images/screenshots/07-card-rewards.png)

**Card rewards** compares every purchase with the best card the family already holds. The family earned
**$1,844** in rewards and could have earned about **$2,509**: **$665 missed** over the year. The card fit
matrix shows which card pays most in each category, and the **cheat sheet** ("which card to use for what")
can be downloaded and stuck on the fridge.

## 6. Reports: share the recap

![Year in review](images/screenshots/09-recap-year.png)

**Recap** writes a plain summary of the month, or of the whole year with the Year toggle: where the money
went, the biggest changes, who spent what, subscriptions and fees, and the top five things from the year.
It prints cleanly (Ctrl/Cmd + P) and downloads as Markdown, so Sara can share it with Mike.

**Transactions search** finds any single charge by merchant, category or amount.

## What Sara leaves with

- November was normal.
- Three phone calls worth about $2,900 a year: daycare, car insurance, internet.
- One Netflix plan to cancel.
- A card cheat sheet for the fridge.
- A recap to share.

It took about ten minutes, and every number came with the charges behind it.
