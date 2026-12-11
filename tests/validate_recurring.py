"""Checks for subscription price history and next-charge dates (ADR 0020).

Run from the repository root:  python3 tests/validate_recurring.py
Exit code 1 if any check fails.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from data import DATA_DIR, data_end, load_transactions  # noqa: E402
from recurring_calc import is_variable, next_charges, price_changes, upcoming  # noqa: E402

fails = []


def check(name: str, ok: bool, detail: str = ""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        fails.append(name)


def main() -> int:
    tx = load_transactions()
    end = data_end(tx)
    rec = tx[tx.is_recurring & (tx.transaction_type == "purchase") & (tx.category != "Fees & Interest")]
    key = pd.read_csv(DATA_DIR / "answer_key.csv")

    # 1. Every planted price rise or ended promo shows up as a price change at its start date.
    for row in key[key.scenario_type.isin(["Price creep", "Promo ended"])].itertuples():
        start = pd.Timestamp(row.start_date)
        for m in [x.strip() for x in row.merchants.split(",")]:
            g = rec[(rec.household_id == row.household_id) & (rec.merchant == m)]
            hit = [c for c in price_changes(g) if c.new > c.old and abs((c.date - start).days) <= 31]
            check(f"{row.scenario_id} {m}: price rise found near {start:%b %Y}", bool(hit),
                  hit[0].label() if hit else f"{len(g)} charges")

    nxt_all, var_changes, bad_month, bad_year, stopped_with_next = 0, 0, [], [], []
    for (hh, m), g in rec.groupby(["household_id", "merchant"]):
        if is_variable(g):
            var_changes += len(price_changes(g))
        for card, c in g.groupby("card_label"):
            last = c.date.max()
            ns = [n for n in next_charges(g, end) if n.card == card]
            gap = c.date.drop_duplicates().diff().dt.days.median() if c.date.nunique() > 1 else 365
            period = 365 if gap > 200 else 30.4
            if (end - last).days > period * 1.5:
                if ns:
                    stopped_with_next.append(f"{hh} {m}")
                continue
            for n in ns:
                nxt_all += 1
                if n.annual and not (end < n.date <= end + pd.Timedelta(days=366)):
                    bad_year.append(f"{hh} {m} {n.date:%Y-%m-%d}")
                if not n.annual and not (end < n.date <= end + pd.Timedelta(days=31)):
                    bad_month.append(f"{hh} {m} {n.date:%Y-%m-%d}")
    # 2. Usage-based bills never report price changes.
    check("usage-based bills have no price changes", var_changes == 0, f"{var_changes} found")
    # 3. Next charges fall after the data and within one billing period.
    check("monthly next charges fall in the 31 days after the data", not bad_month, ", ".join(bad_month[:5]))
    check("annual next charges fall in the year after the data", not bad_year, ", ".join(bad_year[:5]))
    check("stopped plans get no next charge", not stopped_with_next, ", ".join(stopped_with_next[:5]))
    check("some next charges were estimated", nxt_all > 30, f"{nxt_all}")

    # 4. The YMCA summer camp (seasonal, last charged in summer) is not expected in December.
    h2 = rec[rec.household_id == "H2"]
    up = upcoming(h2, end)
    check("H2: summer camp not expected in the next 30 days", "YMCA Summer Camp" not in set(up.merchant))
    # 5. A service billed on two cards gets two upcoming charges (H2 Netflix duplicate).
    check("H2: duplicate Netflix shows two upcoming charges", (up.merchant == "Netflix").sum() == 2)
    check("upcoming charges all fall inside the 30-day window",
          up.empty or ((up.date > end) & (up.date <= end + pd.Timedelta(days=30))).all())

    print(f"\n{'All checks passed' if not fails else f'{len(fails)} check(s) failed'}.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
