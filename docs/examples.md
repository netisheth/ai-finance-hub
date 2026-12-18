# Worked examples

> **Classic dashboard.** The calculations below use the original sample households and rules.
> See the [current four-card app](../README.md) or run the [classic app](../app/classic.py) with `streamlit run app/classic.py`.

Real findings from the sample data, with the rule behind each one and how its number is worked out.
All numbers come from the dashboard with its default view (last 12 months, December 2025 to November 2026)
unless a date is given. The same rule text appears in the app under **How?** on each to-do item.

## 1. A price rise: car insurance up 28%

**Household:** young family · **Where:** Home to-do list, Recurring and fees

> **GEICO Auto Insurance up 28% since Jun 2025.** $212.00 → $248.00 (Jun 2025) → $271.00 (Jun 2026) on Amex
> Blue Cash Preferred ••5520. Costs $708/year more than before. Worth shopping around or asking for a better rate.

- **Rule:** a recurring charge rose by more than $1.99 *and* more than 5% compared with the charge before,
  and stayed at the new price.
- **Number:** (today's price − the price before the first rise) × charges in the last year
  = ($271 − $212) × 12 = **$708 a year**.
- **Promo or price rise?** If one step is 40% or more, the app calls it "Intro price ended" and suggests
  asking for the promo rate again. Xfinity going from $55 to $85 is one of those.

## 2. A duplicate: Netflix on two cards

**Household:** young family · **Where:** Home to-do list, Recurring and fees (two dots a month)

> **Netflix is billed on 2 cards.** Chase Freedom Unlimited ••3344 ($24.99) and Capital One Quicksilver
> ••9081 ($17.99). Overlapping since Feb 2025. Cancelling one saves about $216/year.

- **Rule:** the same recurring merchant is charged on two or more cards for the same month. An annual plan
  counts for 12 months.
- **Number:** cancelling the cheaper plan saves $17.99 × 12 = **$216 a year**.
- **Why it matters:** each bank's own app sees only one Netflix charge. Only a view across the family's
  cards can spot this.

## 3. An overlap: two music plans

**Household:** young family

> **2 music streaming plans at once.** Spotify Premium Family ($240/yr) and Spotify Premium Individual
> ($156/yr), both active since Dec 2024 on 2 cards. Dropping the smallest saves about $156/year.

- **Rule:** two *different* merchants of the same type (music, cloud storage, antivirus, fitness, home
  internet) billing in the same months. Video streaming is left out on purpose, because many families
  choose to have several video services.

## 4. A better card for the purchase

**Household:** young family · **Where:** Card rewards, Home to-do list

> **Put Kids on Citi Double Cash ••7712.** $24,094 of Kids over 24 purchases on Amex Blue Cash Preferred
> ••5520 earned $241; on Citi Double Cash ••7712 (Mike's card) about $482. Now: 1% on everything else.
> Instead: 2% on everything.

- **Rule:** every purchase is valued on every card the family holds, using the reward rules in
  `data/rewards/`. The app walks through the purchases in date order and keeps track of spending caps, so a
  6% grocery rate stops once its $6,000 a year is used up.
- **Number:** the 2% card would have earned about $482, against $241 actually earned: **about $241 a year**.
- **Only cards the family already has.** The app never suggests a new card
  ([decision 0014](decisions/0014-card-optimization-existing-cards.md)). A switch shows only when it is worth
  $10 or more.
- **Across the year:** the family earned $1,844 and could have earned about $2,509 with the best family card
  for each purchase, so about $665 was missed.

## 5. Adding it up: "$4,452 a year to win back"

**Household:** young family · **Where:** Home, "Where you could save"

The headline adds up every ongoing to-do by type:

| Group | Items | A year |
| --- | --- | --- |
| Price rises to challenge | 7 | $3,263 |
| Duplicates and overlaps | 4 | $547 |
| Better card for the purchase | 13 | $642 |
| **Total** | **24** | **$4,452** |

A 25th item, Paramount+ (a new plan to check), is on the list but not in the total, because a new
subscription is a cost, not a saving. The page says "worth a call, not guaranteed savings": a price rise may
not be reversible, but each one is worth asking about.

The *Better card* total ($642) is smaller than the *missed rewards* on the Card rewards page ($665), because
the to-do list only keeps switches worth $10 or more.

## 6. A double charge

**Household:** retired couple · **Where:** Home one-off checks

> **2 × $132.44 at Publix, Dec 19, 2025**

- **Rule:** the same date, merchant, amount and card more than once, for something that is not a regular
  bill. If a matching refund follows within 14 days, the check is marked resolved instead.
- In the young family, Costco charged twice in February 2026 and refunded five days later, so it shows as
  resolved, while a double Target charge in June 2025 was never refunded.

## 7. A suspicious charge

**Household:** retired couple

> **$1.00 test charge, then $489.99 at TECHSUPPORT-ONLINE.NET**

- **Rule:** a charge of $2 or less at a merchant never seen before, followed within a day by a charge of
  $100 or more at another new merchant on the same card. This is the usual pattern of a stolen card being
  tested before a bigger charge.

## 8. Spending creep

**Household:** single professional · **Where:** Home one-off checks

> **Dining up 24% on last year**

- **Rule:** a category's spending over the last 6 months against the same 6 months a year earlier,
  flagged when it is up more than 20% *and* more than $300.

## 9. Is this month normal?

**Household:** young family · **Where:** Home, the pace chart

> **Latest month: November closed $2,219 below typical**

- The grey band is the usual range: the middle half of the 12 months before, day by day.
- The dashed line is a typical month. November finished at $6,765 against a typical $8,984.
- Mid-month, the same chart shows whether you are ahead of or behind a usual month so far.

## How we know the rules work

The sample data has 38 problems planted on purpose, each listed in `data/sample/answer_key.csv` with its
dates, merchants and cost. `tests/validate_insights.py` runs every rule and checks that each planted problem
is found: **37 of 37** (the 38th, seasonal kids' spending, is background pattern rather than something to
flag). See [testing](testing.md).
