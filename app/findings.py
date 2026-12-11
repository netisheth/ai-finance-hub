"""One findings model (ADR 0022): every rule engine feeds one ranked list.

Insights (insights.py) and card switches (rewards.py) become the same Insight objects with one id
each, so "Mark OK" hides a finding everywhere. Findings split into:

- to-dos: ongoing costs someone can act on, ranked by dollars a year; and
- checks: one-off things to look at once (an unusual charge, a travel spike, a double charge).

The money-leaks total adds up the to-dos by type. Pure pandas, no Streamlit, so
tests/validate_findings.py can run it.
"""
from __future__ import annotations

import pandas as pd

from insights import INFO, Insight

# Leak type of each to-do kind, in display order. Price rises are worth a call, not guaranteed savings.
LEAK_GROUPS = {
    "price_up": "Price rises to challenge",
    "duplicate": "Duplicates and overlaps",
    "overlap": "Duplicates and overlaps",
    "card_switch": "Better card for the purchase",
    "late_interest": "Fees and interest",
    "foreign_fees": "Fees and interest",
}
LEAK_ORDER = ["Price rises to challenge", "Duplicates and overlaps", "Better card for the purchase", "Fees and interest"]
TODO_KINDS = set(LEAK_GROUPS) | {"new_sub"}
CHECK_KINDS = {"double_charge", "suspicious", "unusual", "spike", "creep", "mover"}
MIN_SWITCH = 10.0  # same threshold as the Card rewards page: a switch must add $10 or more in the period


def switch_id(hh: str, mode: str, category: str, card: str, plan_card: str) -> str:
    """Same id the Card rewards page uses, so Mark OK in one place hides it in the other."""
    return f"rw|{hh}|{mode}|{category}|{card}|{plan_card}"


def card_switches(sim: pd.DataFrame, hh: str, mode: str, n_months: int, holder: dict) -> list[Insight]:
    """Card-switch findings from a rewards simulation already limited to the period and filters.
    Impact is per year (the period's missed value scaled to 12 months), so it ranks with the rest."""
    moved = sim[sim.moved]
    if moved.empty:
        return []
    per_year = 12 / max(n_months, 1)
    sw = (moved.groupby(["category", "card_label", "plan_card"])
          .agg(spend=("amount", "sum"), earned=("earned", "sum"), plan=("plan_value", "sum"),
               n=("amount", "size"), last=("date", "max"), ids=("transaction_id", list),
               rule_now=("earned_rule", lambda x: x.mode().iloc[0]),
               rule_best=("plan_rule", lambda x: x.mode().iloc[0]))
          .reset_index())
    sw["missed"] = sw.plan - sw.earned
    out = []
    for s in sw[sw.missed >= MIN_SWITCH].itertuples():
        yearly = s.missed * per_year
        out.append(Insight(
            id=switch_id(hh, mode, s.category, s.card_label, s.plan_card), household_id=hh, kind="card_switch",
            kind_label="Card switch", severity=INFO,
            title=f"Put {s.category} on {s.plan_card}",
            detail=f"${s.spend:,.0f} of {s.category} over {s.n} purchases on {s.card_label} earned ${s.earned:,.0f}; "
                   f"on {s.plan_card} ({holder.get(s.plan_card, '')}'s card) about ${s.plan:,.0f}. "
                   f"Now: {s.rule_now}. Instead: {s.rule_best}.",
            how="Each purchase is valued on every household card using the reward rules in data/rewards/, counting "
                "spend caps and rotating quarters in date order; points at the stated cents-per-point value. "
                "An estimate: merchant coding at the card network can differ.",
            impact=yearly, impact_label=f"+${yearly:,.0f}/yr est.", date=s.last, txn_ids=s.ids,
            cards=[s.card_label, s.plan_card]))
    return out


def split(findings: list[Insight]) -> tuple[list[Insight], list[Insight]]:
    """(to-dos ranked by dollars a year, one-off checks ranked by dollars)."""
    todos = sorted((i for i in findings if i.kind in TODO_KINDS), key=lambda i: -i.impact)
    checks = sorted((i for i in findings if i.kind in CHECK_KINDS), key=lambda i: -i.impact)
    return todos, checks


def leaks(todos: list[Insight]) -> list[tuple[str, float, int]]:
    """[(leak type, dollars a year, count)] in display order; types with nothing are left out."""
    tot: dict[str, list] = {g: [0.0, 0] for g in LEAK_ORDER}
    for i in todos:
        g = LEAK_GROUPS.get(i.kind)
        if g:
            tot[g][0] += i.impact
            tot[g][1] += 1
    return [(g, round(v, 2), n) for g, (v, n) in tot.items() if n]
