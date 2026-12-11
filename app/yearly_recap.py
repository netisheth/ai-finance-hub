"""Yearly family recap, "year in review" (ADR 0017). Same rules as the monthly recap (ADR 0012):
household-wide, printable, and every sentence is a fixed template with numbers dropped in (no AI).

Years are calendar years with at least 6 months of data. A year is compared with the same months
of the year before, and only when that year has all of those months, so a partial year (2026 runs
Jan-Nov) is compared like for like and a first year on record is not compared at all.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from data import HOUSEHOLDS
from insights import ATTENTION, INFO, PRICE_UP_ABS, PRICE_UP_PCT, VARIABLE_SUBCATS, WARNING
from ui import money

MIN_MONTHS = 6
FEED_KINDS_YEAR = {"duplicate", "overlap", "price_up", "double_charge", "suspicious", "late_interest",
                   "foreign_fees", "unusual", "spike", "creep", "new_sub"}  # monthly "movers" left out
ONGOING = {"duplicate", "overlap", "price_up", "new_sub", "creep"}  # dated by their latest charge


def _price_rises(rec: pd.DataFrame, y: int) -> list[tuple[str, float]]:
    """(merchant, extra per year) for each recurring charge whose price stepped up during year y,
    using the insight engine's thresholds (ADR 0002). Usage-based bills are left out."""
    out = []
    for (mer, _card), g in rec.groupby(["merchant", "card_label"]):
        g = g.sort_values("date")
        if g.subcategory.iloc[-1] in VARIABLE_SUBCATS or len(g) < 2:
            continue
        gap = g.date.diff().dt.days.median()
        per_year = 1 if gap > 200 else 12
        extra = 0.0
        for (_, a), (_, b) in zip(g.iloc[:-1].iterrows(), g.iloc[1:].iterrows()):
            if b.date.year == y and b.amount - a.amount > PRICE_UP_ABS and b.amount > a.amount * (1 + PRICE_UP_PCT):
                extra += (b.amount - a.amount) * per_year
        if extra:
            out.append((mer, extra))
    return sorted(out, key=lambda x: -x[1])


def _pct(now: float, before: float) -> str:
    """'12% more than' / 'about the same as' (followed by the comparison)."""
    ch = now / before - 1
    return "about the same as" if abs(ch) < 0.01 else f"{abs(ch):.0%} {'more' if ch > 0 else 'less'} than"


def _year_label(months: list) -> str:
    y = months[0].year
    return str(y) if len(months) == 12 else f"{y} ({months[0]:%b}–{months[-1]:%b})"


def render(v: ui.View, hh: pd.DataFrame, picker_col) -> None:
    """hh = the household's spend rows (all members, cards and categories)."""
    by_year = {y: sorted(g.month.unique()) for y, g in hh.groupby(hh.month.dt.year)}
    years = [y for y, ms in by_year.items() if len(ms) >= MIN_MONTHS]
    default = v.focus.year if v.focus.year in years else years[-1]
    y = picker_col.selectbox("Year", years, index=years.index(default), label_visibility="collapsed",
                             format_func=lambda x: _year_label(by_year[x]))
    months = [pd.Timestamp(m) for m in by_year[y]]
    label = _year_label(months)
    cur = hh[hh.month.dt.year == y]
    prev_months = [m - pd.DateOffset(years=1) for m in months]
    prev = hh[hh.month.isin(prev_months)]
    comparable = prev.month.nunique() == len(months)
    prev_label = f"the same months of {y - 1}" if len(months) < 12 else str(y - 1)

    total = cur.amount.sum()
    cats = cur.groupby("category").amount.sum().sort_values(ascending=False)
    pcats = prev.groupby("category").amount.sum()
    lines = []

    para = (f"**{label}: {money(total)} spent** across {cur.card_label.nunique()} cards, "
            f"about {money(total / len(months))} a month. ")
    if comparable:
        p_total = prev.amount.sum()
        para += f"That is {_pct(total, p_total)} {prev_label} ({money(p_total)}). "
    else:
        para += "This is the first full year on record, so there is no earlier year to compare with. "
    para += f"{cats.index[0]} was the biggest category ({money(cats.iloc[0])}, {cats.iloc[0] / total:.0%} of spending)."
    lines.append(para)

    st.markdown(f"## Year in review · {label}")
    st.caption(f"{HOUSEHOLDS[v.hh]} · household-wide, written from fixed templates (no AI)")
    with ui.card():
        st.markdown(para)

        st.markdown("#### Where it went")
        top = []
        for c, amt in cats.head(5).items():
            ln = f"- **{c}:** {money(amt)} ({amt / total:.0%})"
            if comparable and pcats.get(c, 0) > 0:
                ln += f", {_pct(amt, pcats[c])} {prev_label}"
            top.append(ln + ".")
        st.markdown("\n".join(top))
        lines += top

        if comparable:
            st.markdown(f"#### Biggest changes vs. {prev_label}")
            diff = (cats.reindex(cats.index.union(pcats.index), fill_value=0)
                    - pcats.reindex(cats.index.union(pcats.index), fill_value=0))
            diff = diff.drop("Fees & Interest", errors="ignore")
            # Same paired thresholds idea as the insight engine: a real change in dollars and percent.
            moved = [(c, d) for c, d in diff.items()
                     if abs(d) >= 250 and (pcats.get(c, 0) <= 0 or abs(d) / pcats[c] >= 0.15)]
            ups = sorted([x for x in moved if x[1] > 0], key=lambda x: -x[1])[:3]
            downs = sorted([x for x in moved if x[1] < 0], key=lambda x: x[1])[:2]
            ch = [f"- **{c}** {'up' if d > 0 else 'down'} {money(abs(d))}: {money(cats.get(c, 0))} vs. "
                  f"{money(pcats.get(c, 0))}." for c, d in ups + downs]
            st.markdown("\n".join(ch) or "No category moved by more than $250 and 15%.")
            lines += ch

        st.markdown("#### Who spent what")
        for p in sorted(cur.cardholder.unique()):
            pc, pp = cur[cur.cardholder == p], prev[prev.cardholder == p]
            pt = pc.groupby("category").amount.sum().nlargest(1)
            n = pc.card_label.nunique()
            ln = (f"- **{p}:** {money(pc.amount.sum())} on {n} card{'s' * (n > 1)}, "
                  f"mostly {pt.index[0]} ({money(pt.iloc[0])})")
            ln += (f"; {_pct(pc.amount.sum(), pp.amount.sum())} {prev_label}."
                   if comparable and pp.amount.sum() > 0 else ".")
            st.markdown(ln)
            lines.append(ln)

        st.markdown("#### Subscriptions and bills")
        rec = cur[cur.is_recurring & (cur.transaction_type == "purchase") & (cur.category != "Fees & Interest")]
        all_rec = hh[hh.is_recurring & (hh.transaction_type == "purchase") & (hh.category != "Fees & Interest")]
        first = all_rec.groupby("merchant").date.min()
        new = sorted(m for m, d in first.items()
                     if d.year == y and d > hh.date.min() + pd.Timedelta(days=60))
        rises = _price_rises(all_rec, y)
        sub = [f"- **{money(rec.amount.sum())}** on {rec.merchant.nunique()} recurring charges "
               f"(subscriptions, bills and insurance), about {money(rec.amount.sum() / len(months))} a month."]
        if new:
            sub.append(f"- **New this year:** {', '.join(new[:6])}{' and more' if len(new) > 6 else ''}.")
        if rises:
            sub.append(f"- **Price rises:** {len(rises)}, adding about "
                       f"{money(sum(x[1] for x in rises))} a year "
                       f"({', '.join(m for m, _ in rises[:4])}{' and more' if len(rises) > 4 else ''}).")
        st.markdown("\n".join(sub))
        lines += sub

        st.markdown("#### Fees and interest")
        fees = cur[cur.category == "Fees & Interest"]
        pf = prev[prev.category == "Fees & Interest"].amount.sum()
        vs = f" ({prev_label}: {money(pf, True)})" if comparable else ""
        if fees.empty:
            fee_lines = [f"No fees or interest all year{vs}. 👍"]
        else:
            fl = fees.groupby("subcategory").amount.agg(["sum", "size"]).sort_values("sum", ascending=False)
            fee_lines = [f"**{money(fees.amount.sum(), True)} in total**{vs}.", ""]
            fee_lines += [f"- {s}: {money(r['sum'], True)}" + (f" ({int(r['size'])} charges)" if r["size"] > 1 else "")
                          for s, r in fl.iterrows()]
        st.markdown("\n".join(fee_lines))
        lines += fee_lines

        st.markdown("#### Top 5 things from the year")
        # One-off insights count in the year they happened; ongoing ones (a duplicate, a price
        # rise) in every year they were costing money, as the monthly recap does.
        y0, y1 = pd.Timestamp(y, 1, 1), pd.Timestamp(y, 12, 31)
        # A price rise only costs money from the year it happened, not from its first charge.
        risen = {m for yy in years if yy <= y for m, _ in _price_rises(all_rec, yy)}

        def started(i) -> pd.Timestamp:
            """When the problem began: a duplicate or overlap begins when its second card or
            plan starts charging, not at the first charge of the first one."""
            rows = hh[hh.transaction_id.isin(i.txn_ids)]
            if rows.empty:
                return i.date
            by = {"duplicate": "card_label", "overlap": "merchant"}.get(i.kind)
            return rows.groupby(by).date.min().max() if by else rows.date.min()

        items = [i for i in ui.household_insights(v.hh)
                 if i.kind in FEED_KINDS_YEAR and not i.resolved and i.id not in st.session_state.dismissed
                 and (i.date.year == y
                      or (i.kind in ONGOING and i.date >= y0 and started(i) <= y1
                          and (i.kind != "price_up" or set(i.merchants) & risen)))]
        # Same order as the Overview feed (ui.insights_for): needs attention, then warnings
        # (actionable: duplicates, price rises), then info (spikes, one-offs); dollars within each.
        order = {ATTENTION: 0, WARNING: 1, INFO: 2}
        items = sorted(items, key=lambda i: (order[i.severity], -i.impact))[:5]
        if not items:
            st.markdown("Nothing needed attention this year.")
            lines.append("Nothing needed attention this year.")
        for n, i in enumerate(items, 1):
            ln = f"{n}. **{i.title}** ({i.impact_label}). {i.detail}"
            st.markdown(ln)
            lines.append(ln)

    visuals(v, hh, y, months, cur, prev, cats, pcats, comparable, prev_label)

    st.download_button("Download recap (Markdown)", f"# Year in review, {label}\n\n" + "\n\n".join(lines),
                       file_name=f"recap-{v.hh}-{y}.md", mime="text/markdown")


# ------------------------------------------------------------------ the year in pictures (ADR 0024)
UP, DOWN = "#e8590c", "#0f8a7e"
CFG = {"displayModeBar": False}


def _to_explore(cat: str, y: int, months: list):
    """A click on a category line opens Explore on that category for the year (ADR 0021: clicks select)."""
    ss = st.session_state
    for k_ in ui.FILTER_KEYS:
        ss[k_] = []
    ss.hl, ss.drill = None, None
    ss.f_cats = [cat]
    ui.set_period(months[0], months[-1])
    ui.queue_explore()


def _label_ys(vals: list[float], gap: float) -> list[float]:
    """Nudge end labels apart so none overlap: keep each at least `gap` from its neighbour."""
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    out = list(vals)
    for a, b in zip(order, order[1:]):
        if out[b] - out[a] < gap:
            out[b] = out[a] + gap
    return out


def _calendar(cur: pd.DataFrame, y: int, months: list) -> go.Figure:
    days = pd.date_range(months[0], months[-1] + pd.offsets.MonthEnd(0), freq="D")
    tot = cur.groupby(cur.date.dt.normalize()).amount.sum().reindex(days, fill_value=0)
    top = cur.sort_values("amount").groupby(cur.date.dt.normalize()).merchant.last().reindex(days).fillna("")
    week = days - pd.to_timedelta(days.weekday, unit="D")
    df = pd.DataFrame({"week": week, "wd": days.weekday, "amt": tot.values})
    df["txt"] = [f"{d:%a %b %-d}: ${a:,.0f}" + (f"<br>Biggest: {tp}" if tp else "")
                 for d, a, tp in zip(days, tot.values, top.values)]
    zmax = float(df.amt.quantile(0.95)) or 1
    piv = df.pivot(index="wd", columns="week", values="amt")
    text = df.pivot(index="wd", columns="week", values="txt").fillna("").values
    fig = go.Figure(go.Heatmap(
        z=piv.values, x=piv.columns, y=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], zmin=0, zmax=zmax,
        colorscale=[[0, "#f4f6f9"], [0.01, "#e3edf9"], [1, "#1f5fae"]], showscale=False, xgap=2, ygap=2,
        hovertext=text, hovertemplate="%{hovertext}<extra></extra>"))
    ui.base_layout(fig, height=190)
    fig.update_xaxes(tickformat="%b", dtick="M1", ticklabelmode="period", showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont=dict(size=10))
    return fig


def _bump(hh: pd.DataFrame, y: int) -> tuple[go.Figure, str, str]:
    """Category ranks over the year. Ranked on the 12 months to each quarter end, so lumpy annual bills
    (insurance, travel) do not make every quarter a reshuffle; a year without 12 months of history
    before it falls back to plain quarters."""
    sp = hh[hh.category != "Fees & Interest"]
    m_first, m_last = sp.month.min(), sp.month.max()
    ends = [pd.Timestamp(y - 1, 12, 1)] + [pd.Timestamp(y, q, 1) for q in (3, 6, 9, 12)]
    ends = [e for e in ends if e <= m_last] + ([m_last] if m_last.year == y and m_last.month % 3 else [])
    ends = [e for e in ends if e - pd.DateOffset(months=11) >= m_first]
    if len(ends) >= 3:
        rows = {e: sp[(sp.month > e - pd.DateOffset(months=12)) & (sp.month <= e)].groupby("category").amount.sum()
                for e in ends}
        by = pd.DataFrame(rows).T.fillna(0)
        xl = [f"to {e:%b %Y}" for e in ends]
        basis = "Ranked on the 12 months up to each point, so one-off bills do not reshuffle the order."
    else:
        qs = sp[sp.month.dt.year == y].copy()
        qs["q"] = qs.month.dt.to_period("Q")
        by = qs.groupby(["q", "category"]).amount.sum().unstack(fill_value=0)
        xl = [f"Q{p.quarter} {p.year}" for p in by.index]
        basis = "Ranked on each quarter's spending."
    top = by.sum().nlargest(8).index
    rank = by[top].rank(axis=1, ascending=False, method="first").astype(int)
    first, last = rank.iloc[0], rank.iloc[-1]
    fig = go.Figure()
    story = ""
    for cat in top:
        mv = first[cat] - last[cat]  # positive = climbed
        col = UP if mv >= 2 else DOWN if mv <= -2 else "#c3c9d2"
        fig.add_scatter(x=xl, y=rank[cat], mode="lines+markers", line=dict(color=col, width=3 if abs(mv) >= 2 else 2),
                        marker=dict(size=8, color=col), customdata=[[cat, int(r)] for r in rank[cat]], showlegend=False,
                        hovertemplate=f"<b>{cat}</b><br>12 months %{{x}}: #%{{customdata[1]}}<br><i>Click to explore it</i><extra></extra>")
        fig.add_annotation(x=xl[-1], y=last[cat], text=f"{cat}", xanchor="left", xshift=10, showarrow=False,
                           font=dict(size=11, color=col if abs(mv) >= 2 else "#5b6472"))
    climbers = sorted(top, key=lambda c: last[c] - first[c])
    c0 = climbers[0]
    if first[c0] - last[c0] >= 2:
        story = f"{c0} climbed from #{first[c0]} to #{last[c0]}"
        passed = [c for c in top if first[c] < first[c0] and last[c] > last[c0]]
        if passed:
            story += f", overtaking {passed[0]}"
    ui.base_layout(fig, height=300)
    fig.update_layout(margin=dict(l=8, r=130, t=8, b=8))
    fig.update_yaxes(autorange="reversed", tickvals=list(range(1, 9)), ticktext=[f"#{i}" for i in range(1, 9)],
                     showgrid=False, range=[8.5, 0.5])
    fig.update_xaxes(showgrid=False, type="category")
    return fig, story, basis


def _slope(cats: pd.Series, pcats: pd.Series, y: int, prev_label: str) -> go.Figure:
    both = pd.DataFrame({"a": pcats, "b": cats}).fillna(0).drop("Fees & Interest", errors="ignore")
    both = both.loc[both.max(axis=1).nlargest(10).index]
    fig = go.Figure()
    xa, xb = prev_label.replace("the same months of ", ""), str(y)
    # Log scale: a $700 category and a $24k one both get room, and equal slopes mean equal % changes.
    import math
    lg = lambda s: [math.log10(max(x, 50)) for x in s]
    # annotations on a log axis take log10 positions (Plotly's rule), so these stay in log units
    ly = _label_ys(lg(both.b), 0.075)
    la = _label_ys(lg(both.a), 0.075)
    for (cat, r), yb, ya in zip(both.iterrows(), ly, la):
        d = r.b - r.a
        big = abs(d) >= 250 and (r.a <= 0 or abs(d) / r.a >= 0.15)
        col = (UP if d > 0 else DOWN) if big else "#c3c9d2"
        fig.add_scatter(x=[0, 1], y=[r.a, r.b], mode="lines+markers", line=dict(color=col, width=3 if big else 1.5),
                        marker=dict(size=7, color=col), customdata=[[cat]] * 2, showlegend=False,
                        hovertext=[xa, xb], hovertemplate=f"<b>{cat}</b><br>%{{hovertext}}: $%{{y:,.0f}}<br><i>Click to explore it</i><extra></extra>")
        pct = f" {d / r.a:+.0%}" if r.a > 0 else " new"
        fig.add_annotation(x=1, y=yb, text=f"{cat} {ui.k(r.b)}{pct if big else ''}", xanchor="left", xshift=10,
                           showarrow=False, font=dict(size=11, color=col if big else "#5b6472"))
        fig.add_annotation(x=0, y=ya, text=ui.k(r.a), xanchor="right", xshift=-10, showarrow=False,
                           font=dict(size=10, color="#5b6472"))
    ui.base_layout(fig, height=340)
    fig.update_layout(margin=dict(l=60, r=170, t=8, b=8))
    fig.update_yaxes(visible=False, type="log")
    fig.update_xaxes(showgrid=False, zeroline=False, range=[-0.08, 1.08], tickvals=[0, 1], ticktext=[xa, xb])
    return fig


def _people(cur: pd.DataFrame, prev: pd.DataFrame, months: list, comparable: bool) -> go.Figure:
    colors = ["#257de0", "#7c3aed", "#475467", "#d97706"]
    fig = go.Figure()
    for i, p in enumerate(sorted(cur.cardholder.unique())):
        col = colors[i % len(colors)]
        s = cur[cur.cardholder == p].groupby("month").amount.sum().reindex(months, fill_value=0)
        fig.add_scatter(x=s.index, y=s.values, mode="lines+markers", name=p, line=dict(color=col, width=2.5),
                        marker=dict(size=6), hovertemplate=f"<b>{p}</b><br>%{{x|%b %Y}}: $%{{y:,.0f}}<extra></extra>")
        fig.add_annotation(x=s.index[-1], y=s.values[-1], text=p, xanchor="left", xshift=8, showarrow=False,
                           font=dict(size=11, color=col))
        if comparable:
            pp = prev[prev.cardholder == p].groupby("month").amount.sum()
            pp.index = pp.index + pd.DateOffset(years=1)
            pp = pp.reindex(months, fill_value=0)
            fig.add_scatter(x=pp.index, y=pp.values, mode="lines", line=dict(color=col, width=1, dash="dot"),
                            opacity=0.6, showlegend=False,
                            hovertemplate=f"<b>{p}, a year earlier</b><br>$%{{y:,.0f}}<extra></extra>")
    ui.base_layout(fig, height=260)
    fig.update_layout(margin=dict(l=8, r=60, t=8, b=8))
    fig.update_yaxes(tickprefix="$", tickformat="~s", rangemode="tozero")
    fig.update_xaxes(tickformat="%b", dtick="M1")
    return fig


def visuals(v: ui.View, hh: pd.DataFrame, y: int, months: list, cur: pd.DataFrame, prev: pd.DataFrame,
            cats: pd.Series, pcats: pd.Series, comparable: bool, prev_label: str) -> None:
    def _on(key):
        pts = st.session_state[key].selection.points
        if pts and pts[0].get("customdata"):
            _to_explore(pts[0]["customdata"][0], y, months)

    with ui.card():
        st.markdown("#### Every day of the year")
        days = cur.groupby(cur.date.dt.normalize()).amount.sum()
        big = days.nlargest(1)
        st.caption(f"One square per day, darker = more spent (the top 5% of days share the darkest blue). "
                   f"Biggest day: {big.index[0]:%b %-d} ({money(big.iloc[0])}). Hover for the day's total.")
        st.plotly_chart(_calendar(cur, y, months), theme=None, config=CFG, key=f"yr_cal_{v.hh}_{y}")

    c = st.columns(2, gap="medium")
    with c[0], ui.card():
        fig, story, basis = _bump(hh, y)
        st.markdown("#### How the top categories ranked")
        st.caption((story + ". " if story else "") + f"#1 = the biggest category. {basis} Orange = climbed two "
                   "places or more, teal = fell two or more. **Click a line** to explore that category for the year.")
        bk = ui.sel_key(f"yr_bump_{y}")
        st.plotly_chart(fig, theme=None, config=CFG, key=bk, on_select=lambda: _on(bk), selection_mode="points")
    with c[1], ui.card():
        if comparable:
            st.markdown(f"#### {y} vs. {prev_label.replace('the same months of ', '')}, per category")
            st.caption("Orange = up and teal = down by at least $250 and 15% (the same test as the text above); "
                       "grey = steady. Log scale, so equal slopes mean equal % changes. "
                       "**Click a line** to explore that category for the year.")
            sk = ui.sel_key(f"yr_slope_{y}")
            st.plotly_chart(_slope(cats, pcats, y, prev_label), theme=None, config=CFG, key=sk,
                            on_select=lambda: _on(sk), selection_mode="points")
        else:
            st.markdown("#### Who spent what, month by month")
            st.caption("No earlier year on record to compare with, so the slope chart is left out.")
            st.plotly_chart(_people(cur, prev, months, False), theme=None, config=CFG, key=f"yr_ppl_{v.hh}_{y}")
    if comparable:
        with ui.card():
            st.markdown("#### Who spent what, month by month")
            st.caption(f"Solid = {y}, dotted = the same month a year earlier. Hover for amounts.")
            st.plotly_chart(_people(cur, prev, months, True), theme=None, config=CFG, key=f"yr_ppl_{v.hh}_{y}")
