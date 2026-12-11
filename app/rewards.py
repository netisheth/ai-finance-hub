"""Card optimization with the cards the household already holds (ADR 0014, 0019).

Rule-based and transparent, no AI (ADR 0011). Reward terms live in two editable files, never in code:

- data/rewards/reward_programs.csv: one row per card product. Cash back or points, and the stated
  cents-per-point value used to turn points into dollars.
- data/rewards/reward_rules.csv: earn rates per category / subcategory / merchant, with optional
  quarter (rotating categories) and spend caps per year or quarter. Rows with the same cap_group
  share one cap. Every card needs a category "*" row: the base rate on everything else.

Two simulations run over every purchase in date order, each with its own cap counters:
  actual  - what each purchase earned on the card it was put on;
  plan    - what it would have earned on the best eligible household card at that moment, given
            the caps the plan has already used up (a greedy, cap-aware estimate, not a proof of
            the optimum). Ties stay on the card that was used, so nothing moves without a gain.
Missed value = plan - actual. Annual fees are fixed costs of cards already held, so they do not
change missed value; they are weighed per card in the scorecard instead.

Pure pandas, no Streamlit, so tests/validate_rewards.py can run it too.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from data import DATA_DIR

RULES_DIR = DATA_DIR.parent / "rewards"
# Fees, interest and card payments never earn rewards.
ELIGIBLE_TYPES = {"purchase", "refund"}
NOT_ELIGIBLE_CATEGORIES = {"Fees & Interest"}
HOUSEHOLD, OWN = "household", "own"  # which cards a purchase may move to


@dataclass(frozen=True)
class Rule:
    category: str
    subcategories: tuple
    merchants: tuple
    period: str           # "" or "2026Q1"
    value_per_dollar: float
    cap: float | None
    cap_period: str       # "", "year" or "quarter"
    cap_group: str
    note: str
    points: bool = False  # earn is in points, valued at the program's cents per point

    @property
    def earns(self) -> str:
        """The rule's own wording, plus its dollar value when it is in points."""
        return f"{self.note} (about {self.value_per_dollar:.1%} back)" if self.points else self.note

    def matches(self, category: str, subcategory: str, merchant: str, quarter: str) -> bool:
        if self.period and self.period != quarter:
            return False
        if self.category != "*" and self.category != category:
            return False
        if self.subcategories and subcategory not in self.subcategories:
            return False
        if self.merchants and not any(m.lower() in merchant.lower() for m in self.merchants):
            return False
        return True

    def cap_key(self, card: str, date: pd.Timestamp):
        if self.cap is None:
            return None
        per = f"{date.year}" if self.cap_period == "year" else f"{date.year}Q{date.quarter}"
        return (card, self.cap_group or self.note, per)


def _split(x) -> tuple:
    return tuple(p.strip() for p in str(x).split("|") if p.strip()) if pd.notna(x) else ()


def load_programs() -> pd.DataFrame:
    return pd.read_csv(RULES_DIR / "reward_programs.csv")


def load_rules() -> dict[tuple, list[Rule]]:
    """{(issuer, product): [Rule, ...] sorted best first}."""
    progs = load_programs().set_index(["card_issuer", "card_product"])
    raw = pd.read_csv(RULES_DIR / "reward_rules.csv", dtype=str).fillna("")
    out: dict[tuple, list[Rule]] = {}
    for r in raw.itertuples():
        key = (r.card_issuer, r.card_product)
        if key not in progs.index:
            raise ValueError(f"reward_rules.csv: {key} has no row in reward_programs.csv")
        p = progs.loc[key]
        cpp = float(p.cents_per_point) if p.reward_unit == "points" else 1.0
        out.setdefault(key, []).append(Rule(
            category=r.category, subcategories=_split(r.subcategory), merchants=_split(r.merchant_contains),
            period=r.period, value_per_dollar=float(r.earn) * cpp / 100,
            cap=float(r.cap_usd) if r.cap_usd else None, cap_period=r.cap_period, cap_group=r.cap_group,
            note=r.note, points=p.reward_unit == "points"))
    for key, rules in out.items():
        if not any(x.category == "*" and not x.period and not x.merchants and x.cap is None for x in rules):
            raise ValueError(f"reward_rules.csv: {key} needs an uncapped category '*' base rate")
        rules.sort(key=lambda x: -x.value_per_dollar)
    return out


def describe_earn(issuer: str, product: str, earn: float) -> str:
    p = load_programs().set_index(["card_issuer", "card_product"]).loc[(issuer, product)]
    return f"{earn:g}x points" if p.reward_unit == "points" else f"{earn:g}%"


class _Wallet:
    """Cap counters for one simulation."""

    def __init__(self):
        self.used: dict = {}

    def earn(self, rules: list[Rule], card: str, t, commit: bool):
        """Dollar value of putting purchase t on this card, and the rule that drove most of it."""
        q = f"{t.date.year}Q{t.date.quarter}"
        hits = [r for r in rules if r.matches(t.category, t.subcategory, t.merchant, q)]
        amt = float(t.amount)
        if amt <= 0:  # refunds claw back at the best rate that applies; caps are not restored
            r = hits[0]
            return amt * r.value_per_dollar, r
        left, value, top, top_take = amt, 0.0, hits[-1], 0.0
        for r in hits:
            if left <= 0:
                break
            ck = r.cap_key(card, t.date)
            room = left if ck is None else max(0.0, r.cap - self.used.get(ck, 0.0))
            take = min(left, room)
            if take <= 0:
                continue
            value += take * r.value_per_dollar
            left -= take
            if take > top_take:
                top, top_take = r, take
            if commit and ck is not None:
                self.used[ck] = self.used.get(ck, 0.0) + take
        return value, top


def simulate(tx: pd.DataFrame, cards: pd.DataFrame, household_id: str, mode: str = HOUSEHOLD) -> pd.DataFrame:
    """One row per reward-eligible transaction: earned, plan card, plan value, missed.

    mode HOUSEHOLD: any card the household holds (e.g. via authorized users).
    mode OWN: only cards in the cardholder's own name.
    """
    rules = load_rules()
    hc = cards[cards.household_id == household_id]
    by_label = {c.card_label: rules[(c.card_issuer, c.card_product)] for c in hc.itertuples()}
    holder = dict(zip(hc.card_label, hc.cardholder))
    labels = list(hc.card_label)
    el = tx[(tx.household_id == household_id) & tx.transaction_type.isin(ELIGIBLE_TYPES)
            & ~tx.category.isin(NOT_ELIGIBLE_CATEGORIES)].sort_values(["date", "transaction_id"])
    actual, plan = _Wallet(), _Wallet()
    rows = []
    for t in el.itertuples():
        earned, rule = actual.earn(by_label[t.card_label], t.card_label, t, commit=True)
        best, best_v, best_rule = t.card_label, None, None
        if t.amount > 0:
            pool = labels if mode == HOUSEHOLD else [c for c in labels if holder[c] == t.cardholder or c == t.card_label]
            cand = {c: plan.earn(by_label[c], c, t, commit=False) for c in pool}
            best_v, best_rule = cand[t.card_label]
            for c, (val, r) in cand.items():
                if val > best_v + 1e-9:
                    best, best_v, best_rule = c, val, r
            plan.earn(by_label[best], best, t, commit=True)
        else:
            best_v, best_rule = earned, rule
        rows.append((t.transaction_id, t.date, t.month, t.category, t.subcategory, t.merchant, t.amount,
                     t.card_label, t.cardholder, earned, rule.earns, best, best_v, best_rule.earns))
    out = pd.DataFrame(rows, columns=["transaction_id", "date", "month", "category", "subcategory", "merchant",
                                      "amount", "card_label", "cardholder", "earned", "earned_rule", "plan_card",
                                      "plan_value", "plan_rule"])
    out["missed"] = out.plan_value - out.earned
    out["moved"] = out.plan_card.ne(out.card_label)
    return out


def best_card_now(cards: pd.DataFrame, household_id: str, category: str, subcategory: str,
                  quarter: str, merchant: str = "", owner: str | None = None):
    """Ranked [(card_label, rule)] for one kind of purchase this quarter, ignoring caps used so far."""
    rules = load_rules()
    hc = cards[cards.household_id == household_id]
    if owner:
        hc = hc[hc.cardholder == owner]
    ranked = []
    for c in hc.itertuples():
        hit = next(r for r in rules[(c.card_issuer, c.card_product)]
                   if r.matches(category, subcategory, merchant, quarter))
        ranked.append((c.card_label, hit))
    return sorted(ranked, key=lambda x: -x[1].value_per_dollar)
