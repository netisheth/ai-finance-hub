"""Ask my cards: questions about rewards, fees and benefits, answered only from the card issuers' terms.

The Week 2 RAG assistant (ask_backend.py wraps notebooks/learn/lab.py) as one focused page: starter
questions picked from the household's own cards, then a conversation where every fact carries a [n]
source and "Not in the documents." gets its own calm style. Only the household filter applies here.
"""
import html
import re

import pandas as pd
import streamlit as st

import ask_backend as ab
import ui
from data import HOUSEHOLDS

v: ui.View = st.session_state.view
covered, missing = ab.household_cards(v.cards)
hist_key = f"ask_hist_{v.hh}"
history: list[dict] = st.session_state.setdefault(hist_key, [])
ANY = "Any card"

st.markdown("""<style>
  .ask-col {max-width: 780px; margin: 0 auto;}
  .cite {display:inline-block; min-width:18px; padding:0 5px; margin:0 1px; border-radius:5px; background:#e3edfb;
    color:#1d5fb8; font-size:.75rem; font-weight:700; line-height:18px; text-align:center; vertical-align:1px;}
  .ask-q {margin-left:auto; width:fit-content; max-width:80%; padding:10px 16px; border-radius:14px 14px 4px 14px;
    background:#257de0; color:#fff; font-size:1rem; line-height:1.45; margin-bottom:14px;}
  .ask-refusal-title {font-size:1.06rem; font-weight:700; color:#101828;}
  .ask-refusal-why {color:#475467; font-size:.92rem; margin-top:2px;}
  .ask-src {display:inline-flex; gap:6px; align-items:center; padding:3px 10px 3px 4px; border:1px solid #e3e7ee;
    border-radius:14px; font-size:.82rem; color:#344054; margin:0 6px 6px 0; background:#fff;}
  .ask-because {color:#5b6472; font-size:.84rem;}
  .ask-foot {color:#5b6472; font-size:.84rem; border-top:1px solid #e3e7ee; padding-top:10px; margin-top:8px;}
  [class*="st-key-ask_ans_"] {background:#fff; border:1px solid #e3e7ee !important; border-radius:12px !important;
    padding:16px 20px 10px !important;}
  [class*="st-key-ask_ref_"] {background:#fafaf8; border:1px dashed #b9bfc9 !important; border-radius:12px !important;
    padding:14px 20px 18px !important;}
  [class*="st-key-ask_sug_"] {background:#fff; border:1px solid #e3e7ee !important; border-radius:10px !important;
    padding:10px 14px !important;}
</style>""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------- starter questions
def _suggestions() -> list[tuple[str, str]]:
    """(question, why it is suggested) for the household's cards that the documents cover."""
    out = []
    spend = v.hh_tx[v.hh_tx.is_spend & (v.hh_tx.month > v.data_end - pd.DateOffset(months=12))]
    for label, name in covered:
        fee = v.cards.loc[v.cards.card_label == label, "annual_fee"].iloc[0]
        if name == "Amex Gold":
            if fee:
                out.append((f"How do I get the ${fee:,.0f} Amex Gold fee back in credits?",
                            f"{label} has a ${fee:,.0f} annual fee"))
            groc = spend[(spend.category == "Groceries") & (spend.card_label != label)].amount.sum()
            if groc > 0:
                out.append(("Do warehouse clubs and superstores count as supermarkets for Amex Gold 4X?",
                            f"${groc:,.0f} of groceries in the last 12 months went on other cards"))
            out.append(("When do the Amex Gold monthly credits reset, and do unused credits roll over?",
                        f"{label} has monthly credits"))
        elif name == "Citi Double Cash":
            out.append(("Does the Citi Double Cash charge a foreign transaction fee?", f"{label} is one of your cards"))
            out.append(("What trip delay coverage does the Citi Double Cash have?",
                        "See what happens when the terms don't cover something"))
        elif name == "Discover it":
            out.append(("I forgot to activate Discover's 5% categories until mid-quarter. Do my earlier purchases earn 5%?",
                        f"{label} has 5% categories you activate each quarter"))
            out.append(("Which Discover 5% categories run from January to March 2027?",
                        f"{label} rotates its 5% categories every quarter"))
        elif name == "Chase Sapphire Preferred":
            out.append(("What travel-delay coverage do I get, and after how many hours?", f"{label} is one of your cards"))
    return out[:3]


GENERAL = ["Which card has no foreign transaction fee?", "Which card covers rental-car damage, and is it primary?"]


def _queue(q: str):
    st.session_state.ask_pending = q


def _clear():
    st.session_state[hist_key] = []


# ----------------------------------------------------------------------------- one answer
def _cite(text: str) -> str:
    t = html.escape(text, quote=False)
    return re.sub(r"\[(\d+)\]", r"<span class='cite'>\1</span>", t)


def _show_turn(i: int, turn: dict):
    st.markdown(f"<div class='ask-q'>{html.escape(turn['q'])}</div>", unsafe_allow_html=True)
    r = turn.get("result")
    if turn.get("error"):
        st.error(turn["error"])
        return
    if r["refused"]:
        why = {"weak evidence": "The search found nothing close enough to this question in the card terms.",
               "bad citations": "The draft answer didn't point to its sources, so it was held back."}.get(
            r["reason"], "The card terms don't answer this, so there is nothing to quote. Check with the issuer.")
        with st.container(key=f"ask_ref_{i}"):
            st.markdown(f"<div class='ask-refusal-title'>{ab.REFUSAL}</div><div class='ask-refusal-why'>{why}</div>",
                        unsafe_allow_html=True)
        return
    with st.container(key=f"ask_ans_{i}"):
        st.markdown(_cite(r["answer"]), unsafe_allow_html=True)
        cited = [s for s in r["sources"] if s["cited"]]
        chips = "".join(f"<span class='ask-src'><span class='cite'>{s['n']}</span>{s['card']} · "
                        f"{ab.doc_name(s['doc'])}, p. {s['page']}</span>" for s in cited)
        st.markdown(f"<div style='margin-top:6px'>{chips}</div>", unsafe_allow_html=True)
        with st.expander("Show the quotes and how it searched"):
            for s in cited:
                st.markdown(f"<span class='cite'>{s['n']}</span> **{s['card']}** · {ab.doc_name(s['doc'])}, page {s['page']}",
                            unsafe_allow_html=True)
                st.markdown(f"<div style='color:#475467;font-size:.88rem;margin:-6px 0 10px'>“{html.escape(ab.quote(s['text']))}”</div>",
                            unsafe_allow_html=True)
            scope = f"only {r['card']}" if r["card"] else "each of the 4 cards"
            st.markdown(f"**How it searched:** keyword and meaning search over {scope}, then the best passages "
                        f"re-ranked. The answer could use only these {len(r['sources'])} passages:")
            st.dataframe(pd.DataFrame([{"#": s["n"], "Card": s["card"], "Document": ab.doc_name(s["doc"]),
                                        "Page": s["page"], "Rerank score": round(s["score"], 2),
                                        "Cited": "✓" if s["cited"] else ""} for s in r["sources"]]),
                         hide_index=True, width="stretch")


# ----------------------------------------------------------------------------- page
_, mid, _ = st.columns([1, 5, 1])
with mid:
    head = st.columns([5, 1.4], vertical_alignment="bottom")
    with head[0]:
        ui.page_header("Ask my cards", "Rewards, fees and benefits, answered only from the card issuers' terms. "
                       "Every fact has a numbered source. If the terms don't say, it tells you: "
                       f"<b>\"{ab.REFUSAL}\"</b>", v)
    with head[1]:
        if history:
            st.button("New question", on_click=_clear, icon=":material/add:", width="stretch")

    card_opts = [ANY] + [c for c in ab.CORPUS_CARDS]
    yours = {name for _, name in covered}
    card_pick = st.columns([2, 3])[0].selectbox("Cards", card_opts, key="ask_card",
                             format_func=lambda c: f"{c} (yours)" if c in yours else c,
                             help="Any card: the question decides. A card name limits the search to that card's terms.")

    if not history:
        sug = _suggestions()
        if sug:
            st.markdown(f"<div class='sb-head'>For {HOUSEHOLDS[v.hh].split(' (')[0].lower()}, from the dashboard</div>",
                        unsafe_allow_html=True)
            for n, (q, why) in enumerate(sug):
                with st.container(key=f"ask_sug_{n}"):
                    c1, c2 = st.columns([5, 1.1], vertical_alignment="center")
                    c1.markdown(f"**{html.escape(q)}**<br><span class='ask-because'>Because: {html.escape(why)}</span>",
                                unsafe_allow_html=True)
                    c2.button("Ask", key=f"askgo_{n}", on_click=_queue, args=(q,), icon=":material/arrow_forward:",
                              width="stretch")
        st.markdown("<div class='sb-head'>Or try</div>", unsafe_allow_html=True)
        cols = st.columns(len(GENERAL))
        for n, q in enumerate(GENERAL):
            cols[n].button(q, key=f"chip_ask_{n}", on_click=_queue, args=(q,), width="stretch")
        names = ", ".join(ab.CORPUS_CARDS[:-1]) + " and " + ab.CORPUS_CARDS[-1]
        mine = ", ".join(label for label, _ in covered) or "none"
        st.markdown(f"<div class='ask-foot'>Reads the terms for {names}, saved Dec 2026. Of this household's cards, "
                    f"covered: {mine}. Not covered: {', '.join(missing) or 'none'}. Not financial advice.</div>",
                    unsafe_allow_html=True)

    for i, turn in enumerate(history):
        _show_turn(i, turn)

    question = st.chat_input("Ask about rewards, fees or benefits…") or st.session_state.pop("ask_pending", None)
    if question:
        turn = {"q": question}
        st.markdown(f"<div class='ask-q'>{html.escape(question)}</div>", unsafe_allow_html=True)
        try:
            with st.spinner("Searching the card terms…"):
                turn["result"] = ab.ask(question, None if card_pick == ANY else card_pick)
        except ab.SetupProblem as e:
            turn["error"] = f"Ask My Cards isn't set up on this machine yet. {e}"
        except Exception as e:  # network, rate limit, model error: say so, keep the page working
            turn["error"] = f"Couldn't answer just now ({type(e).__name__}: {e}). Try again in a minute."
        history.append(turn)
        st.rerun()
