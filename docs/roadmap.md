# Roadmap and limitations

> **Classic dashboard.** These plans and limitations describe the earlier dashboard.
> See the [current four-card app](../README.md) or run the [classic app](../app/classic.py) with `streamlit run app/classic.py`.

This is a portfolio prototype on sample data ([decision 0016](decisions/0016-roadmap-scope.md)). It is meant
to show product thinking, data work and dashboard design, not to be a finance service.

## What is built

All four planned phases are built, and the dashboard has since been redesigned once.

| Phase | Goal | Built as |
| --- | --- | --- |
| 1. Where the money goes | How much, where, which card, who, and the trend | Home and Explore, the shared sidebar filters, Transactions search |
| 2. Recurring and hidden costs | Subscriptions, duplicates, price rises, trials, fees | Recurring and fees: dot grid, price rises, bill clock, subscriptions table, fees, card costs ([0020](decisions/0020-price-history-next-charges.md), [0027](decisions/0027-dot-grid-and-bill-clock.md)) |
| 3. Insights and alerts | What to act on, and anything unusual | One to-do list ranked by dollars a year, one-off checks, the money-leaks total ([0022](decisions/0022-one-findings-list.md)) |
| 4. Card optimization | Use the cards the family already has, better | Card rewards: card fit matrix, biggest switches, cheat sheet, fee vs. value ([0019](decisions/0019-card-rewards-page.md)) |
| Extras | Share the picture | Monthly and yearly recap, printable ([0012](decisions/0012-monthly-family-recap.md), [0017](decisions/0017-yearly-recap.md)) |

How the design got here: six pages first ([0001](decisions/0001-dashboard-structure.md)), then a redesign
into three views with one selection ([0021](decisions/0021-three-views-one-selection.md) to
[0027](decisions/0027-dot-grid-and-bill-clock.md)).

## Ideas for next

None of these are committed. They are the natural next steps if the project continues.

- **Automated UI tests.** Turn the one-off Playwright click checks into a test that runs every page and the
  main clicks.
- **Budgets.** A simple monthly budget per category, with "money left this month".
- **Snooze and "expected".** Let a finding be snoozed for a while or marked as expected, and remember it
  between visits. Today *Mark OK* lasts only for the session.
- **Rotating-category reminders.** A note at the start of each quarter for cards with 5% rotating categories.
- **Card terms kept fresh.** A date on each reward rule and a reminder when rules are more than a year old.
- **Income, optionally.** Let a household type in a monthly income to show card spend as a share of it
  ([0010](decisions/0010-spending-only-no-income.md)).
- **AI, carefully.** Started in Week 2 with **Ask my cards**, a question box that answers only from the card
  issuers' terms, with citations ([0028](decisions/0028-ask-my-cards-rag.md), [design](ask-my-cards.md)). It
  sits beside the rules, never instead of them ([0011](decisions/0011-no-ai-in-v1.md)).
- **Hosting.** Publish a read-only demo on sample data (for example on Streamlit Community Cloud).

## On hold

- **Uploading real statements** (CSV or OFX), with a cleaning and categorization step. On hold by choice
  ([0016](decisions/0016-roadmap-scope.md)).

## Out of scope

- **Bank or institution linking**, because of the security and privacy risk of handling real credentials.
- **Recommending new cards.** The app only compares cards the household already holds
  ([0014](decisions/0014-card-optimization-existing-cards.md)).

## Limitations

- **Sample data only.** The data is generated and already clean: merchant names are consistent and every
  charge already has a category. Real statements would need a cleaning and categorizing step.
- **Credit cards only.** No checking or savings accounts, so no income, rent, mortgage or savings rate.
- **US cards and categories.** Reward rules cover the nine sample cards, checked against 2026 issuer terms.
  Discover's Q3 2026 categories could not be confirmed and are marked as assumed. Rules are not updated
  automatically.
- **Rewards are an estimate.** The best-card plan is a simple walk through purchases in date order, not a
  proven best. It leaves out sign-up bonuses, statement credits, travel-portal rates and card protections.
- **Savings are "worth a call".** A price rise may not be reversible. The headline is labelled "up to", not
  guaranteed savings.
- **Session memory only.** *Mark OK* and other choices reset when the browser session ends.
- **One user at a time on a laptop.** No accounts, sign-in or saved settings.
- **Desktop first.** Built for a laptop screen; below about 1,200px wide some cards stack, and it has not
  been designed for phones.
