"""Opt-in local diagnostics for one Ask My Cards request at a time."""
from __future__ import annotations

import json
import logging
import os
import time
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

ENABLED = os.environ.get("AI_FINANCE_EVAL") == "1"
TRACE_DIR = Path(__file__).resolve().parents[1] / ".local" / "ask-traces"
logger = logging.getLogger(__name__)


class Trace:
    def __init__(self, question, selected_card):
        self.start = time.monotonic()
        self.now = datetime.now(timezone.utc)
        self.timings = {"generation_requested": False}
        self.data = {
            "schema_version": 1, "started_at": self.now.isoformat(),
            "question": question, "selected_card": selected_card,
            "outcome": "error", "reason": "setup", "answer": None, "cited": [],
        }

    def configure(self, card, chunks, **settings):
        counts = Counter((c["card"], c["doc"]) for c in chunks)
        self.data.update(
            effective_card=card, settings=settings, reason="retrieval",
            documents=[{"card": name, "doc": doc, "chunks": n}
                       for (name, doc), n in sorted(counts.items())],
        )

    def observe(self, stage, ranked):
        # Preserve order and cross-stage IDs. Never serialize raw provider metadata.
        self.data[stage] = [
            {"card": c.get("card"), "doc": c.get("doc"), "page": c.get("page"),
             "id": c.get("id"), "score": float(score)}
            for score, c in ranked
        ]
        if stage == "reranked":
            self.data["reason"] = "generation"

    def finish(self, row):
        reason = row.get("reason", "")
        if row["refused"]:
            outcome = "invalid_citations" if reason == "bad citations" else "refused"
            # A rejected draft can contain unsupported or sensitive material.
            self.data.update(outcome=outcome, reason=reason)
        else:
            self.data.update(outcome="answered", reason="", answer=row["answer"], cited=row["cited"])

    def snapshot(self):
        """The app and evaluation runner share exactly the same recorded fields."""
        return {
            **self.data,
            "seconds": round(time.monotonic() - self.start, 4),
            "sent_to_model": self.timings["generation_requested"],
            "timings": {k: v for k, v in self.timings.items() if type(v) in (int, float)},
        }

    def save(self):
        payload = json.dumps(self.snapshot(), ensure_ascii=False, indent=2, allow_nan=False)
        TRACE_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Private, unique files. A concurrent reader only sees finished JSON.
        prefix = self.now.strftime("%Y%m%dT%H%M%S.%fZ-")
        tmp = NamedTemporaryFile("w", encoding="utf-8", prefix=prefix, suffix=".tmp",
                                 dir=TRACE_DIR, delete=False)
        path = Path(tmp.name)
        try:
            with tmp as f:
                f.write(payload + "\n")
            path.replace(path.with_suffix(".json"))
        finally:
            path.unlink(missing_ok=True)


@contextmanager
def record(question, selected_card):
    """No shared request state, including when two Streamlit sessions overlap."""
    if not ENABLED:
        yield None
        return
    trace = Trace(question, selected_card)
    try:
        yield trace
    finally:
        try:
            trace.save()
        except (OSError, TypeError, ValueError):
            # Never turn an otherwise successful answer into a failed chat.
            logger.warning("Could not save the local Ask My Cards trace. Check the trace directory.")
