"""Home: am I on track this month, what changed, and what should we do? (ADR 0021, 0022, 0023)

The month is the last month of the selected period. Every chart here respects the sidebar selection
(members, cards, categories, merchants); the to-do list covers the whole selected period.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from findings import LEAK_ORDER, LEAK_GROUPS, leaks
from ui import ACCENT, INK, MUTED, k, money

v: ui.View = st.session_state.view
CFG = {"displayModeBar": False}
from ui import BAND, DOWN, SLATE, UP
LEAK_COLOR = {"Price rises to challenge": UP, "Duplicates and overlaps": "#d97706",
              "Better card for the purchase": ACCENT, "Fees and interest": "#475467"}

s = v.all_spend
m = v.end
prev_m = m - pd.DateOffset(months=1)
ndays = m.days_in_month
month_end = m + pd.offsets.MonthEnd(0)
complete = v.data_end >= month_end
last_day = ndays if complete else v.data_end.day
first_month = v.hh_tx.month.min()


def cum(month: pd.Timestamp) -> np.ndarray:
    g = s[s.month == month]
    return g.groupby(g.date.dt.day)["amount"].sum().reindex(range(1, 32), fill_value=0).cumsum().values[:ndays]


ui.page_header("Home", f"{ui.period_label(v)}: the big picture first, then what changed, then what to do.", v)

# ------------------------------------------------------------------ headline strip
n_m = len(v.months)
spent = v.spend.amount.sum()
p_start, p_end = v.start - pd.DateOffset(months=n_m), v.start - pd.DateOffset(months=1)
has_prev = p_start >= first_month
prev_spent = s[(s.month >= p_start) & (s.month <= p_end)].amount.sum() if has_prev else None
todos, checks = ui.findings_for(v)
lk = leaks(todos)
rec_m = v.spend[v.spend.is_recurring].amount.sum() / n_m
kp = st.columns(4)
ui.tile(kp[0], "Spent in the period", money(spent), f"{money(spent / n_m)} a month on average",
        help=f"All spending in {ui.period_label(v)} for the current selection. Refunds are netted off.")
if has_prev:
    ch_ = spent / prev_spent - 1 if prev_spent else 0
    ui.tile(kp[1], f"vs. the {n_m} months before", f"{ch_:+.0%}",
            f"{money(abs(spent - prev_spent))} {'more' if spent > prev_spent else 'less'} than {p_start:%b %Y}–{p_end:%b %Y}",
            tone="up" if ch_ > 0.02 else "down" if ch_ < -0.02 else None,
            help="The same number of months just before your period. The bridge below breaks this change down by category.")
else:
    ui.tile(kp[1], "vs. the period before", "—", "the data does not go back that far",
            help="Pick a shorter period to compare with the months before it.")
ui.tile(kp[2], "To win back, a year", money(sum(x for _, x, _ in lk)),
        f"{len(todos)} things on the to-do list", tone="up" if lk else None,
        help="Every ongoing finding (price rises, duplicates, better card, fees) added up per year. Worth a call, "
             "not guaranteed savings.")
ui.tile(kp[3], "Recurring charges", f"{money(rec_m)} a month",
        f"{rec_m * n_m / spent:.0%} of spending" if spent else "", help="Subscriptions, bills, insurance and other "
        "charges that repeat on a schedule, averaged over the period.")

top = st.columns([1.9, 1], gap="medium")

# ------------------------------------------------------------------ bridge
with top[0]:
    with ui.card():
        # The selected period against the same number of months just before it (Neti, Dec 11): the bridge
        # follows the period in the sidebar instead of always comparing the last two months.
        if not has_prev:
            st.markdown("### What changed")
            st.info(f"The data starts in {first_month:%B %Y}, so there is no earlier {n_m}-month period to compare "
                    "with. Pick a shorter period in the sidebar to see what changed.")
            a = b = pd.Series(dtype=float)
        else:
            a = s[(s.month >= p_start) & (s.month <= p_end)].groupby("category")["amount"].sum()
            b = v.spend.groupby("category")["amount"].sum()
        d = b.sub(a, fill_value=0)
        d = d[d.abs() >= 1].sort_values(key=abs, ascending=False)
        steps = list(d.head(6).items())
        rest = d.iloc[6:].sum()
        if abs(rest) >= 1:
            steps.append(("Everything else", rest))
        start_t, end_t = a.sum(), b.sum()
        change = end_t - start_t
        if steps:
            top_c, top_v = steps[0]
            if np.sign(top_v) == np.sign(change) and abs(top_v) >= 0.5 * abs(change):
                head = f"{top_c} explains most of the {'drop' if change < 0 else 'rise'}"
            else:
                head = f"spending {'fell' if change < 0 else 'rose'} {money(abs(change))}; {top_c} moved most"
        else:
            head = "no change"
        lab_a = f"{p_start:%b %Y}" if n_m == 1 else f"{p_start:%b %y}–<br>{p_end:%b %y}"
        lab_b = f"{v.start:%b %Y}" if n_m == 1 else f"{v.start:%b %y}–<br>{v.end:%b %y}"
        if has_prev:
            st.markdown(f"### What changed: {head}")
            st.caption(f"From the {n_m} month{'s' * (n_m > 1)} before ({lab_a.replace('<br>', '')}) to your period ({lab_b.replace('<br>', '')}). Each step is one "
                       "category's change; orange = spent more, teal = spent less. Change the period in the sidebar. "
                       "**Click a step** to explore that category.")
        labels, bases, heights, colors, texts, cats = [lab_a], [0], [start_t], [SLATE], [f"${start_t:,.0f}"], [""]
        run = start_t
        for c, x in steps:
            labels.append({"Transportation": "Transport", "Everything else": "Everything<br>else",
                           "Bills & Utilities": "Bills &<br>Utilities", "Gifts & Donations": "Gifts &<br>Donations",
                           "Personal Care": "Personal<br>Care", "Fees & Interest": "Fees &<br>Interest"}.get(c, c))
            bases.append(min(run, run + x))
            heights.append(abs(x))
            colors.append(UP if x > 0 else DOWN)
            texts.append(("+" if x > 0 else "−") + f"${abs(x):,.0f}")
            cats.append("" if c == "Everything else" else c)
            run += x
        labels.append(lab_b)
        bases.append(0)
        heights.append(end_t)
        colors.append(SLATE)
        texts.append(f"${end_t:,.0f}")
        cats.append("")
        lo = max(0, (min(start_t, end_t, *[bb for bb in bases[1:-1]] or [start_t]) * 0.8) // 1000 * 1000)
        hi = max(start_t, end_t, *[bb + hh for bb, hh in zip(bases[1:-1], heights[1:-1])] or [start_t]) * 1.08
        fig = go.Figure(go.Bar(
            x=labels, y=heights, base=bases, marker=dict(color=colors, cornerradius=3), text=texts,
            textposition="outside", cliponaxis=False, textfont=dict(size=12, color=INK), customdata=cats,
            hovertemplate="<b>%{x}</b>: %{text}<extra></extra>"))
        ui.base_layout(fig, height=320, bargap=0.25)
        fig.update_yaxes(range=[lo, hi], tickprefix="$", tickformat="~s")
        fig.update_xaxes(tickfont=dict(size=11), tickangle=0)
        if lo > 0:
            fig.add_annotation(xref="paper", yref="paper", x=0, y=1.0, yanchor="bottom", showarrow=False, xanchor="left",
                               text=f"Axis starts at {k(lo)}, not $0", font=dict(size=10, color=MUTED))
            fig.update_layout(margin=dict(l=8, r=8, t=26, b=8))

        def _on_step(key):
            pts = st.session_state[key].selection.points
            if pts and pts[0].get("customdata"):
                ss = st.session_state
                ss.f_cats, ss.f_merch, ss.drill, ss.hl = [pts[0]["customdata"]], [], None, None
                ui.queue_explore()

        bk = ui.sel_key("bridge")
        if has_prev:
            st.plotly_chart(fig, theme=None, key=bk, on_select=lambda: _on_step(bk), selection_mode="points",
                            config=CFG)

# ------------------------------------------------------------- money leaks
with top[1]:
    with ui.card():
        total = sum(x for _, x, _ in lk)
        st.markdown("### Where you could save")
        st.caption("Every ongoing finding in the period, added up per year, by type. Price rises are worth a call, "
                   "not guaranteed savings. Details in the to-do list below.")
        if not lk:
            st.success("Nothing leaking in this selection.")
        else:
            st.markdown(f"<div style='font-size:2.4rem;font-weight:700;letter-spacing:-.02em;line-height:1.1'>"
                        f"{money(total)}<span style='font-size:.95rem;font-weight:500;color:{MUTED}'> / year</span></div>",
                        unsafe_allow_html=True)
            fig = go.Figure()
            for g, x, _ in lk:
                fig.add_bar(x=[x], y=[""], orientation="h", marker=dict(color=LEAK_COLOR[g]),
                            hovertemplate=f"{g}: ${x:,.0f} a year<extra></extra>")
            ui.base_layout(fig, height=34, barmode="stack", bargap=0)
            fig.update_layout(margin=dict(l=0, r=0, t=4, b=4))
            fig.update_xaxes(visible=False, range=[0, total])
            fig.update_yaxes(visible=False)
            st.plotly_chart(fig, theme=None, config=CFG, key="leakbar")
            rows = "".join(
                f"<div style='display:flex;align-items:center;gap:10px;font-size:.88rem;margin:5px 0'>"
                f"<span style='width:10px;height:10px;border-radius:3px;background:{LEAK_COLOR[g]}'></span>"
                f"<span style='flex:1'>{g} <span style='color:{MUTED}'>({n})</span></span>"
                f"<b>{money(x)}</b></div>" for g, x, n in lk)
            st.markdown(rows, unsafe_allow_html=True)
            st.markdown("<div style='margin-top:14px;font-size:.78rem;font-weight:600;letter-spacing:.04em;"
                        f"text-transform:uppercase;color:{MUTED}'>Biggest three</div>", unsafe_allow_html=True)
            for idx, i in enumerate(todos[:3]):
                c = st.columns([3.4, 1.6], vertical_alignment="center")
                c[0].markdown(f"<div style='font-size:.88rem;line-height:1.3'>{i.title}</div>", unsafe_allow_html=True)
                if c[1].button(money(i.impact), key=f"top3_{idx}", type="tertiary", icon=":material/arrow_forward:",
                               help="Show me: open these charges on Explore"):
                    ui.show_me(i.title, i.txn_ids)
                    st.switch_page(ui.PAGES["explore"])

mid = st.columns([1.4, 1], gap="medium")
# ------------------------------------------------------------------ pace chart
with mid[0]:
    with ui.card():
        prior = [m - pd.DateOffset(months=i) for i in range(1, 13) if m - pd.DateOffset(months=i) >= first_month]
        cur = cum(m)[:last_day]
        if prior:
            mat = np.array([cum(p) for p in prior])
            p25, p50, p75 = (np.percentile(mat, q, axis=0) for q in (25, 50, 75))
        else:
            p25 = p50 = p75 = np.zeros(ndays)
        now, typ = (cur[-1] if len(cur) else 0.0), p50[last_day - 1]
        gap = now - typ
        word = "closed" if complete else f"is at {money(now)} by day {last_day},"
        side = "below" if gap < 0 else "above"
        st.markdown(f"### Latest month: {m:%B} {word} {money(abs(gap))} {side} typical")
        st.caption(f"Running total by day for {m:%B %Y}, the last month of your period. Shaded = the usual range "
                   f"(middle half of the {len(prior)} months before), dashes = a typical month, grey = {prev_m:%B}. "
                   "Mid-month this shows if you are ahead or behind. To see another month, pick it as the period.")
        days = list(range(1, ndays + 1))
        fig = go.Figure()
        fig.add_scatter(x=days, y=p75, mode="lines", line=dict(width=0), hoverinfo="skip")
        fig.add_scatter(x=days, y=p25, mode="lines", line=dict(width=0), fill="tonexty", fillcolor=BAND,
                        hoverinfo="skip")
        fig.add_scatter(x=days, y=p50, mode="lines", line=dict(color="#98a2b3", width=1.5, dash="dash"),
                        hovertemplate="Day %{x}: typical $%{y:,.0f}<extra></extra>")
        prev = cum(prev_m)
        fig.add_scatter(x=days, y=prev, mode="lines", line=dict(color="#c3c9d2", width=1.5),
                        hovertemplate=f"{prev_m:%b} day %{{x}}: $%{{y:,.0f}}<extra></extra>")
        fig.add_scatter(x=days[:last_day], y=cur, mode="lines", line=dict(color=ACCENT, width=3),
                        hovertemplate=f"{m:%b} day %{{x}}: $%{{y:,.0f}}<extra></extra>")
        fig.add_scatter(x=[last_day], y=[now], mode="markers", marker=dict(color=ACCENT, size=9), hoverinfo="skip")
        fig.add_annotation(x=last_day, y=now, text=f"<b>{m:%b} {money(now)}</b>", showarrow=False, xanchor="left",
                           xshift=8, font=dict(color=ACCENT, size=12))
        fig.add_annotation(x=ndays, y=typ, text=f"Typical {money(typ)}", showarrow=False, xanchor="left", xshift=8,
                           yshift=10 if abs(typ - now) < 600 else 0, font=dict(color=MUTED, size=12))
        ui.base_layout(fig, height=300)
        fig.update_layout(margin=dict(l=8, r=120, t=8, b=8))
        fig.update_xaxes(range=[0.5, ndays + 0.5], tickvals=[1, 8, 15, 22, ndays],
                         ticktext=[f"{m:%b} {d}" for d in (1, 8, 15, 22, ndays)])
        fig.update_yaxes(tickprefix="$", tickformat="~s", rangemode="tozero")
        st.plotly_chart(fig, theme=None, config=CFG, key="pace")


# -------------------------------------------------------------- one-off checks
with mid[1]:
    with ui.card():
        st.markdown("### One-off checks")
        st.caption("Single charges worth a second look: double charges, unusual amounts, spikes. "
                   "**→** opens them on Explore.")
        if not checks:
            st.caption("Nothing unusual in this period.")
        for idx, i in enumerate(checks[:6]):
            c = st.columns([5, 1], vertical_alignment="center")
            c[0].markdown(f"<div class='todo-kind' style='color:{MUTED}'>{i.kind_label}</div>"
                          f"<div style='font-size:.9rem;line-height:1.35'>{i.title}</div>", unsafe_allow_html=True)
            if c[1].button("", key=f"chk{idx}", type="tertiary", icon=":material/arrow_forward:",
                           help="Show me: open these charges on Explore"):
                ui.show_me(i.title, i.txn_ids)
                st.switch_page(ui.PAGES["explore"])
        if len(checks) > 6:
            st.caption(f"{len(checks) - 6} more in the period.")

# ------------------------------------------------------------------ to-do list
if True:
    with ui.card():
        st.markdown("### To do, ranked by dollars a year")
        st.caption("Everything ongoing that is worth acting on, biggest first. Pick a group to see only that kind; "
                   "the list scrolls in place. **Show me** opens the charges on Explore; **Mark OK** hides a finding "
                   "everywhere for this session; **How?** gives the rule.")
        # Groups at the top instead of a "Show N more" expander (Neti, Dec 11): each with its count and $ a year.
        NEW_G = "New plans to check"
        grp = lambda i: LEAK_GROUPS.get(i.kind, NEW_G)
        order = [g for g in LEAK_ORDER + [NEW_G] if any(grp(i) == g for i in todos)]
        sums = {g: (sum(i.impact for i in todos if grp(i) == g), sum(1 for i in todos if grp(i) == g)) for g in order}
        ALL = "All"
        # New plans cost money but are not savings, so they add to the count, not the dollars (matches the tile).
        lab = {ALL: f"All · {len(todos)} · {money(sum(x for g, (x, n) in sums.items() if g != NEW_G))}"} | {
            g: (f"{g} · {n}" if g == NEW_G else f"{g} · {n} · {money(x)}") for g, (x, n) in sums.items()}
        pick = st.pills("Group", [ALL] + order, key="leak_pick", default=ALL, label_visibility="collapsed",
                        format_func=lab.get) or ALL
        shown = [i for i in todos if pick == ALL or grp(i) == pick]
        if not shown:
            st.success("Nothing to do in this selection.")

        def todo(i, key):
            color = LEAK_COLOR.get(LEAK_GROUPS.get(i.kind, ""), MUTED)
            yearly = "/yr" in i.impact_label
            c = st.columns([5, 1.3])
            c[0].markdown(f"<div class='todo-kind' style='color:{color}'>{i.kind_label}</div>"
                          f"<div class='todo-title'>{i.title}</div><div class='todo-detail'>{i.detail}</div>",
                          unsafe_allow_html=True)
            c[1].markdown(f"<div class='todo-amt'>{money(i.impact)}<span>{'a year' if yearly else 'paid'}</span></div>",
                          unsafe_allow_html=True)
            with st.container(horizontal=True, gap="small"):
                if st.button("Show me", key=f"sm_{key}", type="primary"):
                    ui.show_me(i.title, i.txn_ids)
                    st.switch_page(ui.PAGES["explore"])
                if st.button("Mark OK", key=f"ok_{key}", help="Mark as expected: hides it everywhere for this session"):
                    st.session_state.dismissed.add(i.id)
                    st.rerun()
                with st.popover("How?"):
                    st.markdown(f"**How we found this**\n\n{i.how}")
            st.markdown("<hr style='margin:10px 0;border:none;border-top:1px solid #edf0f4'>", unsafe_allow_html=True)

        box = st.container(height=640, border=False) if len(shown) > 6 else st.container(border=False)
        with box:
            cols = st.columns(2, gap="large")
            for idx, i in enumerate(shown):
                with cols[idx % 2]:
                    todo(i, f"t{idx}")
        if len(shown) > 6:
            st.caption(f"Showing all {len(shown)}, biggest first. Scroll inside the list for more.")

st.page_link(ui.PAGES["recap"], label=f"Print the {m:%B} recap", icon=":material/print:")
