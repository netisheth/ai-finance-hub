"""AI Finance Hub, Phase 1 prototype. Run from the repository root:

    streamlit run app/app.py
"""
import streamlit as st

import ui

st.set_page_config(page_title="Household spending", page_icon="💳", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
  /* Theme (ADR 0025): cool grey page, white cards with room to breathe, one type scale */
  .stApp {background: #f4f6f9;}
  .block-container {padding: 3.4rem 2.25rem 3rem; max-width: 1440px;}
  [class*="st-key-card_"] {background: #fff; border: 1px solid #e3e7ee !important; border-radius: 14px !important;
    padding: 20px 24px 18px !important; box-shadow: 0 1px 2px rgba(16,24,40,.04), 0 2px 6px rgba(16,24,40,.03);}
  [data-testid="stMetric"] {background: #fff; border-radius: 14px; padding: 14px 18px !important;}
  h3 {font-size: 1.12rem !important; font-weight: 650 !important; color: #101828; margin-bottom: 2px !important;
    letter-spacing: -.005em;}
  h4 {color: #101828;}
  [data-testid="stCaptionContainer"] {color: #5b6472 !important; line-height: 1.45;}
  .pg-title {font-size: 1.75rem; font-weight: 700; color: #101828; letter-spacing: -.02em; margin: 6px 0 0;}
  .pg-sub {color: #475467; font-size: .95rem; margin: 2px 0 6px;}
  .pg-data {color: #8a93a2; font-size: .85rem;}
  .tile {background: #fff; border: 1px solid #e3e7ee; border-radius: 14px; padding: 16px 20px 14px;
    box-shadow: 0 1px 2px rgba(16,24,40,.04); height: 100%; margin-bottom: 10px;}
  .tile-label {font-size: .78rem; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: #5b6472;}
  .tile-help {cursor: help; color: #98a2b3; text-transform: none;}
  .tile-value {font-size: 1.85rem; font-weight: 700; color: #101828; letter-spacing: -.02em; margin-top: 4px;
    font-variant-numeric: tabular-nums;}
  .tile-sub {font-size: .86rem; margin-top: 2px;}
  [data-testid="stDataFrame"] {border-radius: 10px;}
  /* Multi-select filters stay one row high: show the first pick (shortened if needed) and a
     "+N" badge for the rest, instead of a clipped, scrolling line. The caption under the bar
     (ui.active_filter_note) names every pick. */
  [data-testid="stMain"] [data-testid="stMultiSelectTagsContainer"] {flex: 1 1 0 !important; min-width: 0 !important; flex-wrap: nowrap !important;
    overflow: hidden !important; counter-reset: ms-hidden -1;}
  [data-testid="stMain"] [data-testid="stMultiSelectTagsContainer"] > span > span {flex: 0 1 auto !important; min-width: 3.2em !important;
    counter-increment: ms-hidden;}
  [data-testid="stMain"] [data-testid="stMultiSelectTagsContainer"] > span > span:nth-child(n+2) {display: inline-flex !important;
    visibility: hidden; position: absolute; width: 0 !important; min-width: 0 !important; padding: 0 !important; overflow: hidden;}
  [data-testid="stMain"] [data-testid="stMultiSelectTagsContainer"] > span:has(> span:nth-child(2))::after {content: "+" counter(ms-hidden);
    flex: 0 0 auto; align-self: center; margin-left: 2px; padding: 2px 7px; border-radius: 10px;
    background: #e6e9ee; color: #101828; font-size: .8rem; font-weight: 600; white-space: nowrap;}
  [data-testid="stMain"] [data-testid="stMultiSelectTagsContainer"] > input {flex: 1 1 1.5em !important; min-width: 1.5em !important;}
  /* Left sidebar (ADR 0026): page links, then household, what you are looking at, filters */
  [data-testid="stSidebar"] {background: #fff; border-right: 1px solid #e3e7ee;}
  [data-testid="stSidebar"][data-collapsed="false"] {width: 330px !important;}
  [data-testid="stSidebarContent"] {padding-bottom: 1rem;}
  [data-testid="stSidebarUserContent"] {padding: 0 1rem 1rem;}
  .sb-head {font-size: .72rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: #5b6472;
    margin: 14px 0 6px;}
  .sb-look {background: #f4f6f9; border: 1px solid #e3e7ee; border-radius: 10px; padding: 10px 12px; font-size: .88rem;
    line-height: 1.5; color: #101828;}
  .sb-look b {color: #1d5fb8;}
  .sb-foot {color: #98a2b3; font-size: .78rem; margin-top: 18px;}
  [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {font-size: .82rem; font-weight: 600; color: #344054;}
  [data-testid="stSidebar"] .stButton button[kind="tertiary"] {padding-left: 0; color: #1d5fb8;}
  [class*="st-key-chip_"] button {border-radius: 999px !important; background: #e3edfb !important; border: none !important;
    color: #173f73 !important; min-height: 0 !important; padding: 3px 12px !important;}
  [class*="st-key-chip_"] button p {font-size: .85rem !important; font-weight: 500;}
  [class*="st-key-chip_"] button:disabled {background: #eef1f5 !important; color: #101828 !important; opacity: 1 !important;}
  /* Home to-do rows */
  .todo-kind {font-size: .72rem; font-weight: 700; letter-spacing: .05em; text-transform: uppercase;}
  .todo-title {font-weight: 600; font-size: .98rem; line-height: 1.3; margin-top: 1px;}
  .todo-detail {color: #475467; font-size: .84rem; line-height: 1.4; margin-top: 3px;}
  .todo-amt {text-align: right; font-weight: 700; font-size: 1.02rem;}
  .todo-amt span {display: block; font-weight: 400; font-size: .75rem; color: #5b6472;}
  /* Overview: below 1200px stack "Needs a look" under the charts instead of squeezing three columns */
  @media (max-width: 1200px) {
    .st-key-ov_main > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {flex-wrap: wrap;}
    .st-key-ov_main > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {flex: 1 1 100% !important; width: 100% !important; min-width: 100%;}
  }
  @media print {header, [data-testid="stToolbar"], .stButton, [data-testid="stSelectbox"], [data-testid="stButtonGroup"] {display:none !important;}}
</style>""", unsafe_allow_html=True)

ui.PAGES.update({
    "home": st.Page("views/home.py", title="Home", default=True, url_path="start"),
    "explore": st.Page("views/explore.py", title="Explore", url_path="explore"),
    "recurring": st.Page("views/recurring.py", title="Recurring and fees", url_path="recurring"),
    "rewards": st.Page("views/rewards.py", title="Card rewards", url_path="card-rewards"),
    "recap": st.Page("views/recap.py", title="Recap (month or year)", url_path="recap"),
    "transactions": st.Page("views/transactions.py", title="Transactions search", url_path="transactions"),
    "ask": st.Page("views/ask.py", title="Ask my cards", url_path="ask"),
})
P = ui.PAGES
# Streamlit serves the default page only at "/", so a /home link would say "Page not found".
# This hidden page answers /home (and old /overview and /spending links) by opening Home or Explore.
aliases = [st.Page(lambda: st.switch_page(P["home"]), title="Home link", url_path="home", visibility="hidden"),
           st.Page(lambda: st.switch_page(P["home"]), title="Overview link", url_path="overview", visibility="hidden"),
           st.Page(lambda: st.switch_page(P["explore"]), title="Spending link", url_path="spending", visibility="hidden")]
# Three views (ADR 0021): Home and Explore up front, Bills and cards grouped, reports last.
pg = st.navigation({"": [P["home"], P["explore"], P["ask"]], "Bills and cards": [P["recurring"], P["rewards"]],
                    "Reports": [P["recap"], P["transactions"]], "Links": aliases}, position="top")

ui.init_state()
# Ask my cards answers from the card terms, so only the household applies there (Neti, Dec 16).
st.session_state.view = ui.filter_bar(household_only=pg.url_path == "ask")
ui.follow_queued()
pg.run()
