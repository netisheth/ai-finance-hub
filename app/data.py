"""Load the sample CSVs and add the few derived columns every page needs.

Kept free of Streamlit so the insight engine and tests can import it too.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "sample"

HOUSEHOLDS = {
    "H1": "Single professional (Alex)",
    "H2": "Young family (Mike, Sara + 2 kids)",
    "H3": "Retired couple (Robert, Linda)",
}

ISSUER_SHORT = {
    "American Express": "Amex",
    "Bank of America": "BofA",
    "Capital One": "Capital One",
    "Wells Fargo": "Wells Fargo",
    "Chase": "Chase",
    "Citi": "Citi",
    "Discover": "Discover",
}


def card_label(issuer: str, product: str, last4: str) -> str:
    """Short card name used on every chart: 'Amex Gold ••1009'."""
    return f"{ISSUER_SHORT.get(issuer, issuer)} {product} ••{last4}"


def load_cards() -> pd.DataFrame:
    cards = pd.read_csv(DATA_DIR / "cards.csv", dtype={"card_last4": str})
    cards["card_label"] = [
        card_label(i, p, l) for i, p, l in zip(cards.card_issuer, cards.card_product, cards.card_last4)
    ]
    return cards


def load_transactions() -> pd.DataFrame:
    tx = pd.read_csv(
        DATA_DIR / "all_households.csv",
        dtype={"card_last4": str, "transaction_id": str},
        parse_dates=["date"],
    )
    tx["is_recurring"] = tx["is_recurring"].astype(str).str.lower().eq("true")
    labels = load_cards().set_index("card")["card_label"]
    tx["card_label"] = tx["card"].map(labels).fillna(tx["card"])
    tx["month"] = tx["date"].dt.to_period("M").dt.to_timestamp()
    # Spend = everything except card payments; refunds net against their category.
    tx["is_spend"] = tx["transaction_type"].ne("payment")
    return tx


def data_end(tx: pd.DataFrame) -> pd.Timestamp:
    return tx["date"].max().normalize()


def data_start(tx: pd.DataFrame) -> pd.Timestamp:
    return tx["date"].min().normalize()
