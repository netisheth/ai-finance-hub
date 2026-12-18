"""Scoring for both live questions and saved Ask My Cards traces. None means unmeasured."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from statistics import mean, median

CARDS = {"csp": "Chase Sapphire Preferred", "amex": "Amex Gold",
         "citi": "Citi Double Cash", "discover": "Discover it"}


def _document(name):
    # The frozen benchmark uses shorter names for Chase and one optional file.
    name = name.strip().lower().removesuffix(".pdf").removesuffix(".md")
    return {"csp_benefits": "csp_guide_to_benefits", "csp_rewards": "csp_rewards_terms"}.get(name, name)


def _normalize(text):
    # Match lab.norm without importing the live pipeline during offline reviews.
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[®™℠*_`]|<[^>]+>|&#\d+;", "", text).replace("’", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split())


def _citations(row):
    if row["outcome"] == "invalid_citations" or row.get("reason") == "bad citations":
        return False
    if row["outcome"] != "answered":
        return None
    cited = row.get("cited") or []
    final = row.get("reranked") or []
    numbers = set(re.findall(r"\[(\d+)\]", row.get("answer") or ""))
    return (bool(cited) and all(type(n) is int and 1 <= n <= len(final) for n in cited)
            and numbers == {str(n) for n in cited})


def _correctness(row):
    score = row.get("correctness")
    if (row["outcome"] == "answered" and row.get("reference_answer")
            and type(score) is int and 1 <= score <= 5):
        return score
    return None


def _scope_valid(row):
    """Check returned passages, excluding the inventory of all indexed documents."""
    selected = row.get("selected_card")
    effective = row.get("effective_card", selected)
    if selected and effective != selected:
        return False
    if not effective:
        return None
    seen = False
    for stage in ("keyword", "semantic", "merged", "reranked"):
        for p in row.get(stage, []):
            owner = CARDS.get((p.get("doc") or "").split("_", 1)[0])
            if any(card != effective for card in (owner, p.get("card")) if card):
                return False
            seen = seen or bool(owner or p.get("card"))
    return True if seen else None


def _verdict(row, valid, scope_valid):
    outcome, expected = row["outcome"], row.get("must_refuse")
    if outcome == "error":
        return "Blocked"
    if scope_valid is False or valid is False or (outcome == "answered" and expected is True):
        return "Fail"
    if outcome == "refused" and expected is not None:
        return "Pass" if expected else "Fail"
    if row.get("manual_verdict"):
        return row["manual_verdict"]
    if outcome == "answered":
        value = _correctness(row)
        if row.get("faithful") is False or (value is not None and value <= 2):
            return "Fail"
        if row.get("faithful") is True and value is not None:
            return "Pass" if value >= 4 else "Partial"
    return "Unrated"


def score(row, passages=None):
    """Return derived fields only. Text-free traces cannot establish exact quote hits."""
    docs = {_document(d) for d in row.get("expected_docs") or []} - {"", "category_definitions"}
    hit = recall = None
    if docs and row.get("reranked") is not None:
        found = docs & {_document(p["doc"]) for p in row["reranked"] if p.get("doc")}
        hit, recall = bool(found), len(found) / len(docs)

    evidence_hit, evidence_recall = row.get("evidence_hit"), row.get("evidence_recall")
    reciprocal_rank = row.get("reciprocal_rank")
    count, total = row.get("evidence_found"), row.get("evidence_total")
    if passages is not None:
        quotes = [q for q in map(_normalize, row.get("evidence") or []) if q]
        texts = [_normalize(t) for t in passages]
        total = len(quotes)
        count = sum(any(q in text for text in texts) for q in quotes)
        evidence_hit = bool(count) if total else None
        evidence_recall = _rate(count, total)
        if total:
            reciprocal_rank = next(
                (1 / rank for rank, text in enumerate(texts, 1) if any(q in text for q in quotes)), 0.0
            )
    valid = _citations(row)
    scoped = _scope_valid(row)
    return dict(doc_hit=hit, doc_recall=recall, evidence_hit=evidence_hit,
                evidence_recall=evidence_recall, evidence_found=count, evidence_total=total,
                reciprocal_rank=reciprocal_rank,
                citations_valid=valid, scope_valid=scoped, verdict=_verdict(row, valid, scoped))


def _rate(numerator, denominator):
    return numerator / denominator if denominator else None


def summary(rows):
    """Aggregate measured observations only, with denominators for each metric."""
    rows = list(rows)
    outcomes = Counter(r["outcome"] for r in rows)
    verdicts = Counter(r["verdict"] for r in rows)
    graded = sum(verdicts[v] for v in ("Pass", "Partial", "Fail"))
    expected = [r for r in rows if r.get("must_refuse") is True]
    answered = [r for r in rows if r["outcome"] == "answered"]
    quality = [c for r in answered if (c := _correctness(r)) is not None]
    ranks = [r["reciprocal_rank"] for r in rows if r.get("reciprocal_rank") is not None]
    comparisons = [r for r in rows if r.get("group") == "comparison"]
    # Step 7 gives a declined comparison zero. Missing model grades stay unmeasured.
    comp_scores = [0 if r["outcome"] in {"refused", "invalid_citations"} else _correctness(r)
                   for r in comparisons]
    measured_comp = [v for v in comp_scores if v is not None]
    faithful = [r["faithful"] for r in answered if type(r.get("faithful")) is bool]
    claims = [c["supported"] for r in answered for c in r.get("claims") or []
              if type(c.get("supported")) is bool]
    seconds = [r["seconds"] for r in rows if r["outcome"] != "error" and r.get("seconds") is not None]
    result = dict(
        total=len(rows), answered=outcomes["answered"], refused=outcomes["refused"], errors=outcomes["error"],
        graded=graded, passed=verdicts["Pass"], partial=verdicts["Partial"], failed=verdicts["Fail"],
        blocked=verdicts["Blocked"], unrated=verdicts["Unrated"], pass_rate=_rate(verdicts["Pass"], graded),
        grading_coverage=_rate(graded, len(rows)), judge_errors=sum(bool(r.get("judge_error")) for r in rows),
        expected_refusals=len(expected),
        scope_failures=sum(r.get("scope_valid") is False for r in rows),
        correct_refusals=sum(r["outcome"] == "refused" and r["verdict"] == "Pass" for r in expected),
        wrong_refusals=sum(r["outcome"] == "refused" and r.get("must_refuse") is False for r in rows),
        correctness_scored=len(quality), mean_correctness=mean(quality) if quality else None,
        comparison_total=len(comparisons), comparison_scored=len(measured_comp),
        comparison_correctness=mean(measured_comp) if measured_comp else None,
        mrr_scored=len(ranks), mrr=mean(ranks) if ranks else None,
        faithful_scored=len(faithful), faithful_rate=_rate(sum(faithful), len(faithful)),
        claims_scored=len(claims), claim_support_rate=_rate(sum(claims), len(claims)),
        timed=len(seconds), median_seconds=median(seconds) if seconds else None,
    )
    for field in ("embed_tokens", "rerank_tokens", "llm_in_tokens", "llm_out_tokens"):
        usage = [r["timings"][field] for r in rows if field in r.get("timings", {})]
        result[field] = sum(usage) if usage else None
    citations = [r["citations_valid"] for r in rows if r.get("citations_valid") is not None]
    result.update(citations_scored=len(citations), invalid_citations=citations.count(False),
                  citation_valid_rate=_rate(sum(citations), len(citations)))
    for name in ("doc", "evidence"):
        hits = [r[name + "_hit"] for r in rows if r.get(name + "_hit") is not None]
        recalls = [r[name + "_recall"] for r in rows if r.get(name + "_recall") is not None]
        result[name + "_scored"] = len(hits)
        result[name + "_hit_rate"] = _rate(sum(hits), len(hits))
        result["mean_" + name + "_recall"] = mean(recalls) if recalls else None
    # Weight each quote equally for comparison with the saved lab's evidence@5.
    measured = [r for r in rows if r.get("evidence_total") and r.get("evidence_found") is not None]
    total = sum(r["evidence_total"] for r in measured)
    found = sum(r["evidence_found"] for r in measured)
    result.update(evidence_total=total, evidence_found=found, evidence_coverage=_rate(found, total))
    return result


def _latest(rows):
    latest = {}
    for r in rows:
        key = (" ".join(r["question"].casefold().split()), r.get("selected_card"))
        if key not in latest or (r.get("started_at") or "") >= (latest[key].get("started_at") or ""):
            latest[key] = r
    return latest


def compare(rows, previous_rows):
    """Compare latest attempts at each matching question and selected card."""
    previous = _latest(previous_rows)
    matches = []
    for key, row in _latest(rows).items():
        if key not in previous:
            continue
        old = previous[key]
        entry = dict(question=row["question"], selected_card=key[1],
                     previous_verdict=old["verdict"], verdict=row["verdict"])
        for field in ("correctness", "seconds"):
            a, b = ((_correctness(r) if field == "correctness" else r.get(field)) for r in (old, row))
            entry["previous_" + field] = a
            entry[field] = b
            entry[field + "_delta"] = b - a if a is not None and b is not None else None
        matches.append(entry)
    return matches
