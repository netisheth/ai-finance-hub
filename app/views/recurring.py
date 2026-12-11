"""Recurring and fees: find repeat and hidden costs (journey step 5). Subscription list with flags,
fees by type and month, and the card cost panel (ADR 0013, differentiators 2 and 3). Price history and
next-charge dates follow ADR 0020 (rules in recurring_calc.py). Swimlanes, price-rise dumbbells and
the fees sentence follow ADR 0024."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from recurring_calc import is_variable, next_charges, next_renewals, price_change_text, price_changes, upcoming
from ui import ACCENT, AMBER, GREY, GRID, INK, MUTED, k, money

v: ui.View = st.session_state.view
ui.page_header("Recurring and fees", "Subscriptions, bills and insurance: what repeats, on which card, what changed and what is due next.", v)
CFG = {"displayModeBar": False}
yr_start = v.end + pd.offsets.MonthEnd(0) - pd.DateOffset(years=1)

# ---------------------------------------------------------- subscription list
rec = v.all_spend[v.all_spend.is_recurring & (v.all_spend.transaction_type == "purchase")
                  & (v.all_spend.category != "Fees & Interest") & (v.all_spend.month <= v.end)]
flags: dict = {}
for i in ui.household_insights(v.hh):
    if i.kind in ("duplicate", "overlap", "price_up", "new_sub", "review"):
        label = {"duplicate": "Duplicate", "overlap": "Overlap", "new_sub": "New", "review": "Still using?"}.get(
            i.kind, "Promo ended" if i.kind_label == "Intro price ended" else "Price up")
        for m in i.merchants:
            flags.setdefault(m, []).append((label, i.title, i.impact))

rows = []
end_d = v.end + pd.offsets.MonthEnd(0)
for m, g in rec.groupby("merchant"):
    g = g.sort_values("date")
    if g.date.max() < v.start:
        continue
    gaps = g.groupby("card_label").date.apply(lambda d: d.drop_duplicates().diff().dt.days.median()).median()
    annual = pd.isna(gaps) or gaps > 200
    nxt = next_charges(g, end_d)  # one per card still billing at the end of the range
    active = bool(nxt)
    latest_card = g.card_label.iloc[-1]
    last_date = g.date.max()
    per_card_last = g.groupby("card_label").amount.last()
    current = per_card_last.sum() if not annual else g[g.date > end_d - pd.DateOffset(years=1)].amount.sum()
    fl = flags.get(m, [])
    rows.append({
        "Flags": " · ".join(dict.fromkeys(f[0] for f in fl)),
        "Merchant": m,
        "Type": g.subcategory.iloc[-1],
        "_cat": g.category.iloc[-1],
        "Cadence": "Annual" if annual else "Monthly",
        "Amount": current if active else g.amount.iloc[-1],
        "Per year": g[g.date > yr_start].amount.sum(),
        "Price change": price_change_text(g),
        "Price history": g[g.card_label == latest_card].amount.tolist(),  # every charge, not monthly totals
        "Card": ", ".join(per_card_last.index),
        "Who": ", ".join(sorted(g.cardholder.unique())),
        "Last charge": last_date,
        "Next charge": min(n.date for n in nxt) if active else pd.NaT,
        "Status": "Active" if active else "Ended",
        "Why flagged": " | ".join(dict.fromkeys(f[1] for f in fl)),
        "_ids": g.transaction_id.tolist(),
    })
subs = pd.DataFrame(rows)
if subs.empty:
    st.info("No recurring charges match these filters.")
    st.stop()
subs = subs.sort_values(["Status", "Flags", "Per year"], ascending=[True, True, False],
                        key=lambda c: c.eq("") if c.name == "Flags" else c)

act = subs[subs.Status == "Active"]
t = st.columns(3)
ui.tile(t[0], "Active recurring charges", f"{len(act)}",
        f"{(act.Cadence == 'Monthly').sum()} monthly, {(act.Cadence == 'Annual').sum()} annual",
        help="Subscriptions, bills, premiums, tuition and refills that are still charging.")
ui.tile(t[1], "Paid in the last 12 months", money(act["Per year"].sum()),
        f"{money(act['Per year'].sum() / 12)} a month on average",
        help=f"Actual recurring charges {yr_start + pd.Timedelta(days=1):%b %Y}-{v.end:%b %Y}, including annual plans.")
nflag = (subs.Flags != "").sum()
ui.tile(t[2], "Flagged to check", f"{nflag}", "duplicates, overlaps, price rises, new or unchanged plans",
        tone="up" if nflag else None, help="Each flag comes from a simple rule; the table's 'Why flagged' column says which.")

# ------------------------------------------------------------ subscriptions, month by month
# ADR 0024 drew lanes; ADR 0027 replaces them with a month-by-month dot grid (Neti, Dec 11).
ss = st.session_state
ss.setdefault("sub_pick", None)
if ss.sub_pick not in set(subs.Merchant):
    ss.sub_pick = None
# Card colours avoid orange and teal, which mean "up" and "down" everywhere else (ADR 0023).
CARD_COLORS = ui.CARD_COLORS
card_col = {c: CARD_COLORS[i % len(CARD_COLORS)] for i, c in enumerate(v.cards.card_label)}
from ui import DOWN, UP
GROUP_ORDER = {"Subscriptions": 0, "Bills & Utilities": 1, "Insurance": 2}
GROUP_NAME = {0: "Subscriptions", 1: "Bills and utilities", 2: "Insurance", 3: "Kids, care and other"}
first_d = v.hh_tx.date.min()


def _pick_sub(m: str):
    ss.sub_pick = None if ss.sub_pick == m else m


lanes = subs.assign(_g=subs._cat.map(GROUP_ORDER).fillna(3)).sort_values(["_g", "Per year"],
                                                                           ascending=[True, False])
# Month-by-month dot grid (ADR 0027, Neti's pick "1B"): one row per merchant, one column per month, a dot
# for each charge coloured by card. Two dots in a month = billed on two cards; a square = an annual
# charge; an orange ring = the price went up that month, with the old and new price in the hover.
months = pd.period_range(first_d.to_period("M"), end_d.to_period("M"), freq="M")
mpos = {m: i for i, m in enumerate(months)}
with ui.card():
    st.markdown("### Every subscription and bill, month by month")
    st.caption("A dot for each month a plan charged, coloured by card. Two small dots = billed on two cards that "
               "month; a square = an annual charge; an empty cell = no charge; an orange ring = the price went up "
               "(**hover** it for how much). The note on the right says why a plan is flagged. **Click a dot** for "
               "the plan's price history and next charge.")
    fig = go.Figure()
    labels, y_of, notes = [], {}, []
    yy, last_g = 0, None
    for m_, fl_, st_, py_, g_ in zip(lanes.Merchant, lanes.Flags, lanes.Status, lanes["Per year"], lanes._g):
        if g_ != last_g:
            if last_g is not None:
                fig.add_hline(y=yy - 0.5, line=dict(color="#e3e7ee", width=1))
            labels.append(f"<b>{GROUP_NAME[int(g_)].upper()}</b>")
            yy += 1
            last_g = g_
        y_of[m_] = yy
        labels.append(f"{m_} · {k(py_) + '/yr' if st_ == 'Active' else 'ended'}")
        notes.append((yy, fl_ if fl_ else ("Ended" if st_ != "Active" else "")))
        yy += 1
    # one marker trace per card (legend), plus one ring trace for price rises
    pts = {c: dict(x=[], y=[], sym=[], size=[], cd=[]) for c in v.cards.card_label}
    ring = dict(x=[], y=[], cd=[])
    for m, g in rec.groupby("merchant"):
        if m not in y_of:
            continue
        g = g.sort_values("date")
        var = is_variable(g)
        chg = {} if var else {(c_.card, c_.date): c_ for c_ in price_changes(g)}
        ann = g.groupby("card_label").date.apply(lambda d: d.drop_duplicates().diff().dt.days.median())
        per_year = 1 if (ann.dropna() > 200).all() and len(ann.dropna()) else 12
        g = g.assign(_m=g.date.dt.to_period("M"))
        for mo, gm in g.groupby("_m"):
            if mo not in mpos:
                continue
            n_c = gm.card_label.nunique()
            for j, (card, gc) in enumerate(gm.groupby("card_label", sort=False)):
                r_ = gc.iloc[-1]
                off = 0 if n_c == 1 else (-0.2 if j == 0 else 0.2)
                annual_c = pd.notna(ann.get(card)) and ann.get(card) > 200 or (pd.isna(ann.get(card)) and per_year == 1)
                c_ = chg.get((card, r_.date))
                tip = f"{money(r_.amount, True)} on {card}"
                if var:
                    tip += "<br><i>usage-based: the amount varies</i>"
                if c_ is not None:
                    up_ = c_.new > c_.old
                    tip += (f"<br><b style='color:{UP if up_ else DOWN}'>Price {'up' if up_ else 'down'}: "
                            f"{money(c_.old, True)} → {money(c_.new, True)} "
                            f"({'+' if up_ else '−'}{money(abs(c_.new - c_.old), True)}, "
                            f"{'+' if up_ else '−'}{money(abs(c_.new - c_.old) * per_year)} a year)</b>")
                    if up_:
                        ring["x"].append(mpos[mo]); ring["y"].append(y_of[m] + off)
                        ring["cd"].append([m, card, f"{mo:%b %Y}", tip])
                d = pts.setdefault(card, dict(x=[], y=[], sym=[], size=[], cd=[]))
                d["x"].append(mpos[mo]); d["y"].append(y_of[m] + off)
                d["sym"].append("square" if annual_c else "circle")
                d["size"].append((11 if annual_c else 10) if n_c == 1 else 7)
                d["cd"].append([m, card, f"{mo:%b %Y}", tip])
    for card, d in pts.items():
        if not d["x"]:
            continue
        col = card_col.get(card, GREY)
        fig.add_scatter(x=[None], y=[None], mode="markers", name=card, marker=dict(size=10, color=col))  # legend
        fig.add_scatter(x=d["x"], y=d["y"], mode="markers", name=card, showlegend=False,
                        marker=dict(symbol=d["sym"], size=d["size"], color=col, line=dict(color="white", width=1)),
                        customdata=d["cd"],
                        hovertemplate="<b>%{customdata[0]}</b> · %{customdata[2]}<br>%{customdata[3]}"
                                      "<br><i>Click for its price history</i><extra></extra>")
    if ring["x"]:
        fig.add_scatter(x=[None], y=[None], mode="markers", name="Square = annual charge",
                        marker=dict(symbol="square", size=10, color=GREY))
        fig.add_scatter(x=ring["x"], y=ring["y"], mode="markers", name="Price went up",
                        marker=dict(symbol="circle-open", size=17, color=UP, line=dict(width=2.2)),
                        customdata=ring["cd"],
                        hovertemplate="<b>%{customdata[0]}</b> · %{customdata[2]}<br>%{customdata[3]}<extra></extra>")
    for y_, note in notes:
        if note:
            fig.add_annotation(x=1.01, xref="paper", y=y_, text=note, xanchor="left", showarrow=False,
                               font=dict(size=11, color=UP if ("Price" in note or "Promo" in note) else
                                         (AMBER if ("Duplicate" in note or "Overlap" in note) else MUTED)))
    if ss.sub_pick in y_of:
        fig.add_hrect(y0=y_of[ss.sub_pick] - 0.45, y1=y_of[ss.sub_pick] + 0.45, fillcolor=ACCENT, opacity=0.1,
                      line_width=0, layer="below")
    if v.start.to_period("M") in mpos:
        fig.add_vrect(x0=mpos[v.start.to_period("M")] - 0.5, x1=len(months) - 0.5, fillcolor="#eef3fb", opacity=1,
                      line_width=0, layer="below")
    for m_, i in mpos.items():
        if m_.month == 1:
            fig.add_vline(x=i - 0.5, line=dict(color="#d0d5dd", width=1))
    ui.base_layout(fig, height=80 + 25 * len(labels), showlegend=True,
                   legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0, font=dict(size=11), title=None))
    fig.update_layout(margin=dict(l=8, r=190, t=30, b=8), hoverlabel=dict(align="left"))
    fig.update_yaxes(tickvals=list(range(len(labels))), ticktext=labels, autorange="reversed", showgrid=False,
                     ticks="", tickfont=dict(size=12, color=INK), range=[len(labels) - 0.4, -0.6], zeroline=False)
    fig.update_xaxes(tickvals=list(range(len(months))), range=[-0.6, len(months) - 0.4], showgrid=True,
                     gridcolor="#f2f4f7", zeroline=False, tickfont=dict(size=10, color=MUTED),
                     ticktext=[f"{m_.month}<br><b>{m_:%Y}</b>" if (m_.month == 1 or i == 0) else f"{m_.month}"
                               for i, m_ in enumerate(months)])

    def _on_lane(key):
        pts_ = st.session_state[key].selection.points
        if pts_ and pts_[0].get("customdata"):
            _pick_sub(pts_[0]["customdata"][0])

    lk = ui.sel_key("swim") + f"|{ss.sub_pick}"
    st.plotly_chart(fig, theme=None, key=lk, on_select=lambda: _on_lane(lk), selection_mode="points", config=CFG)

    # ---- detail for the picked subscription: opens right under the lanes (ADR 0020 panel, moved here)
    if ss.sub_pick:
        r = subs[subs.Merchant == ss.sub_pick].iloc[0]
        g = rec[rec.merchant == r.Merchant].sort_values("date")
        ch = price_changes(g)
        nxt = next_charges(g, end_d)
        st.divider()
        hd = st.columns([4, 1.1, 0.9])
        hd[0].markdown(f"#### {r.Merchant}: price history")
        if hd[1].button("Show me", icon=":material/arrow_forward:", type="primary", width="stretch",
                        help="Open Explore with every charge from this merchant highlighted"):
            ui.show_me(f"{r.Merchant}, all charges", r._ids)
            st.switch_page(ui.PAGES["explore"])
        hd[2].button("Close", icon=":material/close:", width="stretch", on_click=_pick_sub, args=(r.Merchant,))
        var = is_variable(g)
        summary = ("Usage-based bill: the amount moves every month, so no price changes are marked. "
                   if var else
                   (f"{len(ch)} price change{'s' if len(ch) != 1 else ''}: "
                    + "; ".join(f"{c.label()}" + (f" on {c.card}" if g.card_label.nunique() > 1 else "") for c in ch) + ". "
                    if ch else "The price has not changed. "))
        summary += (" Next charge (est.): " + ", ".join(f"{money(n.amount, True)} on {n.date:%b %-d, %Y}"
                                                       + (f" ({n.card})" if len(nxt) > 1 else "") for n in sorted(nxt, key=lambda n: n.date)) + "."
                    if nxt else " No next charge: this plan has stopped.")
        if r["Why flagged"]:
            summary += f" Flagged: {r['Why flagged']}."
        hd[0].caption(summary)
        fig = go.Figure()
        for card, c in g.groupby("card_label", sort=False):
            col = card_col.get(card, INK)
            fig.add_scatter(x=c.date, y=c.amount, mode="lines+markers", name=card,
                            line=dict(color=col, width=2, shape="spline" if var else "hv"), marker=dict(size=6, color=col),
                            hovertemplate=f"<b>{card}</b><br>%{{x|%b %-d, %Y}}: $%{{y:,.2f}}<extra></extra>")
            for n in nxt:
                if n.card == card:
                    fig.add_scatter(x=[c.date.iloc[-1], n.date], y=[c.amount.iloc[-1], n.amount], mode="lines+markers",
                                    line=dict(color=col, width=1.5, dash="dot", shape="hv"),
                                    marker=dict(size=[0, 9], color="white", line=dict(color=col, width=2)), showlegend=False,
                                    hovertemplate="<b>Next charge (est.)</b><br>%{x|%b %-d, %Y}: $%{y:,.2f}<extra></extra>")
        for c in ch:
            up_ = c.new > c.old
            fig.add_annotation(x=c.date, y=c.new, text=f"{'+' if up_ else '−'}${abs(c.new - c.old):,.2f}",
                               showarrow=True, arrowhead=0, ay=-26, ax=0,
                               font=dict(size=11, color=UP if up_ else DOWN), arrowcolor=GREY)
        ui.base_layout(fig, height=250, showlegend=g.card_label.nunique() > 1,
                       legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(size=11)))
        fig.update_layout(margin=dict(l=8, r=8, t=34, b=8))
        fig.update_yaxes(tickprefix="$", tickformat=",.2f" if g.amount.max() < 100 else ",.0f", rangemode="tozero")
        fig.update_xaxes(tickformat="%b<br>%Y", dtick="M2")
        st.plotly_chart(fig, theme=None, config=CFG)

# --------------------------------------------------- price rises (dumbbell) + coming up
# Dumbbell: what each plan cost before its rises and what it costs now, sorted by dollars a year.
rises = []
for r in subs[subs.Status == "Active"].itertuples():
    g = rec[rec.merchant == r.Merchant].sort_values("date")
    if is_variable(g):
        continue
    for card, c in g.groupby("card_label"):
        ups_ = [x for x in price_changes(c) if x.new > x.old]
        if not ups_ or card not in set(x.card for x in next_charges(c, end_d)):
            continue
        old, new = ups_[0].old, c.amount.iloc[-1]
        if new <= old:
            continue
        mult = 1 if r.Cadence == "Annual" else 12
        rises.append({"m": r.Merchant, "card": card, "old": old, "new": new, "yr": (new - old) * mult,
                      "since": ups_[0].date, "n": len(ups_), "cad": "a year" if mult == 1 else "a month"})
rises = sorted(rises, key=lambda x: -x["yr"])
row2 = st.columns([1, 1], gap="medium")
with row2[0]:
    with ui.card():
        tot_r = sum(x["yr"] for x in rises)
        st.markdown(f"### Price rises: {money(tot_r)} a year more" if rises else "### Price rises")
        if not rises:
            st.caption("No active plan has gone up in price.")
        else:
            st.caption("Grey = the price before its first rise, orange = the price now; label = the extra it costs a year. "
                       "Worth a call to ask for the old rate. **Click a row** to open it in the grid above.")
            fig = go.Figure()
            ylab = [f"{x['m']}" + (f" ({x['card'].split(' ••')[-1]})" if sum(y['m'] == x['m'] for y in rises) > 1 else "")
                    for x in rises]
            for lab, x in zip(ylab, rises):
                fig.add_scatter(x=[x["old"], x["new"]], y=[lab, lab], mode="lines", line=dict(color=GREY, width=3),
                                hoverinfo="skip", showlegend=False)
            fig.add_scatter(x=[x["old"] for x in rises], y=ylab, mode="markers", showlegend=False,
                            marker=dict(size=10, color="white", line=dict(color=MUTED, width=2)),
                            customdata=[[x["m"]] for x in rises],
                            hovertemplate="<b>%{y}</b><br>Before: $%{x:,.2f}<extra></extra>")
            fig.add_scatter(x=[x["new"] for x in rises], y=ylab, mode="markers+text", showlegend=False,
                            marker=dict(size=11, color=UP), textposition="middle right",
                            text=[f"  +{money(x['yr'])}/yr" for x in rises], textfont=dict(size=11, color=UP),
                            customdata=[[x["m"]] for x in rises],
                            hovertemplate=[f"<b>{x['m']}</b><br>${x['old']:,.2f} → ${x['new']:,.2f} {x['cad']} "
                                           f"({x['n']} rise{'s' * (x['n'] > 1)} since {x['since']:%b %Y})<br>{x['card']}"
                                           "<br><i>Click to open it above</i><extra></extra>" for x in rises])
            ui.base_layout(fig, height=50 + 34 * len(rises))
            fig.update_xaxes(type="log", showgrid=True, gridcolor=GRID,
                             tickvals=[10, 30, 100, 300, 1000, 3000],
                             ticktext=["$10", "$30", "$100", "$300", "$1k", "$3k"],
                             range=[__import__("math").log10(min(x["old"] for x in rises) * 0.7),
                                    __import__("math").log10(max(x["new"] for x in rises) * 6)])
            fig.update_yaxes(autorange="reversed", showgrid=False, ticks="")

            def _on_rise(key):
                pts = st.session_state[key].selection.points
                if pts and pts[0].get("customdata"):
                    _pick_sub(pts[0]["customdata"][0])

            dk = ui.sel_key("rises") + f"|{ss.sub_pick}"
            st.plotly_chart(fig, theme=None, key=dk, on_select=lambda: _on_rise(dk), selection_mode="points",
                            config=CFG)
            st.caption("Log scale, so a $12 plan and a $1,500 one both read clearly.")

# ------------------------------------------------------- coming up next (ADR 0020)
up = upcoming(rec[rec.month <= v.end], end_d)
ren = next_renewals(rec[rec.month <= v.end], end_d)
win = f"{end_d + pd.Timedelta(days=1):%b %-d}-{end_d + pd.Timedelta(days=30):%b %-d, %Y}"
with row2[1]:
    with ui.card():
        st.markdown(f"### Coming up: {money(up.amount.sum()) if len(up) else '$0'} in the next 30 days")
        var_n = int(up.variable.sum()) if len(up) else 0
        st.caption(f"{win}: {len(up)} expected charges" + (f", {var_n} usage-based (estimated)" if var_n else "")
                   + ". The days run clockwise from the top; each bubble is one charge (bigger = more), coloured by card, "
                   "with an amber ring for an annual renewal. **Click a bubble** for that plan's price history.")
        if up.empty:
            st.info("No recurring charges expected in this window.")
        else:
            # Bill clock (ADR 0027, Neti's pick "2D"): the next 30 days run clockwise from the top; each
            # bubble is one charge, its area the amount and its colour the card. Charges on the same day
            # stack inward. A click opens the plan's price history above.
            d0 = end_d + pd.Timedelta(days=1)
            up = up.assign(day=(up.date - d0).dt.days + 1).sort_values(["day", "amount"], ascending=[True, False])
            up["r"] = 0.8
            for dd, gd in up.groupby("day"):
                rr, prev = 0.8, None
                for ix, a in zip(gd.index, gd.amount):
                    if prev is not None:
                        rr -= 0.05 + 0.11 * (prev ** 0.5 + a ** 0.5) / (up.amount.max() ** 0.5)
                    up.loc[ix, "r"] = rr
                    prev = a
            theta = (up.day - 1) / 30 * 360
            sref = 2.0 * up.amount.max() / (40 ** 2)
            cc = st.columns([1.2, 1], vertical_alignment="center")
            with cc[0]:
                fig = go.Figure()
                fig.add_scatterpolar(r=[0.8] * 61, theta=[i * 6 for i in range(61)], mode="lines", hoverinfo="skip",
                                     line=dict(color="#e6e9ee", width=10), showlegend=False)
                for card, gcard in up.groupby("card", sort=False):
                    col = card_col.get(card, GREY)
                    th = (gcard.day - 1) / 30 * 360
                    fig.add_scatterpolar(
                        r=gcard.r, theta=th, mode="markers", name=card, showlegend=False,
                        marker=dict(size=gcard.amount, sizemode="area", sizeref=sref, sizemin=5, color=col, opacity=0.9,
                                    line=dict(color=[AMBER if a_ else "white" for a_ in gcard.annual],
                                              width=[3 if a_ else 1.5 for a_ in gcard.annual])),
                        customdata=[[m_, c_, f"{d_:%a %b %-d}", money(a_, True) + (" (estimate, usage-based)" if va else "")
                                     + (" · annual renewal" if an else "")]
                                    for m_, c_, d_, a_, va, an in zip(gcard.merchant, gcard.card, gcard.date,
                                                                      gcard.amount, gcard.variable, gcard.annual)],
                        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[2]}: %{customdata[3]}"
                                      "<br>%{customdata[1]}<extra></extra>")
                ticks = [1, 6, 11, 16, 21, 26]
                fig.update_layout(
                    height=380, margin=dict(l=30, r=30, t=26, b=26), paper_bgcolor="white", showlegend=False,
                    font=dict(family=ui.FONT, color=INK),
                    polar=dict(bgcolor="white", hole=0.0,
                               radialaxis=dict(visible=False, range=[0, 1.08]),
                               angularaxis=dict(direction="clockwise", rotation=90, showgrid=False, showline=False,
                                                ticks="", tickvals=[(x - 1) / 30 * 360 for x in ticks],
                                                ticktext=[f"{d0 + pd.Timedelta(days=x - 1):%b %-d}" for x in ticks],
                                                tickfont=dict(size=11, color=MUTED))))
                fig.add_annotation(x=0.5, y=0.54, xref="paper", yref="paper", showarrow=False,
                                   text=f"<b>{money(up.amount.sum())}</b>", font=dict(size=26, color=INK))
                fig.add_annotation(x=0.5, y=0.44, xref="paper", yref="paper", showarrow=False,
                                   text=f"due · {len(up)} charges", font=dict(size=12, color=MUTED))

                def _on_clock(key):
                    p_ = st.session_state[key].selection.points
                    if p_ and p_[0].get("customdata"):
                        _pick_sub(p_[0]["customdata"][0])

                ck = ui.sel_key("clock") + f"|{ss.sub_pick}"
                st.plotly_chart(fig, theme=None, key=ck, on_select=lambda: _on_clock(ck), selection_mode="points",
                                config=CFG)
            with cc[1]:
                # Every expected charge, by date, in a scrolling list (Neti, Dec 11: "+11 smaller" hid them).
                wk1 = up[up.day <= 7].amount.sum()
                st.markdown(f"<div class='sb-head' style='margin-top:0'>All {len(up)} charges, by date</div>"
                            f"<div style='font-size:.82rem;color:{MUTED};margin-bottom:4px'><b style='color:{INK}'>"
                            f"{money(wk1)}</b> lands in the first week</div>", unsafe_allow_html=True)
                with st.container(height=300, border=False):
                    st.markdown("".join(
                        f"<div style='display:flex;gap:8px;align-items:center;border-bottom:1px solid #edf0f4;"
                        f"padding:6px 2px;font-size:.86rem' title='{r_.card}'><span style='width:9px;height:9px;"
                        f"border-radius:50%;flex:none;background:{card_col.get(r_.card, GREY)};"
                        f"{'box-shadow:0 0 0 2px ' + AMBER if r_.annual else ''}'></span>"
                        f"<span style='color:{MUTED};width:44px;flex:none'>{r_.date:%b %-d}</span>"
                        f"<span style='overflow:hidden;text-overflow:ellipsis;white-space:nowrap'>{r_.merchant}</span>"
                        f"<b style='margin-left:auto;font-variant-numeric:tabular-nums;padding-right:4px'>"
                        f"{'~' if r_.variable else ''}{money(r_.amount, r_.amount < 100)}</b></div>"
                        for r_ in up.sort_values(["date", "amount"], ascending=[True, False]).itertuples()),
                        unsafe_allow_html=True)
        if len(ren):
            lines = [f"{'⚑ ' if r.date <= end_d + pd.Timedelta(days=14) else ''}**{r.merchant}** {money(r.amount)}, "
                     f"{r.date:%b %-d, %Y}" for r in ren.itertuples()]
            st.caption("Next annual renewals (⚑ = within 14 days, time to decide):  \n" + "  \n".join(lines))

# --------------------------------------------------------------- subscription table
FLAG_TYPES = ["Price up", "Promo ended", "Duplicate", "Overlap", "New", "Still using?"]


def _on_table():
    rows_ = st.session_state.get(f"subs_tbl|{ss.sub_pick}|{ss.get('sub_flags')}")
    if rows_ and rows_.selection.rows:
        _pick_sub(ss._subs_shown.iloc[rows_.selection.rows[0]].Merchant)


with ui.card():
    st.markdown("### Subscriptions and bills")
    st.caption("The detail list, flagged items first. Pick one or more flag types to narrow it down. "
               "'Price history' = every charge on the latest card. **Select a row** to open it in the grid above.")
    have = [f for f in FLAG_TYPES if subs.Flags.str.contains(f, regex=False).any()]
    counts = {f: int(subs.Flags.str.contains(f, regex=False).sum()) for f in have}
    extra = ["Not flagged"] if (subs.Flags == "").any() else []
    if (subs.Status != "Active").any():
        extra.append("Ended")
    opts = have + extra
    cnt = counts | {"Not flagged": int((subs.Flags == "").sum()), "Ended": int((subs.Status != "Active").sum())}
    picked_f = st.pills("Flag", opts, selection_mode="multi", key="sub_flags", label_visibility="collapsed",
                        format_func=lambda f: f"{f} ({cnt[f]})") or []
    shown = subs
    if picked_f:
        mask = pd.Series(False, index=subs.index)
        for f in picked_f:
            if f == "Not flagged":
                mask |= subs.Flags == ""
            elif f == "Ended":
                mask |= subs.Status != "Active"
            else:
                mask |= subs.Flags.str.contains(f, regex=False)
        shown = subs[mask]
    ss._subs_shown = shown
    if picked_f:
        st.caption(f"{len(shown)} of {len(subs)} plans · {money(shown['Per year'].sum())} a year")
    st.dataframe(
        shown[["Flags", "Merchant", "Why flagged", "Amount", "Per year", "Price change", "Price history", "Cadence", "Type",
               "Card", "Who", "Last charge", "Next charge", "Status"]], hide_index=True, on_select=_on_table,
        selection_mode="single-row", key=f"subs_tbl|{ss.sub_pick}|{ss.get('sub_flags')}",
        height=min(640, 38 + 35 * max(len(shown), 1)),
        column_config={
            "Flags": st.column_config.TextColumn(width="medium", help="Duplicate, Overlap, Price up, Promo ended, New, Still using?"),
            "Amount": st.column_config.NumberColumn("Current", format="dollar", help="Latest charge (sum across cards); annual plans show the yearly price"),
            "Per year": st.column_config.NumberColumn(format="dollar", help="Charged in the last 12 months"),
            "Price change": st.column_config.TextColumn(width="medium",
                                                        help="Latest change in the charged price (50¢ or more, either way); "
                                                             "usage-based bills show their range"),
            "Price history": st.column_config.LineChartColumn(width="small", y_min=0),
            "Last charge": st.column_config.DateColumn(format="MMM D, YYYY"),
            "Next charge": st.column_config.DateColumn("Next (est.)", format="MMM D, YYYY",
                                                       help="From the plan's own billing day and cadence (monthly or annual). "
                                                            "Blank once a plan has stopped."),
            "Why flagged": st.column_config.TextColumn(width="large"),
        })

left, right = st.columns([1, 1.4], gap="medium")

# -------------------------------------------------------------- fees (ADR 0027)
# Fees are a handful of one-off charges (an annual fee, now and then a late fee or interest), so a
# month-by-month bar chart was mostly empty (Neti, Dec 11). A headline and the fees themselves, as a
# short list with date, type and card, say it all; the card table beside it gives the yearly picture.
fees = v.all_spend[(v.all_spend.category == "Fees & Interest")]
fr = fees[(fees.month >= v.start) & (fees.month <= v.end)]
TYPES = {"Annual Fee": ACCENT, "Late Fee": "#d93f3f", "Interest": UP, "Foreign Transaction Fee": "#7c3aed"}
with left:
    with ui.card():
        tot_f = fr.amount.sum()
        if fr.empty:
            st.markdown("### Fees and interest: none")
            st.caption(f"No fees or interest {v.start:%b %Y}-{v.end:%b %Y}. 👍")
        else:
            st.markdown(f"### Fees and interest: {money(tot_f, True)}")
            byt = fr.groupby("subcategory").amount.agg(["sum", "count"]).sort_values("sum", ascending=False)
            parts = [f"{money(r_['sum'], True)} {t_.lower().replace('foreign transaction fee', 'foreign fees')}"
                     + (f" ({int(r_['count'])} charges)" if r_["count"] > 1 else "") for t_, r_ in byt.iterrows()]
            avoid = fr[fr.subcategory.isin(["Late Fee", "Interest", "Foreign Transaction Fee"])].amount.sum()
            st.caption(f"{v.start:%b %Y}-{v.end:%b %Y}: " + ", ".join(parts) + ". "
                       + (f"**{money(avoid, True)} of it was avoidable** (late fees, interest, foreign fees)."
                          if avoid > 0 else "All of it is annual fees, which come with the card. Nothing avoidable."))
            # one bar per type, so the split reads at a glance
            bar = "".join(f"<span title='{t_}: {money(r_['sum'], True)}' style='display:inline-block;height:10px;"
                          f"width:{r_['sum'] / tot_f * 100:.2f}%;background:{TYPES.get(t_, GREY)}'></span>"
                          for t_, r_ in byt.iterrows())
            key_ = " ".join(f"<span style='font-size:.8rem;color:{MUTED};margin-right:10px'><span style='display:"
                            f"inline-block;width:8px;height:8px;border-radius:2px;background:{TYPES.get(t_, GREY)};"
                            f"margin-right:4px'></span>{t_}</span>" for t_ in byt.index)
            if len(byt) > 1:
                st.markdown(f"<div style='border-radius:6px;overflow:hidden;display:flex;margin:4px 0 6px'>{bar}</div>"
                            f"{key_}", unsafe_allow_html=True)
            lst = fr.sort_values("date", ascending=False)
            box = st.container(height=240, border=False) if len(lst) > 6 else st.container(border=False)
            box.markdown("".join(
                f"<div style='display:flex;gap:10px;align-items:center;border-bottom:1px solid #edf0f4;padding:7px 2px;"
                f"font-size:.86rem'><span style='width:8px;height:8px;border-radius:2px;flex:none;"
                f"background:{TYPES.get(r_.subcategory, GREY)}'></span><span style='color:{MUTED};width:86px;flex:none'>"
                f"{r_.date:%b %-d, %Y}</span><span style='flex:1;min-width:0'><b>{r_.subcategory}</b><br>"
                f"<span style='color:{MUTED}'>{r_.card_label}</span></span><b style='font-variant-numeric:tabular-nums'>"
                f"{money(r_.amount, True)}</b></div>" for r_ in lst.itertuples()), unsafe_allow_html=True)

# ------------------------------------------------------------ card cost panel
with right:
    with ui.card():
        st.markdown("### What each card really costs")
        st.caption(f"Fees and interest charged per card, {v.start:%b %Y}-{v.end:%b %Y}, with each card's terms. Sorted by cost.")
        in_rng = (v.hh_tx.month >= v.start) & (v.hh_tx.month <= v.end)
        f12 = v.hh_tx[(v.hh_tx.category == "Fees & Interest") & in_rng]
        piv = f12.pivot_table(index="card_label", columns="subcategory", values="amount", aggfunc="sum", fill_value=0)
        cc = v.cards.set_index("card_label")
        if st.session_state.f_cards:
            cc = cc.loc[[c for c in cc.index if c in st.session_state.f_cards]]
        out = pd.DataFrame({
            "Holder": cc.cardholder,
            "Annual fee": piv.get("Annual Fee", pd.Series(dtype=float)).reindex(cc.index, fill_value=0),
            "Interest": piv.get("Interest", pd.Series(dtype=float)).reindex(cc.index, fill_value=0),
            "Late fees": piv.get("Late Fee", pd.Series(dtype=float)).reindex(cc.index, fill_value=0),
            "Foreign fees": piv.get("Foreign Transaction Fee", pd.Series(dtype=float)).reindex(cc.index, fill_value=0),
        })
        out["Total"] = out[["Annual fee", "Interest", "Late fees", "Foreign fees"]].sum(axis=1)
        out["Foreign fee %"] = cc.foreign_txn_fee_pct
        out["APR %"] = cc.purchase_apr_pct
        spend12 = v.hh_tx[v.hh_tx.is_spend & in_rng
                          & (v.hh_tx.category != "Fees & Interest")].groupby("card_label").amount.sum()
        out["Spend"] = spend12.reindex(cc.index, fill_value=0)
        out = out.sort_values("Total", ascending=False).rename_axis("Card").reset_index()
        money_col = st.column_config.NumberColumn(format="dollar")
        st.dataframe(out, hide_index=True, column_config={c: money_col for c in ["Annual fee", "Interest", "Late fees", "Foreign fees", "Total", "Spend"]}
                     | {"Foreign fee %": st.column_config.NumberColumn("Foreign fee", format="%.1f%%"),
                        "APR %": st.column_config.NumberColumn("APR", format="%.2f%%"),
                        "Spend": st.column_config.NumberColumn("Card spend", format="dollar",
                                                               help="Purchases on the card, for scale")})
        nofx = cc[cc.foreign_txn_fee_pct == 0].index.tolist()
        tips = []
        if nofx:
            tips.append(f"No foreign fee: **{', '.join(nofx)}**. Take it abroad.")
        worst = out[out.Total > 0]
        if len(worst):
            w = worst.Card.iloc[0]
            tips.append(f"Most expensive card: **{w}**, {money(worst.Total.iloc[0], True)} in fees and interest.")
        st.caption(" ".join(tips))
