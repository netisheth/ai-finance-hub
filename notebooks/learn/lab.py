"""Ask My Cards lab: the Step 1-6 pipeline in one file, plus experiment tracking.

Used by step7_experiments.ipynb. Everything here is the same logic as the learning notebooks,
gathered so that each experiment is one small config instead of a copy of the whole notebook.

Sections
  1. setup()            read, clean, chunk, keyword index, Voyage + Pinecone clients
  2. retrieval          keyword, meaning, hybrid + rerank, card filter, per-card retrieval
  3. prompts            v1 (Step 5) and v2 (context tags, refusal rule right before the question)
  4. answer             the three refusal checks from Step 5
  5. judge              faithfulness (judge v2) and correctness
  6. experiments        run_experiment(cfg) with caching, so experiments reuse saved searches
  7. timing and cost    stage-by-stage timing for a few questions
"""
from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np

# ----------------------------------------------------------------------------- 1. setup

CARD = {"amex": "Amex Gold", "csp": "Chase Sapphire Preferred", "citi": "Citi Double Cash", "discover": "Discover it"}
CARDS = list(CARD.values())
CARD_NAMES = {   # words that point to each card (whole words only)
    "Amex Gold": ["amex", "american express", "gold card", "membership rewards"],
    "Chase Sapphire Preferred": ["chase", "sapphire", "csp", "ultimate rewards"],
    "Citi Double Cash": ["citi", "double cash", "thankyou"],
    "Discover it": ["discover"],
}
REFUSAL = "Not in the documents."

S = {}   # shared state filled by setup(): chunks, bm25, vo, index, root, gold


def _pages(path):
    import pymupdf
    return [path.read_text()] if path.suffix == ".md" else [p.get_text() for p in pymupdf.open(path)]


def _remove_noise(page_texts):
    if len(page_texts) < 3:
        return page_texts
    counts = Counter(l.strip() for t in page_texts for l in set(t.splitlines()) if l.strip())
    noisy = {l for l, n in counts.items() if n >= len(page_texts) / 2}
    return ["\n".join(l for l in t.splitlines() if l.strip() not in noisy) for t in page_texts]


def tokenize(text):
    return re.findall(r"\$?\d+(?:[.,]\d+)*%?x?|[a-z]+", text.lower())


def setup(connect=True):
    """Build chunks exactly like Steps 2-6 (same ids, so Pinecone and saved runs line up)."""
    import yaml
    from dotenv import load_dotenv
    from rank_bm25 import BM25Okapi

    here = Path.cwd()
    root = next(p for p in [here, *here.parents] if (p / "data/corpus/raw").exists())
    load_dotenv(root / ".env", override=True)
    raw = root / "data/corpus/raw"
    chunks = []
    for f in sorted([*raw.glob("*.pdf"), *raw.glob("*.md")]):
        for page_no, text in enumerate(_remove_noise(_pages(f)), start=1):
            for piece in [text[s:s + 1200] for s in range(0, len(text), 1050)]:
                if piece.strip():
                    chunks.append({"id": f"{f.stem}-p{page_no}-{len(chunks)}", "doc": f.stem,
                                   "card": CARD[f.stem.split("_")[0]], "page": page_no, "text": piece})
    S.update(root=root, chunks=chunks, bm25=BM25Okapi([tokenize(c["text"]) for c in chunks]),
             gold=yaml.safe_load((root / "evals/golden_set.yaml").read_text())["questions"],
             runs=root / "evals/runs")
    S["runs"].mkdir(parents=True, exist_ok=True)
    if connect:
        import voyageai
        from pinecone import Pinecone
        S["vo"] = voyageai.Client(api_key=os.getenv("VOYAGE_API_KEY"))
        S["index"] = Pinecone(api_key=os.getenv("PINECONE_API_KEY")).Index("ask-my-cards")
    return S


def openrouter(model):
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=model, base_url="https://openrouter.ai/api/v1",
                      api_key=os.getenv("OPENROUTER_API_KEY"), temperature=0)


def call_with_retry(fn, *args, **kwargs):
    """Voyage free tier allows only a few requests a minute: wait and retry."""
    import voyageai
    for attempt in range(8):
        try:
            return fn(*args, **kwargs)
        except voyageai.error.RateLimitError:
            wait = min(30 * (attempt + 1), 90)
            print(f"  (Voyage rate limit, waiting {wait} s)")
            time.sleep(wait)
    raise RuntimeError("Still rate limited after 8 tries.")


# ----------------------------------------------------------------------------- 2. retrieval


def detect_card(question):
    q = question.lower()
    named = [c for c, words in CARD_NAMES.items() if any(re.search(rf"\b{w}\b", q) for w in words)]
    return named[0] if len(named) == 1 else None


def keyword_search(question, k, card=None):
    scores = S["bm25"].get_scores(tokenize(question))
    ranked = [i for i in np.argsort(-scores) if card is None or S["chunks"][i]["card"] == card]
    return [(float(scores[i]), S["chunks"][i]) for i in ranked[:k]]


def embed_query(question, timings=None):
    t = time.time()
    res = call_with_retry(S["vo"].embed, [question], model="voyage-4", input_type="query")
    if timings is not None:
        timings["embed_s"] = time.time() - t
        timings["embed_tokens"] = getattr(res, "total_tokens", 0)
    return res.embeddings[0]


def meaning_search(qvec, k, card=None):
    res = S["index"].query(vector=qvec, top_k=k, namespace="learn", include_metadata=True,
                           filter={"card": {"$eq": card}} if card else None)
    return [(m.score, {**m.metadata, "id": m.id}) for m in res.matches]


def rrf(*lists, limit, observe=None):
    fused, keep = {}, {}
    for results in lists:
        for rank, (_, c) in enumerate(results, start=1):
            fused[c["id"]] = fused.get(c["id"], 0) + 1 / (60 + rank)
            keep[c["id"]] = c
    ids = sorted(fused, key=fused.get, reverse=True)[:limit]
    if observe:
        observe("merged", [(fused[i], keep[i]) for i in ids])
    return [keep[i] for i in ids]


def rerank(question, cands, k, timings=None):
    t = time.time()
    res = call_with_retry(S["vo"].rerank, question, [c["text"] for c in cands], model="rerank-2.5", top_k=k)
    if timings is not None:
        timings["rerank_s"] = time.time() - t
        timings["rerank_tokens"] = getattr(res, "total_tokens", 0)
    return [(r.relevance_score, cands[r.index]) for r in res.results]


def retrieve(question, k=5, candidates=20, card=None, per_card=False, timings=None, observe=None):
    """Step 4's hybrid + rerank. per_card=True (for questions naming no card): search each card
    separately (top 5 each), rerank those 20 candidates once, then keep the best `per_card_k` chunks of each card.
    Same Voyage cost as normal: one query embedding, one rerank call."""
    qvec = embed_query(question, timings)
    t = time.time()
    if per_card and card is None:
        cands = []
        per_card_limit = max(1, candidates // len(CARDS))   # 5 a card = 20 to rerank, same as normal
        for c in CARDS:                                       # (40 was too big for the free Voyage tier)
            cands += rrf(keyword_search(question, 10, c), meaning_search(qvec, 10, c), limit=per_card_limit)
        search_s = time.time() - t
        ranked = rerank(question, cands, len(cands), timings)
        out, per = [], Counter()
        for score, ch in ranked:                       # best chunks first, at most k // 4 per card
            if per[ch["card"]] < max(1, k // len(CARDS)):
                out.append((score, ch))
                per[ch["card"]] += 1
        result = out[:k]
    else:
        # The app can inspect the v4 rankings without re-running either search.
        keywords = keyword_search(question, candidates, card)
        if observe:
            observe("keyword", keywords)
        matches = meaning_search(qvec, candidates, card)
        if observe:
            observe("semantic", matches)
        cands = rrf(keywords, matches, limit=candidates, observe=observe)
        search_s = time.time() - t
        result = rerank(question, cands, k, timings)
    if timings is not None:
        timings["search_s"] = search_s
    return result


# ----------------------------------------------------------------------------- 3. prompts

RULES_V1 = f"""You answer questions about credit cards using ONLY the numbered sources below.
- After every fact, cite its source number in square brackets, like [1] or [2][3].
- Name the card each fact is about.
- If the sources answer only part of the question, answer that part and say what is missing.
- If the sources do not answer the question at all, reply with exactly: {REFUSAL}
- Never use outside knowledge, even if you think you know the answer."""

RULES_V2 = """You answer questions about credit cards using ONLY the sources inside <context>.
- After every fact, cite its source id in square brackets, like [1] or [2][3].
- Name the card each fact is about. Each source's card attribute tells you which card it covers.
- If the sources answer only part of the question, answer that part and say what is missing.
- Never use outside knowledge, even if you think you know the answer."""

REFUSAL_REMINDER_V2 = f"""Before answering, check: does the context contain the information this question asks for?
Facts about a different card, the current state when the question asks about the future, or general
terms that are merely related do NOT answer it. If the context does not answer it, reply with exactly:
{REFUSAL}"""


def build_messages(question, results, version):
    if version == "v1":
        sources = "\n\n".join(f"[{n}] ({c['doc']}, page {c['page']})\n{c['text']}" for n, (_, c) in enumerate(results, 1))
        return [("system", RULES_V1), ("user", f"Sources:\n\n{sources}\n\nQuestion: {question}")]
    # v2: system rules → evidence in <context>, best chunk first → refusal rule → question last
    sources = "\n".join(f'<source id="{n}" card="{c["card"]}" doc="{c["doc"]}" page="{c["page"]}">\n{c["text"]}\n</source>'
                        for n, (_, c) in enumerate(results, 1))
    user = f"<context>\n{sources}\n</context>\n\n{REFUSAL_REMINDER_V2}\n\n<question>{question}</question>"
    return [("system", RULES_V2), ("user", user)]


def cited_numbers(answer):
    return sorted({int(n) for n in re.findall(r"\[(\d+)\]", answer)})


# ----------------------------------------------------------------------------- 4. answer


def answer(question, results, llm, prompt="v1", min_score=0.30, timings=None):
    """Step 5's three refusal checks. Returns a dict saved in the run file."""
    top = results[0][0] if results else 0
    if top < min_score:
        return {"answer": REFUSAL, "refused": True, "reason": "weak evidence"}
    t = time.time()
    if timings is not None and "generation_requested" in timings:
        timings["generation_requested"] = True
    msg = llm.invoke(build_messages(question, results, prompt))
    if timings is not None:
        timings["generate_s"] = time.time() - t
        usage = getattr(msg, "usage_metadata", None) or {}
        timings["llm_in_tokens"] = usage.get("input_tokens", 0)
        timings["llm_out_tokens"] = usage.get("output_tokens", 0)
    reply = msg.content.strip()
    nums = cited_numbers(reply)
    if reply.startswith(REFUSAL.rstrip(".")):
        return {"answer": REFUSAL, "refused": True, "reason": "AI refused"}
    if not nums or any(n < 1 or n > len(results) for n in nums):
        return {"answer": reply, "refused": True, "reason": "bad citations"}
    return {"answer": reply, "refused": False, "reason": "", "cited": nums}


# ----------------------------------------------------------------------------- 5. judge

FAITHFULNESS_V2 = """You check whether an ANSWER is supported by its SOURCES.
Split the answer into short factual claims (ignore the [n] citation numbers themselves).
Each source starts with a label: its document, the card it belongs to, and the page. A claim that names
that card for a fact from that source IS supported (the label tells you which card it is about).
For each claim: is it directly stated in the SOURCES? Paraphrase is fine. Simple arithmetic on numbers the
sources state (e.g. 3 points per $1 on a $600 purchase = 1,800 points) counts as supported. Any other added
number, condition or generalisation the sources don't state is NOT supported. Saying something is not in
the documents counts as supported.
Return only JSON: {"claims": [{"claim": "...", "supported": true, "why": "..."}]}

SOURCES:
{sources}

ANSWER:
{answer}"""

CORRECTNESS = """Compare an ANSWER with a REFERENCE answer to the same QUESTION.
Score 1-5: 5 = all key facts of the reference and nothing wrong; 4 = minor omission; 3 = some key facts
missing; 2 = mostly missing or partly wrong; 1 = wrong. Extra correct detail is fine.
Return only JSON: {"score": 4, "missing": ["..."]}

QUESTION: {question}
REFERENCE: {reference}
ANSWER: {answer}"""


def ask_json(model, prompt):
    text = model.invoke(prompt).content
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def judge_row(q, row, judge):
    cited = [row["retrieved"][n - 1] for n in row["cited"]]
    sources = "\n\n".join(f"[{n}] ({c['doc']}, {c['card']} card, page {c['page']})\n{c['text']}" for n, c in zip(row["cited"], cited))
    claims = ask_json(judge, FAITHFULNESS_V2.replace("{sources}", sources).replace("{answer}", row["answer"])).get("claims", [])
    # Free-form tests can check support without an answer key.
    corr = {}
    if q.get("reference_answer"):
        corr = ask_json(judge, CORRECTNESS.replace("{question}", q["question"]).replace("{reference}", q["reference_answer"])
                        .replace("{answer}", row["answer"]))
    return {"claims": claims, "faithful": bool(claims) and all(c.get("supported") for c in claims),
            "correctness": corr.get("score"), "missing": corr.get("missing", []), "judge_version": 2}


# ----------------------------------------------------------------------------- 6. experiments


def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"[®™℠*_`]|<[^>]+>|&#\d+;", "", s).replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def _cache():
    p = S["runs"] / "lab_retrieval_cache.json"
    return p, (json.loads(p.read_text()) if p.exists() else {})


def retrieval_key(qid, card, k, candidates, per_card):
    return f"{qid}|card={card}|k={k}|cand={candidates}|per_card={per_card and card is None}"


def seed_from_learn_runs():
    """Put Step 6's saved searches into the cache, so experiments that reuse them make no Voyage calls."""
    path, cache = _cache()
    added = 0
    for name in ["baseline", "card_filter"]:
        f = S["runs"] / f"learn_{name}.json"
        if not f.exists():
            continue
        for qid, row in json.loads(f.read_text()).items():
            key = retrieval_key(qid, row.get("card"), 5, 20, False)
            if key not in cache:
                cache[key] = [[c["score"], {k_: v for k_, v in c.items() if k_ != "score"}] for c in row["retrieved"]]
                added += 1
    path.write_text(json.dumps(cache))
    return added


def import_learn_run(name, as_name):
    """Re-use Step 6's answers as an experiment (only the judge is re-run, with judge v2)."""
    src = json.loads((S["runs"] / f"learn_{name}.json").read_text())
    out = S["runs"] / f"lab_{as_name}.json"
    if out.exists():
        return
    rows = {}
    for qid, r in src.items():
        rows[qid] = {k_: r[k_] for k_ in ("card", "top_score", "retrieved", "answer", "refused", "reason", "cited", "seconds") if k_ in r}
    out.write_text(json.dumps(rows, indent=1))


def run_experiment(cfg, llm, judge, log=print):
    """cfg: name, prompt, card_filter, min_score, k, candidates, per_card. Saves after every question."""
    out = S["runs"] / f"lab_{cfg['name']}.json"
    rows = json.loads(out.read_text()) if out.exists() else {}
    cpath, cache = _cache()
    for q in S["gold"]:
        row = rows.get(q["id"])
        if row is None:
            card = detect_card(q["question"]) if cfg["card_filter"] else None
            k = cfg["k"] if card is None else cfg.get("k_single", cfg["k"])   # k_single: chunks for one-card questions
            key = retrieval_key(q["id"], card, k, cfg["candidates"], cfg["per_card"])
            if key not in cache:
                cache[key] = [[s, c] for s, c in retrieve(q["question"], k, cfg["candidates"], card, cfg["per_card"])]
                cpath.write_text(json.dumps(cache))
            results = [(s, c) for s, c in cache[key]]
            t = time.time()
            row = {"card": card, "top_score": results[0][0] if results else 0,
                   "retrieved": [{"score": s, **c} for s, c in results],
                   **answer(q["question"], results, llm, cfg["prompt"], cfg["min_score"])}
            row["seconds"] = round(time.time() - t, 1)
            rows[q["id"]] = row
            out.write_text(json.dumps(rows, indent=1))
        if not row["refused"] and row.get("judge_version") != 2:
            row.update(judge_row(q, row, judge))
            out.write_text(json.dumps(rows, indent=1))
        log(f"{cfg['name']:16} {q['id']}  {'REFUSED (' + row['reason'] + ')' if row['refused'] else 'answered':26}"
            f" faithful={row.get('faithful', '-')!s:5} correct={row.get('correctness', '-')}")
    return rows


def score(rows, cfg):
    gold = S["gold"]
    hits, found, total, rr, n = 0, 0, 0, 0.0, 0
    for q in gold:
        if not q["evidence"]:
            continue
        texts = [norm(c["text"]) for c in rows[q["id"]]["retrieved"]]
        quotes = [norm(e) for e in q["evidence"]]
        ranks = [i + 1 for i, t in enumerate(texts) if any(e in t for e in quotes)]
        hits += bool(ranks); rr += 1 / ranks[0] if ranks else 0; n += 1
        found += sum(any(e in t for t in texts) for e in quotes); total += len(quotes)
    must = [q for q in gold if q["group"] == "must_refuse"]
    wrong = [q["id"] for q in gold if rows[q["id"]]["refused"] != (q["group"] == "must_refuse")]
    answered = [rows[q["id"]] for q in gold if not rows[q["id"]]["refused"]]
    claims = [c for r in answered for c in r.get("claims", [])]
    corr = [r["correctness"] for r in answered if r.get("correctness")]
    comp = [rows[q["id"]].get("correctness") or 0 for q in gold if q["group"] == "comparison"]
    return {
        "name": cfg["name"], "prompt": cfg["prompt"], "card_filter": cfg["card_filter"], "min_score": cfg["min_score"],
        "k": cfg["k"], "per_card": cfg["per_card"],
        "hit@k": round(hits / n, 2), "evidence@k": round(found / total, 2), "mrr": round(rr / n, 2),
        "must_refuse_ok": f"{sum(rows[q['id']]['refused'] for q in must)}/{len(must)}",
        "wrong_refusals": ",".join(wrong) or "-",
        "faithful": round(sum(r.get("faithful", False) for r in answered) / max(1, len(answered)), 2),
        "claim_support": round(sum(bool(c.get("supported")) for c in claims) / max(1, len(claims)), 2),
        "correctness": round(sum(corr) / max(1, len(corr)), 2),
        "comparison_correctness": round(sum(comp) / max(1, len(comp)), 2),
    }


# ----------------------------------------------------------------------------- 7. timing and cost

PRICES_PER_MILLION = {          # ✏️ USD per 1M tokens. CHECK CURRENT PRICES before quoting these anywhere.
    "voyage-4": 0.06,           # assumption: check voyageai pricing page (MongoDB Atlas)
    "rerank-2.5": 0.05,         # assumption
    "llm_in": 3.00,             # assumption for a Sonnet-class model on OpenRouter: check openrouter.ai/models
    "llm_out": 15.00,           # assumption
}


def timed_query(question, llm, prompt="v2", card_filter=True, per_card=True, k=8):
    """One full query with a stopwatch on every stage. Rate-limit waits are excluded (retries reset
    the timer only after success), so on the free tier some numbers include a wait: re-run if odd."""
    timings = {}
    card = detect_card(question) if card_filter else None
    t0 = time.time()
    results = retrieve(question, k if card is None and per_card else 5, 20, card, per_card, timings)
    row = answer(question, results, llm, prompt, 0.0, timings)
    timings["total_s"] = time.time() - t0
    p = PRICES_PER_MILLION
    timings["cost_usd"] = (timings.get("embed_tokens", 0) * p["voyage-4"] + timings.get("rerank_tokens", 0) * p["rerank-2.5"]
                           + timings.get("llm_in_tokens", 0) * p["llm_in"] + timings.get("llm_out_tokens", 0) * p["llm_out"]) / 1e6
    timings["refused"] = row["refused"]
    return timings
