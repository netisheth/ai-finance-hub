"""Public entry point policy. The browser cannot grant live access or set quotas."""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

import streamlit as st

import demo_examples
from ask_backend import CORPUS_CARDS
from ask_ui import display_reply

SESSION_LIMIT = 5
MAX_DAILY_LIMIT = 10
MAX_KEY_LIMIT_USD = 5
MAX_LENGTH = 300
# A backstop for obvious identifiers, not a general personal-data detector.
PRIVATE = re.compile(r"\S+@\S+|(?:\d[\s().+-]*){9,}|\b(?:sk-|pcsk_|pa-)[\w-]{12,}", re.I)
UNAVAILABLE = "Live answers are unavailable right now. Try a saved example below."


def live_config():
    """Live mode requires explicit approval as well as every credential."""
    try:
        return validated_config(st.secrets["public_demo"])
    except (FileNotFoundError, KeyError, st.errors.StreamlitSecretNotFoundError):
        return None


def validated_config(settings):
    try:
        c = dict(settings)
        if c.get("enable_live") is not True or c.get("corpus_approved") is not True:
            return None
        for key in ("voyage_api_key", "openrouter_api_key", "pinecone_api_key", "upstash_token"):
            if not isinstance(c.get(key), str) or not c[key].strip():
                return None
        if not re.fullmatch(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)*\.upstash\.io/?", c["upstash_url"]):
            return None
        if not re.fullmatch(r"[0-9a-f]{64}", c["corpus_sha256"]):
            return None
        limit = c.setdefault("daily_limit", MAX_DAILY_LIMIT)
        if type(limit) is not int or not 1 <= limit <= MAX_DAILY_LIMIT:
            return None
        return c
    except (KeyError, TypeError, ValueError):
        return None


def reserve(config):
    """Reserve before retrieval. Only the UTC day key and integers reach Redis.

    One atomic transaction across sessions, processes and reboots. A failed or
    ambiguous reservation must never fall back to a process-local counter.
    """
    import requests

    day = datetime.now(timezone.utc).date().isoformat()
    key = "ai-finance-hub:demo:" + day
    response = requests.post(
        config["upstash_url"].rstrip("/") + "/multi-exec",
        headers={"Authorization": "Bearer " + config["upstash_token"]},
        json=[["INCR", key], ["EXPIRE", key, 172800]],
        timeout=4, allow_redirects=False,
    )
    if response.status_code != 200:
        raise RuntimeError("Quota service unavailable")
    increment, expiry = response.json()
    count = increment["result"]
    if type(count) is not int or count < 1 or expiry != {"result": 1}:
        raise ValueError("Invalid quota response")
    return count <= config["daily_limit"]


def check_budget(key):
    """Check key metadata before retrieval. A key limit is separate from account credit."""
    import requests

    response = requests.get(
        "https://openrouter.ai/api/v1/key",
        headers={"Authorization": "Bearer " + key},
        timeout=5, allow_redirects=False,
    )
    if response.status_code != 200:
        raise RuntimeError("Could not read OpenRouter key limits.")
    data = response.json()["data"]
    limit, left = data["limit"], data["limit_remaining"]
    if (data["limit_reset"] not in ("monthly", None)
            or type(limit) not in (int, float) or not 0 < limit <= MAX_KEY_LIMIT_USD
            or type(left) not in (int, float) or not 0 < left <= limit):
        raise ValueError("Use a capped monthly or one-time key with credit remaining.")


def remaining():
    state = st.session_state
    today = datetime.now(timezone.utc).date().isoformat()
    if state.get("day_full") == today:
        return 0
    return max(0, SESSION_LIMIT - len(state.get("live_ids", ())))


def options():
    # Only this small allowlist goes to the component. Never serialize config.
    return {"live": live_config() is not None, "remaining": remaining(),
            "suggestions": demo_examples.SUGGESTIONS}


def handle(request, cards):
    token = request.get("id")
    text, scope = request.get("question"), request.get("scope")

    def reply(mode, **data):
        return {**data, "id": token, "mode": mode, "remaining": remaining()}

    def notice(message):
        return reply("notice", notice=message)

    if (not isinstance(text, str) or len(text) > MAX_LENGTH or not text.strip()
            or type(scope) is not int or not -1 <= scope < len(cards)):
        return notice("Choose a card and enter a question of up to 300 characters.")
    text = text.strip()
    card = None if scope == -1 else cards[scope]["corpus"]
    if scope != -1 and card not in CORPUS_CARDS:
        return notice("Choose a card from the demo wallet.")
    if example := demo_examples.lookup(text, scope):
        return reply("example", **example)
    config = live_config()
    if config is None:
        return notice("This preview uses saved examples. Choose one below.")
    if PRIVATE.search(text):
        return notice("Remove personal details, numbers and keys before asking a question.")
    attempts = st.session_state.get("live_ids", [])
    if not remaining() or token in attempts:
        return notice("No new live request was sent. Try a saved example below.")

    stage = "shared daily quota"
    try:
        if not reserve(config):
            st.session_state.day_full = datetime.now(timezone.utc).date().isoformat()
            return notice("Today’s shared live limit has been reached. Saved examples are still available.")
        # Charge attempts even on provider failure. Clearing chat never clears this list.
        st.session_state.live_ids = [*attempts, token]
        stage = "OpenRouter key limit"
        check_budget(config["openrouter_api_key"])
        stage = "card search or generation"
        from demo_live import ask
        result = ask(text, card, config)
        return reply("live", **display_reply(token, result))
    except Exception:
        # Log only the stage. Provider errors can include credentials or request contents.
        logging.getLogger(__name__).warning("Live demo unavailable at %s", stage)
        return notice(UNAVAILABLE)
