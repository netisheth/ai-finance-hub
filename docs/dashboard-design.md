# Household spending dashboard: visuals and insights

> **Classic dashboard.** This proposal predates the three-household dashboard.
> See the [current four-card app](../README.md) or run the [classic app](../app/classic.py) with `streamlit run app/classic.py`.

December 11, 2026

> **This is the original design (Dec 11, 2026), kept for history.** The dashboard has since been redesigned
> into three views (Home, Explore, Bills and cards) plus Reports, with one shared selection in a left sidebar.
> For the later classic dashboard, read the [page guide](pages.md). For what changed and why, see decisions
> [0021](decisions/0021-three-views-one-selection.md) to [0027](decisions/0027-dot-grid-and-bill-clock.md)
> and the summary in the [decision log](decisions/README.md#original-dashboard).

## Summary

Build one Overview page that answers five questions in five seconds, then let every number on it be clicked to drill into the detail. The Overview is a row of four headline tiles, a monthly trend, a "where it went" breakdown by category, a card-by-member grid, and a short feed of plain-language insight cards. Three drill-down pages sit behind it: Spending, Recurring and fees, and Transactions.

- **One filter bar drives everything:** date range, household member, card, category. Clicking any bar, slice or cell adds a filter, so the whole page re-slices.
- **Lead with insights, not charts:** each insight card says what changed, by how much, and what to do ("3 streaming services, $47/month: Netflix is billed on two cards").
- **Fewer chart types, used consistently:** bars, lines, a heatmap grid and one Sankey. No pie charts with more than five slices, no 3D, no gauges.
- **Phase 1 needs only the base columns** of the sample data. Phase 2 and 3 add derived fields (subscription groups, baselines, anomaly scores) computed in the app, not in the CSV.

## Questions users want answered

Twelve questions cover almost every reason a household opens a spending dashboard. Each one maps to a decision, which is what makes the dashboard useful rather than just informative.

| # | Question | Decision it drives | Phase |
| --- | --- | --- | --- |
| 1 | How much did we spend this month, and is that more or less than usual? | Tighten up or relax for the rest of the month | 1 |
| 2 | Where is the money going (which categories dominate)? | Pick the 1 to 2 categories worth cutting | 1 |
| 3 | Which card is each expense coming from? | Consolidate spend onto fewer cards; spot the card nobody watches | 1 |
| 4 | Who in the family is spending what? | Agree on shared vs. personal budgets | 1 |
| 5 | Which merchants get the most of our money? | Switch grocers, cut delivery apps, negotiate | 1 |
| 6 | How is spending trending over 24 months, and is it creeping up? | Catch lifestyle creep before it becomes the norm | 1 |
| 7 | What do we pay every month on autopilot? | Know the fixed floor before any discretionary spend | 2 |
| 8 | Are we paying for the same thing twice, or for things we forgot? | Cancel duplicates and forgotten trials | 2 |
| 9 | Which subscriptions quietly went up in price? | Cancel, downgrade or call to negotiate | 2 |
| 10 | How much are we losing to fees (annual, late, interest, foreign)? | Pay on time, switch cards, ask for fee waivers | 2 |
| 11 | Is anything unusual: a spike, a double charge, a new merchant? | Dispute a charge, check for fraud | 3 |
| 12 | Where can we realistically save, and how much? | Set a budget or a goal for next month | 3 |

## Insights the sample data supports

Every insight below can be computed from the planned CSV columns (date, merchant, amount, category, subcategory, card, cardholder, is\_recurring, transaction\_type). Thresholds are starting points to tune against the sample data.

| Insight | How it is computed | Example card text | Phase |
| --- | --- | --- | --- |
| Month vs. usual | This month's spend vs. the trailing 6-month median, pro-rated to today | "You've spent $3,140 so far, $420 more than a typical month at this point." | 1 |
| Category mover | Category change vs. its 6-month median; flag if over 25% and over $50 | "Dining is up 40% ($210) this month." | 1 |
| Top merchants | Sum by merchant, rank, show share of total | "Amazon is 14% of all spending this year." | 1 |
| Card mix | Spend share by card and by member | "Card ending 4412 carries 52% of spend." | 1 |
| Lifestyle creep | Year-over-year change of the 3-month rolling average, by category | "Groceries cost 18% more than this time last year." | 1 |
| Recurring total | Sum of is\_recurring purchases per month, annualized | "$612/month, $7,344/year is on autopilot." | 2 |
| Duplicate subscription | Same merchant or same service type (for example two music services) recurring on 2+ cards in the same month | "Spotify is billed on two cards: $11.99 x 2." | 2 |
| Price creep | Recurring merchant whose charge rose over $1.99 and over 5% vs. its prior amount | "Netflix went from $15.49 to $17.99 (+16%)." | 2 |
| Trial conversion | First charge $0 or tiny, then a full charge about 7 to 30 days later | "A $0 trial at Peacock became $13.99 on Mar 3." | 2 |
| Forgotten subscription | Recurring charge with no other activity at that merchant and no change for 6+ months (a soft signal, the user confirms) | "Still paying for Gym X ($39/mo). Still using it?" | 2 |
| Fees | Sum of transaction\_type = fee by subtype (annual, late, interest, foreign) | "$186 in fees this year, $96 of it late fees." | 2 |
| Double charge | Same merchant, same amount, same card within 48 hours, not a recurring item | "Two $84.20 charges at Target on Jun 4. Dispute?" | 3 |
| Unusual transaction | Amount over the merchant or category median plus 3 median deviations, or a first-time merchant over $200 | "$1,250 at an electronics store is 6x your usual." | 3 |
| Spending spike | Weekly category spend over 2x its rolling average | "Travel spending spiked in the week of Jul 14." | 3 |
| Refund watch | Refunds matched to the original purchase; returns still waiting after 30 days | "Return to Nordstrom ($120) not refunded yet." | 3 |
| Ways to save | Sum of cancel-able duplicates, price creep, and avoidable fees, plus the top flexible category trimmed by 10% | "You could save about $1,100/year." | 3 |

A rule of thumb from Rocket Money: it alerts on a subscription price rise only when the increase is over $1.99 and over 5% ([source](https://www.rocketmoney.com/learn/personal-finance/is-there-an-app-that-can-tell-me-when-my-subscription-price-increased)). Pairing an absolute and a percentage threshold like this keeps insight cards from becoming noise.

## What leading apps do, and what to borrow

The leading apps converge on the same pattern: a simple summary up top, a few standard chart types, and recurring-charge detection as the feature people value most.

| App | What it shows | What to borrow |
| --- | --- | --- |
| [Monarch Money](https://help.monarch.com/hc/en-us/articles/21846787088916-Using-Reports) | Reports with Sankey, trend bars (stacked or grouped), pie, ranked breakdown bars and treemap; grouped by category, group, merchant or owner; filters for timeframe, category, merchant, account, tag and amount | The chart menu and the filter set. Grouping by "owner" is our "cardholder" view. |
| [Monarch Cash Flow](https://help.monarch.com/hc/en-us/articles/20504904768020-Cash-Flow) | Income and expense bars by category, group or merchant; a Sankey of income into expense categories; a summary card with income, spending, difference and savings rate | A one-line summary card above the charts. Our Sankey flows from cards to categories, since we track spending, not income. |
| [Copilot Money](https://www.thepennyhoarder.com/budgeting/budgeting-copilot-money-review/) | Month-over-month and year-over-year category trends, budget progress bars with "money left", automatic recurring detection | Compare against last month and last year side by side; the "money left" framing for budgets in Phase 3. |
| [Rocket Money](https://www.rocketmoney.com/learn/personal-finance/is-there-an-app-that-can-tell-me-when-my-subscription-price-increased) | Subscription list including free trials that became paid; price-increase alerts above $1.99 and 5% | A dedicated Recurring page and threshold-based alerts. |

**Our angle:** none of these leads with the multi-card, multi-person view of a household. Three differentiators: a household-first view (the card x member grid and per-member recaps), cross-card overlap detection (the same subscription or service on two cards), and the true cost of each card (fees and interest per card).

## Recommended layout

Four pages, one shared filter bar. The Overview is designed to be read top to bottom in five seconds: headline numbers, then the trend, then where and who, with the insight feed alongside.

![Overview page wireframe (low-fi, placeholder values)](images/overview-wireframe.png)

| Page | Purpose | Contents |
| --- | --- | --- |
| Overview | At-a-glance health check | 4 headline tiles, monthly trend, "Where it went" ranked bars (plus top merchants for one picked category), card x member grid, insight feed |
| Spending | Explore where and who | Card-to-category Sankey, category small multiples, top merchants, spending calendar, category detail drawer |
| Recurring and fees | Find hidden and repeat costs | Subscription list with flags, recurring total and annual cost, fees by type and month |
| Transactions | The evidence behind every number | Search, filter chips, sortable columns, flag badges, totals for the current selection |

## User journey

The pages follow the order people actually think in: am I OK, then where did it go, then what repeats, then show me the receipts. Each step goes one level deeper and hands over the current filters, so nothing has to be re-selected.

1. **Check in (Overview tiles, 5 seconds).** "How much this month, and is that normal?" If all tiles are neutral, the user can stop here.
2. **Get pointed to what matters (Insight feed).** At most 5 cards, ranked by dollars. Each card links straight to its evidence.
3. **Understand the shape (Overview trend, category bars, grid).** When, on what, on which card, by whom. Clicking any of them filters the page; clicking again clears it (ADR 0018).
4. **Explore one thread (Spending page).** Opened from a click on a category, card or member: merchants, category trends, calendar, card-to-category flow for that slice.
5. **Find repeat and hidden costs (Recurring and fees page).** Opened from the Recurring or Fees tile, or a subscription insight.
6. **Verify and act (Transactions).** The end of every path: the exact rows, with flags, to cancel, dispute or mark as expected.

## Visual catalog

Each visual earns its place by answering one question from the list above. Eleven visuals cover all twelve questions.

| Visual | Answers | Chart type and encoding | Why this form | Page |
| --- | --- | --- | --- | --- |
| Headline tiles | Q1, Q7, Q10 | 4 tiles: Spent this month (with pace vs. usual), Change vs. last month, Recurring per month, Fees this year; each with a 12-month sparkline | A number plus direction is read in under a second | Overview |
| Monthly trend | Q1, Q6 | Bars per month for 24 months, a line for the 6-month average, last year's month as a faint tick | Bars for totals, the line shows creep without noise | Overview |
| Where it went | Q2 | Ranked bars of categories, labelled with amount and share, coloured by change vs. the previous period (grey = within ±10%, red = up, green = down) | Shows share and change at once, handles 10+ categories where a pie cannot, and can be clicked (a treemap cannot in Streamlit, ADR 0018) | Overview |
| Card x member grid | Q3, Q4 | Heatmap matrix: rows = cards, columns = family members, cell = spend, row and column totals | The household view no competitor leads with; one glance shows who uses which card | Overview |
| Insight feed | Q1, Q8 to Q12 | 3 to 5 ranked cards, each with headline, number, mini chart and an action ("View", "Mark as OK") | Turns analysis into a to-do list | Overview |
| Card to category flow | Q2, Q3 | Sankey: cards on the left, categories on the right, band width = spend | Shows which card funds which kind of spending | Spending |
| Category trend | Q2, Q6 | Small multiples: one tiny line chart per category, same y-scale option | Compares 10 trends without a spaghetti chart | Spending |
| Top merchants | Q5 | Ranked horizontal bars, top 15, with visit count and average ticket | Ranked bars are the easiest form to compare lengths | Spending |
| Spending calendar | Q11 | Calendar heatmap, one cell per day, darker = more spend | Weekend patterns, paydays and spikes pop out | Spending |
| Subscription list | Q7 to Q9 | Table with logo, amount, cadence, card, next charge, a price-history sparkline, and flags (Duplicate, Price up, Trial, Unused) | Recurring items are a list to act on, not a chart | Recurring and fees |
| Fees breakdown | Q10 | Stacked bar by month, split by fee type, plus a total | Fees are small and scattered; stacking makes the total visible | Recurring and fees |
| Transaction table | All | Searchable, sortable table with filter chips and flag badges | The drill-through destination for every click | Transactions |

**Charts to avoid:** pie or donut charts with more than five slices, 3D charts, gauges, and dual-axis charts. They look busy and make comparisons harder.

**One home per question.** Each question has one primary visual; any other visual that touches it shows a different level of detail, not the same numbers again.

| Question | Primary home | Other appearances and why they are not duplicates |
| --- | --- | --- |
| Q1 How much, vs. usual | Spent this month tile | Trend shows the 24-month context; no other visual repeats this month's total |
| Q2 Where it goes | Category bars (Overview) | Spending page breaks one category into merchants and subcategories |
| Q3 and Q4 Which card, who | Card x member grid | Sankey adds the category dimension and lives only on Spending |
| Q6 Creep over time | Monthly trend | Category small multiples show creep per category, on Spending only |
| Q7 to Q10 Recurring, fees | Recurring and fees page | Overview shows only the two totals as tiles |
| Q8, Q9, Q11 Alerts | Insight feed | Flag badges in tables point back to the same finding |

**Tooltips.** Every chart mark has a hover tooltip; the chart itself must still answer its question without hovering.

| Visual | Tooltip shows |
| --- | --- |
| Headline tile | How the number is calculated, the comparison baseline, and the date range |
| Monthly trend bar | Month, total, change vs. prior month, vs. same month last year, top 3 categories |
| Category bar | Category, amount, share of total, change vs. previous period, top merchant |
| Card x member cell | Card, member, amount, number of transactions, top category |
| Sankey band | Card to category, amount, share of that card's spend |
| Merchant bar | Merchant, total, visits, average ticket, first and last seen |
| Calendar day | Date, total, number of transactions, largest one |
| Subscription row flag | Why it was flagged, for example "$15.49 to $17.99 on Mar 3" |
| Insight card | "How we found this": the rule in one line |

**Monthly family recap.** A one-page summary for each month, written from fixed templates filled with that month's numbers, never by AI. It has a household paragraph ("November: $4,210 spent, 6% below usual. Groceries was the biggest category; Dining rose $180."), one line per member, the month's new or changed subscriptions, fees paid, and the top 3 insights. It opens from a "Recap" button on Overview and is printable. Phase 1 builds the household and member lines; Phase 2 and 3 add the subscription, fee and insight lines.

**Card cost panel.** On the Recurring and fees page, one row per card with annual fee, interest, late and foreign fees for the last 12 months, so the household sees what each card really costs.

## Interactions

The dashboard should feel like one connected surface: anything you click narrows everything else, and you are never more than two clicks from the transactions behind a number.

1. **Global filter bar (sticky, top of every page).** Date range presets (This month, Last 3 months, YTD, Last 12 months, Last 24 months, Custom), Household member, Card, Category. Active filters show as removable chips with a "Clear all".
2. **Cross-filtering.** Clicking a category bar, a category trend or a grid cell adds that value as a filter chip; every visual on every page re-draws, and the clicked chart keeps showing all values with the pick highlighted. Clicking again removes it; "Clear filters" removes all. The Sankey, calendar and fees chart are hover only (ADR 0018).
3. **Drill-through.** Every number has a "See transactions" path: tile → Transactions filtered to that month; category bar → top merchants for that category, then Spending for the full detail; insight card → the exact transactions that triggered it, highlighted.
4. **Hover tooltips.** Amount, share of total, and change vs. usual on every mark. No information only available on hover that the user needs to act on.
5. **Compare toggle.** "vs. last month" / "vs. same month last year" / "vs. 6-month average" switches the baseline used by tiles, category-bar colour and insights together.
6. **Act on insights.** Each insight card offers "Mark as expected" (hides it and similar ones), "Snooze", and a link to the evidence. In the prototype these just update local state.
7. **Household switcher.** A dropdown to load each of the three sample households (single professional, young family, retired couple), so demos can show how insights differ.
8. **URL-encoded state.** Filters live in the URL, so a view can be bookmarked or shared.

## Phases and priorities

Phase 1 ships a complete, useful dashboard on its own; each later phase adds one page and a few insight types. This is a portfolio project on sample data only: CSV upload is on hold and bank linking is out of scope.

| Phase | Goal | Build | Must-have | Nice-to-have |
| --- | --- | --- | --- | --- |
| 1. Where the money goes | Answer Q1 to Q6 at a glance | Overview (tiles, monthly trend, category bars, card x member grid), Spending page, Transactions table, global filters, cross-filtering | Tiles, trend, category bars, grid, filters, transaction table | Sankey, calendar heatmap, small multiples |
| 2. Recurring and hidden costs | Answer Q7 to Q10 | Recurring and fees page; detection for duplicates, price creep, trials, forgotten subs; fees breakdown | Subscription list with flags, recurring tile, fees tile and chart | Price-history sparklines, "next charge" dates (built, ADR 0020) |
| 3. Insights and alerts | Answer Q11 and Q12 | Insight feed on Overview, anomaly and double-charge detection, simple category budgets, "ways to save" total | Insight feed with 6 rule types, double charge, unusual transaction | Budgets with "money left", snooze and "mark as expected" |
| 4. Card optimization | Get the most from cards the household already holds | Reward-rules file per card, best-card-per-category table, "value missed" total, optimization insight cards | Rules for the sample cards, best card per category, value missed | Annual fee vs. value per card, rotating-category reminders |
| On hold | Real data in | CSV upload of real statements |  |  |
| Out of scope |  | Bank or institution linking (security concerns); the prototype runs on sample data only |  |  |

**Phase 4: card optimization with existing cards (built as the Card rewards page, ADR 0019).** For each purchase, compare the rewards it earned with what the best card the household already holds would have earned. For example: "Groceries on the Chase card earned about $48 this year; on your Amex Gold the same spend would have earned about $110."

- **Existing cards only.** The app never recommends, markets or links to a card the household does not already have.
- **Editable reward rules.** `data/rewards/reward_rules.csv` lists each card's earn rates by category, caps and rotating quarterly categories; `reward_programs.csv` sets cash vs. points and cents per point; annual fees stay in `cards.csv`.
- **Points valued plainly.** Points convert to dollars at a stated rough cents-per-point value, shown on screen and editable.
- **Honest caveats.** Caps, rotating-category activation and spending limits are applied; the annual fee is weighed against the value each card actually delivers.
- **Outputs.** A "best card for each category" table for the household, a yearly "value missed" total, and an insight card per category.

**Prototype stack:** a local web app reading the sample CSVs directly; all detection rules run in the browser or a small script. No database, no accounts, no network calls.

## Design principles and data needs

**Principles**

**No AI in version 1.** Every insight, recap and alert comes from transparent rules and templates. There is no natural-language Q&A, no machine learning and no language models in the prototype.

- **Five-second rule:** the Overview above the fold answers "how much, more or less than usual, where, which card, anything wrong?"
- **Every number has context:** show a comparison (vs. usual, vs. last month) next to every total. A number alone is not an insight.
- **Grey first, colour for meaning:** neutral grey for normal, one accent for the selected item, red only for "needs attention". Each category keeps the same colour on every page.
- **Plain language:** "Dining is up 40%" beats a chart the user has to interpret. Insight cards lead; charts back them up.
- **Expenses only, as positive numbers:** the dashboard shows card spending only, with no income or savings-rate view, because checking and savings accounts (mortgage, rent, paychecks) are out of scope. Payments to the card are excluded from spend; refunds net against their category; fees are their own category. A later option: let the household type in a monthly income to show card spend as a share of it.
- **Quiet by default:** cap the insight feed at 5 cards, ranked by dollar impact, so alerts stay meaningful.

**Fields the dashboard needs**

| Field | Source | Used for |
| --- | --- | --- |
| date, merchant, amount, category, subcategory | CSV | All spending views |
| card (bank + last 4), cardholder | CSV | Filters, card x member grid, Sankey |
| transaction\_type (purchase, refund, fee, payment) | CSV | Excluding payments, netting refunds, fees panel |
| is\_recurring | CSV | Recurring total, subscription list |
| fee\_type (annual, late, interest, foreign) | CSV, or derived from merchant text | Fees breakdown |
| merchant\_normalized | Derived in app | Grouping "NETFLIX.COM 866" and "Netflix" |
| service\_group (music, video, cloud storage...) | Small lookup table in app | Duplicate-service detection across different merchants |
| baseline\_amount, anomaly\_score, flags | Derived in app | Insight feed, badges |

Ask for the data thread: include a fee\_type column (or a fee subcategory) and keep merchant names consistent per merchant, so the prototype needs no cleaning step.
