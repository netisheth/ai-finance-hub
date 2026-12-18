# Project overview

> **Classic dashboard.** This overview covers the original three households.
> See the [current four-card app](../README.md) or run the [classic app](../app/classic.py) with `streamlit run app/classic.py`.

## The problem

A typical household spends on three or four credit cards. Each person has their own, each card is at a
different bank, and each bank shows only its own statement. Nobody sees the whole picture, so small leaks go
unnoticed for months:

- the same streaming service billed on two cards;
- a promo price that quietly ended, or an insurance premium that went up 28%;
- a late fee and interest after one missed payment;
- groceries on a card paying 1% while another card in the family pays 6%;
- a double charge at a store that was never refunded.

Each one is small. Together they add up to thousands of dollars a year.

## Who it is for

A household that shares money: a couple, a family with kids, or a retired couple. One person usually looks
after the bills and wants to check in once a month without building a spreadsheet.

They want answers, not charts:

- *Did this month go OK?*
- *Where did the money go, and who spent it?*
- *What should we do, and is it worth the phone call?*

## What the dashboard does

1. **Brings every card together.** All cards and all family members in one view, with a filter for any of them.
2. **Says whether the month is normal.** A pace chart compares this month's running total with the usual range.
3. **Explains what changed.** A bridge chart walks from the last period's total to this one, category by category.
4. **Lists what to act on, biggest first.** One to-do list, each item with a yearly dollar value, a "Show me"
   button with the charges behind it, and a "How?" note with the rule that found it.
5. **Watches the bills.** Every subscription and bill, month by month, with price rises, duplicates, and
   what is due in the next 30 days.
6. **Checks card rewards.** Compares each purchase with the best card *the family already holds*. It never
   suggests a new card.
7. **Writes a recap.** A printable month or year in review, written from fixed templates.

See the [user journey](user-journey.md) for how these fit together in one sitting.

## The sample households

The project uses generated data only ([decision 0005](decisions/0005-sample-data-only.md)). Three households
cover different lives, two full years (Dec 2024 to Nov 2026), and about 5,800 transactions:

| Household | Who | Cards | What makes it interesting |
| --- | --- | --- | --- |
| **Single professional** | Alex | 2 | A forgotten gym, a free trial that converted, dining creeping up 50% over two years, a trip to Lisbon with foreign fees |
| **Young family** | Mike, Sara and 2 kids | 4 | Netflix and Amazon Prime on two cards each, daycare and insurance price rises, a late fee, a car repair and an ER bill |
| **Retired couple** | Robert and Linda | 3 | A suspicious $1 test charge followed by $489.99, an HVAC bill carried with interest, a cruise, Medicare premium rises |

Each household has problems planted on purpose and written down in an answer key, so every insight can be
checked against a known right answer. More in [sample data](sample-data.md).

## What makes it different

Apps like Monarch, Copilot and Rocket Money do budgets and subscription tracking well. This project leans
into three things they do not lead with ([decision 0013](decisions/0013-differentiators.md)):

1. **Household first.** Who spent what, on which card, is on every page: a member × card grid, a line per
   person in the year in review, and a member filter everywhere.
2. **Across cards.** Duplicates are found *across* cards (Netflix on Mike's card and on Sara's), which a
   single bank's app cannot see.
3. **The true cost of each card.** Annual fees, interest, late fees and foreign fees per card, set against the
   rewards it earned.

And two choices that make it easy to trust:

- **Every number can be explained.** All insights are plain rules, not AI ([decisions 0002](decisions/0002-rule-based-insights.md)
  and [0011](decisions/0011-no-ai-in-v1.md)). Each to-do item has a "How?" note.
- **Savings are honest.** The headline says "up to $X a year to win back" and treats a price rise as worth a
  call, not as guaranteed savings ([decision 0022](decisions/0022-one-findings-list.md)).

## Scope

This is a portfolio prototype ([decision 0016](decisions/0016-roadmap-scope.md)). It covers credit card
spending only, not income or bank accounts ([decision 0010](decisions/0010-spending-only-no-income.md)), and
it does not connect to any bank. See [roadmap and limitations](roadmap.md).
