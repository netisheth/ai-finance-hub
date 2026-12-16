"""Shared state, filters, colours and small UI pieces used by every page."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from data import HOUSEHOLDS, data_end, load_cards, load_transactions
from insights import ATTENTION, INFO, WARNING, Insight, money, month_movers, run_all

# ---- colour system (ADR 0003, refreshed in ADR 0025): cool neutrals, one blue accent, orange = more,
# teal = less, red only for attention ----
INK, MUTED, GRID = "#101828", "#5b6472", "#edf0f4"
GREY, GREY_LIGHT = "#c3c9d2", "#e6e9ee"
ACCENT = "#257de0"
UP, DOWN, SLATE, BAND = "#e8590c", "#0f8a7e", "#475467", "#e8ecf2"
FAINT, ACCENT_LIGHT, ACCENT_TINT = "#98a2b3", "#9cc3f0", "#eef3fb"
# Cards: strong colours for lines and dots, light tints of the same hues for wide bars (swimlanes)
# (no orange, teal or amber: those mean "more", "less" and "renewal/duplicate")
CARD_COLORS = ["#257de0", "#7c3aed", "#0891b2", "#db2777", "#475467", "#98a2b3"]
CARD_TINTS = ["#9cc3f0", "#c4b5fd", "#93d3e2", "#f5a8c8", "#b4bfcd", "#d0d5dd"]
# Category colours for line charts (one per top category, colour-blind-safe order, no orange/teal clash)
CAT_COLORS = ["#257de0", "#7c3aed", "#d97706", "#db2777", "#0891b2", "#65a30d", "#92400e", "#475467",
              "#be123c", "#0e7490"]
RED, AMBER, GREEN = "#d93f3f", "#d97706", "#1f8a3a"
SEVERITY_COLOR = {ATTENTION: RED, WARNING: AMBER, INFO: GREY}
DIVERGING = [[0, GREEN], [0.5, "#d0d5dd"], [1, RED]]  # down = green, normal = grey, up = red
SEQUENTIAL = [[0, "#f4f7fb"], [1, "#2a6fc4"]]

RANGES = ["Last 3 months", "Last 6 months", "Last 12 months", "Year to date", "Last 24 months"]
FONT = '"Source Sans 3", "Source Sans Pro", -apple-system, "Segoe UI", sans-serif'


@st.cache_data
def _tx():
    return load_transactions()


@st.cache_data
def _cards():
    return load_cards()


@st.cache_data
def household_insights(hh: str) -> list[Insight]:
    return run_all(_tx(), _cards(), hh)


@st.cache_data
def rewards_sim(hh: str, mode: str) -> pd.DataFrame:
    """Card optimization simulation for the whole household, all dates (rewards.py, ADR 0019).
    Pages filter the result by transaction id, so caps are always counted over the full year/quarter."""
    from rewards import simulate
    return simulate(_tx(), _cards(), hh, mode)


@dataclass
class View:
    """Everything a page needs for the current filter selection."""
    hh: str
    hh_tx: pd.DataFrame       # all rows for the household (incl. payments)
    all_spend: pd.DataFrame   # spend rows, member/card/category filters, all dates
    spend: pd.DataFrame       # ... and inside the date range
    start: pd.Timestamp       # first month of the range
    end: pd.Timestamp         # last month of the range
    focus: pd.Timestamp       # the "this month" of the tiles (last month of range unless clicked)
    data_end: pd.Timestamp
    cards: pd.DataFrame
    filtered: bool            # any member/card/category filter active

    @property
    def months(self) -> list[pd.Timestamp]:
        return list(pd.date_range(self.start, self.end, freq="MS"))


CUSTOM = "Custom"


def _range_bounds(name: str, last_month: pd.Timestamp, first_month: pd.Timestamp):
    if name == CUSTOM and st.session_state.get("f_period"):
        a, b = (pd.Timestamp(x) for x in st.session_state.f_period)
        return max(min(a, b), first_month), min(max(a, b), last_month)
    n = {"Last 3 months": 3, "Last 6 months": 6, "Last 12 months": 12, "Last 24 months": 24}.get(name, 12)
    start = last_month.replace(month=1) if name == "Year to date" else last_month - pd.DateOffset(months=n - 1)
    return max(start, first_month), last_month


# ----------------------------------------------------------------- selection state
# One selection for the whole app (ADR 0021): period, members, cards, categories and merchants.
# Every page shows it as chips in the selection bar; every click on a chart changes it.
FILTER_KEYS = ("f_members", "f_cards", "f_cats", "f_merch")


def _reset_household():
    for k in FILTER_KEYS:
        st.session_state[k] = []
    st.session_state.focus_month = None
    st.session_state.txn_focus = None
    st.session_state.hl = None
    st.session_state.drill = None


def _reset_focus():
    st.session_state.focus_month = None
    if st.session_state.f_range != CUSTOM:
        st.session_state.f_period = None


def reset_period():
    st.session_state.f_range = "Last 12 months"
    st.session_state.f_period = None


def set_period(a: pd.Timestamp, b: pd.Timestamp):
    """Brushed or clicked months on the Explore time chart become a custom period."""
    st.session_state.f_range = CUSTOM
    st.session_state.f_period = (min(a, b).strftime("%Y-%m"), max(a, b).strftime("%Y-%m"))


def clear_filters():
    """'Clear all': member, card, category and merchant filters, a custom period and highlights."""
    for k in FILTER_KEYS:
        st.session_state[k] = []
    st.session_state.focus_month = None
    st.session_state.hl = None
    st.session_state.drill = None
    reset_period()


def remove_value(key: str, value: str):
    st.session_state[key] = [x for x in st.session_state[key] if x != value]
    if key == "f_cats" and st.session_state.get("drill") == value:
        st.session_state.drill = None


def init_state():
    _card_n[0] = 0
    if st.session_state.get("_init"):
        return
    qp = st.query_params
    st.session_state._init = True
    st.session_state.f_hh = qp.get("hh") if qp.get("hh") in HOUSEHOLDS else "H2"
    st.session_state.f_range = qp.get("range") if qp.get("range") in RANGES + [CUSTOM] else "Last 12 months"
    st.session_state.f_period = (qp["from"], qp["to"]) if qp.get("from") and qp.get("to") else None
    if st.session_state.f_range == CUSTOM and not st.session_state.f_period:
        st.session_state.f_range = "Last 12 months"
    st.session_state.f_members = qp.get_all("member")
    st.session_state.f_cards = qp.get_all("card")
    st.session_state.f_cats = qp.get_all("cat")
    st.session_state.f_merch = qp.get_all("merchant")
    st.session_state.focus_month = None
    st.session_state.dismissed = set()
    st.session_state.txn_focus = None
    st.session_state.hl = None
    st.session_state.drill = None


def _chip(label: str, key: str, on_click=None, args=(), removable=True):
    st.button(f"{label}  ✕" if removable else label, key=f"chip_{key}", on_click=on_click, args=args,
              disabled=not removable, help="Remove from the selection" if removable else None)


def filter_bar(household_only: bool = False) -> View:
    """The selection panel (ADR 0021, moved to the left sidebar in ADR 0026): household, a plain summary of
    what you are looking at, and every filter. Rendered once, for every page."""
    tx = _tx()
    hh = st.session_state.f_hh
    hh_tx = tx[tx.household_id == hh]
    cards = _cards()[_cards().household_id == hh]
    end_d = data_end(tx)
    last_month = end_d.to_period("M").to_timestamp()
    first_month = tx.date.min().to_period("M").to_timestamp()

    def widget(fn, col, label, options, key, after=None, **kw):
        # Widgets use their own "w_" keys, seeded from the persistent "f_" keys every run, because
        # Streamlit drops widget state when switching pages. The user's pick is copied into the
        # "f_" key in an on_change callback, which runs before the script; without it the seeding
        # line below overwrites the new pick with the old value and the filter never changes.
        def _sync():
            st.session_state[key] = st.session_state["w_" + key]
            if after:
                after()

        st.session_state["w_" + key] = st.session_state[key]
        val = getattr(col, fn)(label, options, key="w_" + key, on_change=_sync, **kw)
        st.session_state[key] = val
        return val

    members = sorted(hh_tx.cardholder.unique())
    card_opts = cards.card_label.tolist()
    cats = sorted(hh_tx.loc[hh_tx.is_spend, "category"].unique())
    merchants = set(hh_tx.merchant.unique())
    st.session_state.f_members = [m for m in st.session_state.f_members if m in members]
    st.session_state.f_cards = [x for x in st.session_state.f_cards if x in card_opts]
    st.session_state.f_cats = [x for x in st.session_state.f_cats if x in cats]
    st.session_state.f_merch = [x for x in st.session_state.f_merch if x in merchants]
    start, end = _range_bounds(st.session_state.f_range, last_month, first_month)
    ss = st.session_state

    # Left sidebar (ADR 0026, Neti, Dec 11): household, what you are looking at and every filter stay in
    # view on every page, under the page links, so each page starts straight with its content.
    sb = st.sidebar
    with sb:
        st.markdown("<div class='sb-head'>Household</div>", unsafe_allow_html=True)
        widget("selectbox", st, "Household", list(HOUSEHOLDS), "f_hh", format_func=HOUSEHOLDS.get,
               after=_reset_household, label_visibility="collapsed",
               help="Switch between the three sample households.")
        if not household_only:   # Ask my cards: only the household applies (Neti, Dec 16)
            period = f"{start:%b %Y}" if start == end else f"{start:%b %Y} – {end:%b %Y}"
            who = ", ".join(ss.f_members) if ss.f_members else "Whole household"
            what = ", ".join(ss.f_cats + ss.f_merch) if (ss.f_cats or ss.f_merch) else "All spending"
            cards_txt = f"<br>{len(ss.f_cards)} card{'s' * (len(ss.f_cards) > 1)}" if ss.f_cards else ""
            st.markdown(f"<div class='sb-head'>Looking at</div><div class='sb-look'><b>{period}</b><br>{who}<br>{what}"
                        f"{cards_txt}</div>", unsafe_allow_html=True)
            if any(ss[k] for k in FILTER_KEYS) or ss.f_range == CUSTOM:
                st.button("Clear all filters", type="tertiary", on_click=clear_filters, key="sel_clear",
                          icon=":material/close:", help="Back to the whole household, last 12 months")
            st.markdown("<div class='sb-head'>Filters</div>", unsafe_allow_html=True)
            ranges = RANGES + ([CUSTOM] if ss.f_range == CUSTOM else [])
            widget("selectbox", st, "Period", ranges, "f_range", after=_reset_focus,
                   help="Ranges end at the last month in the data. On Explore you can also click or drag across the "
                        "monthly bars to pick any period, which shows here as Custom.")
            if ss.f_range == CUSTOM:
                _chip(f"{period}", "period", reset_period)
            widget("multiselect", st, "Member", members, "f_members", placeholder="All members",
                   help="Who made the charge (the cardholder).")
            widget("multiselect", st, "Card", card_opts, "f_cards", placeholder="All cards")
            widget("multiselect", st, "Category", cats, "f_cats", placeholder="All categories")
            widget("multiselect", st, "Merchant", sorted(merchants), "f_merch", placeholder="All merchants",
                   help="Charts on Explore and Bills set this when you click a merchant.")
        st.markdown(f"<div class='sb-foot'>Sample data through {end_d:%b %-d, %Y}</div>", unsafe_allow_html=True)

    start, end = _range_bounds(ss.f_range, last_month, first_month)  # a widget callback may have changed it
    spend_all = hh_tx[hh_tx.is_spend]
    sel = spend_all
    if ss.f_members:
        sel = sel[sel.cardholder.isin(ss.f_members)]
    if ss.f_cards:
        sel = sel[sel.card_label.isin(ss.f_cards)]
    if ss.f_cats:
        sel = sel[sel.category.isin(ss.f_cats)]
    if ss.f_merch:
        sel = sel[sel.merchant.isin(ss.f_merch)]
    focus = end
    spend = sel[(sel.month >= start) & (sel.month <= end)]

    # Keep the view in the URL so it can be bookmarked or shared.
    q = {"hh": hh, "range": ss.f_range}
    if ss.f_range == CUSTOM:
        q["from"], q["to"] = start.strftime("%Y-%m"), end.strftime("%Y-%m")
    for key, name in (("f_members", "member"), ("f_cards", "card"), ("f_cats", "cat"), ("f_merch", "merchant")):
        if ss[key]:
            q[name] = ss[key]
    st.query_params.from_dict(q)

    filtered = bool(ss.f_members or ss.f_cards or ss.f_cats or ss.f_merch)
    return View(hh, hh_tx, sel, spend, start, end, focus, end_d, cards, filtered)


def spend_for(v: View, exclude: tuple = (), start=None, end=None) -> pd.DataFrame:
    """Household spend with the selection applied, except the dimensions named in `exclude`
    ("member", "card", "cat", "merch"). A chart that sets a filter by click uses this to keep showing
    all of its own values and highlight the picked ones, instead of shrinking to the pick (ADR 0018)."""
    s = v.hh_tx[v.hh_tx.is_spend]
    for dim, col, key in (("member", "cardholder", "f_members"), ("card", "card_label", "f_cards"),
                          ("cat", "category", "f_cats"), ("merch", "merchant", "f_merch")):
        if dim not in exclude and st.session_state[key]:
            s = s[s[col].isin(st.session_state[key])]
    start, end = start or v.start, end or v.end
    return s[(s.month >= start) & (s.month <= end)]


def sel_key(name: str) -> str:
    """Chart key that changes whenever the selection changes, so a chart never keeps a stale click
    selection after the page state moved on (and a second click always registers)."""
    ss = st.session_state
    return (f"{name}|{ss.f_hh}|{ss.f_range}|{ss.get('f_period')}|{ss.f_members}|{ss.f_cards}|{ss.f_cats}"
            f"|{ss.f_merch}|{ss.get('drill')}")


def add_filter(key: str, value: str):
    cur = list(st.session_state.get(key, []))
    st.session_state[key] = [v for v in cur if v != value] if value in cur else cur + [value]


def active_filter_note(v: View):
    """The selection bar names the selection now; pages keep a one-line data note."""
    st.caption(f"Data through {v.data_end:%b %d, %Y} · sample data")


# ------------------------------------------------------------- shared page pieces (ADR 0025)
def period_label(v: View) -> str:
    rng = st.session_state.f_range
    span = f"{v.start:%b %Y}" if v.start == v.end else f"{v.start:%b %Y} – {v.end:%b %Y}"
    return span if rng == CUSTOM else f"{rng} ({span})"


def page_header(title: str, subtitle: str, v: View):
    """Same top on every page: a title, what the page answers, and the data note."""
    st.markdown(f"<div class='pg-title'>{title}</div><div class='pg-sub'>{subtitle}</div>", unsafe_allow_html=True)


_card_n = [0]


def card():
    """A white, padded card (every chart or list sits in one). Keys only need to be unique per run."""
    _card_n[0] += 1
    return st.container(border=True, key=f"card_{_card_n[0]}")


def tile(col, label: str, value: str, sub: str = "", tone: str | None = None, help: str | None = None):
    """Headline number tile. tone 'up' = spending more (orange), 'down' = less (teal)."""
    color = {"up": UP, "down": DOWN}.get(tone, MUTED)
    tip = f" <span class='tile-help' title=\"{help}\">ⓘ</span>" if help else ""
    col.markdown(f"<div class='tile'><div class='tile-label'>{label}{tip}</div><div class='tile-value'>{value}</div>"
                 f"<div class='tile-sub' style='color:{color}'>{sub}</div></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------- insights
def insights_for(v: View, feed_only=True) -> list[Insight]:
    """Insights for the household, limited to the date range and current filters."""
    items = household_insights(v.hh) + month_movers(v.all_spend, v.focus, v.hh)
    out = []
    for i in items:
        if feed_only and not i.in_feed:
            continue
        if i.id in st.session_state.dismissed:
            continue
        if not (v.start <= i.date.to_period("M").to_timestamp() <= v.end):
            continue
        if st.session_state.f_cards and i.cards and not set(i.cards) & set(st.session_state.f_cards):
            continue
        if st.session_state.f_members or st.session_state.f_cats or st.session_state.f_merch:
            ids = set(v.all_spend.transaction_id)
            if i.txn_ids and not ids & set(i.txn_ids):
                continue
        out.append(i)
    order = {ATTENTION: 0, WARNING: 1, INFO: 2}
    return sorted(out, key=lambda i: (order[i.severity], -i.impact))


def findings_for(v: View) -> tuple[list[Insight], list[Insight]]:
    """One findings list (ADR 0022): rule insights plus card switches, limited to the selection.
    Returns (to-dos ranked by dollars a year, one-off checks)."""
    from findings import card_switches, split
    from rewards import HOUSEHOLD
    sim = rewards_sim(v.hh, HOUSEHOLD)
    sim = sim[sim.transaction_id.isin(set(v.spend.transaction_id))]
    holder = dict(zip(v.cards.card_label, v.cards.cardholder))
    sw = [i for i in card_switches(sim, v.hh, HOUSEHOLD, len(v.months), holder)
          if i.id not in st.session_state.dismissed]
    return split(insights_for(v) + sw)


def show_me(label: str, ids: list[str]):
    """'Show me' on a finding: select what produced it and open Explore with its rows highlighted.
    The selection is derived from the rows: one merchant, else one category; one card; their months."""
    tx = _tx()
    rows = tx[tx.transaction_id.isin(set(ids))]
    ss = st.session_state
    if rows.empty:
        return
    for k_ in FILTER_KEYS:
        ss[k_] = []
    if rows.merchant.nunique() == 1:
        ss.f_merch = [rows.merchant.iloc[0]]
    elif rows.category.nunique() == 1:
        ss.f_cats = [rows.category.iloc[0]]
    if rows.card_label.nunique() == 1:
        ss.f_cards = [rows.card_label.iloc[0]]
    lo, hi = rows.month.min(), rows.month.max()
    if hi - lo < pd.Timedelta(days=330):  # widen short spans to a year so the context shows
        lo = max(hi - pd.DateOffset(months=11), tx.month.min())
    set_period(lo, hi)
    ss.drill = None
    ss.hl = {"label": label, "ids": list(ids)}


def queue_explore():
    """For chart callbacks, where switching page is not allowed: app.py follows it on the rerun."""
    st.session_state._goto_explore = True


def go_to_transactions(label: str, ids: list[str]):
    st.session_state.txn_focus = {"label": label, "ids": list(ids)}
    st.switch_page(PAGES["transactions"])


def queue_transactions(label: str, ids: list[str]):
    """For chart callbacks, where switching page is not allowed: app.py follows it on the rerun."""
    st.session_state._goto = {"label": label, "ids": list(ids)}


def follow_queued():
    if st.session_state.pop("_goto_explore", False):
        st.switch_page(PAGES["explore"])
    goto = st.session_state.pop("_goto", None)
    if goto:
        go_to_transactions(goto["label"], goto["ids"])


def insight_card(i: Insight, key: str, compact=False):
    color = SEVERITY_COLOR[i.severity]
    with st.container(border=True):
        st.markdown(
            f"<div style='border-left:4px solid {color};padding-left:10px;margin:-2px 0 2px 0'>"
            f"<div style='font-size:0.78rem;color:{MUTED};text-transform:uppercase;letter-spacing:.04em'>"
            f"{i.kind_label} · <b style='color:{INK}'>{i.impact_label}</b></div>"
            f"<div style='font-weight:600;font-size:1rem;line-height:1.3;margin-top:2px'>{i.title}</div>"
            + ("" if compact else f"<div style='color:#3d3d3d;font-size:0.84rem;line-height:1.35;margin-top:4px'>{i.detail}</div>")
            + "</div>", unsafe_allow_html=True)
        b = st.columns([1, 1, 1.1], gap="small")
        if b[0].button("View", key=f"v_{key}", help="Open the exact transactions behind this insight",
                       width="stretch"):
            go_to_transactions(i.title, i.txn_ids)
        if b[1].button("Mark OK", key=f"d_{key}", help="Mark as expected: hides this card for the session",
                       width="stretch"):
            st.session_state.dismissed.add(i.id)
            st.rerun()
        with b[2].popover("How?", width="stretch"):
            st.markdown(f"**How we found this**\n\n{i.how}")
            if compact:
                st.markdown(i.detail)


def base_layout(fig, height=320, **kw):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=8, b=8), plot_bgcolor="white", paper_bgcolor="white",
        font=dict(family=FONT, size=12, color=INK), hoverlabel=dict(bgcolor="white", font_size=12, font_family=FONT),
        **({"showlegend": False} | kw))
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickcolor=GRID, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True)
    return fig


def k(x: float) -> str:
    return f"${x / 1000:,.1f}k" if abs(x) >= 10000 else f"${x:,.0f}"


PAGES: dict = {}
__all__ = ["money"]
