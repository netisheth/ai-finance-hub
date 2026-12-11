"""Explore: when, what, who and which card, with the rows always underneath (ADR 0021, 0023).

One rule for clicks: every click changes the selection (shown in the sidebar), and the
transaction panel at the bottom always shows the rows behind what is on screen. A chart never
filters itself: it keeps all of its values visible and highlights the picked ones.
"""
import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.colors import hex_to_rgb

import ui
from ui import ACCENT, GREY, GREY_LIGHT, INK, MUTED, k, money

v: ui.View = st.session_state.view
ss = st.session_state
CFG = {"displayModeBar": False}
from ui import DOWN, GRID, SLATE, UP
from recurring_calc import is_variable, price_changes
if ss.get("drill") and ss.f_cats != [ss.drill]:
    ss.drill = None


def rgba(c: str, a: float) -> str:
    r, g, b = hex_to_rgb(c)
    return f"rgba({r},{g},{b},{a})"


def _undrill():
    ss.drill, ss.f_merch = None, []


def _clear_hl():
    ss.hl = None


ui.page_header("Explore", f"{ui.period_label(v)}: when, on what, by whom, and the charges behind it. Every click narrows the selection.", v)

# ------------------------------------------------------------ when: time brush
with ui.card():
    st.markdown("### When: click a month, or drag across months, to set the period")
    st.caption("Grey = all household spending; blue = the current selection. The shaded box is the period. "
               "Click the only picked month again, or pick a Period in the sidebar, to go back.")
    allm = v.hh_tx[v.hh_tx.is_spend].groupby("month")["amount"].sum()
    selm = v.all_spend.groupby("month")["amount"].sum().reindex(allm.index, fill_value=0)
    inside = (allm.index >= v.start) & (allm.index <= v.end)
    fig = go.Figure()
    fig.add_bar(x=allm.index, y=allm.values, marker=dict(color=[GREY_LIGHT if i else "#eef1f5" for i in inside],
                                                         cornerradius=2),
                hovertemplate="<b>%{x|%B %Y}</b><br>Household $%{y:,.0f}<extra></extra>")
    fig.add_bar(x=selm.index, y=selm.values,
                marker=dict(color=[ACCENT if i else rgba(ACCENT, 0.35) for i in inside], cornerradius=2),
                hovertemplate="<b>%{x|%B %Y}</b><br>Selection $%{y:,.0f}<extra></extra>")
    fig.add_vrect(x0=v.start - pd.Timedelta(days=14), x1=v.end + pd.Timedelta(days=14), fillcolor=ACCENT,
                  opacity=0.07, line=dict(color=ACCENT, width=1), layer="below")
    ui.base_layout(fig, height=210, barmode="overlay", bargap=0.2, dragmode="select")
    fig.update_xaxes(dtick="M3", tickformat="%b %y")
    fig.update_yaxes(tickprefix="$", tickformat="~s")

    def _on_time(key):
        pts = st.session_state[key].selection.points
        xs = sorted({pd.Timestamp(p["x"]).to_period("M").to_timestamp() for p in pts if p.get("x")})
        if not xs:
            return
        if len(xs) == 1 and v.start == v.end == xs[0]:
            ui.reset_period()
        else:
            ui.set_period(xs[0], xs[-1])

    tk = ui.sel_key("time")
    st.plotly_chart(fig, theme=None, key=tk, on_select=lambda: _on_time(tk), selection_mode=("points", "box"),
                    config=CFG)

s = v.spend
n = len(v.months)
p_end = v.start - pd.DateOffset(months=1)
p_start = p_end - pd.DateOffset(months=n - 1)
period = f"{v.start:%B %Y}" if n == 1 else f"{v.start:%b %Y} – {v.end:%b %Y}"
row = st.columns([1.1, 1], gap="medium")

# ------------------------------------------------- what: categories, drill in place
with row[0]:
    with ui.card():
        drill = ss.get("drill")
        if not drill:
            st.markdown("### What: categories")
            st.caption(f"Bar = {period}; black tick = the {n} months before. **Click** to select a category; "
                       "click the selected one again to open its merchants.")
            # a picked merchant narrows the categories too (it sits inside one), so keep it applied here
            sc = ui.spend_for(v, exclude=("cat",))
            sp = ui.spend_for(v, exclude=("cat",), start=p_start, end=p_end)
            cur = sc.groupby("category")["amount"].sum()
            cur = cur[cur > 0].sort_values(ascending=False)
            prev = sp.groupby("category")["amount"].sum().reindex(cur.index, fill_value=0)
            picked = ss.f_cats
            names = list(cur.index)
        else:
            st.markdown(f"### {drill}, opened: by merchant")
            st.caption(f"Bar = {period}; black tick = the {n} months before. **Click** a merchant to select it.")
            st.button("All categories", icon=":material/arrow_back:", type="tertiary", key="undrill", on_click=_undrill)
            sc = ui.spend_for(v, exclude=("merch",))
            sp = ui.spend_for(v, exclude=("merch",), start=p_start, end=p_end)
            cur = sc.groupby("merchant")["amount"].sum()
            cur = cur[cur > 0].sort_values(ascending=False).head(15)
            prev = sp.groupby("merchant")["amount"].sum().reindex(cur.index, fill_value=0)
            picked = ss.f_merch
            names = list(cur.index)
        if cur.empty:
            st.info("Nothing matches this selection.")
        else:
            chg = [(c / p - 1) if p > 0 else None for c, p in zip(cur.values, prev.values)]
            text = [f"{k(x)}" + ("" if c is None else f" · {c:+.0%}") for x, c in zip(cur.values, chg)]
            on = [not picked or nm in picked for nm in names]
            fig = go.Figure(go.Bar(
                x=cur.values, y=names, orientation="h",
                marker=dict(color=[(ACCENT if picked and nm in picked else "#9cc3f0") if o else rgba(GREY, 0.45)
                                   for nm, o in zip(names, on)], cornerradius=3),
                customdata=[[f"{p:,.0f}"] for p in prev.values],
                hovertemplate="<b>%{y}</b><br>$%{x:,.0f} (before: $%{customdata[0]})<extra></extra>"))
            fig.add_scatter(x=prev.values, y=names, mode="markers", hoverinfo="skip",
                            marker=dict(symbol="line-ns", size=16, line=dict(width=2, color=INK)))
            fig.add_scatter(x=[max(a, b) for a, b in zip(cur.values, prev.values)], y=names, mode="text", text=text,
                            textposition="middle right", textfont=dict(size=11, color=MUTED), hoverinfo="skip",
                            cliponaxis=False)
            ui.base_layout(fig, height=40 + 27 * len(names), bargap=0.28)
            fig.update_xaxes(visible=False, range=[0, max(cur.max(), prev.max()) * 1.6])
            fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont=dict(size=12))

            def _on_what(key, drilled=drill):
                pts = [p for p in st.session_state[key].selection.points if p.get("y")]
                if not pts:
                    return
                y = pts[0]["y"]
                if drilled:
                    ui.add_filter("f_merch", y)
                elif ss.f_cats == [y]:
                    ss.drill = y
                else:
                    ss.f_cats = [] if y in ss.f_cats else [y]
                    ss.f_merch = []
                ss.hl = None

            wk = ui.sel_key("what")
            st.plotly_chart(fig, theme=None, key=wk, on_select=lambda: _on_what(wk), selection_mode="points",
                            config=CFG)

# ------------------------------------------------------- who and which card
with row[1]:
    with ui.card():
        st.markdown("### Who and which card")
        st.caption(f"Spending in the selection by person and card, {period}. **Click a cell** to select that card "
                   "and person; click it again to clear.")
        s_grid = ui.spend_for(v, exclude=("member", "card"))
        cards_all = v.cards.card_label.tolist()
        members_all = sorted(v.hh_tx.cardholder.unique())
        grid = s_grid.pivot_table(index="card_label", columns="cardholder", values="amount", aggfunc="sum",
                                  fill_value=0).reindex(index=cards_all, columns=members_all, fill_value=0)

        def _wrap(label: str) -> str:
            name, last4 = label.rsplit(" ", 1)
            if len(name) > 16 and " " in name:
                cut = min((i for i, ch in enumerate(name) if ch == " "), key=lambda i: abs(i - len(name) / 2))
                name = name[:cut] + "<br>" + name[cut + 1:]
            return f"{name}<br><span style='color:{MUTED}'>{last4} · {k(grid.loc[label].sum())}</span>"

        ylab = [_wrap(c) for c in grid.index]
        xlab = [f"{mb}<br>{k(grid[mb].sum())}" for mb in grid.columns]
        card_of, member_of = dict(zip(ylab, grid.index)), dict(zip(xlab, grid.columns))

        def _on_grid(key):
            pts = st.session_state[key].selection.points
            if pts:
                card, member = card_of.get(pts[0].get("y")), member_of.get(pts[0].get("x"))
                if card and member:
                    same = ss.f_cards == [card] and ss.f_members == [member]
                    ss.f_cards, ss.f_members = ([], []) if same else ([card], [member])
                    ss.hl = None

        z = grid.values
        fig = go.Figure(go.Heatmap(z=z, x=xlab, y=ylab, text=[[k(x) if x else "–" for x in r] for r in z],
                                   texttemplate="%{text}", colorscale=ui.SEQUENTIAL, showscale=False, xgap=3, ygap=3,
                                   textfont=dict(size=13), hoverinfo="skip"))
        fig.add_scatter(x=[xl for _ in ylab for xl in xlab], y=[yl for yl in ylab for _ in xlab], mode="markers",
                        marker=dict(symbol="square", size=70, opacity=0.01, color="white"),
                        customdata=[[c, mb, f"{grid.loc[c, mb]:,.0f}"] for c in grid.index for mb in grid.columns],
                        hovertemplate="<b>%{customdata[0]}</b> · %{customdata[1]}<br>$%{customdata[2]}<extra></extra>")
        fc, fm = ss.f_cards, ss.f_members
        if fc or fm:
            for i, c in enumerate(grid.index):
                for j, mb in enumerate(grid.columns):
                    if (not fc or c in fc) and (not fm or mb in fm):
                        fig.add_shape(type="rect", x0=j - 0.5, x1=j + 0.5, y0=i - 0.5, y1=i + 0.5,
                                      line=dict(color=ACCENT, width=3), xref="x", yref="y")
        ui.base_layout(fig, height=max(300, 70 + 62 * len(ylab)))
        fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", automargin=True, tickfont=dict(size=11))
        fig.update_xaxes(side="top", ticks="", automargin=True)
        fig.update_layout(margin=dict(l=8, r=8, t=40, b=8))
        gk = ui.sel_key("grid")
        st.plotly_chart(fig, theme=None, key=gk, on_select=lambda: _on_grid(gk), selection_mode="points", config=CFG)

# ------------------------------------------------------------------ trends
# One line chart, a colour per category (Neti, Dec 11), instead of small multiples. Eight lines can tangle,
# so a picked category stays bold and the rest fade, every line is named at its end, and the legend
# hides or isolates lines on the page without changing the selection.
with ui.card():
    st.markdown("### How each category moves, month by month")
    st.caption("Monthly spend for the top 8 categories in the selection (member, card and merchant picks applied). "
               "**Click a line** to select that category; the others fade. In the legend, click a name to hide it, "
               "double-click to show only that one.")
    sc = ui.spend_for(v, exclude=("cat",))
    tc = sc.groupby("category")["amount"].sum().sort_values(ascending=False)
    tc = tc[tc > 0]
    tc = tc[tc.index.isin(list(tc.index[:8]) + list(ss.f_cats))]  # a picked category always gets its line
    mm = sc.groupby(["category", "month"])["amount"].sum().unstack(fill_value=0).reindex(columns=v.months,
                                                                                     fill_value=0)
    if tc.empty or n < 2:
        st.caption("Pick two or more months to see trends.")
    else:
        picked = set(ss.f_cats)
        fig = go.Figure()
        ends = []
        for i, c in enumerate(tc.index):
            col = ui.CAT_COLORS[i % len(ui.CAT_COLORS)]
            on = not picked or c in picked
            y = mm.loc[c]
            fig.add_scatter(x=y.index, y=y.values, mode="lines+markers", name=c, customdata=[c] * len(y),
                            line=dict(color=col if on else rgba(col, 0.22), width=3.2 if c in picked else 2,
                                      shape="linear"),
                            marker=dict(size=5 if on else 3, color=col if on else rgba(col, 0.22)),
                            hovertemplate=f"<b>{c}</b> · %{{x|%b %Y}}: $%{{y:,.0f}}<extra></extra>")
            ends.append((c, float(y.iloc[-1]), col if on else rgba(col, 0.4)))
        top_y = float(mm.loc[tc.index].values.max()) or 1
        gap = top_y * 0.055
        order = sorted(range(len(ends)), key=lambda i: ends[i][1])
        ys = [e[1] for e in ends]
        for a, b in zip(order, order[1:]):
            if ys[b] - ys[a] < gap:
                ys[b] = ys[a] + gap
        for (c, _, col), yy in zip(ends, ys):
            fig.add_annotation(x=v.months[-1], y=yy, text=c, xanchor="left", xshift=8, showarrow=False,
                               font=dict(size=11, color=col))
        ui.base_layout(fig, height=360, showlegend=True,
                       legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(size=11), title=None,
                                   itemclick="toggle", itemdoubleclick="toggleothers"))
        fig.update_layout(margin=dict(l=8, r=130, t=30, b=8))
        fig.update_xaxes(dtick="M1" if n <= 12 else "M2", tickformat="%b<br>%Y")
        fig.update_yaxes(rangemode="tozero", tickprefix="$", tickformat="~s")

        def _on_trend(key):
            pts = st.session_state[key].selection.points
            if pts and pts[0].get("customdata") is not None:
                cd = pts[0]["customdata"]
                c = cd[0] if isinstance(cd, list) else cd
                ss.f_cats = [] if ss.f_cats == [c] else [c]
                ss.drill, ss.f_merch, ss.hl = None, [], None

        trk = ui.sel_key("trends")
        st.plotly_chart(fig, theme=None, key=trk, on_select=lambda: _on_trend(trk), selection_mode="points",
                        config=CFG)

# ------------------------------------------------- the charges: subscriptions or one-offs
# Neti (Dec 11): one dot per charge was hard to read, and subscriptions do not need dots: they stay flat
# until the price steps up. So the card shows either subscriptions and bills as step lines, or one-off
# purchases as dots (log scale, the biggest named). It opens on whichever makes up most of the selection.
hl = ss.get("hl") or {}
hl_ids = set(hl.get("ids", []))
with ui.card():
    tot_s = s.amount.sum()
    rec_rows = s[s.is_recurring & (s.transaction_type == "purchase") & (s.category != "Fees & Interest")]
    one_rows = s[~s.is_recurring & (s.amount > 0)]
    VIEWS = ["Subscriptions and bills", "One-off purchases"]
    default = VIEWS[0] if tot_s and rec_rows.amount.sum() / tot_s >= 0.5 else VIEWS[1]
    hd = st.columns([3, 1.6], vertical_alignment="center")
    view = hd[1].segmented_control("Show", VIEWS, default=default, key=f"chg_view|{ui.sel_key('chg')}",
                                   label_visibility="collapsed") or default
    if view == VIEWS[0]:
        nm_ = rec_rows.merchant.nunique()
        hd[0].markdown(f"### The charges: {nm_} subscriptions and bills")
        st.caption("One row per subscription or bill, biggest first. The line runs through every charge in the period "
                   "and is labelled with the price: grey = steady, orange from the date the price went up. "
                   "Usage-based bills (power, water) show their range. The total on the right is what it cost in the "
                   "period. **Click a row** to select that merchant.")
        if rec_rows.empty:
            st.info("No subscriptions or bills in this selection.")
        else:
            tot_m = rec_rows.groupby("merchant").amount.sum().sort_values(ascending=False)
            topm = tot_m.head(16).index
            fig = go.Figure()
            x_end = v.end + pd.offsets.MonthEnd(0)
            for y_, mname in enumerate(topm):
                g = rec_rows[rec_rows.merchant == mname].sort_values("date")
                var = is_variable(g)
                ch = [] if var else [c_ for c_ in price_changes(g) if c_.date >= g.date.min()]
                dim = bool(ss.f_merch) and mname not in ss.f_merch
                base = rgba("#98a2b3", 0.35) if dim else "#98a2b3"
                hot = rgba(UP, 0.35) if dim else UP
                rise_d = next((c_.date for c_ in ch if c_.new > c_.old), None)
                pre = g if rise_d is None else g[g.date < rise_d]
                post = g.iloc[0:0] if rise_d is None else g[g.date >= rise_d]
                xs0 = list(pre.date) + ([rise_d] if rise_d is not None else [])
                if len(xs0):
                    fig.add_scatter(x=xs0, y=[y_] * len(xs0), mode="lines", line=dict(color=base, width=3),
                                    hoverinfo="skip", showlegend=False)
                if len(post):
                    fig.add_scatter(x=post.date, y=[y_] * len(post), mode="lines", line=dict(color=hot, width=3),
                                    hoverinfo="skip", showlegend=False)
                fig.add_scatter(x=g.date, y=[y_] * len(g), mode="markers", showlegend=False,
                                marker=dict(size=7, color=[hot if rise_d is not None and d_ >= rise_d else base
                                                           for d_ in g.date], line=dict(color="white", width=1)),
                                customdata=g[["merchant", "card_label"]].assign(a=g.amount).values,
                                hovertemplate="<b>%{customdata[0]}</b><br>%{x|%b %-d, %Y}: $%{customdata[2]:,.2f}"
                                              "<br>%{customdata[1]}<extra></extra>")
                tcol = rgba(INK, 0.4) if dim else INK
                if var:
                    fig.add_annotation(x=g.date.iloc[0], y=y_, text=f"varies ${g.amount.min():,.0f}–${g.amount.max():,.0f}",
                                       xanchor="left", yshift=11, showarrow=False, font=dict(size=10, color=MUTED))
                else:
                    first = pre.amount.iloc[0] if len(pre) else g.amount.iloc[0]
                    fig.add_annotation(x=g.date.iloc[0], y=y_, text=f"${first:,.2f}", xanchor="left", yshift=11,
                                       showarrow=False, font=dict(size=10, color=MUTED))
                    for c_ in ch:
                        up_ = c_.new > c_.old
                        fig.add_annotation(x=c_.date, y=y_, text=f"→ ${c_.new:,.2f} ({'+' if up_ else '−'}${abs(c_.new - c_.old):,.2f})",
                                           xanchor="left", yshift=11, showarrow=False,
                                           font=dict(size=10, color=UP if up_ else DOWN))
                ncard = g.card_label.nunique()
                fig.add_annotation(x=x_end, y=y_, xanchor="left", xshift=10, showarrow=False, align="left",
                                   text=f"<b>{money(tot_m[mname])}</b>" + (f"  <span style='color:{UP}'>on {ncard} cards</span>" if ncard > 1 else ""),
                                   font=dict(size=11, color=tcol))
            ui.base_layout(fig, height=60 + 38 * len(topm))
            fig.update_layout(margin=dict(l=8, r=130, t=10, b=8))
            fig.update_yaxes(tickvals=list(range(len(topm))), ticktext=list(topm), autorange="reversed",
                             range=[len(topm) - 0.4, -0.7], showgrid=False, ticks="", tickfont=dict(size=12, color=INK))
            fig.update_xaxes(range=[v.start - pd.Timedelta(days=4), x_end + pd.Timedelta(days=4)],
                             tickformat="%b<br>%Y", dtick="M1" if n <= 12 else "M2")

            def _on_sub(key):
                pts = st.session_state[key].selection.points
                if pts and pts[0].get("customdata"):
                    mname = pts[0]["customdata"][0]
                    ss.f_merch = [] if ss.f_merch == [mname] else [mname]
                    ss.drill, ss.hl = None, None

            sk = ui.sel_key("subs")
            st.plotly_chart(fig, theme=None, key=sk, on_select=lambda: _on_sub(sk), selection_mode="points",
                            config=CFG)
            if nm_ > len(topm):
                st.caption(f"The {len(topm)} biggest are shown; the other {nm_ - len(topm)} are in the table below.")
    else:
        hd[0].markdown(f"### The charges: {len(one_rows):,} one-off purchases")
        nref = int((s.amount < 0).sum())
        st.caption("One dot per purchase (not subscriptions or bills): date across, amount up on a log scale, so "
                   "everyday and big purchases both read. The five biggest merchants have colours and the three "
                   "largest charges are named. **Click a dot** to highlight its row below."
                   + (f" {nref} refund{'s' * (nref > 1)} are in the table, not the chart." if nref else ""))
        if one_rows.empty:
            st.info("No one-off purchases in this selection.")
        else:
            top5 = one_rows.groupby("merchant")["amount"].sum().nlargest(5).index.tolist()
            fig = go.Figure()
            groups = [(mname, ui.CAT_COLORS[i]) for i, mname in enumerate(top5)] + [("Other", "#c3c9d2")]
            for mname, color in groups:
                g = one_rows[one_rows.merchant == mname] if mname != "Other" else one_rows[~one_rows.merchant.isin(top5)]
                if g.empty:
                    continue
                fig.add_scatter(
                    x=g.date, y=g.amount, mode="markers", name=mname, customdata=g[["transaction_id", "merchant"]].values,
                    marker=dict(size=[13 if tid in hl_ids else 8 for tid in g.transaction_id], color=color,
                                opacity=0.85 if mname != "Other" else 0.7,
                                line=dict(color=[INK if tid in hl_ids else "white" for tid in g.transaction_id],
                                          width=[2.5 if tid in hl_ids else 0.8 for tid in g.transaction_id])),
                    hovertemplate="<b>%{customdata[1]}</b><br>%{x|%b %d, %Y}: $%{y:,.2f}<extra></extra>")
            for j_, r_ in enumerate(one_rows.nlargest(3, "amount").sort_values("date").itertuples()):
                fig.add_annotation(x=r_.date, y=math.log10(r_.amount), text=f"{r_.merchant} ${r_.amount:,.0f}",
                                   showarrow=True, arrowhead=0, ax=0, ay=[-22, -42, -22][j_], arrowcolor="#98a2b3",
                                   font=dict(size=11, color=INK))
            ui.base_layout(fig, height=360, showlegend=True,
                           legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(size=11)))
            fig.update_layout(margin=dict(l=8, r=8, t=34, b=8))
            fig.update_yaxes(type="log", tickvals=[1, 3, 10, 30, 100, 300, 1000, 3000, 10000],
                             ticktext=["$1", "$3", "$10", "$30", "$100", "$300", "$1k", "$3k", "$10k"], gridcolor=GRID)
            fig.update_xaxes(range=[v.start - pd.Timedelta(days=4), v.end + pd.offsets.MonthEnd(0) + pd.Timedelta(days=4)],
                             tickformat="%b<br>%Y", dtick="M1" if n <= 12 else "M2")

            def _on_dot(key):
                pts = st.session_state[key].selection.points
                if pts and pts[0].get("customdata") is not None:
                    tid, mname = pts[0]["customdata"][:2]
                    ss.hl = None if (ss.get("hl") or {}).get("ids") == [tid] else {"label": mname, "ids": [tid]}

            dk = ui.sel_key("dots")
            st.plotly_chart(fig, theme=None, key=dk, on_select=lambda: _on_dot(dk), selection_mode="points",
                            config=CFG)

# ------------------------------------------------------------- transaction panel
with ui.card():
    flag_of: dict = {}
    for i in ui.household_insights(v.hh):
        if i.kind != "review":
            for t in i.txn_ids:
                flag_of.setdefault(t, []).append(i.kind_label)
    d = s.copy()
    if hl_ids:
        d = pd.concat([v.hh_tx[v.hh_tx.transaction_id.isin(hl_ids)], d]).drop_duplicates("transaction_id")
    d["Pick"] = d.transaction_id.isin(hl_ids).map({True: "●", False: ""})
    d["Flags"] = d.transaction_id.map(lambda t: " · ".join(dict.fromkeys(flag_of.get(t, []))))
    d = d.sort_values(["Pick", "date"], ascending=[False, False])
    c = st.columns([4, 1.2], vertical_alignment="center")
    c[0].markdown(f"### Transactions in this selection: {len(s):,} · {money(s.amount.sum(), True)}")
    c[1].page_link(ui.PAGES["transactions"], label="Full search", icon=":material/search:")
    if hl_ids:
        h = st.columns([5, 1], vertical_alignment="center")
        h[0].info(f"**Highlighted:** {hl.get('label', '')} ({len(hl_ids)} rows, marked ● and listed first).",
                  icon=":material/my_location:")
        h[1].button("Clear highlight", on_click=_clear_hl, width="stretch")
    st.dataframe(
        d[["Pick", "date", "merchant", "amount", "Flags", "category", "card_label", "cardholder"]], hide_index=True,
        height=min(460, 40 + 35 * len(d)),
        column_config={
            "Pick": st.column_config.TextColumn("", width=30),
            "date": st.column_config.DateColumn("Date", format="MMM D, YYYY"),
            "merchant": "Merchant",
            "amount": st.column_config.NumberColumn("Amount", format="dollar"),
            "Flags": st.column_config.TextColumn("Flags", width="medium"),
            "category": "Category", "card_label": "Card", "cardholder": "Who"})
