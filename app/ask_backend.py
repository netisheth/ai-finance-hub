"""Ask My Cards for the app: a thin wrapper around the Week 2 RAG pipeline (notebooks/learn/lab.py).

The pipeline itself lives in lab.py (hybrid keyword + meaning search, Voyage rerank, cited answer from
an OpenRouter model, "Not in the documents." when the sources don't answer). This file only:
  - loads it once per app session (chunks, keyword index, Voyage and Pinecone clients),
  - runs one question with the settings that won the Step 7 experiments (v4: prompt v2, card filter,
    minimum rerank score 0.45, top 5 chunks),
  - links the household's own cards to the four cards the documents cover.

Needs the Ask My Cards setup on this machine: data/corpus/raw/ with the issuer documents, and
VOYAGE_API_KEY, PINECONE_API_KEY and OPENROUTER_API_KEY in .env. Without them the page says what is missing
and the rest of the app works as before.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
LAB_DIR = ROOT / "notebooks" / "learn"

REFUSAL = "Not in the documents."
CORPUS_CARDS = ["Chase Sapphire Preferred", "Amex Gold", "Citi Double Cash", "Discover it"]
# Pipeline settings: v4, the winner of notebooks/learn/step7_experiments.ipynb (evals/results/lab_summary.csv).
# v5 (per-card search, 8 chunks) found slightly more evidence but answered less faithfully, so it is off.
PROMPT = "v2"
MIN_SCORE = 0.45
K_ONE_CARD, K_ALL_CARDS, CANDIDATES = 5, 5, 20
PER_CARD = False

# (issuer, product) in data/sample/cards.csv -> card name in the documents
_PRODUCT_TO_CORPUS = {
    ("American Express", "Gold"): "Amex Gold",
    ("Chase", "Sapphire Preferred"): "Chase Sapphire Preferred",
    ("Citi", "Double Cash"): "Citi Double Cash",
    ("Discover", "it Cash Back"): "Discover it",
}

DOC_NAMES = {
    "amex_gold_terms": "Card terms",
    "amex_mr_terms": "Membership Rewards terms",
    "citi_dc_terms": "Card terms",
    "citi_dc_agreement": "Card agreement",
    "csp_guide_to_benefits": "Guide to benefits",
    "csp_rewards_terms": "Rewards terms",
    "discover_calendar": "5% calendar",
    "discover_calendar_footnotes": "5% calendar footnotes",
    "discover_cashback_terms": "Cashback terms",
}


def doc_name(doc: str) -> str:
    return DOC_NAMES.get(doc, doc.replace("_", " "))


def household_cards(cards: pd.DataFrame) -> tuple[list[tuple[str, str]], list[str]]:
    """([(card label, card name in the documents)], [labels the documents don't cover])."""
    covered, missing = [], []
    for row in cards.itertuples():
        name = _PRODUCT_TO_CORPUS.get((row.card_issuer, row.card_product))
        (covered.append((row.card_label, name)) if name else missing.append(row.card_label))
    return covered, missing


class SetupProblem(RuntimeError):
    """The Ask My Cards pieces are missing on this machine. The message says what to fix."""


@st.cache_resource(show_spinner="Loading the card documents…")
def _pipeline():
    if not (ROOT / "data/corpus/raw").exists():
        raise SetupProblem("The card documents aren't here. Put the issuer PDFs in data/corpus/raw/.")
    sys.path.insert(0, str(LAB_DIR))
    try:
        import lab
    except ImportError as e:
        raise SetupProblem(f"A package is missing ({e.name}). Install the Ask My Cards packages into the "
                           "Python environment that runs the app.") from e
    here = os.getcwd()
    os.chdir(ROOT)   # setup() finds the project from the working folder
    try:
        lab.setup(connect=True)
    finally:
        os.chdir(here)
    missing = [k for k in ("VOYAGE_API_KEY", "PINECONE_API_KEY", "OPENROUTER_API_KEY") if not os.getenv(k)]
    if missing:
        raise SetupProblem(f"Add {', '.join(missing)} to the .env file in the project folder.")
    llm = lab.openrouter(os.getenv("LLM_MODEL", "anthropic/claude-sonnet-5.5"))
    return lab, llm


def ask(question: str, card: str | None = None, *, trace=None, pipeline=None) -> dict:
    """One question through the pipeline. card=None lets the question pick (it names a card or not).

    Returns {answer, refused, reason, card, sources}; sources is every passage the model saw, numbered
    as in the answer, with its rerank score and whether the answer cites it."""
    lab, llm = _pipeline() if pipeline is None else pipeline
    card = card or lab.detect_card(question)
    k = K_ONE_CARD if card else K_ALL_CARDS
    per_card = PER_CARD and card is None
    options = {}
    if trace:
        trace.configure(card, lab.S["chunks"], pipeline="v4", prompt=PROMPT,
                        model=getattr(llm, "model_name", None), min_score=MIN_SCORE, k=k,
                        candidates=CANDIDATES, per_card=per_card)
        options = {"observe": trace.observe, "timings": trace.timings}
    results = lab.retrieve(question, k, CANDIDATES, card, per_card=per_card, **options)
    if trace:
        trace.observe("reranked", results)
    row = lab.answer(question, results, llm, PROMPT, MIN_SCORE,
                     timings=trace.timings if trace else None)
    if trace:
        trace.finish(row)
    cited = set(row.get("cited") or [])
    sources = [{"n": n, "card": c["card"], "doc": c["doc"], "page": c["page"], "text": c["text"],
                "score": float(score), "cited": n in cited}
               for n, (score, c) in enumerate(results, 1)]
    return {"answer": row["answer"], "refused": row["refused"], "reason": row.get("reason", ""),
            "card": card, "sources": sources}


def quote(text: str, limit: int = 420) -> str:
    """A passage as one readable line, cut at a word."""
    t = re.sub(r"\s+", " ", text).strip()
    return t if len(t) <= limit else t[:limit].rsplit(" ", 1)[0] + "…"
