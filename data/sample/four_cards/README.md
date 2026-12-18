# Mike and Sara’s four-card demo

The spending dashboard and the card-document assistant now refer to the same four products. This directory contains only synthetic transactions and wallet metadata for household H4. All names, card digits, posting dates and fees are illustrative. The original households H1–H3 and their answer key stay in the parent directory.

## Where the data comes from

[The generator](../../../scripts/generate_four_cards.py) reads the original [young family](../household_2_young_family.csv) and [wallet](../cards.csv). It keeps posting order, merchants, purchase amounts, recurring flags and refunds. It drops 91 card payments to avoid counting the same spending twice, replaces the two January Amex membership fees and adds a May Chase fee in each year. New IDs start at `H4-00001`.

| Holder | Last four | Original product | H4 product | Annual fee in demo |
|---|---|---|---|---:|
| Mike | 3344 | Chase Freedom Unlimited | Chase Sapphire Preferred | $95 |
| Sara | 5520 | Amex Blue Cash Preferred | Amex Gold | $325 |
| Mike | 7712 | Citi Double Cash | Citi Double Cash | $0 |
| Sara | 9081 | Capital One Quicksilver | Discover it Cash Back | $0 |

The 2,003 transactions span December 2024 through November 2026. Spending includes purchases, fees and interest, reduced by refunds. The dashboard starts in November 2026 with 73 transactions and $6,765.39 in spending. October totaled $9,203.04. The most recent 12 months total $104,507.51.

## How to read the estimates

[The loader](../../../app/household.py) uses integer cents and a simplified set of multipliers. It applies each product’s rate to purchases and signed refunds, rounds once per card to the nearest cent and subtracts the actual annual fee rows in the demo. Each point is assigned a value of 1¢. The comparison covers December 2025 through November 2026, regardless of the selected month.

| Product | Illustrative earn rate | Gross rewards | After annual fees |
|---|---|---:|---:|
| Chase Sapphire Preferred | 3× dining, 2× travel, 1× otherwise | $447.52 | $352.52 |
| Amex Gold | 4× dining and supermarkets, 3× airfare, 1× otherwise | $854.65 | $529.65 |
| Citi Double Cash | 2% assuming eligible purchases and full payment | $380.58 | $380.58 |
| Discover it Cash Back | 1% base rate because activation history is unavailable | $121.29 | $121.29 |

The demo uses merchant categories as a proxy for eligibility. Warehouse clubs receive only 1× on Gold. The sample stays below the assumed Gold bonus caps. The calculation omits booking-channel rules, rotating bonuses, credits, special offers and other benefits. It does not reproduce an issuer statement or predict actual redemption value. The card agreements support answers to questions. The estimated dollar amounts come from the transaction math.

The kids’ spending example compares the same 24 eligible purchases totaling $24,094 on two cards. At the sample rates, $481.88 on Citi minus $240.94 on Gold yields a possible $240.94 difference. That assumes both cards were available, all purchases qualified and Citi’s purchase balance was paid. Price increases and overlapping subscriptions are separate findings. Seeing both cards pay the same service for six months does not establish that a subscription is unnecessary.

## Reproduce the data

Run these offline checks from the project root. They leave both the original and H4 data untouched.

```bash
python scripts/generate_four_cards.py --check
python tests/validate_four_cards.py
```

To replace just this directory’s two CSV files from H2, run `python scripts/generate_four_cards.py`. Run the checks again after any change. No API keys or model calls are needed for this data layer.
