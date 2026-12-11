"""Card rewards: get more from the cards the household already holds (Phase 4, ADR 0014, 0019).

Every purchase is compared with the best card the family already has, under the editable reward
rules in data/rewards/. Never suggests, ranks or links to cards the household does not hold.
All values are estimates: points are turned into dollars at a stated cents-per-point value.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.colors import hex_to_rgb

import ui
from insights import INFO, Insight
from rewards import HOUSEHOLD, OWN, best_card_now, load_rules
from ui import ACCENT, GREY, INK, MUTED, k

v: ui.View = st.session_state.view
CFG = {"displayModeBar": False}


def usd(x: float) -> str:
    """Whole dollars everywhere on this page: rewards are estimates, cents would suggest false precision."""
    return f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


MODES = {HOUSEHOLD: "Any family card", OWN: "Each person's own cards"}

head = st.columns([3, 1.5])
with head[0]:
    ui.page_header("Card rewards", "Are the right cards paying? Only cards the family already holds.", v)
# Widget state is dropped on page switches, so seed it from a persistent key (same pattern as ui.filter_bar).
st.session_state.setdefault("rw_mode", HOUSEHOLD)
st.session_state["w_rw_mode"] = st.session_state.rw_mode


def _set_mode():
    st.session_state.rw_mode = st.session_state.w_rw_mode or HOUSEHOLD


head[1].segmented_control(
    "Compare each purchase with", list(MODES), format_func=MODES.get, key="w_rw_mode", on_change=_set_mode,
    help="Any family card: assumes anyone can use any household card (for example as an authorized user). "
         "Each person's own cards: a purchase can only move to a card in the same person's name.")
mode = st.session_state.rw_mode

sim = ui.rewards_sim(v.hh, mode)
r = sim[sim.transaction_id.isin(set(v.spend.transaction_id))]
if r.empty:
    st.info("No purchases match these filters.")
    st.stop()

n_months = len(v.months)
per_year = 12 / n_months
spend, earned, plan = r.amount.sum(), r.earned.sum(), r.plan_value.sum()
missed = plan - earned
moved = r[r.moved]

# ------------------------------------------------------------------ tiles
t = st.columns(4)
ui.tile(t[0], "Rewards earned", usd(earned), f"{earned / spend:.1%} back on {k(spend)}",
        help="Cash back plus points turned into dollars at the stated cents-per-point value (see 'How this is worked "
             "out' below). Fees, interest and card payments earn nothing; refunds take rewards back.")
ui.tile(t[1], "With the best family card", usd(plan), f"{plan / spend:.1%} back",
        help="The same purchases, each put on the household card that pays most for it at the time, counting spend "
             "caps and this quarter's rotating categories. An estimate, not a promise.")
ui.tile(t[2], "Missed (estimate)", usd(missed),
        f"about {usd(missed * per_year)} a year" if n_months != 12 else "over the last 12 months",
        tone="up" if missed >= 1 else None,
        help="Best-card total minus what was earned. Annual fees do not change it: the cards are already held either "
             "way. See the card scorecard for fees.")
on_best = 1 - moved.amount.sum() / spend
ui.tile(t[3], "On the best card already", f"{on_best:.0%}", f"{len(moved):,} of {len(r):,} purchases could move",
        help="Share of purchase dollars already on the card that pays the most for them.")


def _rgba(c: str, a: float) -> str:
    rr, g, b = hex_to_rgb(c)
    return f"rgba({rr},{g},{b},{a})"


# ------------------------------------------------------------ card fit matrix (ADR 0024)
# Categories down, the family's cards across. Cell = what that card pays back on the category's actual
# purchases (merchant- and quarter-aware, before spend caps); dot = where the money went (size = share);
# ring = the card(s) the cap-aware best-card plan puts it on. One picture replaces the two missed-value
# bar charts: where the dot and the ring sit apart, there is money to win back.
holder = dict(zip(v.cards.card_label, v.cards.cardholder))
rc = sim[sim.transaction_id.isin(set(ui.spend_for(v, exclude=("cat",)).transaction_id))]
rc = rc[rc.amount > 0]
hc = v.cards[v.cards.household_id == v.hh] if "household_id" in v.cards else v.cards
card_order = list(hc.card_label)
_rules = load_rules()
_card_rules = {c.card_label: _rules[(c.card_issuer, c.card_product)] for c in hc.itertuples()}
kinds_q = (rc.assign(q=rc.date.dt.year.astype(str) + "Q" + rc.date.dt.quarter.astype(str))
           .groupby(["category", "subcategory", "merchant", "q"]).amount.sum().reset_index())
rate = {}
for card, rules in _card_rules.items():
    vpd = [next(r for r in rules if r.matches(a.category, a.subcategory, a.merchant, a.q)).value_per_dollar
           for a in kinds_q.itertuples()]
    val = (kinds_q.amount * vpd).groupby(kinds_q.category).sum()
    rate[card] = val / kinds_q.groupby("category").amount.sum()
rate = pd.DataFrame(rate)[card_order]
cat_g = rc.groupby("category").agg(spend=("amount", "sum"), earned=("earned", "sum"), plan=("plan_value", "sum"))
cat_g["missed"] = (cat_g.plan - cat_g.earned).clip(lower=0)
cat_g = cat_g[cat_g.spend > 0].sort_values(["missed", "spend"], ascending=False)
share = (rc.groupby(["category", "card_label"]).amount.sum() / rc.groupby("category").amount.sum()).unstack(fill_value=0)
share = share.reindex(index=cat_g.index, columns=card_order, fill_value=0)
# Ring every card the cap-aware plan puts at least a quarter of the category on: once a cap is used up
# (Amex's 6% on groceries stops at $6,000 a year) the plan moves the rest, so a row can have two rings.
plan_sh = rc.groupby(["category", "plan_card"]).amount.sum() / rc.groupby("category").amount.sum()
best_cards = {c: [card for (cc, card), s_ in plan_sh.items() if cc == c and s_ >= 0.25] for c in cat_g.index}
rate = rate.reindex(cat_g.index)
picked = st.session_state.f_cats

with ui.card():
    st.markdown("### Which card fits each kind of spending")
    st.caption("Rows = categories, columns = the family's cards. Cell = % back that card pays on these purchases "
               "(before spend caps). ● = where the money went (bigger = more of it); ◯ = the best family card, counting caps (two rings when a cap runs out part-way through the year). "
               "Where the dot and the ring sit apart, there is money to win back: the row label says how much. "
               "**Click a row** to filter the page to that category; click it again to clear.")
    ylab = [(f"<b>{c}</b>" if c in picked else c) + "<br>"
            + (f"<span style='color:#e8590c'>${m:,.0f} missed</span>" if m >= 1 else "<span style='color:#5b6472'>on the best card</span>")
            for c, m in zip(cat_g.index, cat_g.missed)]
    xlab = [f"{c.split(' ••')[0]}<br>••{c.split('••')[-1]} · {holder.get(c, '')}" for c in card_order]
    # Numeric axes so the rate label can sit beside the dot instead of under it.
    yi = {c: j for j, c in enumerate(cat_g.index)}
    xi = {c: i for i, c in enumerate(card_order)}
    z = rate.values * 100
    fig = go.Figure(go.Heatmap(z=z, x=list(range(len(card_order))), y=list(range(len(cat_g))),
                               colorscale=[[0, "#f4f6f9"], [1, "#9cc3f0"]], showscale=False, xgap=3, ygap=3,
                               hoverinfo="skip"))
    DX = 0.16  # dot and ring left of centre, rate right of it
    fig.add_scatter(x=[i + DX for c in cat_g.index for i in range(len(card_order))],
                    y=[yi[c] for c in cat_g.index for _ in card_order], mode="text", hoverinfo="skip",
                    text=[f"{x:.1f}%".replace(".0%", "%") for row in z for x in row],
                    textfont=dict(size=12, color=INK), showlegend=False)
    # invisible click layer: one big marker per cell, carrying the category
    offs = (-0.3, 0, 0.3)
    fig.add_scatter(x=[i + o for _ in cat_g.index for i in range(len(card_order)) for o in offs],
                    y=[yi[c] for c in cat_g.index for _ in card_order for _o in offs],
                    customdata=[[c] for c in cat_g.index for _ in card_order for _o in offs], mode="markers",
                    showlegend=False,
                    marker=dict(symbol="square", size=40, opacity=0.01, color="white"),
                    hovertemplate="<b>%{customdata[0]}</b><br><i>Click to filter to this category</i><extra></extra>")
    # Every marker carries its category, so a click anywhere in a row (dot, ring or cell) selects it.
    bx, by_, bc = [], [], []
    for cat, cs in best_cards.items():
        for card in cs:
            if card in xi and cat in yi:
                bx.append(xi[card] - DX); by_.append(yi[cat]); bc.append([cat])
    fig.add_scatter(x=bx, y=by_, mode="markers", showlegend=False, customdata=bc,
                    hovertemplate="<b>%{customdata[0]}</b>: best family card<extra></extra>",
                    marker=dict(size=28, color="rgba(255,255,255,0.01)", line=dict(color=ACCENT, width=2.5)))
    dx, dy, ds, dh, dc = [], [], [], [], []
    for cat in cat_g.index:
        for card in card_order:
            s_ = share.loc[cat, card]
            if s_ > 0.005:
                dx.append(xi[card] - DX); dy.append(yi[cat]); ds.append(6 + 16 * s_ ** 0.5); dc.append([cat])
                dh.append(f"<b>{cat}</b> on {card}<br>{s_:.0%} of it went here · {rate.loc[cat, card]:.1%} back"
                          "<br><i>Click to filter to this category</i>")
    fig.add_scatter(x=dx, y=dy, mode="markers", marker=dict(size=ds, color=INK, opacity=0.85), hovertext=dh,
                    customdata=dc, hovertemplate="%{hovertext}<extra></extra>", showlegend=False)
    for c in picked:
        if c in yi:
            fig.add_shape(type="rect", x0=-0.5, x1=len(card_order) - 0.5, y0=yi[c] - 0.5, y1=yi[c] + 0.5,
                          line=dict(color=ACCENT, width=2), fillcolor="rgba(0,0,0,0)")
    ui.base_layout(fig, height=70 + 46 * len(cat_g))
    fig.update_layout(margin=dict(l=8, r=8, t=8, b=8))
    fig.update_xaxes(side="top", showgrid=False, zeroline=False, tickfont=dict(size=12), fixedrange=True,
                     tickvals=list(range(len(card_order))), ticktext=xlab, range=[-0.5, len(card_order) - 0.5])
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont=dict(size=12), fixedrange=True,
                     tickvals=list(range(len(cat_g))), ticktext=ylab)

    def _on_fit(key):
        pts = st.session_state[key].selection.points
        if pts and pts[0].get("customdata"):
            ui.add_filter("f_cats", pts[0]["customdata"][0])

    fk = ui.sel_key("rw_fit")
    st.plotly_chart(fig, theme=None, key=fk, on_select=lambda: _on_fit(fk), selection_mode="points", config=CFG)

# ------------------------------------------------------------ biggest switches
sw = (moved.groupby(["category", "card_label", "plan_card"])
      .agg(spend=("amount", "sum"), earned=("earned", "sum"), plan=("plan_value", "sum"), n=("amount", "size"),
           last=("date", "max"), ids=("transaction_id", list),
           rule_now=("earned_rule", lambda x: x.mode().iloc[0]), rule_best=("plan_rule", lambda x: x.mode().iloc[0]))
      .reset_index())
sw["missed"] = sw.plan - sw.earned
sw = sw[sw.missed >= 10].sort_values("missed", ascending=False).head(4)

st.markdown("### Biggest switches")
if sw.empty:
    st.caption("No switch here would add $10 or more in this period: the family is already using its cards well.")
else:
    st.caption(f"The purchases where another family card pays clearly more ({v.start:%b %Y}-{v.end:%b %Y}). They also appear in the Home to-do list, and Mark OK hides them in both. "
               "**View** opens the purchases behind each one.")
    cols = st.columns(2, gap="medium")
    for j, s in enumerate(sw.itertuples()):
        who = holder.get(s.plan_card, "")
        ins = Insight(
            id=f"rw|{v.hh}|{mode}|{s.category}|{s.card_label}|{s.plan_card}", household_id=v.hh, kind="card_switch",
            kind_label="Card switch", severity=INFO,
            title=f"{s.category} on {s.card_label} earned ${s.earned:,.0f}; on {s.plan_card} it would have been about ${s.plan:,.0f}",
            detail=f"${s.spend:,.0f} over {s.n} purchases. Now: {s.rule_now}. Instead: {s.rule_best} "
                   f"({who}'s card). About ${s.missed * per_year:,.0f} a year.",
            how="Each purchase is valued on every household card using the reward rules in data/rewards/, counting "
                "spend caps and rotating quarters in date order; points at the stated cents-per-point value. "
                "An estimate: merchant coding at the card network can differ.",
            impact=s.missed, impact_label=f"+${s.missed:,.0f} est.", date=s.last, txn_ids=s.ids,
            cards=[s.card_label, s.plan_card])
        if ins.id in st.session_state.dismissed:
            continue
        with cols[j % 2]:
            ui.insight_card(ins, key=f"rw{j}")

# ------------------------------------------------------- cheat sheet + scorecard
def _is_base(rule) -> bool:
    return rule.category == "*" and not rule.merchants and not rule.period


q = f"{v.end.year}Q{v.end.quarter}"
owners = [None] if mode == HOUSEHOLD else sorted(v.cards.cardholder.unique())
el = v.spend[v.spend.transaction_id.isin(set(sim.transaction_id))]
kinds = el.groupby(["category", "subcategory"]).amount.sum()
kinds = kinds[kinds > 0]

# One row per kind of purchase whose best card wins on a bonus rule; purchases where the best card only
# wins on its flat base rate collapse into one "Everything else" row, so the sheet stays short enough to remember.
special, rest_spend, rest_used = [], 0.0, []
for (cat, sub), amt in kinds.items():
    g = el[(el.category == cat) & (el.subcategory == sub)]
    picks = {o: best_card_now(v.cards, v.hh, cat, sub, q, g.merchant.mode().iloc[0], owner=o) for o in owners}
    if all(not rk or _is_base(rk[0][1]) for rk in picks.values()):
        rest_spend += amt
        rest_used.append(g)
        continue
    special.append({"cat": cat, "sub": sub, "spend": amt, "picks": picks,
                    "used": g.groupby("card_label").amount.sum().idxmax()})


def _cell(rk):
    if not rk:
        return "-", ""
    card, rule = rk[0]
    why = rule.earns
    if rule.cap is not None and len(rk) > 1:
        why += f"; after the cap, {rk[1][0]}"
    return card, why


rows = []
for cat in dict.fromkeys(x["cat"] for x in special):
    items = [x for x in special if x["cat"] == cat]
    # One row for the whole category when every kind of purchase in it has the same best card(s).
    whole = (len(items) == len(kinds[cat])
             and len({tuple(_cell(i["picks"][o])[0] for o in owners) for i in items}) == 1)
    groups = [(cat, items)] if whole else [(f"{cat}: {i['sub']}", [i]) for i in items]
    for name, its in groups:
        top = max(its, key=lambda i: i["spend"])
        rec = {"For": name, "Spend": usd(sum(i["spend"] for i in its)), "_s": sum(i["spend"] for i in its)}
        for o in owners:
            card, why = _cell(top["picks"][o])
            rec["Use" if o is None else f"{o} uses"] = card
            rec["Earns" if o is None else f"{o}: earns"] = why
        rec["Mostly on now"] = top["used"]
        rows.append(rec)
rows.sort(key=lambda r: -r["_s"])
if rest_spend > 0:
    rec = {"For": "Everything else", "Spend": usd(rest_spend), "_s": rest_spend}
    for o in owners:
        hc = v.cards if o is None else v.cards[v.cards.cardholder == o]
        rk = best_card_now(hc, v.hh, "*", "", q, "")
        card, rule = rk[0]
        rec["Use" if o is None else f"{o} uses"] = card
        rec["Earns" if o is None else f"{o}: earns"] = rule.earns
    rec["Mostly on now"] = pd.concat(rest_used).groupby("card_label").amount.sum().idxmax()
    rows.append(rec)
sheet = pd.DataFrame(rows).drop(columns="_s")
if mode == HOUSEHOLD:
    sheet.insert(len(sheet.columns), "OK", ["✓" if a == b else "" for a, b in zip(sheet.Use, sheet["Mostly on now"])])

with ui.card():
    st.markdown("### Which card to use for what")
    st.caption(f"The family cheat sheet for **Q{v.end.quarter} {v.end.year}** (rotating categories change each quarter), "
               "ranked by how much you spend there. Only cards the household already holds. "
               "✓ = the family mostly uses the best card already.")
    st.dataframe(sheet, hide_index=True, width="stretch",
                 column_config={"Spend": st.column_config.TextColumn("Spend", width="small",
                                                                     help="Spend in the date range"),
                                "Earns": st.column_config.TextColumn("Earns", width="large"),
                                "OK": st.column_config.TextColumn("✓", width="small")})
    st.download_button("Download cheat sheet (CSV)", sheet.to_csv(index=False),
                       file_name=f"card-cheat-sheet-{v.hh}-{q}.csv", mime="text/csv", type="tertiary",
                       icon=":material/download:")

with ui.card():
    st.markdown("### Is each card paying for itself?")
    st.caption(f"Whole household, {v.start:%b %Y}-{v.end:%b %Y} (member, card and category filters are not applied, "
               f"so fees compare fairly). Fee = the annual fee for these {n_months} months.")
    rr = sim[(sim.month >= v.start) & (sim.month <= v.end)]
    sc = v.cards[["card_label", "cardholder", "annual_fee"]].copy()
    fee = sc.annual_fee * n_months / 12
    earned_c = sc.card_label.map(rr.groupby("card_label").earned.sum()).fillna(0)
    plan_c = sc.card_label.map(rr.groupby("plan_card").plan_value.sum()).fillna(0)
    verdict = [("No annual fee" if f == 0 else "Pays for itself" if e >= f else
                "Pays for itself with the cheat sheet" if p >= f else "Earns less than its fee")
               for f, e, p in zip(fee, earned_c, plan_c)]
    tbl = pd.DataFrame({"Card": sc.card_label + " (" + sc.cardholder + ")", "Fee": fee.map(usd),
                        "Rewards earned": earned_c.map(usd), "After fee": (earned_c - fee).map(usd),
                        "With the cheat sheet": plan_c.map(usd), "After fee then": (plan_c - fee).map(usd),
                        "Verdict": verdict})
    st.dataframe(tbl, hide_index=True, width="stretch", column_config={
        "With the cheat sheet": st.column_config.TextColumn(
            help="Rewards this card would earn if every purchase went on the best family card")})
    bad = tbl[tbl.Verdict == "Earns less than its fee"]
    if len(bad):
        st.caption(f"⚠ {', '.join(bad.Card)}: rewards do not cover the fee even when used well. "
                   "Worth weighing its other benefits before the next renewal.")

with st.expander("How this is worked out (and its limits)"):
    progs = __import__("rewards").load_programs()
    pts = progs[progs.reward_unit == "points"]
    st.markdown(
        "- **Only cards you already hold.** The app never suggests or links to new cards.\n"
        "- **Rules are data, not code:** `data/rewards/reward_rules.csv` (earn rates, caps, rotating quarters) and "
        "`data/rewards/reward_programs.csv` (cash or points, cents per point). Edit them when terms change.\n"
        "- **Points to dollars:** " + ", ".join(f"{p.card_issuer} {p.card_product} at {p.cents_per_point:g}¢ a point"
                                               for p in pts.itertuples()) + ". Real value depends on how you redeem.\n"
        "- **Caps and rotating categories** are applied in date order, separately for what happened and for the "
        "best-card plan. Rotating 5% categories assume they were activated each quarter.\n"
        "- **Merchant coding** at the card network can differ from our categories (for example, warehouse clubs do "
        "not count as supermarkets on Amex), so treat every figure as an estimate.\n"
        "- **Annual fees** do not change missed value, since the cards are held either way; the scorecard weighs them.\n"
        "- Statement credits, sign-up bonuses, travel-portal rates and purchase protections are not counted.")
