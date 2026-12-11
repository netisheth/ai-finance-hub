"""Monthly family recap (ADR 0012): one printable page per month, filled from fixed templates.
No AI: every sentence below is a template with numbers dropped in."""
import pandas as pd
import streamlit as st

import ui
import yearly_recap
from data import HOUSEHOLDS
from insights import month_movers
from ui import money

v: ui.View = st.session_state.view
hh = v.hh_tx[v.hh_tx.is_spend]  # the recap is household-wide: member/card/category filters don't apply
months = sorted(hh.month.unique())[6:]  # need 6 prior months for "usual"
ui.page_header("Recap", "A printable summary written from fixed templates (no AI): one month, or the whole year in review. "
               "Household-wide, so the member, card and category filters do not apply.", v)
c = st.columns([1.2, 3, 1])
c[2].caption("Print with Ctrl/Cmd + P: the controls are hidden on paper.")
# Month = the monthly check-in (ADR 0012); Year = the year in review (ADR 0017). No custom ranges.
mode = c[1].segmented_control("Recap period", ["Month", "Year"], default="Month", key="recap_mode",
                              label_visibility="collapsed") or "Month"
if mode == "Year":
    yearly_recap.render(v, hh, c[0])
    st.stop()
m = c[0].selectbox("Month", months, index=months.index(v.focus) if v.focus in months else len(months) - 1,
                   format_func=lambda x: f"{pd.Timestamp(x):%B %Y}", label_visibility="collapsed")
m = pd.Timestamp(m)

tot = hh.groupby("month").amount.sum()
prior = tot[(tot.index < m) & (tot.index >= m - pd.DateOffset(months=6))]
usual, now = prior.median(), tot.get(m, 0.0)
cur = hh[hh.month == m]
cats = cur.groupby("category").amount.sum().sort_values(ascending=False)
movers = sorted(month_movers(hh, m, v.hh), key=lambda i: -abs(float(i.impact_label.strip("+-$").replace(",", ""))))
ups = [i for i in movers if i.impact > 0]

lines = []
para = (f"**{m:%B %Y}: {money(now)} spent** across {cur.card_label.nunique()} cards, "
        f"{abs(now / usual - 1):.0%} {'above' if now > usual else 'below'} a usual month ({money(usual)}). "
        f"{cats.index[0]} was the biggest category ({money(cats.iloc[0])}).")
if ups:
    para += f" {ups[0].title.split(' is up')[0]} rose the most ({ups[0].impact_label} vs. usual)."
lines.append(para)

st.markdown(f"## Family recap · {m:%B %Y}")
st.caption(f"{HOUSEHOLDS[v.hh]} · household-wide, written from fixed templates (no AI)")
with ui.card():
    st.markdown(para)

    st.markdown("#### Who spent what")
    ptot = hh.groupby(["cardholder", "month"]).amount.sum()
    for p in sorted(cur.cardholder.unique()):
        pc = cur[cur.cardholder == p]
        pu = ptot[p][(ptot[p].index < m) & (ptot[p].index >= m - pd.DateOffset(months=6))].median()
        top = pc.groupby("category").amount.sum().nlargest(1)
        ln = (f"- **{p}:** {money(pc.amount.sum())} on {pc.card_label.nunique()} card{'s' * (pc.card_label.nunique() > 1)}, "
              f"mostly {top.index[0]} ({money(top.iloc[0])})"
              + (f"; {abs(pc.amount.sum() / pu - 1):.0%} {'above' if pc.amount.sum() > pu else 'below'} usual." if pu else "."))
        st.markdown(ln)
        lines.append(ln)

    st.markdown("#### Subscriptions: new or changed")
    rec = hh[hh.is_recurring & (hh.transaction_type == "purchase") & (hh.category != "Fees & Interest")]
    sub_lines = []
    for (mer, card), g in rec.groupby(["merchant", "card_label"]):
        g = g.sort_values("date")
        here = g[g.month == m]
        if here.empty:
            continue
        before = g[g.month < m]
        if before.empty and g.date.min() > hh.date.min() + pd.Timedelta(days=60):
            sub_lines.append(f"- **New:** {mer}, {money(here.amount.iloc[0], True)} on {card}.")
        elif not before.empty:
            a, b = before.amount.iloc[-1], here.amount.iloc[0]
            if b - a > 1.99 and b > a * 1.05 and here.subcategory.iloc[0] not in ("Electricity", "Water", "Pharmacy"):
                sub_lines.append(f"- **Price up:** {mer}, {money(a, True)} → {money(b, True)} (+{b / a - 1:.0%}) on {card}.")
    st.markdown("\n".join(sub_lines) or "No new subscriptions or price changes this month.")
    lines += sub_lines

    st.markdown("#### Fees paid")
    fees = cur[cur.category == "Fees & Interest"]
    if fees.empty:
        st.markdown("No fees or interest this month. 👍")
        lines.append("No fees or interest this month.")
    else:
        fl = fees.groupby(["subcategory", "card_label"]).amount.agg(["sum", "size"])
        fee_lines = [f"- {s} on {cd}: {money(r['sum'], True)}" + (f" ({int(r['size'])} charges)" if r["size"] > 1 else "")
                     for (s, cd), r in fl.iterrows()]
        st.markdown("\n".join(fee_lines))
        lines += fee_lines

    st.markdown("#### Top 3 things to look at")
    ongoing = {"duplicate", "overlap", "price_up"}
    items = [i for i in ui.household_insights(v.hh) + movers
             if i.in_feed and i.id not in st.session_state.dismissed
             and (i.date.to_period("M").to_timestamp() == m
                  or (i.kind in ongoing and i.date >= m and min(hh[hh.transaction_id.isin(i.txn_ids)].date, default=m) <= m + pd.offsets.MonthEnd(0)))]
    items = sorted(items, key=lambda i: (i.severity != "attention", -i.impact))[:3]
    if not items:
        st.markdown("Nothing needs attention this month.")
    for n, i in enumerate(items, 1):
        ln = f"{n}. **{i.title}** ({i.impact_label}). {i.detail}"
        st.markdown(ln)
        lines.append(ln)

st.download_button("Download recap (Markdown)", f"# Family recap, {m:%B %Y}\n\n" + "\n\n".join(lines),
                   file_name=f"recap-{v.hh}-{m:%Y-%m}.md", mime="text/markdown")
