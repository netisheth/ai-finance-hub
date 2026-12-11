#!/usr/bin/env python3
"""
Sample credit card transaction generator for the household finance dashboard prototype.

Creates 2 years of clean, pre-categorized transactions (Dec 1 2024 to Nov 30 2026) for
three households, with realistic everyday spending plus planted "insight" scenarios
(duplicate subscriptions, price creep, trial conversions, fees, double charges, spikes...).

Fully reproducible: same SEED -> identical output. Run from the repo root:  python3 scripts/generate_sample_data.py
Outputs (in data/sample/):
  household_1_single_professional.csv
  household_2_young_family.csv
  household_3_retired_couple.csv
  all_households.csv     (all three stacked, same columns)
  cards.csv              (one row per card)
  answer_key.csv         (planted scenarios, for validating the dashboard)

Sign convention: amount > 0 is money spent (purchase, fee, interest).
                 amount < 0 is money back (refund) or a card payment.
Card payments (transaction_type = payment) are NOT spending; exclude them from spend totals.
"""
import csv
import datetime as dt
import os
import random
import calendar

SEED = 20261211
START = dt.date(2024, 12, 1)
END = dt.date(2026, 11, 30)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "sample")

FIELDS = ["transaction_id", "household_id", "date", "merchant", "amount", "category",
          "subcategory", "card", "card_issuer", "card_last4", "cardholder",
          "is_recurring", "transaction_type"]

KEY_FIELDS = ["scenario_id", "household_id", "scenario_type", "title", "what_to_detect",
              "start_date", "end_date", "merchants", "cards", "approx_cost_usd"]

ANSWER_KEY = []
CARDS_TABLE = []


# ---------------------------------------------------------------- helpers
def D(y, m, d):
    return dt.date(y, m, min(d, calendar.monthrange(y, m)[1]))


def days(start=START, end=END):
    d = start
    while d <= end:
        yield d
        d += dt.timedelta(days=1)


def months(start=START, end=END):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def next_month(y, m):
    return (y + 1, 1) if m == 12 else (y, m + 1)


def progress(d):
    """0.0 at START, 1.0 at END (used for gradual lifestyle creep)."""
    return (d - START).days / (END - START).days


def weekend(d):
    return d.weekday() >= 5


def holiday_shopping(d):
    if d.month == 11 and d.day >= 24:
        return 2.0          # Black Friday / Cyber Monday
    if d.month == 12 and d.day <= 22:
        return 2.3          # December gifting
    return 1.0


class Household:
    def __init__(self, hid, label, cards, seed):
        self.hid, self.label, self.cards = hid, label, cards
        self.rows = []
        self.r = random.Random(seed)
        self.away = set()          # dates the household is travelling (skip local spend)
        for key, (issuer, product, last4, holder, fee, apr) in cards.items():
            CARDS_TABLE.append(dict(household_id=hid, card=f"{issuer} {product} ••{last4}",
                                    card_issuer=issuer, card_product=product, card_last4=last4,
                                    cardholder=holder, annual_fee=fee,
                                    foreign_txn_fee_pct=FTF_PCT[key],
                                    purchase_apr_pct=apr))

    # --- randomness shortcuts
    def p(self, prob):
        return self.r.random() < prob

    def amt(self, lo, hi):
        return round(self.r.uniform(lo, hi), 2)

    def pick(self, seq):
        return self.r.choice(seq)

    # --- add one transaction
    def add(self, date, merchant, amount, cat, sub, card, rec=False, ttype="purchase", holder=None):
        if date < START or date > END:
            return
        issuer, product, last4, h, _, _ = self.cards[card]
        self.rows.append(dict(household_id=self.hid, date=date, merchant=merchant,
                              amount=round(amount, 2), category=cat, subcategory=sub,
                              card=f"{issuer} {product} ••{last4}", card_issuer=issuer,
                              card_last4=last4, cardholder=holder or h,
                              is_recurring=rec, transaction_type=ttype, _card=card))

    def refund(self, date, merchant, amount, cat, sub, card, holder=None):
        self.add(date, merchant, -abs(amount), cat, sub, card, ttype="refund", holder=holder)

    def foreign(self, date, merchant, amount, cat, sub, card, holder=None):
        """Purchase abroad; adds a foreign transaction fee row if the card charges one."""
        self.add(date, merchant, amount, cat, sub, card, holder=holder)
        if FTF_PCT[card]:
            self.add(date, "Foreign Transaction Fee", round(amount * FTF_PCT[card] / 100, 2),
                     "Fees & Interest", "Foreign Transaction Fee", card, ttype="fee", holder=holder)

    def monthly(self, merchant, price, cat, sub, card, day, start=START, end=END,
                holder=None, jitter=0.0):
        """price: number or function(date)->number."""
        for y, m in months():
            d = D(y, m, day)
            if start <= d <= end:
                v = price(d) if callable(price) else price
                if jitter:
                    v = v * self.r.uniform(1 - jitter, 1 + jitter)
                self.add(d, merchant, v, cat, sub, card, rec=True, holder=holder)

    def yearly(self, merchant, price, cat, sub, card, month, day, start=START, end=END,
               holder=None, ttype="purchase"):
        for y in range(START.year, END.year + 1):
            d = D(y, month, day)
            if start <= d <= end:
                v = price(d) if callable(price) else price
                self.add(d, merchant, v, cat, sub, card, rec=True, ttype=ttype, holder=holder)

    def trip(self, start, end):
        for d in days(start, end):
            self.away.add(d)

    def key(self, sid, stype, title, detect, start, end, merchants, cards, cost):
        ANSWER_KEY.append(dict(scenario_id=sid, household_id=self.hid, scenario_type=stype,
                               title=title, what_to_detect=detect, start_date=start,
                               end_date=end, merchants=merchants, cards=cards,
                               approx_cost_usd=cost))

    # --- card payments (autopay of full statement balance, statement = calendar month)
    def settle(self, plans=None):
        """plans: {card: {(y, m): ("miss",) | ("carry", amount)}} for missed payments / carried balances."""
        plans = plans or {}
        for card, spec in self.cards.items():
            apr = spec[5]
            carry = 0.0
            for y, m in months():
                total = sum(r["amount"] for r in self.rows
                            if r["_card"] == card and r["transaction_type"] != "payment"
                            and r["date"].year == y and r["date"].month == m)
                bal = round(total + carry, 2)
                plan = plans.get(card, {}).get((y, m))
                ny, nm = next_month(y, m)
                if plan and plan[0] == "miss":
                    new_carry = bal
                    self.add(D(ny, nm, 23), "Late Payment Fee", 40.00, "Fees & Interest",
                             "Late Fee", card, ttype="fee")
                elif plan and plan[0] == "carry":
                    new_carry = plan[1]
                else:
                    new_carry = 0.0
                pay = round(bal - new_carry, 2)
                if pay > 0:
                    self.add(D(ny, nm, 22), "Payment - Thank You", -pay, "Card Payment",
                             "Payment", card, ttype="payment")
                if new_carry > 0:
                    self.add(D(ny, nm, 27), "Interest Charge on Purchases",
                             round(new_carry * apr / 100 / 12, 2), "Fees & Interest",
                             "Interest", card, ttype="interest")
                carry = new_carry

    def write(self, filename):
        self.rows.sort(key=lambda r: (r["date"], r["card"], r["merchant"]))
        for i, r in enumerate(self.rows, 1):
            r["transaction_id"] = f"{self.hid}-{i:05d}"
        with open(os.path.join(OUT, filename), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            w.writeheader()
            for r in self.rows:
                w.writerow({**r, "date": r["date"].isoformat(),
                            "amount": f"{r['amount']:.2f}",
                            "is_recurring": str(r["is_recurring"]).lower()})
        return self.rows


# Foreign transaction fee % by card (illustrative; keys are household-unique). 0 = no fee.
FTF_PCT = {"H1_CFU": 3, "H1_AMEX": 0, "H2_CFU": 3, "H2_CITI": 3, "H2_AMEX": 2.7, "H2_CAP1": 0,
           "H3_BOA": 3, "H3_WF": 3, "H3_DISC": 0}


# ======================================================================
# Household 1: single professional in a city. 2 cards. Dining, rideshare,
# travel, lots of subscriptions.
# ======================================================================
def household_1():
    hh = Household("H1", "Single professional", {
        # key: (issuer, product, last4, holder, annual_fee, APR %)
        "H1_CFU": ("Chase", "Freedom Unlimited", "4821", "Alex", 0, 24.99),
        "H1_AMEX": ("American Express", "Gold", "1009", "Alex", 325, 26.49),
    }, SEED + 1)
    A, B = "H1_CFU", "H1_AMEX"

    # ---- trips (local spending pauses)
    hh.trip(D(2025, 9, 12), D(2025, 9, 21))     # Lisbon
    hh.trip(D(2026, 5, 21), D(2026, 5, 25))     # Miami
    hh.trip(D(2025, 12, 23), D(2025, 12, 28))   # home for the holidays

    # ---- bills (on cards)
    hh.monthly("Verizon Wireless", 85.00, "Bills & Utilities", "Mobile Phone", A, 12)
    hh.monthly("Spectrum Internet", 69.99, "Bills & Utilities", "Internet", A, 5)
    hh.monthly("Con Edison", lambda d: 70 + (55 if d.month in (7, 8) else 25 if d.month in (1, 2, 6, 9) else 0),
               "Bills & Utilities", "Electricity", A, 18, jitter=0.12)
    hh.monthly("Lemonade Renters Insurance", 14.25, "Insurance", "Renters", A, 3)
    hh.monthly("MTA OMNY Monthly Pass", 132.00,
               "Transportation", "Public Transit", A, 1)

    # ---- subscriptions
    hh.monthly("Netflix", lambda d: 15.49 if d < D(2025, 2, 1) else 17.99 if d < D(2026, 2, 1) else 19.99,
               "Subscriptions", "Streaming Video", B, 9)
    hh.key("H1-S01", "Price creep", "Netflix price increases",
           "Same subscription, rising price: 15.49 -> 17.99 (Feb 2025) -> 19.99 (Feb 2026)",
           "2025-02-09", "2026-02-09", "Netflix", "Amex Gold ••1009", "+54/yr vs. start")
    hh.monthly("Spotify Premium", lambda d: 11.99 if d < D(2025, 7, 1) else 12.99,
               "Subscriptions", "Music", A, 14)
    hh.monthly("Max", 16.99, "Subscriptions", "Streaming Video", B, 21)
    hh.monthly("Max", 16.99, "Subscriptions", "Streaming Video", A, 4, start=D(2025, 4, 4))
    hh.key("H1-S02", "Duplicate subscription", "Max billed on both cards",
           "Same service charged monthly on two different cards (signed up again for a show)",
           "2025-04-04", "2026-11-30", "Max", "Chase Freedom Unlimited ••4821 + Amex Gold ••1009", "204/yr")
    hh.monthly("Apple iCloud+", 2.99, "Subscriptions", "Cloud Storage", B, 27)
    hh.monthly("OpenAI ChatGPT Plus", 20.00, "Subscriptions", "Software", A, 16, start=D(2025, 2, 16))
    hh.monthly("The New York Times", lambda d: 4.00 if d < D(2025, 12, 1) else 25.00,
               "Subscriptions", "News & Magazines", B, 2)
    hh.key("H1-S03", "Promo ended", "NYT intro rate expired",
           "Intro rate 4.00/mo for 12 months jumps to 25.00/mo",
           "2025-12-02", "2026-11-30", "The New York Times", "Amex Gold ••1009", "+252/yr")
    hh.monthly("Blink Fitness", 24.99, "Subscriptions", "Fitness", A, 7)
    hh.monthly("ClassPass", 49.00, "Subscriptions", "Fitness", B, 10, start=D(2025, 9, 1))
    hh.key("H1-S04", "Forgotten subscription", "Old gym still billing after switching to ClassPass",
           "Two fitness memberships overlap from Sep 2025; old gym (Blink) keeps billing",
           "2025-09-07", "2026-11-30", "Blink Fitness, ClassPass", "Chase Freedom Unlimited ••4821", "300/yr")
    hh.monthly("Peloton App", 12.99, "Subscriptions", "Fitness", A, 3, start=D(2025, 7, 3))
    hh.key("H1-S05", "Free trial converted", "Peloton App trial turned paid",
           "New recurring charge appears after a 30-day free trial (Jun 3 2025) and never stops",
           "2025-07-03", "2026-11-30", "Peloton App", "Chase Freedom Unlimited ••4821", "156/yr")
    hh.yearly("Amazon Prime", 139.00, "Subscriptions", "Memberships", B, 3, 14)
    hh.yearly("Annual Membership Fee", 325.00, "Fees & Interest", "Annual Fee", B, 2, 1, ttype="fee")
    hh.key("H1-S06", "Card fee", "Amex Gold annual fee",
           "325 annual fee posts every February", "2025-02-01", "2026-02-01",
           "Annual Membership Fee", "Amex Gold ••1009", "325/yr")

    # ---- everyday spending
    restaurants = ["Sushi Zen", "The Local Tavern", "Thai Basil", "Lucali Pizza", "Cafe Mogador",
                   "Joe's Shanghai", "Carbone", "Shake Shack", "Via Carota", "Tacombi"]
    for d in days():
        if d in hh.away:
            continue
        we = weekend(d)
        c = progress(d)
        if hh.p(0.40 if we else 0.72):
            hh.add(d, hh.pick(["Starbucks", "Blue Bottle Coffee", "Corner Cafe", "Starbucks"]),
                   hh.amt(4.25, 7.80), "Dining", "Coffee Shops", B)
        if not we and hh.p(0.45):
            hh.add(d, hh.pick(["Sweetgreen", "Chipotle", "Dig", "Pret A Manger", "Cava"]),
                   hh.amt(12, 19), "Dining", "Fast Casual", B)
        # dinner out: frequency and spend creep up ~35% / ~20% over two years
        if hh.p((0.55 if d.weekday() in (4, 5) else 0.22) * (1 + 0.35 * c)):
            hh.add(d, hh.pick(restaurants), hh.amt(35, 95) * (1 + 0.20 * c), "Dining", "Restaurants", B)
        if hh.p(0.13 * (1 + 0.45 * c)):
            hh.add(d, hh.pick(["DoorDash", "Uber Eats"]), hh.amt(24, 55), "Dining", "Food Delivery", B)
        if d.weekday() in (3, 4, 5) and hh.p(0.30):
            hh.add(d, hh.pick(["The Dead Rabbit", "Bar Goto", "Death & Co"]), hh.amt(28, 85),
                   "Dining", "Bars", B)
        if hh.p(0.55 if we else 0.40):
            hh.add(d, hh.pick(["Uber", "Lyft", "Uber"]), hh.amt(9, 34), "Transportation", "Rideshare", A)
        if hh.p(0.24):
            hh.add(d, hh.pick(["Trader Joe's", "Whole Foods Market", "Trader Joe's"]), hh.amt(28, 105),
                   "Groceries", "Supermarket", A)
        if hh.p(0.17 * holiday_shopping(d)):
            v = hh.amt(12, 120)
            hh.add(d, "Amazon.com", v, "Shopping", "Online", B)
            if hh.p(0.07):
                hh.refund(d + dt.timedelta(days=hh.r.randint(4, 14)), "Amazon.com", v, "Shopping", "Online", B)
        if hh.p(0.035 * holiday_shopping(d)):
            hh.add(d, hh.pick(["Uniqlo", "Nordstrom", "Everlane", "J.Crew"]), hh.amt(40, 220),
                   "Shopping", "Clothing", A)
        if hh.p(0.045):
            hh.add(d, hh.pick(["CVS Pharmacy", "Walgreens"]), hh.amt(7, 36), "Healthcare", "Pharmacy", A)
        if hh.p(0.04):
            hh.add(d, hh.pick(["AMC Theatres", "Ticketmaster", "Eventbrite"]),
                   hh.amt(18, 75) if hh.p(0.7) else hh.amt(90, 220), "Entertainment", "Events & Movies", B)
        if d.weekday() == 5 and d.isocalendar()[1] % 4 == 0:
            hh.add(d, "Fellow Barber", 48.00, "Personal Care", "Hair", A)
    # holiday gifts
    for y in (2024, 2025):
        for _ in range(4):
            hh.add(D(y, 12, hh.r.randint(5, 20)), hh.pick(["Etsy", "Bloomingdale's", "Apple Store", "Sephora"]),
                   hh.amt(45, 180), "Gifts & Donations", "Gifts", B)

    # ---- one-off events / spikes
    hh.add(D(2025, 8, 9), "Apple Store", 2399.00, "Shopping", "Electronics", B)
    hh.key("H1-S07", "Unusual spike", "New MacBook Pro",
           "Single purchase ~10x a normal shopping transaction",
           "2025-08-09", "2025-08-09", "Apple Store", "Amex Gold ••1009", "2399 one-off")
    # Lisbon trip, booked on the Chase card which charges foreign transaction fees
    hh.add(D(2025, 7, 15), "TAP Air Portugal", 1184.60, "Travel", "Airfare", A)
    hh.foreign(D(2025, 9, 12), "Hotel Lisboa Plaza (Lisbon, PT)", 1426.80, "Travel", "Lodging", A)
    for d in days(D(2025, 9, 12), D(2025, 9, 21)):
        hh.foreign(d, hh.pick(["Time Out Market (Lisbon, PT)", "Cervejaria Ramiro (Lisbon, PT)",
                               "Pasteis de Belem (Lisbon, PT)", "A Cevicheria (Lisbon, PT)"]),
                   hh.amt(25, 110), "Dining", "Restaurants", A)
        if hh.p(0.6):
            hh.foreign(d, "Bolt Rides (Lisbon, PT)", hh.amt(6, 22), "Transportation", "Rideshare", A)
    hh.foreign(D(2025, 9, 16), "Sintra Palace Tickets (PT)", 64.20, "Travel", "Activities", A)
    hh.key("H1-S08", "Foreign transaction fees", "3% fees on Lisbon trip",
           "Fee row after every foreign purchase on a card that charges 3%; using the no-fee Amex would have avoided them",
           "2025-09-12", "2025-09-21", "Foreign Transaction Fee", "Chase Freedom Unlimited ••4821", "~67 one-off")
    hh.key("H1-S09", "Travel / life event", "Lisbon vacation",
           "Airfare in July, then 10 days of foreign lodging/dining; local spending pauses",
           "2025-07-15", "2025-09-21", "TAP Air Portugal, Hotel Lisboa Plaza, ...", "Chase Freedom Unlimited ••4821", "~3500 one-off")
    # Miami long weekend
    hh.add(D(2026, 4, 2), "Delta Air Lines", 412.40, "Travel", "Airfare", B)
    hh.add(D(2026, 5, 25), "Marriott Miami Beach", 896.55, "Travel", "Lodging", B)
    for d in days(D(2026, 5, 21), D(2026, 5, 25)):
        hh.add(d, hh.pick(["Joe's Stone Crab", "Versailles Restaurant", "Pura Vida Miami"]),
               hh.amt(30, 140), "Dining", "Restaurants", B)
        hh.add(d, "Uber", hh.amt(12, 38), "Transportation", "Rideshare", A)

    # ---- double charges
    hh.add(D(2025, 10, 17), "Uber Eats", 38.42, "Dining", "Food Delivery", B)
    hh.add(D(2025, 10, 17), "Uber Eats", 38.42, "Dining", "Food Delivery", B)
    hh.key("H1-S10", "Double charge (unresolved)", "Uber Eats charged twice",
           "Two identical charges, same merchant, same day, same card; no refund follows",
           "2025-10-17", "2025-10-17", "Uber Eats", "Amex Gold ••1009", "38.42")
    hh.add(D(2026, 3, 7), "Sushi Zen", 112.36, "Dining", "Restaurants", B)
    hh.add(D(2026, 3, 7), "Sushi Zen", 112.36, "Dining", "Restaurants", B)
    hh.refund(D(2026, 3, 10), "Sushi Zen", 112.36, "Dining", "Restaurants", B)
    hh.key("H1-S11", "Double charge (refunded)", "Sushi Zen double charge, later refunded",
           "Duplicate charge followed by a matching refund 3 days later (should show as resolved)",
           "2026-03-07", "2026-03-10", "Sushi Zen", "Amex Gold ••1009", "0 (refunded)")
    hh.key("H1-S12", "Lifestyle creep", "Dining out keeps growing",
           "Restaurants + delivery spend rises ~50-60% from first 6 months to last 6 months",
           "2024-12-01", "2026-11-30", "Restaurants, DoorDash, Uber Eats", "Amex Gold ••1009", "gradual")

    hh.settle()
    return hh


# ======================================================================
# Household 2: family with two young kids, 4 cards across 2 adults.
# ======================================================================
def household_2():
    hh = Household("H2", "Young family", {
        "H2_CFU": ("Chase", "Freedom Unlimited", "3344", "Mike", 0, 25.49),
        "H2_CITI": ("Citi", "Double Cash", "7712", "Mike", 0, 24.24),
        "H2_AMEX": ("American Express", "Blue Cash Preferred", "5520", "Sara", 95, 25.24),
        "H2_CAP1": ("Capital One", "Quicksilver", "9081", "Sara", 0, 29.74),
    }, SEED + 2)
    M1, M2, S1, S2 = "H2_CFU", "H2_CITI", "H2_AMEX", "H2_CAP1"

    hh.trip(D(2025, 7, 12), D(2025, 7, 18))   # Disney World
    hh.trip(D(2026, 6, 20), D(2026, 6, 27))   # beach rental

    # ---- bills & insurance
    hh.monthly("T-Mobile", lambda d: 160.00 if d < D(2026, 4, 1) else 175.00,
               "Bills & Utilities", "Mobile Phone", M1, 8)
    hh.monthly("Xfinity Internet", lambda d: 55.00 if d < D(2025, 3, 1) else 85.00,
               "Bills & Utilities", "Internet", M1, 11)
    hh.key("H2-S01", "Promo ended", "Internet promo rate expired",
           "Xfinity jumps from 55 to 85/mo in Mar 2025 with no plan change",
           "2025-03-11", "2026-11-30", "Xfinity Internet", "Chase Freedom Unlimited ••3344", "+360/yr")
    hh.monthly("Duke Energy", lambda d: 135 + (115 if d.month in (7, 8) else 70 if d.month in (1, 2, 6, 9) else 0),
               "Bills & Utilities", "Electricity", M2, 15, jitter=0.10)
    hh.monthly("City Water Utility", 68.00, "Bills & Utilities", "Water", M2, 20, jitter=0.15)
    hh.monthly("GEICO Auto Insurance", lambda d: 212.00 if d < D(2025, 6, 1) else 248.00 if d < D(2026, 6, 1) else 271.00,
               "Insurance", "Auto", S1, 4)
    hh.key("H2-S02", "Price creep", "Auto insurance renewals up ~28%",
           "GEICO premium 212 -> 248 (Jun 2025) -> 271 (Jun 2026), no claims",
           "2025-06-04", "2026-06-04", "GEICO Auto Insurance", "Amex Blue Cash Preferred ••5520", "+708/yr vs. start")
    hh.yearly("Allstate Home Insurance", lambda d: 1640.00 if d.year == 2025 else 1795.00,
              "Insurance", "Home", M2, 10, 6)

    # ---- kids
    hh.monthly("Little Sprouts Daycare", lambda d: 1450.00 if d < D(2025, 9, 1) else 1525.00 if d < D(2026, 9, 1) else 1600.00,
               "Kids", "Childcare", S1, 1)
    hh.monthly("Kids Club Aftercare", lambda d: 0 if d.month in (6, 7, 8) else 320.00,
               "Kids", "Aftercare", S1, 3)
    hh.rows = [r for r in hh.rows if r["amount"] != 0]
    for y in (2025, 2026):
        hh.add(D(y, 6, 2), "YMCA Summer Camp", 1150.00, "Kids", "Camp", S1, rec=True)
        hh.add(D(y, 7, 1), "YMCA Summer Camp", 1150.00, "Kids", "Camp", S1, rec=True)
        hh.add(D(y, 3, 6), "Youth Soccer League", 150.00, "Kids", "Activities", M2)
        hh.add(D(y, 8, 28), "Youth Soccer League", 150.00, "Kids", "Activities", M2)
    hh.monthly("Swim Academy", 95.00, "Kids", "Activities", M2, 5)
    hh.monthly("ABCmouse", 12.99, "Subscriptions", "Kids Apps", S2, 19)
    hh.key("H2-S03", "Forgotten subscription", "ABCmouse still billing",
           "Kids learning app billed every month for 2 years; low-value, easy to forget",
           "2024-12-19", "2026-11-30", "ABCmouse", "Capital One Quicksilver ••9081", "156/yr")

    # ---- subscriptions (with duplicates across the couple's cards)
    hh.monthly("Netflix", lambda d: 22.99 if d < D(2025, 2, 1) else 24.99, "Subscriptions", "Streaming Video", M1, 13)
    hh.monthly("Netflix", lambda d: 15.49 if d < D(2025, 2, 1) else 17.99, "Subscriptions", "Streaming Video", S2, 26,
               start=D(2025, 2, 26))
    hh.key("H2-S04", "Duplicate subscription", "Two Netflix accounts",
           "Netflix Premium on Mike's card and a second Netflix plan on Sara's card",
           "2025-02-26", "2026-11-30", "Netflix", "Chase ••3344 + Capital One ••9081", "216/yr")
    hh.monthly("Spotify Premium Family", lambda d: 16.99 if d < D(2025, 7, 1) else 19.99,
               "Subscriptions", "Music", M1, 22)
    hh.monthly("Spotify Premium Individual", lambda d: 11.99 if d < D(2025, 7, 1) else 12.99,
               "Subscriptions", "Music", S1, 9)
    hh.key("H2-S05", "Duplicate subscription", "Spotify Individual while on Family plan",
           "Sara pays for an Individual plan although the Family plan covers her",
           "2024-12-09", "2026-11-30", "Spotify Premium Individual, Spotify Premium Family", "Amex ••5520 + Chase ••3344", "156/yr")
    hh.yearly("Amazon Prime", 139.00, "Subscriptions", "Memberships", M2, 7, 11)
    hh.yearly("Amazon Prime", 139.00, "Subscriptions", "Memberships", S1, 11, 3)
    hh.key("H2-S06", "Duplicate subscription", "Two Amazon Prime memberships",
           "Annual Prime billed on two cards (Jul and Nov); Prime allows household sharing",
           "2025-07-11", "2026-11-03", "Amazon Prime", "Citi ••7712 + Amex ••5520", "139/yr")
    hh.monthly("Apple iCloud+ 200GB", 2.99, "Subscriptions", "Cloud Storage", M1, 17)
    hh.monthly("Google One 2TB", 9.99, "Subscriptions", "Cloud Storage", S1, 24)
    hh.key("H2-S07", "Overlapping services", "Two cloud storage plans",
           "iCloud+ and Google One both billed monthly (overlap, not exact duplicate)",
           "2024-12-17", "2026-11-30", "Apple iCloud+ 200GB, Google One 2TB", "Chase ••3344 + Amex ••5520", "36-120/yr")
    hh.monthly("Disney+ Bundle", 16.99, "Subscriptions", "Streaming Video", S1, 15)
    hh.monthly("Paramount+", 12.99, "Subscriptions", "Streaming Video", S2, 2, start=D(2026, 1, 2))
    hh.key("H2-S08", "Free trial converted", "Paramount+ trial over the holidays",
           "Free week started Dec 26 2025, first paid charge Jan 2 2026, continues monthly",
           "2026-01-02", "2026-11-30", "Paramount+", "Capital One Quicksilver ••9081", "156/yr")
    hh.yearly("Costco Membership", 130.00, "Subscriptions", "Memberships", M1, 4, 12)
    hh.yearly("Annual Membership Fee", 95.00, "Fees & Interest", "Annual Fee", S1, 1, 15, ttype="fee")
    hh.add(D(2025, 3, 2), "Intuit TurboTax", 129.00, "Services", "Tax Preparation", M1)
    hh.add(D(2026, 3, 8), "Intuit TurboTax", 139.00, "Services", "Tax Preparation", M1)

    # ---- everyday spending
    for d in days():
        if d in hh.away:
            continue
        we = weekend(d)
        hs = holiday_shopping(d)
        if d.weekday() in (2, 6) and hh.p(0.9):
            hh.add(d, hh.pick(["Kroger", "Kroger", "Trader Joe's"]), hh.amt(85, 215), "Groceries", "Supermarket", S1)
        if hh.p(0.10):
            hh.add(d, "Costco", hh.amt(160, 420), "Groceries", "Warehouse Club", M1)
        if hh.p(0.14 * hs):
            v = hh.amt(25, 150)
            hh.add(d, "Target", v, "Shopping", "General Merchandise", S2)
            if hh.p(0.08):
                hh.refund(d + dt.timedelta(days=hh.r.randint(3, 12)), "Target", round(v * hh.r.uniform(0.2, 1), 2),
                          "Shopping", "General Merchandise", S2)
        if hh.p(0.40 * hs):
            v = hh.amt(10, 95)
            card = hh.pick([M2, S1, S2])
            hh.add(d, "Amazon.com", v, "Shopping", "Online", card)
            if hh.p(0.07):
                hh.refund(d + dt.timedelta(days=hh.r.randint(5, 20)), "Amazon.com", v, "Shopping", "Online", card)
        if hh.p(0.27):
            hh.add(d, hh.pick(["Shell", "Exxon", "Costco Gas", "Costco Gas"]), hh.amt(38, 72), "Transportation", "Fuel", M2)
        if we and hh.p(0.55):
            hh.add(d, hh.pick(["Olive Garden", "Red Robin", "Chuy's", "Local Pho House", "Mod Pizza", "Cheesecake Factory"]),
                   hh.amt(48, 115), "Dining", "Restaurants", M1)
        if not we and hh.p(0.25):
            hh.add(d, hh.pick(["Chick-fil-A", "McDonald's", "Chipotle", "Panera Bread", "Subway"]),
                   hh.amt(11, 38), "Dining", "Fast Food", hh.pick([M1, S2]))
        if hh.p(0.08):
            hh.add(d, hh.pick(["DoorDash", "Uber Eats"]), hh.amt(32, 68), "Dining", "Food Delivery", M1)
        if not we and hh.p(0.45):
            hh.add(d, hh.pick(["Starbucks", "Dunkin'"]), hh.amt(4.5, 9), "Dining", "Coffee Shops", S2)
        if hh.p(0.06):
            hh.add(d, hh.pick(["CVS Pharmacy", "Walgreens"]), hh.amt(8, 48), "Healthcare", "Pharmacy", S1)
        if we and hh.p(0.18):
            hh.add(d, hh.pick(["Home Depot", "Lowe's"]), hh.amt(18, 160), "Home", "Home Improvement", M2)
        if hh.p(0.03 * hs):
            hh.add(d, hh.pick(["Old Navy", "Carter's", "Kohl's"]), hh.amt(30, 140), "Shopping", "Clothing", S2)
        if we and hh.p(0.06):
            hh.add(d, hh.pick(["Pediatric Associates", "Smile Kids Dental"]), hh.pick([30.0, 40.0, 65.0]),
                   "Healthcare", "Doctor", S1)
        if hh.p(0.025):
            hh.add(d, hh.pick(["Regal Cinemas", "Sky Zone Trampoline Park", "Children's Museum"]), hh.amt(28, 90),
                   "Entertainment", "Family Outings", M1)
        if d.weekday() == 5 and d.isocalendar()[1] % 6 == 0:
            hh.add(d, "Great Clips", hh.pick([24.0, 48.0]), "Personal Care", "Hair", S2)

    # ---- seasonal spikes
    for y in (2025, 2026):  # back to school
        for dd in (2, 4, 9, 16):
            hh.add(D(y, 8, dd), hh.pick(["Target", "Old Navy", "Staples"]), hh.amt(60, 210), "Kids", "School Supplies & Clothes", S2)
    for y in (2024, 2025):  # holiday gifts + travel to grandparents
        for _ in range(6):
            hh.add(D(y, 12, hh.r.randint(1, 21)), hh.pick(["Amazon.com", "Walmart", "Target", "LEGO Store", "Kohl's"]),
                   hh.amt(40, 260), "Gifts & Donations", "Gifts", hh.pick([M2, S1, S2]))
    for y in (2025, 2026):  # Halloween, birthdays
        hh.add(D(y, 10, 12), "Spirit Halloween", hh.amt(45, 90), "Shopping", "Seasonal", S2)
        hh.add(D(y, 4, 18), "Party City", hh.amt(80, 140), "Kids", "Birthday Party", S2)
        hh.add(D(y, 4, 19), "Sky Zone Trampoline Park", 389.00, "Kids", "Birthday Party", S1)

    # ---- trips / life events
    hh.add(D(2025, 4, 3), "Southwest Airlines", 1238.40, "Travel", "Airfare", M1)
    hh.add(D(2025, 7, 12), "Walt Disney World Resort", 3852.18, "Travel", "Lodging & Tickets", S1)
    for d in days(D(2025, 7, 12), D(2025, 7, 18)):
        hh.add(d, hh.pick(["Disney Dining", "Disney Springs Merchandise", "Disney Dining"]), hh.amt(60, 210),
               "Travel", "Vacation Spending", S1)
    hh.add(D(2025, 7, 12), "Enterprise Rent-A-Car", 412.75, "Travel", "Car Rental", M1)
    hh.key("H2-S09", "Travel / life event", "Disney World vacation",
           "Airfare in April, then a week of resort + park spending in July",
           "2025-04-03", "2025-07-18", "Southwest Airlines, Walt Disney World Resort, Disney Dining", "Chase ••3344 + Amex ••5520", "~6500 one-off")
    hh.add(D(2026, 2, 10), "Vrbo", 2410.00, "Travel", "Lodging", M1)
    for d in days(D(2026, 6, 20), D(2026, 6, 27)):
        hh.add(d, hh.pick(["Harris Teeter", "Outer Banks Seafood Co.", "Duck Donuts", "Kitty Hawk Kites"]),
               hh.amt(35, 160), "Travel", "Vacation Spending", M1)
    hh.add(D(2026, 3, 11), "Firestone Complete Auto Care", 1846.20, "Transportation", "Auto Repair", M2)
    hh.key("H2-S10", "Unusual spike", "Major car repair",
           "Auto repair 1,846 vs. typical car spend of fuel only",
           "2026-03-11", "2026-03-11", "Firestone Complete Auto Care", "Citi Double Cash ••7712", "1846 one-off")
    hh.add(D(2025, 11, 4), "St. Mary's Hospital Billing", 1200.00, "Healthcare", "Hospital", S1)
    hh.key("H2-S11", "Unusual spike", "ER visit bill",
           "Hospital bill far above the family's usual small pharmacy/doctor charges",
           "2025-11-04", "2025-11-04", "St. Mary's Hospital Billing", "Amex Blue Cash Preferred ••5520", "1200 one-off")
    hh.add(D(2025, 5, 17), "Lowe's", 899.00, "Home", "Appliances", M2)

    # ---- double charges
    hh.add(D(2026, 2, 14), "Costco", 247.83, "Groceries", "Warehouse Club", M1)
    hh.add(D(2026, 2, 14), "Costco", 247.83, "Groceries", "Warehouse Club", M1)
    hh.refund(D(2026, 2, 19), "Costco", 247.83, "Groceries", "Warehouse Club", M1)
    hh.key("H2-S12", "Double charge (refunded)", "Costco charged twice, refunded",
           "Duplicate same-day charge followed by matching refund 5 days later",
           "2026-02-14", "2026-02-19", "Costco", "Chase Freedom Unlimited ••3344", "0 (refunded)")
    hh.add(D(2025, 6, 7), "Target", 63.18, "Shopping", "General Merchandise", S2)
    hh.add(D(2025, 6, 7), "Target", 63.18, "Shopping", "General Merchandise", S2)
    hh.key("H2-S13", "Double charge (unresolved)", "Target charged twice",
           "Two identical same-day charges with no refund",
           "2025-06-07", "2025-06-07", "Target", "Capital One Quicksilver ••9081", "63.18")

    # ---- missed payment -> late fee + interest
    hh.key("H2-S14", "Late fee + interest", "Missed Capital One payment",
           "No payment for the July 2025 statement: 40 late fee (Aug 23) and interest (Aug 27), caught up in Sep",
           "2025-08-22", "2025-09-22", "Late Payment Fee, Interest Charge on Purchases", "Capital One Quicksilver ••9081", "~49")
    hh.key("H2-S15", "Seasonality", "Back-to-school, summer camp, holidays",
           "Kids spend spikes in Jun-Aug (camp, school shopping); gifts spike in Dec; daycare tuition steps up each Sep",
           "2024-12-01", "2026-11-30", "YMCA Summer Camp, Target, Little Sprouts Daycare", "multiple", "seasonal")
    hh.settle({S2: {(2025, 7): ("miss",)}})
    return hh


# ======================================================================
# Household 3: retired couple. 3 cards. Healthcare, insurance premiums,
# travel, forgotten legacy subscriptions.
# ======================================================================
def household_3():
    hh = Household("H3", "Retired couple", {
        "H3_BOA": ("Bank of America", "Customized Cash", "2290", "Robert", 0, 23.99),
        "H3_WF": ("Wells Fargo", "Active Cash", "6614", "Linda", 0, 24.49),
        "H3_DISC": ("Discover", "it Cash Back", "0457", "Robert", 0, 21.24),
    }, SEED + 3)
    R, L, J = "H3_BOA", "H3_WF", "H3_DISC"

    hh.trip(D(2025, 5, 6), D(2025, 5, 19))    # Italy
    hh.trip(D(2026, 10, 10), D(2026, 10, 17)) # Caribbean cruise

    # ---- insurance & health premiums
    for who in ("Robert", "Linda"):
        hh.monthly("UnitedHealthcare Medicare Supplement", lambda d: 186.00 if d < D(2026, 1, 1) else 203.00,
                   "Insurance", "Medicare Supplement", R, 1, holder=who)
        hh.monthly("SilverScript Part D Plan", lambda d: 38.40 if d.year < 2026 else 44.10,
                   "Insurance", "Prescription Plan", R, 2, holder=who)
    hh.key("H3-S01", "Price creep", "Medicare supplement premiums up 9%",
           "Two premiums (one per spouse) rise in Jan 2026: 186 -> 203 each; Part D 38.40 -> 44.10 each",
           "2026-01-01", "2026-11-30", "UnitedHealthcare Medicare Supplement, SilverScript Part D Plan", "Bank of America ••2290", "+522/yr")
    hh.monthly("Delta Dental", 46.00, "Insurance", "Dental", R, 6)
    hh.monthly("State Farm Auto", lambda d: 142.00 if d < D(2025, 9, 1) else 151.00, "Insurance", "Auto", R, 9)
    hh.yearly("State Farm Homeowners", lambda d: 2180.00 if d.year == 2025 else 2390.00, "Insurance", "Home", R, 3, 15)

    # ---- bills
    hh.monthly("Consumer Cellular", 55.00, "Bills & Utilities", "Mobile Phone", L, 14)
    hh.monthly("AT&T Internet", 75.00, "Bills & Utilities", "Internet", L, 19)
    hh.monthly("AT&T Internet", 75.00, "Bills & Utilities", "Internet", R, 19, start=D(2026, 8, 1), end=D(2026, 9, 30))
    hh.key("H3-S02", "Duplicate bill payment", "Internet bill paid on two cards",
           "AT&T billed on both Linda's and Robert's cards in Aug and Sep 2026 after an autopay change",
           "2026-08-19", "2026-09-19", "AT&T Internet", "Wells Fargo ••6614 + Bank of America ••2290", "150")
    hh.monthly("Florida Power & Light", lambda d: 120 + (95 if d.month in (6, 7, 8, 9) else 40 if d.month in (5, 10) else 0),
               "Bills & Utilities", "Electricity", L, 16, jitter=0.10)
    hh.monthly("Pinecrest Golf Club", 180.00, "Entertainment", "Golf", R, 1)
    hh.monthly("St. Jude Children's Research Hospital", 25.00, "Gifts & Donations", "Charity", L, 10)

    # ---- legacy / forgotten subscriptions
    hh.monthly("AOL Advantage Plan", 9.99, "Subscriptions", "Software", J, 23)
    hh.key("H3-S03", "Forgotten subscription", "AOL Advantage legacy plan",
           "Old 9.99/mo plan from the dial-up era still billing; no related activity",
           "2024-12-23", "2026-11-30", "AOL Advantage Plan", "Discover it ••0457", "120/yr")
    hh.yearly("Norton 360 Deluxe", lambda d: 129.99 if d.year == 2025 else 139.99, "Subscriptions", "Software", R, 10, 2)
    hh.yearly("McAfee Total Protection", 119.99, "Subscriptions", "Software", L, 2, 20)
    hh.key("H3-S04", "Overlapping services", "Two antivirus subscriptions",
           "Norton (Oct, Robert) and McAfee (Feb, Linda) both auto-renew yearly",
           "2025-02-20", "2026-10-02", "Norton 360 Deluxe, McAfee Total Protection", "Bank of America ••2290 + Wells Fargo ••6614", "~125/yr")
    hh.yearly("Reader's Digest", 44.98, "Subscriptions", "News & Magazines", L, 9, 8)
    hh.monthly("The Tampa Bay Times", lambda d: 34.00 if d < D(2025, 10, 1) else 39.00, "Subscriptions", "News & Magazines", J, 4)
    hh.monthly("SiriusXM", lambda d: 5.00 if d < D(2025, 6, 1) else 22.99, "Subscriptions", "Music", R, 25)
    hh.key("H3-S05", "Promo ended", "SiriusXM promo rate expired",
           "5.00/mo promo jumps to 22.99/mo in Jun 2025",
           "2025-06-25", "2026-11-30", "SiriusXM", "Bank of America ••2290", "+216/yr")
    hh.monthly("Amazon Prime", 14.99, "Subscriptions", "Memberships", R, 12)
    hh.yearly("Amazon Prime", 139.00, "Subscriptions", "Memberships", L, 6, 5)
    hh.key("H3-S06", "Duplicate subscription", "Amazon Prime monthly AND annual",
           "Robert pays Prime monthly (14.99) while Linda pays the annual plan (139)",
           "2024-12-12", "2026-11-30", "Amazon Prime", "Bank of America ••2290 + Wells Fargo ••6614", "180/yr")
    hh.monthly("Netflix", lambda d: 6.99 if d < D(2025, 2, 1) else 7.99, "Subscriptions", "Streaming Video", L, 28)

    # ---- everyday spending
    for d in days():
        if d in hh.away:
            continue
        we = weekend(d)
        if d.weekday() in (1, 4) and hh.p(0.9):
            hh.add(d, hh.pick(["Publix", "Publix", "Sprouts Farmers Market"]), hh.amt(55, 140), "Groceries", "Supermarket", L)
        if hh.p(0.05):
            hh.add(d, "Costco", hh.amt(110, 290), "Groceries", "Warehouse Club", R)
        if not we and hh.p(0.32):
            hh.add(d, hh.pick(["Panera Bread", "First Watch", "Cracker Barrel", "Carrabba's Italian Grill",
                               "Bonefish Grill", "Local Diner"]), hh.amt(28, 72), "Dining", "Restaurants", J)
        if we and hh.p(0.30):
            hh.add(d, hh.pick(["Columbia Restaurant", "Ocean Prime", "Carrabba's Italian Grill"]), hh.amt(60, 150),
                   "Dining", "Restaurants", J)
        if hh.p(0.17):
            hh.add(d, hh.pick(["Shell", "Wawa", "Costco Gas"]), hh.amt(35, 58), "Transportation", "Fuel", R)
        if hh.p(0.14 * holiday_shopping(d)):
            v = hh.amt(12, 85)
            hh.add(d, "Amazon.com", v, "Shopping", "Online", L)
            if hh.p(0.05):
                hh.refund(d + dt.timedelta(days=hh.r.randint(5, 18)), "Amazon.com", v, "Shopping", "Online", L)
        if we and hh.p(0.22):
            hh.add(d, hh.pick(["Home Depot", "Lowe's", "Ace Hardware", "Lukas Nursery"]), hh.amt(15, 130),
                   "Home", "Home & Garden", R)
        if hh.p(0.03):
            hh.add(d, hh.pick(["Dr. Patel Family Medicine", "Gulf Coast Cardiology", "Bay Area Dermatology"]),
                   hh.pick([20.0, 35.0, 50.0]), "Healthcare", "Doctor", L)
        if hh.p(0.025):
            hh.add(d, hh.pick(["Barnes & Noble", "Bealls", "Michaels"]), hh.amt(15, 75), "Shopping", "Hobbies & Books", L)
    # prescriptions: monthly refills
    for y, m in months():
        hh.add(D(y, m, 8), "Walgreens Pharmacy", hh.amt(32, 58), "Healthcare", "Pharmacy", L, rec=True, holder="Linda")
        hh.add(D(y, m, 21), "Walgreens Pharmacy", hh.amt(18, 44), "Healthcare", "Pharmacy", R, rec=True, holder="Robert")
        if m in (3, 9):
            hh.add(D(y, m, 12), "Coastal Smiles Dentistry", 35.00, "Healthcare", "Dental", L)
        if m == 6:
            hh.add(D(y, m, 6), hh.pick(["Visionworks", "LensCrafters"]), hh.amt(180, 340), "Healthcare", "Vision", R)
    # grandkids: birthdays + holidays
    for y in (2025, 2026):
        hh.add(D(y, 3, 2), "Target", hh.amt(60, 110), "Gifts & Donations", "Gifts", L)
        hh.add(D(y, 8, 15), "Amazon.com", hh.amt(50, 100), "Gifts & Donations", "Gifts", L)
    for y in (2024, 2025):
        for _ in range(5):
            hh.add(D(y, 12, hh.r.randint(1, 20)), hh.pick(["Macy's", "Amazon.com", "Target", "Barnes & Noble"]),
                   hh.amt(35, 160), "Gifts & Donations", "Gifts", L)
        hh.add(D(y, 12, 21), "Delta Air Lines", hh.amt(780, 940), "Travel", "Airfare", J)
    hh.add(D(2025, 4, 14), "H&R Block", 285.00, "Services", "Tax Preparation", R)
    hh.add(D(2026, 4, 10), "H&R Block", 299.00, "Services", "Tax Preparation", R)

    # ---- Italy trip: flights on Discover, spending abroad on Wells Fargo (3% foreign fee)
    hh.add(D(2025, 1, 28), "Delta Air Lines", 2642.80, "Travel", "Airfare", J)
    for d in days(D(2025, 5, 7), D(2025, 5, 18)):
        hh.foreign(d, hh.pick(["Trattoria da Mario (Florence, IT)", "Ristorante Roma (Rome, IT)",
                               "Osteria del Ponte (Venice, IT)", "Caffe Greco (Rome, IT)"]),
                   hh.amt(45, 160), "Dining", "Restaurants", L)
        if hh.p(0.5):
            hh.foreign(d, hh.pick(["Trenitalia", "Uffizi Gallery", "Vatican Museums", "Gelateria La Carraia (IT)"]),
                       hh.amt(18, 120), "Travel", "Activities", L)
    hh.foreign(D(2025, 5, 11), "Hotel Lungarno (Florence, IT)", 1388.40, "Travel", "Lodging", L)
    hh.foreign(D(2025, 5, 18), "Hotel Artemide (Rome, IT)", 1214.60, "Travel", "Lodging", L)
    hh.key("H3-S07", "Foreign transaction fees", "3% fees on Italy trip",
           "Fee row after each purchase in Italy on Wells Fargo; Discover card in wallet had no foreign fee",
           "2025-05-07", "2025-05-18", "Foreign Transaction Fee", "Wells Fargo Active Cash ••6614", "~131 one-off")
    # Caribbean cruise
    hh.add(D(2026, 3, 30), "Royal Caribbean", 4218.00, "Travel", "Cruise", J)
    hh.add(D(2026, 10, 17), "Royal Caribbean Onboard Charges", 612.35, "Travel", "Cruise", J)

    # ---- one-off events
    hh.add(D(2025, 7, 22), "Cool Breeze HVAC", 6800.00, "Home", "Repairs", J)
    hh.key("H3-S08", "Interest from carried balance", "HVAC replacement paid over 3 months",
           "6,800 purchase; balance partly carried Aug-Sep 2025, creating interest charges on a no-fee card",
           "2025-07-22", "2025-09-27", "Cool Breeze HVAC, Interest Charge on Purchases", "Discover it ••0457", "~125 interest")
    hh.add(D(2026, 2, 18), "Bright Smile Dental Implants", 3850.00, "Healthcare", "Dental", R)
    hh.key("H3-S09", "Unusual spike", "Dental implant",
           "Single healthcare charge ~100x a typical copay",
           "2026-02-18", "2026-02-18", "Bright Smile Dental Implants", "Bank of America ••2290", "3850 one-off")

    # ---- suspicious charges (card testing), disputed & refunded
    hh.add(D(2026, 6, 3), "WEB*VERIFY SVC", 1.00, "Shopping", "Online", L)
    hh.add(D(2026, 6, 3), "TECHSUPPORT-ONLINE.NET", 489.99, "Shopping", "Online", L)
    hh.refund(D(2026, 6, 17), "TECHSUPPORT-ONLINE.NET", 489.99, "Shopping", "Online", L)
    hh.key("H3-S10", "Suspicious charge", "Card-testing pattern, disputed",
           "1.00 test charge then 489.99 from unknown merchant same day; dispute credit 2 weeks later",
           "2026-06-03", "2026-06-17", "WEB*VERIFY SVC, TECHSUPPORT-ONLINE.NET", "Wells Fargo Active Cash ••6614", "0 (refunded)")
    hh.add(D(2025, 12, 19), "Publix", 132.44, "Groceries", "Supermarket", L)
    hh.add(D(2025, 12, 19), "Publix", 132.44, "Groceries", "Supermarket", L)
    hh.key("H3-S11", "Double charge (unresolved)", "Publix charged twice",
           "Two identical same-day grocery charges with no refund",
           "2025-12-19", "2025-12-19", "Publix", "Wells Fargo Active Cash ••6614", "132.44")

    hh.settle({J: {(2025, 7): ("carry", 4800.00), (2025, 8): ("carry", 2400.00)}})
    return hh


def main():
    files = {"H1": "household_1_single_professional.csv",
             "H2": "household_2_young_family.csv",
             "H3": "household_3_retired_couple.csv"}
    all_rows = []
    for build in (household_1, household_2, household_3):
        hh = build()
        all_rows += hh.write(files[hh.hid])

    with open(os.path.join(OUT, "all_households.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in all_rows:
            w.writerow({**r, "date": r["date"].isoformat(), "amount": f"{r['amount']:.2f}",
                        "is_recurring": str(r["is_recurring"]).lower()})

    with open(os.path.join(OUT, "cards.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(CARDS_TABLE[0].keys()))
        w.writeheader()
        w.writerows(CARDS_TABLE)

    with open(os.path.join(OUT, "answer_key.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=KEY_FIELDS)
        w.writeheader()
        w.writerows(ANSWER_KEY)

    # quick summary
    for hid in ("H1", "H2", "H3"):
        rows = [r for r in all_rows if r["household_id"] == hid]
        spend = sum(r["amount"] for r in rows if r["transaction_type"] != "payment")
        print(f"{hid}: {len(rows):5d} rows, net spend ${spend:,.0f} over 2 yrs (${spend/24:,.0f}/mo)")
    print(f"answer key: {len(ANSWER_KEY)} scenarios")


if __name__ == "__main__":
    main()
