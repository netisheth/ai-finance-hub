"""Check the rule-based insights against data/sample/answer_key.csv (ADR 0009).

Run from the repository root:  python3 tests/validate_insights.py
Exit code 1 if any targeted scenario is missed.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from data import DATA_DIR, load_cards, load_transactions  # noqa: E402
from insights import run_all  # noqa: E402

# Which insight kinds can satisfy each answer-key scenario type.
KINDS = {
    "Duplicate subscription": {"duplicate", "overlap"},
    "Overlapping services": {"overlap"},
    "Duplicate bill payment": {"duplicate"},
    "Price creep": {"price_up"},
    "Promo ended": {"price_up"},
    "Free trial converted": {"new_sub"},
    "Forgotten subscription": {"review", "overlap"},
    "Card fee": {"annual_fee"},
    "Foreign transaction fees": {"foreign_fees"},
    "Late fee + interest": {"late_interest"},
    "Interest from carried balance": {"late_interest"},
    "Double charge (unresolved)": {"double_charge"},
    "Double charge (refunded)": {"double_charge_resolved"},
    "Unusual spike": {"unusual", "spike"},
    "Travel / life event": {"spike"},
    "Suspicious charge": {"suspicious"},
    "Lifestyle creep": {"creep"},
}
NOT_TARGETED = {"Seasonality"}  # shown by the trend chart, not an alert


def matches(ins, row) -> bool:
    if ins.kind not in KINDS.get(row.scenario_type, set()):
        return False
    names = [m.strip() for m in str(row.merchants).replace("...", "").split(",") if m.strip()]
    if ins.kind == "spike":  # match trips by date overlap instead of merchant
        return pd.Timestamp(row.start_date) - pd.Timedelta(days=31) <= ins.date <= pd.Timestamp(row.end_date) + pd.Timedelta(days=31)
    if ins.kind == "creep":
        return True
    return any(n in m or m in n for n in names for m in ins.merchants)


def main() -> int:
    tx, cards = load_transactions(), load_cards()
    key = pd.read_csv(DATA_DIR / "answer_key.csv")
    found = {h: run_all(tx, cards, h) for h in key.household_id.unique()}
    missed, rows = 0, []
    for row in key.itertuples():
        if row.scenario_type in NOT_TARGETED:
            rows.append((row.scenario_id, row.scenario_type, "n/a", "not an alert (trend chart)"))
            continue
        hit = [i for i in found[row.household_id] if matches(i, row)]
        missed += not hit
        rows.append((row.scenario_id, row.scenario_type, "PASS" if hit else "MISS", hit[0].title if hit else row.title))
    for r in rows:
        print(f"{r[0]:7} {r[2]:4}  {r[1]:28} {r[3]}")
    targeted = sum(r[2] != "n/a" for r in rows)
    print(f"\n{targeted - missed}/{targeted} planted scenarios detected ({len(rows) - targeted} not targeted).")
    extra = [i for h in found.values() for i in h if not any(matches(i, r) for r in key[key.household_id == i.household_id].itertuples())]
    print(f"{len(extra)} further insights not in the answer key (real patterns in the data, review below):")
    for i in extra:
        print(f"  {i.household_id} {i.kind_label:24} {i.title}")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
