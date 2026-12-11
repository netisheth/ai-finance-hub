"""Price history and next-charge estimates for recurring charges (ADR 0020).

Pure pandas, no Streamlit, so tests/validate_recurring.py can check it. Rules only (ADR 0011):
- A price change is any step of 50 cents or more between consecutive charges on the same card, in
  either direction. This is history, not an alert, so it is looser than the insight engine's "price
  up" thresholds (ADR 0002: $1.99 and 5%): a daycare going from $1,525 to $1,600 (+4.9%) still shows.
  Usage-based bills (electricity, water, pharmacy) are described as a range instead.
- The next charge follows each card's own billing rhythm: the median gap between its charges picks
  monthly or annual, and the billing day is the most common day of the month it charges on. A plan
  whose last charge is older than 1.5 billing periods before the end of the data gets no next date.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from insights import VARIABLE_SUBCATS

ANNUAL_GAP_DAYS = 200
UPCOMING_DAYS = 30
RENEWAL_WARN_DAYS = 14
MIN_STEP = 0.50  # smaller differences are rounding, not a new price


@dataclass
class PriceChange:
    date: pd.Timestamp
    card: str
    old: float
    new: float

    @property
    def pct(self) -> float:
        return self.new / self.old - 1 if self.old else 0.0

    def label(self) -> str:
        return f"${self.old:,.2f} → ${self.new:,.2f} in {self.date:%b %Y}, {self.pct:+.0%}"


def is_variable(g: pd.DataFrame) -> bool:
    return g.subcategory.iloc[-1] in VARIABLE_SUBCATS


def price_changes(g: pd.DataFrame) -> list[PriceChange]:
    """Steps in the charged price, per card, oldest first. Empty for usage-based bills."""
    if is_variable(g):
        return []
    out = []
    for card, c in g.sort_values("date").groupby("card_label"):
        amts, dates = c.amount.round(2).tolist(), c.date.tolist()
        for i in range(1, len(amts)):
            old, new = amts[i - 1], amts[i]
            if old > 0 and abs(new - old) >= MIN_STEP:
                out.append(PriceChange(dates[i], card, old, new))
    return sorted(out, key=lambda x: x.date)


def price_change_text(g: pd.DataFrame) -> str:
    """One line for the table: the latest change, or the range of a usage-based bill."""
    if is_variable(g):
        return f"Varies with usage: ${g.amount.min():,.0f}-${g.amount.max():,.0f}"
    ch = price_changes(g)
    if not ch:
        return "No change"
    more = f" (+{len(ch) - 1} earlier)" if len(ch) > 1 else ""
    return ch[-1].label() + more


@dataclass
class NextCharge:
    card: str
    date: pd.Timestamp
    amount: float
    annual: bool


def _billing_day(dates: pd.Series) -> int:
    return int(dates.dt.day.mode().max())


def _add_period(last: pd.Timestamp, annual: bool, day: int) -> pd.Timestamp:
    nxt = last + pd.DateOffset(years=1) if annual else last + pd.DateOffset(months=1)
    if annual:
        return nxt
    month_end = (nxt + pd.offsets.MonthEnd(0)).day
    return nxt.replace(day=min(day, month_end))


def next_charges(g: pd.DataFrame, data_end: pd.Timestamp) -> list[NextCharge]:
    """Expected next charge per card still billing at the end of the data."""
    out = []
    for card, c in g.sort_values("date").groupby("card_label"):
        d = c.date.drop_duplicates()
        gap = d.diff().dt.days.median() if len(d) > 1 else 365
        annual = gap > ANNUAL_GAP_DAYS
        period = 365 if annual else 30.4
        last = c.date.max()
        if (data_end - last).days > period * 1.5:
            continue  # stopped or paused
        nxt = _add_period(last, annual, _billing_day(c.date))
        while nxt <= data_end:  # a charge due inside the data that has not posted yet
            nxt = _add_period(nxt, annual, _billing_day(c.date))
        out.append(NextCharge(card, nxt, float(c.amount.iloc[-1]), annual))
    return out


def next_renewals(rec: pd.DataFrame, data_end: pd.Timestamp, n: int = 3) -> pd.DataFrame:
    """The next `n` annual renewals, however far out, so there is time to decide on each."""
    rows = [{"date": x.date, "merchant": m, "card": x.card, "amount": x.amount}
            for m, g in rec.groupby("merchant") for x in next_charges(g, data_end) if x.annual]
    return pd.DataFrame(rows, columns=["date", "merchant", "card", "amount"]).sort_values("date").head(n)


def upcoming(rec: pd.DataFrame, data_end: pd.Timestamp, days: int = UPCOMING_DAYS) -> pd.DataFrame:
    """Every expected charge in the `days` after the end of the data, one row per merchant and card."""
    rows = []
    for m, g in rec.groupby("merchant"):
        for n in next_charges(g, data_end):
            if n.date <= data_end + pd.Timedelta(days=days):
                rows.append({"date": n.date, "merchant": m, "card": n.card, "amount": n.amount,
                             "annual": n.annual, "variable": is_variable(g),
                             "renewal_soon": n.annual and n.date <= data_end + pd.Timedelta(days=RENEWAL_WARN_DAYS)})
    return pd.DataFrame(rows, columns=["date", "merchant", "card", "amount", "annual", "variable", "renewal_soon"]) \
        .sort_values("date").reset_index(drop=True)
