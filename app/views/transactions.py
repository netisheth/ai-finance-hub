"""Transactions: the evidence behind every number (journey step 6)."""
import pandas as pd
import streamlit as st

import ui
from ui import money

v: ui.View = st.session_state.view
focus = st.session_state.get("txn_focus")
ui.page_header("Transactions search", f"{ui.period_label(v)}: search and sort every charge in the selection.", v)

flag_of: dict = {}
for i in ui.household_insights(v.hh):
    if i.kind in ("review",):
        continue
    for t in i.txn_ids:
        flag_of.setdefault(t, []).append(i.kind_label)

if focus:
    rows = v.hh_tx[v.hh_tx.transaction_id.isin(focus["ids"])]
    c = st.columns([5, 1])
    c[0].info(f"**Showing:** {focus['label']} ({len(rows)} transactions). Filters above don't apply until you clear this.")
    if c[1].button("Clear", width="stretch", help="Back to the filtered view"):
        st.session_state.txn_focus = None
        st.rerun()
else:
    rows = v.spend

c = st.columns([2.2, 1, 1, 1])
q = c[0].text_input("Search", placeholder="Merchant, category or amount", label_visibility="collapsed")
flagged = c[1].toggle("Flagged only", help="Rows behind an insight: duplicates, price rises, fees, double charges...")
big = c[2].toggle("Over $200 only")
if not focus:
    pay = c[3].toggle("Include card payments", help="Payments to the card are not spending, so they are hidden by default")
    if pay:
        rng = v.hh_tx[(v.hh_tx.month >= v.start) & (v.hh_tx.month <= v.end) & ~v.hh_tx.is_spend]
        if st.session_state.f_cards:
            rng = rng[rng.card_label.isin(st.session_state.f_cards)]
        rows = pd.concat([rows, rng])

d = rows.copy()
d["Flags"] = d.transaction_id.map(lambda t: " · ".join(dict.fromkeys(flag_of.get(t, []))))
if q:
    ql = q.lower()
    d = d[d.merchant.str.lower().str.contains(ql, regex=False) | d.category.str.lower().str.contains(ql, regex=False)
          | d.subcategory.str.lower().str.contains(ql, regex=False) | d.amount.map(lambda a: f"{a:.2f}").str.contains(ql, regex=False)]
if flagged:
    d = d[d.Flags != ""]
if big:
    d = d[d.amount.abs() >= 200]
d = d.sort_values("date", ascending=False)

spend = d[d.is_spend]
m = st.columns(4)
m[0].metric("Transactions", f"{len(d):,}", border=True)
m[1].metric("Net spend", money(spend.amount.sum(), True), border=True, help="Purchases + fees + interest, minus refunds. Payments excluded.")
m[2].metric("Refunds", money(-spend[spend.amount < 0].amount.sum(), True), border=True)
m[3].metric("Flagged rows", f"{(d.Flags != '').sum():,}", border=True)

show = d[["date", "merchant", "amount", "Flags", "category", "subcategory", "card_label", "cardholder", "transaction_type", "transaction_id"]]
st.dataframe(
    show, hide_index=True, height=620,
    column_config={
        "date": st.column_config.DateColumn("Date", format="MMM D, YYYY"),
        "merchant": "Merchant",
        "amount": st.column_config.NumberColumn("Amount", format="dollar", help="Positive = money out, negative = refund or payment"),
        "category": "Category", "subcategory": "Subcategory", "card_label": "Card", "cardholder": "Member",
        "transaction_type": "Type",
        "Flags": st.column_config.TextColumn("Flags", width="medium", help="Which insight rule this row is part of"),
        "transaction_id": st.column_config.TextColumn("ID", width="small"),
    })
st.download_button("Download these rows (CSV)", show.to_csv(index=False), file_name="transactions.csv", mime="text/csv")
