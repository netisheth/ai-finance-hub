"""Checks the one findings model (ADR 0022): to-dos vs. checks, card-switch ids and the money-leaks total.

Run from the repository root:  python3 tests/validate_findings.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import pandas as pd  # noqa: E402

import data  # noqa: E402
import findings  # noqa: E402
import insights  # noqa: E402
import rewards  # noqa: E402

tx, cards = data.load_transactions(), data.load_cards()
end = data.data_end(tx).to_period("M").to_timestamp()
start = end - pd.DateOffset(months=11)
fails = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


for hh in data.HOUSEHOLDS:
    hc = cards[cards.household_id == hh]
    holder = dict(zip(hc.card_label, hc.cardholder))
    feed = [i for i in insights.run_all(tx, cards, hh) if i.in_feed
            and start <= i.date.to_period("M").to_timestamp() <= end]
    spend_ids = set(tx[(tx.household_id == hh) & tx.is_spend & (tx.month >= start) & (tx.month <= end)].transaction_id)
    sim = rewards.simulate(tx, cards, hh, rewards.HOUSEHOLD)
    sim = sim[sim.transaction_id.isin(spend_ids)]
    sw = findings.card_switches(sim, hh, rewards.HOUSEHOLD, 12, holder)
    todos, checks = findings.split(feed + sw)
    lk = findings.leaks(todos)

    check(all(i.kind in findings.TODO_KINDS for i in todos), f"{hh}: to-dos hold only ongoing kinds")
    check(all(i.kind in findings.CHECK_KINDS for i in checks), f"{hh}: checks hold only one-off kinds")
    check(len(todos) + len(checks) == len(feed) + len(sw), f"{hh}: every finding lands in exactly one list")
    check([i.impact for i in todos] == sorted((i.impact for i in todos), reverse=True), f"{hh}: to-dos ranked by $/yr")
    ids = [i.id for i in sw]
    check(len(ids) == len(set(ids)), f"{hh}: card-switch ids are unique")
    check(all(i.id.startswith(f"rw|{hh}|") for i in sw), f"{hh}: card-switch ids match the Card rewards page")
    check(all(i.impact >= findings.MIN_SWITCH for i in sw), f"{hh}: card switches meet the $10 threshold")
    check(all(set(i.cards) <= set(hc.card_label) for i in sw), f"{hh}: card switches use only cards the household holds")
    expect = sum(i.impact for i in todos if i.kind in findings.LEAK_GROUPS)
    check(abs(sum(x for _, x, _ in lk) - expect) < 0.01, f"{hh}: leaks total = sum of leak-type to-dos")
    check([g for g, _, _ in lk] == [g for g in findings.LEAK_ORDER if g in {x for x, _, _ in lk}],
          f"{hh}: leak types in display order")
    print(f"     {hh}: {len(todos)} to-dos, {len(checks)} checks, leaks "
          + ", ".join(f"{g} ${x:,.0f}" for g, x, _ in lk))

# Young family, last 12 months: the totals shown in the approved mock-up.
hc = cards[cards.household_id == "H2"]
ids2 = set(tx[(tx.household_id == "H2") & tx.is_spend & (tx.month >= start) & (tx.month <= end)].transaction_id)
sim = rewards.simulate(tx, cards, "H2", rewards.HOUSEHOLD)
sw = findings.card_switches(sim[sim.transaction_id.isin(ids2)], "H2", rewards.HOUSEHOLD, 12,
                            dict(zip(hc.card_label, hc.cardholder)))
feed = [i for i in insights.run_all(tx, cards, "H2") if i.in_feed and start <= i.date.to_period("M").to_timestamp() <= end]
lk = dict((g, x) for g, x, _ in findings.leaks(findings.split(feed + sw)[0]))
check(round(lk.get("Price rises to challenge", 0)) == 3263, "H2: price rises $3,263/yr")
check(round(lk.get("Duplicates and overlaps", 0)) == 547, "H2: duplicates and overlaps $547/yr")

print(f"\n{'ALL PASS' if not fails else f'{len(fails)} FAILED'}")
sys.exit(1 if fails else 0)
