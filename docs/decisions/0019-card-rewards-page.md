# 0019. Card rewards page: rules in data files, cap-aware best-card estimate

- Status: Accepted (Neti); amended by [0022](0022-one-findings-list.md): card switches also show on Home, sharing Mark OK; amended by [0024](0024-bills-cards-year-visuals.md): a card fit matrix replaces the missed-value bars
- Date: 2026-12-11
- Builds on: [0014 Card optimization with existing cards only](0014-card-optimization-existing-cards.md),
  [0016 Roadmap scope](0016-roadmap-scope.md) (Phase 4), [0011 No AI in v1](0011-no-ai-in-v1.md),
  [0018 Click rules](0018-click-rules.md), [0003 Chart vocabulary](0003-chart-vocabulary.md)

## Context
0014 committed to comparing each purchase with the best card the household already holds. This record
fixes how the comparison works and where it appears.

## Decision
- **Reward terms are data, not code.** `data/rewards/reward_programs.csv` has one row per card product:
  cash or points, and a stated cents-per-point value (1¢ by default). `data/rewards/reward_rules.csv`
  has earn rates by category, subcategory or merchant, with an optional quarter (rotating categories)
  and spend caps per year or quarter. Rows with the same `cap_group` share one cap, as BofA's 3%/2% do.
  Each card needs an uncapped `*` row, its base rate. Rates were checked against 2026 issuer terms.
  Discover's Q3 2026 calendar could not be confirmed and is marked as assumed in its rows.
- **Cap-aware, greedy estimate.** `app/rewards.py` walks every purchase in date order twice, with
  separate cap counters: once for what it actually earned, and once for a "best family card" plan that
  puts it on the card paying most at that moment, given the caps the plan has used. Ties stay on the
  card used. Missed value is the plan minus actual. This is an estimate, not a proven optimum.
- **What earns:** purchases earn and refunds take rewards back. Fees, interest and card payments
  earn nothing.
- **Two comparison modes, behind one toggle:** any family card (the default, which assumes authorized
  users), or each person's own cards only.
- **Annual fees** do not change missed value, because the cards are held either way. A per-card
  scorecard weighs each card's fee for the period against the rewards it earned, now and under the
  cheat sheet.
- **A new "Card rewards" page, kept off the Overview feed.** It has:
  - tiles for earned, best family card, missed value and the share of spend already on the best card;
  - ranked grey bars of missed value by category and by card used, both filter charts under 0018;
  - up to four "Biggest switches" insight cards (≥ $10 each, with View, Mark OK and How?);
  - a "Which card to use for what" cheat sheet for the current quarter, downloadable as CSV;
  - the fee scorecard and a plain list of assumptions.
- **No red on this page:** missed rewards are an opportunity, not an alarm (0003).
- **Not counted:** statement credits, sign-up bonuses, travel-portal rates and protections.

## Consequences
- When terms change, you edit a CSV row and no code changes. `load_rules()` refuses a card with no
  program row or no base rate.
- `tests/validate_rewards.py` checks that:
  - only held cards are suggested;
  - the plan total is at least the actual total;
  - own-cards mode keeps each purchase with its holder;
  - Amex Gold supermarket groceries win over Chase, and warehouse clubs are not counted as
    supermarkets;
  - the Blue Cash Preferred and Discover caps hold;
  - refunds claw rewards back.
- `tests/validate_insights.py` is unchanged and still passes 37/37.
- Possible later additions: rotating-category reminders at the start of a quarter, and a choice
  between categories for cards like Customized Cash.
