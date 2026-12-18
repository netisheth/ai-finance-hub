"""Load the four-card demo without a model, a network request or a mutable database."""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample" / "four_cards"
START, END = "2024-12-01", "2026-11-30"
REWARD_START = "2025-12-01"

# Product order also identifies each card's artwork and compact label in the client.
# The issuer/product keys match ask_backend._PRODUCT_TO_CORPUS exactly.
# Each value holds the full display name, short label, and RAG document metadata value.
PRODUCTS = {
    ("Chase", "Sapphire Preferred"): ("Chase Sapphire Preferred", "Chase Sapphire", "Chase Sapphire Preferred"),
    ("American Express", "Gold"): ("Amex Gold", "Amex Gold", "Amex Gold"),
    ("Citi", "Double Cash"): ("Citi Double Cash", "Citi Double Cash", "Citi Double Cash"),
    ("Discover", "it Cash Back"): ("Discover it Cash Back", "Discover it", "Discover it"),
}

# Simplified demo multipliers. Each point is valued at 1 cent. See the fixture README.
# Each rule is (base percentage, category overrides, subcategory overrides).
RATES = {
    "Chase Sapphire Preferred": (1, {"Dining": 3, "Travel": 2}, {}),
    "Amex Gold": (1, {"Dining": 4}, {"Supermarket": 4, "Airfare": 3}),
    "Citi Double Cash": (2, {}, {}),   # eligible purchases assumed paid in full
    "Discover it": (1, {}, {}),        # no evidence of quarterly activation
}


def _rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def _cents(amount: str) -> int:
    value = Decimal(amount) * 100
    if value != int(value):
        raise ValueError(f"Amount has fractional cents: {amount!r}")
    return int(value)


def reward_rate(card: str, category: str, subcategory: str) -> int:
    base, categories, subcategories = RATES[card]
    return subcategories.get(subcategory, categories.get(category, base))


def annual_rewards(entries: list, cards: list[dict]) -> list[dict]:
    """Estimate cash value in cents, rounding once per card after subtracting refunds."""
    weighted = [0] * len(cards)
    fees = [0] * len(cards)
    for day, _, cents, category, subcategory, i, _, kind in entries:
        if not REWARD_START <= day <= END:
            continue
        if kind == "fee" and subcategory == "Annual Fee":
            fees[i] += cents
        if kind in ("purchase", "refund"):
            weighted[i] += cents * reward_rate(cards[i]["corpus"], category, subcategory)

    result = []
    for i, value in enumerate(weighted):
        # Integer arithmetic matches Math.round(value / 100) without float conversion.
        rewards = (value + 50) // 100
        result.append({"i": i, "fee": fees[i], "rewards": rewards, "net": rewards - fees[i]})
    return result


def load_demo(folder: Path = SAMPLE) -> dict:
    """Read one known synthetic household and validate the wallet before displaying it."""
    source = list(_rows(folder / "cards.csv"))
    by_product = {(r["card_issuer"], r["card_product"]): r for r in source}
    if len(source) != len(PRODUCTS) or set(by_product) != set(PRODUCTS):
        raise ValueError("Expected one card for each of the four demo products.")

    cards, by_label = [], {}
    for product, (name, abbr, corpus) in PRODUCTS.items():
        row = by_product[product]
        if row["household_id"] != "H4" or row["card"] in by_label:
            raise ValueError(f"Invalid demo card: {row['card']}")
        by_label[row["card"]] = len(cards), row
        cards.append({
            "name": name, "abbr": abbr, "corpus": corpus,
            "holder": row["cardholder"], "last4": row["card_last4"],
        })

    entries = []
    for number, row in enumerate(_rows(folder / "transactions.csv"), 1):
        key = row["transaction_id"]
        day = date.fromisoformat(row["date"]).isoformat()
        if key != f"H4-{number:05d}" or not START <= day <= END or (entries and day < entries[-1][0]):
            raise ValueError(f"Unexpected transaction ID, date or sort order at {key}")
        if row["card"] not in by_label:
            raise ValueError(f"Unrecognized card at {key}")
        i, card = by_label[row["card"]]
        if any(row[k] != card[k] for k in ("household_id", "cardholder", "card_last4", "card_issuer")):
            raise ValueError(f"Card metadata does not match the wallet at {key}")
        amount, kind = _cents(row["amount"]), row["transaction_type"]
        if kind not in ("purchase", "refund", "fee", "interest") or (kind == "refund") != (amount < 0):
            raise ValueError(f"Unexpected spending type or sign at {key}")
        rec = {"true": 1, "false": 0}[row["is_recurring"]]
        entries.append([day, row["merchant"], amount, row["category"], row["subcategory"], i, rec, kind])

    stats = annual_rewards(entries, cards)
    for i, product in enumerate(PRODUCTS):
        if stats[i]["fee"] != _cents(by_product[product]["annual_fee"]):
            raise ValueError(f"Expected one year of membership fees for {cards[i]['name']}")
    return {"entries": entries, "cards": cards, "stats": stats}
