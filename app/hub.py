"""Shared presentation for the local app and the isolated demo entry point."""
from functools import partial
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import declare_component

from household import load_demo, reward_rate

STYLES = """
<style>
[data-testid="stHeader"], [data-testid="stToolbar"] {display:none}
[data-testid="stMainBlockContainer"] {max-width:none; padding:0; margin:0}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] {gap:0}
iframe[title$="finance_hub"] {
    display:block; width:100%; height:100vh !important; height:100dvh !important; border:none
}
</style>
"""


@st.cache_data(show_spinner=False)
def public_sample():
    demo = load_demo()
    demo["kidsRates"] = [reward_rate(demo["cards"][i]["corpus"], "Kids", "Childcare") for i in (1, 2)]
    return demo


def on_question(handle):
    """A component change represents a user action. Passive reruns never call the model."""
    request = st.session_state.get("finance_workspace")
    if not isinstance(request, dict):
        return
    token = request.get("id")
    if not isinstance(token, str) or not 1 <= len(token) <= 80:
        return
    if token == st.session_state.get("last_request"):
        return
    st.session_state.last_request = token
    if request.get("clear") is True:
        st.session_state.pop("last_reply", None)
        return
    st.session_state.last_reply = handle(request, public_sample()["cards"])


def render(handle, *, options=None):
    st.set_page_config(page_title="AI Finance Hub", page_icon="💳", layout="wide")
    dashboard = declare_component("finance_hub", path=str(Path(__file__).parent / "client"))
    st.html(STYLES)
    demo = public_sample()
    if options is not None:
        demo["publicDemo"] = options
    dashboard(
        demo=demo,
        reply=st.session_state.get("last_reply"),
        key="finance_workspace",
        on_change=partial(on_question, handle),
        default=None,
    )
