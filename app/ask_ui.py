"""UI adapter. The retrieval, generation and citation logic stays in ask_backend."""

from __future__ import annotations

from pathlib import Path

import ask_backend as backend
import eval_trace
from issuer_files import ISSUER_FILES

RAW = Path(__file__).resolve().parents[1] / "data/corpus/raw"


def handle(request: dict, cards: list[dict], raw: Path = RAW) -> dict:
    """Map one component event to a single call, exposing only display-safe fields."""
    token = request.get("id")
    text, index = request.get("question"), request.get("scope")
    if (not isinstance(text, str) or not 0 < len(text.strip()) <= 1800
            or type(index) is not int or not -1 <= index < len(cards)):
        return {"id": token, "error": "Check the question and selected card, then try again."}

    card = None if index == -1 else cards[index]["corpus"]
    if card is not None and card not in backend.CORPUS_CARDS:
        return {"id": token, "error": "This product has no matching document collection."}

    question = text.strip()
    with eval_trace.record(question, card) as trace:
        if not any((raw / name).is_file() for name in ISSUER_FILES if name.endswith(".pdf")):
            return {
                "id": token,
                "error": "Ask my cards needs the local issuer documents. Add the files in "
                         "data/corpus/raw/ on your configured machine and restart Streamlit. "
                         "You can still explore the sample spending.",
            }

        try:
            result = backend.ask(question, card, **({"trace": trace} if trace else {}))
        except backend.SetupProblem as exc:
            return {"id": token, "error": str(exc)}
        except Exception:
            # SDK exceptions may contain credentials, endpoints or document content.
            return {"id": token, "error": "Couldn't reach the card assistant. Check your local "
                                          "configuration, connection and provider limits before retrying."}

    return display_reply(token, result)


def display_reply(token: str, result: dict) -> dict:
    """Expose only display-safe evidence, including in the optional public demo."""
    if result["refused"]:
        # The trace keeps the original outcome. Never pass a rejected draft to the browser.
        scope = result["card"]
        documents = f"saved {scope} documents" if scope else "saved card documents"
        if result["reason"] == "bad citations":
            message = "I couldn’t verify the citations for this answer."
            guidance = "Try rephrasing your question or check the issuer’s current terms."
        else:
            message = f"I couldn’t verify this in the {documents}."
            guidance = "Check the latest card terms or contact the issuer to confirm."
        return {"id": token, "card": scope, "refusal": message, "reason": guidance}

    passages = []
    for source in result["sources"]:
        passages.append({
            "n": source["n"], "card": source["card"], "page": source["page"],
            "title": backend.doc_name(source["doc"]), "score": round(source["score"], 3),
            "cited": source["cited"],
            "quote": backend.quote(source["text"]) if source["cited"] else "",
        })
    return {"id": token, "answer": result["answer"], "card": result["card"], "sources": passages}
