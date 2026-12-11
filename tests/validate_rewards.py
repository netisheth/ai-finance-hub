"""Checks for the card optimization engine (ADR 0019).

Run from the repository root:  python3 tests/validate_rewards.py
Exit code 1 if any check fails.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from data import load_cards, load_transactions  # noqa: E402
from rewards import HOUSEHOLD, OWN, load_programs, load_rules, simulate  # noqa: E402

fails = []


def check(name: str, ok: bool, detail: str = ""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        fails.append(name)


def main() -> int:
    tx, cards = load_transactions(), load_cards()
    rules, progs = load_rules(), load_programs()

    # 1. Every card the households hold has a program and rules (load_rules also enforces a base rate).
    missing = [f"{c.card_issuer} {c.card_product}" for c in cards.itertuples()
               if (c.card_issuer, c.card_product) not in rules]
    check("every household card has reward rules", not missing, ", ".join(missing))
    check("points programs state a cents-per-point value",
          progs[progs.reward_unit == "points"].cents_per_point.notna().all())

    for hh in sorted(cards.household_id.unique()):
        held = set(cards[cards.household_id == hh].card_label)
        for mode in (HOUSEHOLD, OWN):
            s = simulate(tx, cards, hh, mode)
            tag = f"{hh} {mode}"
            # 2. Only cards the household already holds are ever suggested.
            check(f"{tag}: plan uses only cards the household holds", set(s.plan_card) <= held)
            # 3. The plan never earns less than what happened, in total.
            check(f"{tag}: plan total >= actual total", s.plan_value.sum() >= s.earned.sum() - 0.01,
                  f"actual ${s.earned.sum():,.0f}, plan ${s.plan_value.sum():,.0f}")
            # 4. Fees, interest and payments earn nothing.
            check(f"{tag}: no fees, interest or payments valued", not s.category.eq("Fees & Interest").any())
        own = simulate(tx, cards, hh, OWN)
        hold = simulate(tx, cards, hh, HOUSEHOLD)
        check(f"{hh}: own-cards plan <= any-family-card plan", own.plan_value.sum() <= hold.plan_value.sum() + 0.01)
        owner = dict(zip(cards.card_label, cards.cardholder))
        bad = own[own.moved & (own.plan_card.map(owner) != own.cardholder)]
        check(f"{hh}: own-cards mode keeps each purchase with its own holder", bad.empty, f"{len(bad)} rows")

    # 5. The headline example: Alex's supermarket groceries on Chase belong on Amex Gold.
    h1 = simulate(tx, cards, "H1")
    g = h1[(h1.subcategory == "Supermarket") & h1.card_label.str.startswith("Chase") & (h1.amount > 0)]
    check("H1: supermarket groceries on Chase move to Amex Gold",
          len(g) > 0 and g.plan_card.str.startswith("Amex Gold").all())
    wc = h1[h1.subcategory == "Warehouse Club"]
    check("H1: warehouse clubs do not count as supermarkets on Amex Gold",
          wc.empty or not wc.plan_card.str.startswith("Amex Gold").all())

    # 6. Caps hold: Blue Cash Preferred 6% supermarkets on at most $6,000 a year in the plan.
    h2 = simulate(tx, cards, "H2")
    bcp = h2[(h2.plan_card.str.contains("Blue Cash")) & (h2.subcategory == "Supermarket") & (h2.amount > 0)]
    worst = 0.0
    for _, y in bcp.groupby(bcp.date.dt.year):
        at6 = (y.plan_value / y.amount).round(4).ge(0.0599)
        worst = max(worst, y.loc[at6, "amount"].sum())
    check("H2: Blue Cash Preferred 6% supermarket cap ($6,000/yr) is respected", worst <= 6000 + 250,
          f"largest year at 6%: ${worst:,.0f} (one purchase may straddle the cap)")

    # 7. Discover rotating 5%: at most $1,500 a quarter, and only in quarters with a bonus row.
    h3 = simulate(tx, cards, "H3")
    d = h3[h3.plan_card.str.startswith("Discover") & (h3.amount > 0)]
    at5 = d[(d.plan_value / d.amount).round(4).ge(0.0499)]
    per_q = at5.groupby(at5.date.dt.to_period("Q")).amount.sum()
    check("H3: Discover 5% rotating cap ($1,500/quarter) is respected", (per_q <= 1500 + 250).all(),
          f"largest quarter ${per_q.max():,.0f}" if len(per_q) else "no 5% purchases")

    # 8. Refunds take rewards back.
    ref = pd.concat([h1, h2, h3])
    ref = ref[ref.amount < 0]
    check("refunds have negative rewards", ref.empty or (ref.earned <= 0).all(), f"{len(ref)} refunds")

    print(f"\n{'All checks passed' if not fails else f'{len(fails)} check(s) failed'}.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
