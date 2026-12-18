"""Offline regression checks for the H4 wallet, monthly totals and evidence shown on screen."""

from __future__ import annotations

import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "app"), str(ROOT / "scripts")]

from generate_four_cards import generate
from household import SAMPLE, annual_rewards, load_demo, reward_rate


class FourCards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo = load_demo()
        cls.entries = cls.demo["entries"]
        cls.november = [r for r in cls.entries if r[0][:7] == "2026-11"]
        cls.year = [r for r in cls.entries if "2025-12" <= r[0][:7] <= "2026-11"]

    def test_reproducible_from_h2(self):
        for name, content in generate().items():
            self.assertEqual((SAMPLE / name).read_text(encoding="utf-8"), content)

    def test_card_order_and_payload(self):
        self.assertEqual(json.loads(json.dumps(self.demo)), self.demo)
        cards = [(c["corpus"], c["holder"], c["last4"]) for c in self.demo["cards"]]
        self.assertEqual(cards, [
            ("Chase Sapphire Preferred", "Mike", "3344"),
            ("Amex Gold", "Sara", "5520"),
            ("Citi Double Cash", "Mike", "7712"),
            ("Discover it", "Sara", "9081"),
        ])
        self.assertEqual({r[5] for r in self.entries}, set(range(4)))
        self.assertEqual(len({r[0][:7] for r in self.entries}), 24)
        self.assertEqual(Counter(r[7] for r in self.entries),
                         {"purchase": 1974, "refund": 23, "fee": 5, "interest": 1})

    def test_spending_and_recap(self):
        october = [r for r in self.entries if r[0][:7] == "2026-10"]
        for rows, count, total in [(october, 94, 920304), (self.november, 73, 676539), (self.year, 1023, 10450751)]:
            self.assertEqual(len(rows), count)
            self.assertEqual(sum(r[2] for r in rows), total)
        cards = [sum(r[2] for r in self.november if r[5] == i) for i in range(4)]
        self.assertEqual(cards, [111672, 353911, 124547, 86409])
        self.assertEqual(sum(cards), 676539)

    def test_rewards_and_membership_fees(self):
        values = [(s["i"], s["rewards"], s["fee"], s["net"]) for s in self.demo["stats"]]
        self.assertEqual(values, [
            (0, 44752, 9500, 35252),
            (1, 85465, 32500, 52965),
            (2, 38058, 0, 38058),
            (3, 12129, 0, 12129),
        ])

    def test_rate_boundaries(self):
        self.assertEqual(reward_rate("Amex Gold", "Groceries", "Warehouse Club"), 1)
        self.assertEqual(reward_rate("Amex Gold", "Groceries", "Supermarket"), 4)
        self.assertEqual(reward_rate("Discover it", "Dining", "Restaurants"), 1)
        self.assertEqual(reward_rate("Chase Sapphire Preferred", "Dining", "Restaurants"), 3)
        self.assertEqual(reward_rate("Chase Sapphire Preferred", "Travel", "Lodging"), 2)
        entries = [
            ["2025-11-30", "Prior month", 4000, "Groceries", "Supermarket", 1, 0, "purchase"],
            ["2025-12-01", "Store", 1000, "Groceries", "Supermarket", 1, 0, "purchase"],
            ["2026-11-30", "Store", -500, "Groceries", "Supermarket", 1, 0, "refund"],
            ["2026-11-30", "Fee", 4000, "Fees & Interest", "Late Fee", 1, 0, "fee"],
            ["2026-12-01", "Next month", 2000, "Groceries", "Supermarket", 1, 0, "purchase"],
        ]
        self.assertEqual(annual_rewards(entries, self.demo["cards"])[1]["net"], 20)

    def test_kids_comparison(self):
        kids = [r[2] for r in self.year if r[3] == "Kids" and r[5] == 1 and r[7] == "purchase"]
        gold = reward_rate("Amex Gold", "Kids", "Childcare")
        citi = reward_rate("Citi Double Cash", "Kids", "Childcare")
        self.assertEqual((len(kids), sum(kids)), (24, 2409400))
        self.assertEqual(sum(kids) * (citi - gold) // 100, 24094)

    def test_recurring_charges(self):
        for merchant, amounts in [("Netflix", [1799, 2499]), ("Spotify", [1299, 1999])]:
            for month in range(6, 12):
                rows = [r for r in self.year if r[0][:7] == f"2026-{month:02}" and r[1].startswith(merchant)]
                self.assertEqual(len({r[5] for r in rows}), 2)
                self.assertEqual(sorted(r[2] for r in rows if r[6]), amounts)
        for merchant, month, increase in [
            ("GEICO Auto Insurance", "2026-06", 27600),
            ("Little Sprouts Daycare", "2026-09", 90000),
        ]:
            charges = [r for r in self.year if r[1] == merchant]
            self.assertEqual(len(charges), 12)
            changes = [(b[0][:7], (b[2] - a[2]) * 12) for a, b in zip(charges, charges[1:]) if a[2] != b[2]]
            self.assertEqual(changes, [(month, increase)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
