# Page guide

> **Classic dashboard.** The screenshots and navigation below belong to the earlier interface.
> See the [current four-card app](../README.md) or run the [classic app](../app/classic.py) with `streamlit run app/classic.py`.

Every page, every chart, and what a click does. The screenshots show the sample young family with the
default view (last 12 months). To retake them, see [testing](testing.md#screenshots).

## Layout on every page

- **Top bar: the pages.** Home, Explore, Bills and cards (Recurring and fees, Card rewards), and Reports
  (Recap, Transactions search).
- **Left sidebar: the selection.** From top to bottom: the household, a plain "Looking at" summary (period,
  who, what), *Clear all filters*, then the filters: Period, Member, Card, Category and Merchant. The sidebar
  can be collapsed for more room.
- **The selection is shared.** A filter set on one page stays set on every page, and it is saved in the
  URL, so a view can be bookmarked or shared.
- **Every page reads top-down:** a header with the question the page answers, headline tiles, then charts
  from overview to detail.
- **One set of colours** ([decision 0026](decisions/0026-left-sidebar-and-one-palette.md)): blue is the
  selection, orange means *spent more*, teal means *spent less*, amber marks renewals and duplicates, grey is
  context. Each card keeps the same colour on every page.

## Home

*Did this month go OK, and what should we do?* · [screenshot](images/screenshots/01-home-young-family.png)
· also for the [single professional](images/screenshots/02-home-single-professional.png) and the
[retired couple](images/screenshots/03-home-retired-couple.png)

| Part | What it shows | Click |
| --- | --- | --- |
| Four tiles | Spent in the period, change vs. the period before, to win back a year, recurring charges a month | Hover the ⓘ for how each is worked out |
| What changed (bridge) | Last period's total, then each of the biggest category changes, then this period's total. It compares your period with the same number of months just before it. | A step opens Explore on that category |
| Where you could save | The money-leaks total, a stacked bar by type, and the three biggest items | → opens the item on Explore |
| Latest month (pace chart) | The latest month's running total by day, against the usual range (grey band) and a typical month (dashes) | Hover only |
| One-off checks | Double charges, unusual purchases, spikes, creep and category movers | → opens the charges on Explore |
| To do, ranked by dollars a year | Every ongoing finding, biggest first, with group pills at the top and a list that scrolls in place | **Show me** opens the charges on Explore · **Mark OK** hides it everywhere · **How?** shows the rule |
| Print the recap | A link to the month's recap | Opens Recap |

## Explore

*When, on what, by whom, and which charges?* · [screenshot](images/screenshots/04-explore.png) ·
[filtered to Groceries](images/screenshots/05-explore-groceries.png)

The rule on this page: **every click narrows the selection, and the table at the bottom is the evidence.**
Clicking the picked value again clears it ([decision 0021](decisions/0021-three-views-one-selection.md)).

| Part | What it shows | Click |
| --- | --- | --- |
| When | Monthly bars: household total in grey, the selection in blue, the period shaded | Click a month or drag across months to set the period |
| What: categories | Bars for this period with a black tick for the period before | First click picks a category; a second click opens its merchants in place |
| Who and which card | A member × card grid of spending | A cell picks that card and person |
| How each category moves | One line per top-8 category, month by month | A line picks that category; the legend hides or isolates lines |
| The charges | Two views: *Subscriptions and bills* (one row per plan, the price on the row, orange from a rise) or *One-off purchases* (a dot per purchase on a log scale) | A dot highlights its row in the table |
| Transactions in this selection | Every charge behind the numbers above | *Full search* opens Transactions search |

## Bills and cards → Recurring and fees

*What repeats, on which card, what went up, and what is due next?* ·
[screenshot](images/screenshots/06-recurring-and-fees.png)

| Part | What it shows | Click |
| --- | --- | --- |
| Three tiles | Active recurring charges, paid in the last 12 months, flagged to check | |
| Every subscription and bill, month by month | A **dot grid**: one row per plan, one column per month. Dot colour = card; two small dots = billed on two cards; square = annual charge; orange ring = price rise. The reason for each flag is written at the right. | Hover for the amount and any price change · click a row for the plan's price history and next charge |
| Price rises | A **dumbbell** per plan: the price before its first rise (grey) and now (orange), sorted by extra cost a year | A row opens its price history |
| Coming up | A **bill clock** of the next 30 days, running clockwise from the top. Bubble size = amount, colour = card, amber ring = annual renewal. A scrolling list beside it gives exact dates. | A bubble opens the plan's price history |
| Subscriptions and bills | The detail table, flagged items first, with pills (Price up, Promo ended, Duplicate, Overlap, New, Still using?, Not flagged, Ended) | Pick pills to combine them · a row opens the plan in the grid |
| Fees and interest | A headline, how much was avoidable, and every fee listed | |
| What each card really costs | Annual fee, interest, late and foreign fees per card, with each card's terms | |

## Bills and cards → Card rewards

*Is each purchase on the best card the family already holds?* ·
[screenshot](images/screenshots/07-card-rewards.png)

| Part | What it shows | Click |
| --- | --- | --- |
| Compare with | *Any family card* (default) or *Each person's own cards* | Toggle |
| Four tiles | Rewards earned, with the best family card, missed (estimate), share already on the best card | |
| Which card fits each kind of spending | A **card fit matrix**: categories × cards. Cell = % back before caps; dot = where the money went; ring = the best card once caps are counted. The row label says how much was missed. | A row filters to that category |
| Biggest switches | Up to four switches worth $10 or more, the same items as on the Home to-do list | View · Mark OK · How? |
| Which card to use for what | The family cheat sheet for this quarter | Download as CSV |
| Is each card paying for itself? | Each card's annual fee against the rewards it earned, now and with the cheat sheet | |
| How this is worked out | The assumptions and limits, in plain words | Expand |

## Reports → Recap

*A printable summary of one month or the whole year* · [month](images/screenshots/08-recap-month.png) ·
[year](images/screenshots/09-recap-year.png)

- **Month / Year** toggle and a picker for which month or year.
- Written from fixed templates (no AI): where it went, biggest changes, who spent what, subscriptions,
  fees, and the top things to look at.
- **The year in review** adds four charts: a calendar of every day, a bump chart of how the top categories
  ranked, a slope chart of this year against last, and a line per person by month. A bump or slope line opens
  Explore on that category for the year.
- A year is compared only with the same months of the year before, so a part year is still fair.
- The recap is for the whole household, so member, card and category filters do not apply.
- Prints cleanly with Ctrl/Cmd + P, and downloads as Markdown.

## Reports → Transactions search

[screenshot](images/screenshots/10-transactions.png) · Search by merchant, category or amount, sort any
column, and see the flags each charge carries.
