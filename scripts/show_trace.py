"""Inspect one local Ask My Cards trace without calling the app or any provider."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

TRACE_DIR = Path(__file__).resolve().parents[1] / ".local" / "ask-traces"
STAGES = ("keyword", "semantic", "merged", "reranked")


def clean(text: str) -> str:
    # Pasted questions and model replies can include terminal control characters.
    return re.sub(r"[\x00-\x09\x0b-\x1f\x7f-\x9f]", " ", text)


def inventory(trace: dict) -> None:
    # Include any remote matches missing from the local keyword index as well.
    local = {d["doc"]: d["chunks"] for d in trace.get("documents", [])}
    cards = {d["doc"]: d["card"] for d in trace.get("documents", [])}
    counts = {}
    for stage in STAGES:
        if stage in trace:
            counts[stage] = Counter(p["doc"] for p in trace[stage])
            for p in trace[stage]:
                cards.setdefault(p["doc"], p["card"])
    if not cards:
        print("\nNo document inventory or matches recorded.")
        return

    if "cited" in trace:
        counts["cited"] = Counter(
            p["doc"] for i, p in enumerate(trace.get("reranked", []), 1) if i in trace["cited"]
        )
    print("\nPassages by document · Local = indexed chunks · Scope = eligible card")
    print("A dash means unavailable. Zero means no passages returned at that stage.")
    row = "{:<8} {:<27} {:>5} {:>5} {:>4} {:>6} {:>6} {:>5} {:>5}"
    print(row.format("Card", "Document", "Local", "Scope", "BM25", "Vector", "Merged", "Final", "Cited"))
    for doc, card in sorted(cards.items()):
        scope = "yes" if trace.get("effective_card") in (None, card) else "no"
        values = [counts[s][doc] if s in counts else "-" for s in (*STAGES, "cited")]
        eligible = scope if "effective_card" in trace else "-"
        print(row.format(clean(card).split(" ")[0], clean(doc), local.get(doc, "-"), eligible, *values))


def show(trace: dict, details: bool) -> None:
    if trace.get("schema_version") != 1:
        raise ValueError("Unsupported trace version")
    print(clean(trace["question"]))
    for label, key in [("Selected", "selected_card"), ("Search", "effective_card")]:
        print(f"{label:10} {clean(trace.get(key, 'Unknown') or 'All four cards')}")
    inventory(trace)

    for stage in STAGES if details else ("reranked",):
        if stage not in trace:
            continue
        print(f"\n{stage.capitalize()} · {len(trace[stage])} passages")
        for i, p in enumerate(trace[stage], 1):
            score = f"{p['score']:.4f}" if p.get("score") is not None else "      "
            cited = " · cited" if stage == "reranked" and i in trace.get("cited", []) else ""
            source = p.get("id") if details else p["doc"]
            print(clean(f"[{i}] {score}  {p['card']} · {source or p['doc']} p. {p['page']}{cited}"))
    if "sent_to_model" in trace:
        print("Sent to answer model", "yes" if trace["sent_to_model"] else "no")
    elapsed = f" · {trace['seconds']:.2f}s" if "seconds" in trace else ""
    print(f"\n{trace['outcome']}{elapsed}")
    for key in ("reason", "answer"):
        if trace.get(key):
            print(clean(trace[key]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", help="trace JSON file (default: newest)")
    parser.add_argument("--details", action="store_true", help="show passage IDs at every stage")
    args = parser.parse_args()
    try:
        path = args.path or max(
            TRACE_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime_ns, default=None
        )
        if path is None:
            raise SystemExit("No local traces yet. Enable evaluation mode and ask a new question.")
        trace = json.loads(path.read_text(encoding="utf-8"))
        print(path.name)
        show(trace, args.details)
    except OSError as exc:
        raise SystemExit(f"Cannot read the trace file. {exc}") from None
    except (ValueError, AttributeError, TypeError, KeyError):
        raise SystemExit("Invalid trace. Choose a complete version 1 JSON file.") from None


if __name__ == "__main__":
    main()
