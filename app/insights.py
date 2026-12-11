"""Rule-based insight engine (ADR 0002, 0011). No models, no AI: every insight is a
transparent rule with paired absolute and percentage thresholds, and carries a one-line
"how we found this" plus the exact transaction ids that triggered it.

Pure pandas, no Streamlit, so tests/validate_insights.py can run it against the answer key.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

# Severity drives colour: red only for "needs attention" (ADR 0003).
ATTENTION, WARNING, INFO = "attention", "warning", "info"

# Kinds that belong in the Overview feed (actionable). Annual fees, resolved double
# charges and "still using?" reviews live on their own pages instead.
FEED_KINDS = {
    "duplicate", "overlap", "price_up", "double_charge", "suspicious",
    "late_interest", "foreign_fees", "unusual", "spike", "creep", "new_sub", "mover",
}

# Only these categories can hold a "duplicate subscription" (pharmacy refills per spouse
# on two cards are normal, for example).
DUP_CATEGORIES = {"Subscriptions", "Bills & Utilities", "Insurance"}

# Different merchants that sell the same kind of service (small lookup, design doc
# "service_group"). Streaming video is deliberately left out: several video services
# at once is a common, deliberate choice.
SERVICE_GROUPS = {
    "music streaming": lambda m, s: m.startswith(("Spotify", "Apple Music", "YouTube Music", "Pandora")),
    "cloud storage": lambda m, s: s == "Cloud Storage",
    "antivirus": lambda m, s: m.startswith(("Norton", "McAfee", "Bitdefender", "Kaspersky")),
    "fitness": lambda m, s: s == "Fitness",
    "home internet": lambda m, s: s == "Internet",
}

# Bills that vary every month by usage; a rise there is not a "price increase".
VARIABLE_SUBCATS = {"Electricity", "Water", "Pharmacy"}

PRICE_UP_ABS, PRICE_UP_PCT = 1.99, 0.05  # Rocket Money threshold, ADR 0002


@dataclass
class Insight:
    id: str
    household_id: str
    kind: str
    kind_label: str
    severity: str
    title: str
    detail: str
    how: str
    impact: float  # dollars: per year for ongoing costs, one-off amount otherwise
    impact_label: str
    date: pd.Timestamp  # latest date the insight relates to (for date-range filtering)
    txn_ids: list = field(default_factory=list)
    merchants: list = field(default_factory=list)
    cards: list = field(default_factory=list)
    action: str = "View transactions"
    resolved: bool = False

    @property
    def in_feed(self) -> bool:
        return self.kind in FEED_KINDS and not self.resolved


def money(x: float, cents: bool = False) -> str:
    return f"${x:,.2f}" if cents or abs(x) < 100 and x != round(x) else f"${x:,.0f}"


def _cadence_days(dates: pd.Series) -> float:
    d = dates.sort_values().drop_duplicates()
    return float(d.diff().dt.days.median()) if len(d) > 1 else np.nan


def _months_covered(g: pd.DataFrame) -> set:
    """Months a recurring item paid for: its own month, or 12 months for an annual plan."""
    cad = _cadence_days(g["date"])
    months = set()
    for m in g["month"]:
        span = 12 if (len(g) == 1 or cad > 200) else 1
        months.update(pd.period_range(m, periods=span, freq="M"))
    return months


def _run_rate(g: pd.DataFrame, end: pd.Timestamp) -> float:
    """What this item costs per year right now (last 12 months of charges)."""
    return float(g.loc[g["date"] > end - pd.DateOffset(years=1), "amount"].sum())


class InsightEngine:
    def __init__(self, tx: pd.DataFrame, cards: pd.DataFrame, household_id: str):
        self.hh = household_id
        self.tx = tx[tx["household_id"] == household_id].copy()
        self.cards = cards[cards["household_id"] == household_id]
        self.end = tx["date"].max().normalize()
        self.start = tx["date"].min().normalize()
        self.spend = self.tx[self.tx["is_spend"]]
        self.purchases = self.tx[self.tx["transaction_type"] == "purchase"]
        self.recurring = self.purchases[self.purchases["is_recurring"]]
        self._n = 0

    def _new(self, **kw) -> Insight:
        self._n += 1
        return Insight(id=f"{self.hh}-I{self._n:02d}", household_id=self.hh, **kw)

    # ---------------------------------------------------------------- recurring
    def duplicates(self) -> list[Insight]:
        out = []
        rec = self.recurring[self.recurring["category"].isin(DUP_CATEGORIES)]
        for merchant, g in rec.groupby("merchant"):
            if g["card_label"].nunique() < 2:
                continue
            cover = {c: _months_covered(cg) for c, cg in g.groupby("card_label")}
            all_m = [m for s in cover.values() for m in s]
            overlap = sorted({m for m in all_m if all_m.count(m) > 1})
            if not overlap:
                continue
            ongoing = overlap[-1] >= pd.Period(self.end, "M") - 1
            per_card = {c: _run_rate(cg, self.end) for c, cg in g.groupby("card_label")}
            cards = sorted(per_card, key=per_card.get, reverse=True)
            last_amt = {c: g[g.card_label == c].sort_values("date")["amount"].iloc[-1] for c in cards}
            cards_txt = " and ".join(f"{c} ({money(last_amt[c], True)})" for c in cards)
            if ongoing:
                impact = min(per_card.values())
                title = f"{merchant} is billed on {len(cards)} cards"
                detail = (f"{cards_txt}. Overlapping since {overlap[0].strftime('%b %Y')}. "
                          f"Cancelling one saves about {money(impact)}/year.")
                label = f"{money(impact)}/yr"
            else:
                rows = g[g["month"].dt.to_period("M").isin(overlap)]
                impact = float(rows["amount"].sum() - rows.groupby("month")["amount"].max().sum())
                title = f"{merchant} was paid twice for {len(overlap)} month{'s' * (len(overlap) > 1)}"
                detail = (f"{cards_txt} both paid {overlap[0].strftime('%b')}"
                          f"{'-' + overlap[-1].strftime('%b %Y') if len(overlap) > 1 else ' ' + overlap[0].strftime('%Y')}. "
                          f"Ask {merchant} to refund the extra {money(impact)}.")
                label = f"{money(impact)} to recover"
            out.append(self._new(
                kind="duplicate", kind_label="Duplicate subscription", severity=WARNING,
                title=title, detail=detail,
                how="Same recurring merchant charged on 2+ cards for the same month (annual plans cover 12 months).",
                impact=impact, impact_label=label, date=g["date"].max(),
                txn_ids=g["transaction_id"].tolist(), merchants=[merchant], cards=cards,
                action="Cancel one"))
        return out

    def overlaps(self) -> list[Insight]:
        out = []
        rec = self.recurring
        for group, match in SERVICE_GROUPS.items():
            g = rec[[match(m, s) for m, s in zip(rec["merchant"], rec["subcategory"])]]
            if g["merchant"].nunique() < 2:
                continue
            cover = {m: _months_covered(mg) for m, mg in g.groupby("merchant")}
            recent = pd.Period(self.end, "M") - 1
            active = [m for m, s in cover.items() if max(s) >= recent]
            if len(active) < 2:
                continue
            g = g[g["merchant"].isin(active)]
            since = max(min(cover[m]) for m in active)
            per = {m: _run_rate(mg, self.end) for m, mg in g.groupby("merchant")}
            impact = min(per.values())
            names = sorted(per, key=per.get, reverse=True)
            cards = sorted(g["card_label"].unique())
            out.append(self._new(
                kind="overlap", kind_label="Overlapping services", severity=WARNING,
                title=f"{len(names)} {group} plans at once",
                detail=(", ".join(f"{m} ({money(per[m])}/yr)" for m in names)
                        + f", all active since {since.strftime('%b %Y')}"
                        + (f" on {len(cards)} cards" if len(cards) > 1 else "")
                        + f". Dropping the smallest saves about {money(impact)}/year."),
                how=f"Two or more different merchants of the same service type ({group}) billing in the same months.",
                impact=impact, impact_label=f"{money(impact)}/yr", date=g["date"].max(),
                txn_ids=g["transaction_id"].tolist(), merchants=names, cards=cards,
                action="Keep one"))
        return out

    def price_changes(self) -> list[Insight]:
        out = []
        rec = self.recurring[~self.recurring["subcategory"].isin(VARIABLE_SUBCATS)
                             & (self.recurring["category"] != "Fees & Interest")]
        for (merchant, card), g in rec.groupby(["merchant", "card_label"]):
            g = g.sort_values("date")
            a = g["amount"].round(2).tolist()
            steps = []
            for i in range(1, len(a)):
                prev, new = a[i - 1], a[i]
                sustained = i == len(a) - 1 or abs(a[i + 1] - new) <= 0.02 * new
                if new - prev > PRICE_UP_ABS and new > prev * (1 + PRICE_UP_PCT) and sustained:
                    steps.append((g["date"].iloc[i], prev, new))
            if not steps:
                continue
            first, last = steps[0][1], a[-1]
            per_year = len(g[g["date"] > self.end - pd.DateOffset(years=1)])
            impact = (last - first) * per_year
            promo = any(n >= p * 1.4 for _, p, n in steps)
            path = " → ".join([money(first, True)] + [f"{money(n, True)} ({d.strftime('%b %Y')})" for d, _, n in steps])
            out.append(self._new(
                kind="price_up", kind_label="Intro price ended" if promo else "Price went up",
                severity=WARNING,
                title=f"{merchant} up {last / first - 1:.0%} since {steps[0][0].strftime('%b %Y')}",
                detail=f"{path} on {card}. Costs {money(impact)}/year more than before. "
                       + ("Call to ask for the promo rate again or switch plans." if promo
                          else "Worth shopping around or asking for a better rate."),
                how=f"Recurring charge rose more than {money(PRICE_UP_ABS, True)} and more than {PRICE_UP_PCT:.0%} vs. the previous charge, and stayed there.",
                impact=impact, impact_label=f"+{money(impact)}/yr", date=g["date"].max(),
                txn_ids=g["transaction_id"].tolist(), merchants=[merchant], cards=[card],
                action="Negotiate"))
        return out

    def new_subscriptions(self) -> list[Insight]:
        out = []
        rec = self.recurring[self.recurring["category"] == "Subscriptions"]
        for merchant, g in rec.groupby("merchant"):
            first, last = g["date"].min(), g["date"].max()
            if first < self.start + pd.Timedelta(days=90) or last < self.end - pd.Timedelta(days=45):
                continue
            if not (_cadence_days(g["date"]) <= 40):
                continue
            amt = g.sort_values("date")["amount"].iloc[-1]
            out.append(self._new(
                kind="new_sub", kind_label="New subscription", severity=INFO,
                title=f"{merchant} started {first.strftime('%b %Y')} and still bills",
                detail=f"{money(amt, True)}/month on {g['card_label'].iloc[-1]} since {first.strftime('%b %d, %Y')} "
                       f"({money(_run_rate(g, self.end))}/year). Often a free trial that rolled over: still using it?",
                how="A monthly subscription that first appears partway through the history and is still charging.",
                impact=_run_rate(g, self.end), impact_label=f"{money(_run_rate(g, self.end))}/yr", date=last,
                txn_ids=g["transaction_id"].tolist(), merchants=[merchant], cards=[g["card_label"].iloc[-1]],
                action="Still using?"))
        return out

    def review_candidates(self) -> list[Insight]:
        """Soft signal: unchanged monthly subscription with no other activity at that merchant."""
        out = []
        rec = self.recurring[self.recurring["category"] == "Subscriptions"]
        other = set(self.purchases.loc[~self.purchases["is_recurring"], "merchant"])
        for merchant, g in rec.groupby("merchant"):
            if len(g) < 12 or merchant in other or g["amount"].max() - g["amount"].min() > 0.01:
                continue
            if _cadence_days(g["date"]) > 40 or g["date"].max() < self.end - pd.Timedelta(days=45):
                continue
            months = g["month"].nunique()
            out.append(self._new(
                kind="review", kind_label="Still using?", severity=INFO,
                title=f"{merchant}: same {money(g['amount'].iloc[0], True)} for {months} months",
                detail="No other activity at this merchant. If nobody uses it, cancelling saves "
                       f"{money(_run_rate(g, self.end))}/year.",
                how="Monthly subscription, unchanged price for 12+ months, no other purchases there. A soft signal: you confirm.",
                impact=_run_rate(g, self.end), impact_label=f"{money(_run_rate(g, self.end))}/yr", date=g["date"].max(),
                txn_ids=g["transaction_id"].tolist(), merchants=[merchant], cards=sorted(g["card_label"].unique()),
                action="Still using?"))
        return out

    # --------------------------------------------------------------------- fees
    def fees(self) -> list[Insight]:
        out = []
        fees = self.tx[self.tx["category"] == "Fees & Interest"]
        no_fx = self.cards[self.cards["foreign_txn_fee_pct"] == 0]["card_label"].tolist()
        # Foreign fees: one insight per card per trip (fees within 14 days of each other).
        fx = fees[fees["subcategory"] == "Foreign Transaction Fee"].sort_values("date")
        for card, g in fx.groupby("card_label"):
            trip = (g["date"].diff().dt.days > 14).cumsum()
            for _, t in g.groupby(trip):
                alt = [c for c in no_fx if c != card]
                out.append(self._new(
                    kind="foreign_fees", kind_label="Foreign transaction fees", severity=WARNING,
                    title=f"{money(t['amount'].sum(), True)} in foreign fees, {t['date'].min().strftime('%b %Y')}",
                    detail=f"{len(t)} fees on {card} during a trip abroad."
                           + (f" {alt[0]} charges no foreign fee: use it when travelling." if alt else ""),
                    how="Rows with subcategory Foreign Transaction Fee, grouped by card and trip.",
                    impact=float(t["amount"].sum()), impact_label=money(t["amount"].sum(), True),
                    date=t["date"].max(), txn_ids=t["transaction_id"].tolist(),
                    merchants=["Foreign Transaction Fee"], cards=[card], action="Switch card"))
        # Late fees and interest: one insight per card per episode.
        li = fees[fees["subcategory"].isin(["Late Fee", "Interest"])].sort_values("date")
        for card, g in li.groupby("card_label"):
            ep = (g["date"].diff().dt.days > 60).cumsum()
            for _, e in g.groupby(ep):
                late = e.loc[e["subcategory"] == "Late Fee", "amount"].sum()
                intr = e.loc[e["subcategory"] == "Interest", "amount"].sum()
                parts = ([f"{money(late, True)} late fee"] if late else []) + ([f"{money(intr, True)} interest"] if intr else [])
                out.append(self._new(
                    kind="late_interest", kind_label="Late fee and interest" if late else "Interest charged",
                    severity=ATTENTION,
                    title=f"{' + '.join(parts)} on {card}",
                    detail=(f"Charged {e['date'].min().strftime('%b %d')}"
                            f"{'-' + e['date'].max().strftime('%b %d') if len(e) > 1 else ''}, {e['date'].max().year}. "
                            + ("A payment was missed. Turn on autopay and ask the issuer for a one-time waiver."
                               if late else "A balance was carried. Paying in full each month avoids interest.")),
                    how="Rows with subcategory Late Fee or Interest, grouped by card.",
                    impact=float(e["amount"].sum()), impact_label=money(e["amount"].sum(), True),
                    date=e["date"].max(), txn_ids=e["transaction_id"].tolist(),
                    merchants=sorted(e["merchant"].unique()), cards=[card], action="Ask for waiver"))
        for card, g in fees[fees["subcategory"] == "Annual Fee"].groupby("card_label"):
            out.append(self._new(
                kind="annual_fee", kind_label="Annual fee", severity=INFO,
                title=f"{card} annual fee {money(g['amount'].iloc[-1])}",
                detail=f"Posted {', '.join(d.strftime('%b %Y') for d in g['date'])}. Worth it only if the card's perks beat the fee.",
                how="Rows with subcategory Annual Fee.",
                impact=float(g["amount"].iloc[-1]), impact_label=f"{money(g['amount'].iloc[-1])}/yr",
                date=g["date"].max(), txn_ids=g["transaction_id"].tolist(), merchants=["Annual Membership Fee"],
                cards=[card], action="Review card"))
        return out

    # ---------------------------------------------------------------- anomalies
    def double_charges(self) -> list[Insight]:
        out = []
        p = self.purchases[~self.purchases["is_recurring"]]
        refunds = self.tx[self.tx["transaction_type"] == "refund"]
        for (date, merchant, amount, card), g in p.groupby(["date", "merchant", "amount", "card_label"]):
            if len(g) < 2:
                continue
            r = refunds[(refunds["merchant"] == merchant) & (refunds["amount"].round(2) == -round(amount, 2))
                        & (refunds["date"] >= date) & (refunds["date"] <= date + pd.Timedelta(days=14))]
            resolved = len(r) >= len(g) - 1
            extra = amount * (len(g) - 1)
            ids = g["transaction_id"].tolist() + r["transaction_id"].tolist()
            out.append(self._new(
                kind="double_charge" if not resolved else "double_charge_resolved",
                kind_label="Double charge" + (" (refunded)" if resolved else ""),
                severity=ATTENTION if not resolved else INFO,
                title=f"{len(g)} × {money(amount, True)} at {merchant}, {date.strftime('%b %d, %Y')}",
                detail=(f"Identical charges on {card} the same day"
                        + (f", refunded {r['date'].max().strftime('%b %d')}. Nothing to do." if resolved
                           else f" with no refund since. Dispute the extra {money(extra, True)}.")),
                how="Same date, merchant, amount and card more than once (not a recurring item); resolved if a matching refund follows within 14 days.",
                impact=0.0 if resolved else extra, impact_label="refunded" if resolved else money(extra, True),
                date=date, txn_ids=ids, merchants=[merchant], cards=[card],
                action="Dispute", resolved=resolved))
        return out

    def suspicious(self) -> list[Insight]:
        """Card-testing pattern: a tiny charge at a never-seen merchant, then a bigger one the same day."""
        out = []
        p = self.purchases.sort_values("date")
        first_seen = p.groupby("merchant")["date"].min()
        refunds = self.tx[self.tx["transaction_type"] == "refund"]
        tiny = p[(p["amount"] <= 2) & (p["date"] == p["merchant"].map(first_seen))]
        for _, t in tiny.iterrows():
            big = p[(p["card_label"] == t["card_label"]) & (p["date"].between(t["date"], t["date"] + pd.Timedelta(days=1)))
                    & (p["amount"] >= 100) & (p["date"] == p["merchant"].map(first_seen))]
            if big.empty:
                continue
            r = refunds[refunds["merchant"].isin(big["merchant"]) & (refunds["date"] > t["date"])]
            resolved = not r.empty
            total = t["amount"] + big["amount"].sum()
            out.append(self._new(
                kind="suspicious", kind_label="Possible card testing", severity=ATTENTION,
                title=f"{money(t['amount'], True)} test charge, then {money(big['amount'].sum(), True)} at {big['merchant'].iloc[0]}",
                detail=(f"Both on {t['card_label']}, {t['date'].strftime('%b %d, %Y')}, at merchants never seen before. "
                        + (f"Disputed and credited {r['date'].max().strftime('%b %d')}; consider a new card number."
                           if resolved else "Call the issuer, dispute it and replace the card.")),
                how="A charge of $2 or less at a first-time merchant, followed within a day by a $100+ charge at another first-time merchant on the same card.",
                impact=0.0 if resolved else total, impact_label="credited" if resolved else money(total, True),
                date=t["date"], txn_ids=[t["transaction_id"]] + big["transaction_id"].tolist() + r["transaction_id"].tolist(),
                merchants=[t["merchant"]] + big["merchant"].tolist(), cards=[t["card_label"]],
                action="Dispute", resolved=resolved))
        return out

    def unusual(self) -> list[Insight]:
        """Single purchases far above the household's usual for that category (median + 3 MADs, and 5x)."""
        out = []
        p = self.purchases[~self.purchases["is_recurring"] & (self.purchases["category"] != "Travel")]
        for cat, g in p.groupby("category"):
            med = g["amount"].median()
            mad = (g["amount"] - med).abs().median() * 1.4826
            thr = max(med + 3 * mad, 5 * med, 500)
            for _, t in g[g["amount"] > thr].iterrows():
                out.append(self._new(
                    kind="unusual", kind_label="Unusual purchase", severity=INFO,
                    title=f"{money(t['amount'])} at {t['merchant']}, {t['date'].strftime('%b %d, %Y')}",
                    detail=f"{t['amount'] / med:.0f}× your usual {cat} purchase ({money(med, True)}), on {t['card_label']} by {t['cardholder']}. Expected?",
                    how=f"Above the larger of: category median + 3 median deviations, 5× the median, or $500.",
                    impact=float(t["amount"]), impact_label=money(t["amount"]), date=t["date"],
                    txn_ids=[t["transaction_id"]], merchants=[t["merchant"]], cards=[t["card_label"]],
                    action="Mark as expected"))
        return out

    def travel_spikes(self) -> list[Insight]:
        """Trips: months where Travel spend is over 2x its usual month and over $1,000."""
        out = []
        tr = self.spend[self.spend["category"] == "Travel"]
        monthly = tr.groupby("month")["amount"].sum()
        all_months = pd.date_range(self.start, self.end, freq="MS")
        monthly = monthly.reindex(all_months, fill_value=0)
        usual = monthly.median()
        hits = monthly[(monthly > max(2 * usual, 1000))]
        for m, v in hits.items():
            g = tr[tr["month"] == m]
            top = g.groupby("merchant")["amount"].sum().nlargest(2)
            out.append(self._new(
                kind="spike", kind_label="Travel spike", severity=INFO,
                title=f"Travel: {money(v)} in {m.strftime('%b %Y')}",
                detail=(f"vs. a usual {money(usual)}/month. " if usual else "Most months have no travel spend. ")
                       + "Biggest: " + ", ".join(f"{k} {money(x)}" for k, x in top.items()) + ".",
                how="Monthly Travel spend over 2× its usual month and over $1,000.",
                impact=float(v), impact_label=money(v), date=g["date"].max(),
                txn_ids=g["transaction_id"].tolist(), merchants=top.index.tolist(),
                cards=sorted(g["card_label"].unique()), action="Mark as expected"))
        return out

    def lifestyle_creep(self) -> list[Insight]:
        """Last 6 months vs. the same 6 months a year earlier, by category (+20% and +$300)."""
        out = []
        s = self.spend[~self.spend["category"].isin(["Travel", "Fees & Interest"])]
        recent0 = (self.end - pd.DateOffset(months=6)).to_period("M").to_timestamp() + pd.DateOffset(months=1)
        prior0, prior1 = recent0 - pd.DateOffset(years=1), self.end - pd.DateOffset(years=1)
        first6 = (self.start, self.start + pd.DateOffset(months=6) - pd.Timedelta(days=1))
        for cat, g in s.groupby("category"):
            now = g.loc[g["date"] >= recent0, "amount"].sum()
            before = g.loc[(g["date"] >= prior0) & (g["date"] <= prior1), "amount"].sum()
            start = g.loc[g["date"].between(*first6), "amount"].sum()
            if before <= 0 or now - before < 300 or now / before - 1 < 0.20:
                continue
            ids = g.loc[g["date"] >= recent0, "transaction_id"].tolist()
            out.append(self._new(
                kind="creep", kind_label="Spending creep", severity=WARNING,
                title=f"{cat} up {now / before - 1:.0%} on last year",
                detail=f"{money(now)} in the last 6 months vs. {money(before)} in the same months last year"
                       + (f" and {money(start)} in your first 6 months on record" if start else "")
                       + f". That is {money((now - before) * 2)}/year more.",
                how="Category spend over the last 6 months vs. the same 6 months a year earlier; flagged above +20% and +$300.",
                impact=float((now - before) * 2), impact_label=f"+{money((now - before) * 2)}/yr",
                date=g["date"].max(), txn_ids=ids, merchants=g.groupby("merchant")["amount"].sum().nlargest(3).index.tolist(),
                cards=sorted(g["card_label"].unique()), action="Set a budget"))
        return out

    def run(self) -> list[Insight]:
        found = []
        for rule in (self.duplicates, self.overlaps, self.price_changes, self.new_subscriptions,
                     self.review_candidates, self.fees, self.double_charges, self.suspicious,
                     self.unusual, self.travel_spikes, self.lifestyle_creep):
            found.extend(rule())
        # A "still using?" review is redundant when a sharper rule already names the merchant.
        named = {m for i in found if i.kind in ("duplicate", "new_sub", "price_up") for m in i.merchants}
        return [i for i in found if not (i.kind == "review" and i.merchants[0] in named)]


def month_movers(spend: pd.DataFrame, month: pd.Timestamp, household_id: str) -> list[Insight]:
    """Category movers for one month vs. its trailing 6-month median (+/-25% and $50)."""
    out = []
    by = spend.groupby(["category", "month"])["amount"].sum().unstack(fill_value=0)
    prior = [m for m in by.columns if month - pd.DateOffset(months=6) <= m < month]
    if month not in by.columns or len(prior) < 3:
        return out
    for cat, row in by.iterrows():
        if cat in ("Fees & Interest",):
            continue
        now, usual = row[month], row[prior].median()
        if usual <= 0 or abs(now - usual) < 50 or abs(now / usual - 1) < 0.25:
            continue
        up = now > usual
        ids = spend.loc[(spend["category"] == cat) & (spend["month"] == month), "transaction_id"].tolist()
        out.append(Insight(
            id=f"{household_id}-M-{cat}", household_id=household_id, kind="mover",
            kind_label="Category mover", severity=WARNING if up else INFO,
            title=f"{cat} is {'up' if up else 'down'} {abs(now / usual - 1):.0%} ({money(abs(now - usual))}) in {month.strftime('%b')}",
            detail=f"{money(now)} vs. a usual {money(usual)} (median of the previous 6 months).",
            how="This month's category spend vs. its 6-month median; flagged when it moves more than 25% and $50.",
            impact=float(abs(now - usual)) if up else 0.0, impact_label=f"{'+' if up else '-'}{money(abs(now - usual))}",
            date=month + pd.offsets.MonthEnd(0), txn_ids=ids, merchants=[], cards=[], action="See why"))
    return out


def run_all(tx: pd.DataFrame, cards: pd.DataFrame, household_id: str) -> list[Insight]:
    return InsightEngine(tx, cards, household_id).run()
