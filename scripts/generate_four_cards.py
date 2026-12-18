"""Rebuild the standalone H4 wallet from the original synthetic H2 spending history.

Run this after regenerating the three original households. --check only compares files.
"""

from __future__ import annotations

import argparse
import csv
import io
from pathlib import Path

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample"
DEST = SAMPLE / "four_cards"

# Synthetic digits are stable IDs within H2. Product replacements do not describe real accounts.
WALLET = {
    "3344": ("Chase", "Sapphire Preferred", 95),
    "5520": ("American Express", "Gold", 325),
    "7712": ("Citi", "Double Cash", 0),
    "9081": ("Discover", "it Cash Back", 0),
}
CARD_FIELDS = ("household_id", "card", "card_issuer", "card_last4", "cardholder")


def _read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def _render(rows: list[dict]) -> str:
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def generate(sample: Path = SAMPLE) -> dict[str, str]:
    original = [c for c in _read(sample / "cards.csv") if c["household_id"] == "H2"]
    by_last = {c["card_last4"]: c for c in original}
    if len(original) != len(WALLET) or set(by_last) != set(WALLET):
        raise ValueError("H2 no longer has the four expected cards. Review the product mapping.")

    cards = {}
    for last, (issuer, product, fee) in WALLET.items():
        cards[last] = {
            "household_id": "H4",
            "card": f"{issuer} {product} ••{last}",
            "card_issuer": issuer,
            "card_product": product,
            "card_last4": last,
            "cardholder": by_last[last]["cardholder"],
            "annual_fee": fee,
        }

    rows = []
    for row in _read(sample / "household_2_young_family.csv"):
        last = row["card_last4"]
        if last not in by_last or any(row[k] != by_last[last][k] for k in CARD_FIELDS):
            raise ValueError(f"Unexpected H2 card details at {row['transaction_id']}")
        if row["transaction_type"] == "payment":
            continue  # The charges are already counted. A balance payment is a transfer.
        card = cards[last]
        row.update({k: card[k] for k in CARD_FIELDS})
        if row["subcategory"] == "Annual Fee":
            row["amount"] = f"{card['annual_fee']:.2f}"
        rows.append(row)

    # H2's Amex has an existing January fee. Its original Chase card has no fee.
    chase = cards["3344"]
    for year in (2025, 2026):
        rows.append({
            **{k: chase[k] for k in CARD_FIELDS},
            "date": f"{year}-05-15",
            "merchant": "Annual Membership Fee",
            "amount": f"{chase['annual_fee']:.2f}",
            "category": "Fees & Interest",
            "subcategory": "Annual Fee",
            "is_recurring": "true",
            "transaction_type": "fee",
        })

    # A stable sort keeps original posting order and places new fees last on their day.
    rows.sort(key=lambda row: row["date"])
    for number, row in enumerate(rows, 1):
        row["transaction_id"] = f"H4-{number:05d}"
    return {"cards.csv": _render(list(cards.values())), "transactions.csv": _render(rows)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the checked-in data without writing")
    args = parser.parse_args()
    outputs = generate()
    if not args.check:
        DEST.mkdir(exist_ok=True)
    for name, content in outputs.items():
        path = DEST / name
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Mismatch in {name}. Review H2 before regenerating H4.")
            print(f"Verified {name} against H2")
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
            print(f"Wrote {name}")


if __name__ == "__main__":
    main()
