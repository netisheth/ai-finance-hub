"""Run or review Ask My Cards evaluations. Only explicit live runs call providers."""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

from card_metrics import CARDS, compare, score, summary

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from eval_trace import TRACE_DIR, Trace

RUNS = ROOT / "evals/runs/cards"
GOLD = ROOT / "evals/golden_set.yaml"
JUDGE = "openai/gpt-5-mini"


def _items(value):
    if isinstance(value, str):
        value = value.split("|")
    return [str(x).strip() for x in (value or []) if str(x).strip()]


def _case(raw, number):
    if isinstance(raw, str):
        raw = {"question": raw}
    if not isinstance(raw, dict) or not isinstance(raw.get("question"), str):
        raise ValueError(f"Missing question on row {number}.")
    question = raw["question"].strip()
    if not 1 <= len(question) <= 1800:
        raise ValueError(f"Question {number} must have 1 to 1800 characters.")
    card = str(raw.get("card") or "").strip()
    card = CARDS.get(card.lower(), card) or None
    if card and card not in CARDS.values():
        raise ValueError(f"Unknown card on row {number}. Use one of {list(CARDS)} or leave blank.")
    reference = str(raw.get("reference_answer") or "").strip()
    flag = raw.get("must_refuse")
    flag = "" if flag is None else str(flag).lower().strip()
    if flag not in ("", "true", "false"):
        raise ValueError(f"Use true, false or blank for must_refuse on row {number}.")
    group = raw.get("group") or "custom"
    refusal = False if reference else None
    if flag or group == "must_refuse":
        refusal = flag == "true" if flag else True
    return {"id": str(raw.get("id") or f"test-{number:03}"), "question": question,
            "card": card, "reference_answer": reference, "must_refuse": refusal,
            "group": group, "expected_docs": _items(raw.get("expected_docs")),
            "evidence": _items(raw.get("evidence"))}


def _cases(items):
    result = [_case(q, i) for i, q in enumerate(items, 1)]
    if not result or len({q["id"] for q in result}) != len(result):
        raise ValueError("Supply at least one question and use unique IDs.")
    return result


def load_cases(path):
    """Read a benchmark, a CSV with a question column, or one prompt per line."""
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".csv":
        return _cases(csv.DictReader(io.StringIO(text)))
    if path.suffix.lower() == ".txt":
        return _cases(line for line in text.splitlines() if line.strip())
    if path.suffix.lower() not in {".yaml", ".yml"}:
        raise ValueError("Choose a .csv, .txt or .yaml question file.")
    import yaml
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        raise ValueError("Could not parse the question YAML.") from None
    data = data.get("questions") if isinstance(data, dict) else data
    if not isinstance(data, list):
        raise ValueError("Expected a list of questions.")
    return _cases(data)


def golden_cases():
    return load_cases(GOLD)


def _judge(row, sources):
    """Evaluate only accepted answers. Do not copy the source bodies into the run."""
    import lab
    start = time.monotonic()
    row["judge_model"] = os.getenv("JUDGE_MODEL") or JUDGE
    try:
        result = lab.judge_row(row, {**row, "retrieved": sources}, lab.openrouter(row["judge_model"]))
        claims = result["claims"]
        if isinstance(claims, list) and claims and all(
                isinstance(c, dict) and type(c.get("supported")) is bool and c.get("claim") for c in claims):
            row.update(claims=claims, faithful=result["faithful"])
        value = result["correctness"]
        if row["reference_answer"] and type(value) is int and 1 <= value <= 5:
            row.update(correctness=value, missing=result["missing"])
        if "faithful" not in row or (row["reference_answer"] and "correctness" not in row):
            row["judge_error"] = "Incomplete judge response"
    except Exception:
        row["judge_error"] = "Judge unavailable"
    finally:
        row["judge_seconds"] = round(time.monotonic() - start, 3)


def _ask(case, judge):
    import ask_backend
    trace = Trace(case["question"], case["card"])
    sources = []
    try:
        sources = ask_backend.ask(case["question"], case["card"], trace=trace)["sources"]
    except Exception:
        # The trace keeps the last stage reached. Provider errors can expose keys.
        pass
    row = {**case, **trace.snapshot(), "source": "live", "judge_requested": judge}
    if judge and row["outcome"] == "answered":
        _judge(row, sources)
    texts = [s["text"] for s in sources] if row["outcome"] != "error" else None
    row.update(score(row, texts))
    return row


def _write(path, text):
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        tmp.write(text)
    Path(tmp.name).replace(path)


def _json(path, data):
    _write(path, json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def _cell(value):
    # Keep pasted questions and generated text inert when opened in spreadsheets.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def _export(folder, rows):
    _json(folder / "summary.json", summary(rows))
    columns = ("id", "group", "verdict", "question", "selected_card", "effective_card", "outcome", "reason",
               "answer", "reference_answer", "must_refuse", "citations", "citations_valid", "scope_valid",
               "doc_hit", "evidence_hit", "evidence_found", "evidence_total", "reciprocal_rank",
               "faithful", "correctness", "judge_error", "seconds",
               "judge_seconds", "llm_in_tokens", "llm_out_tokens", "notes", "trace_file")
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(columns)
    for row in rows:
        refs = [f"[{i}] {p['doc']} p.{p['page']}" for i, p in enumerate(row.get("reranked", []), 1)
                if i in row.get("cited", [])]
        flat = {**row, **row.get("timings", {}), "citations": " | ".join(refs)}
        writer.writerow([_cell(flat.get(key)) for key in columns])
    _write(folder / "results.csv", buf.getvalue())


def _save(rows, label):
    label = re.sub(r"[^A-Za-z0-9_-]", "-", label)[:48].strip("-") or "run"
    folder = RUNS / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ-") + label)
    folder.mkdir(mode=0o700, parents=True)
    print(f"Saving results in {folder}", flush=True)
    saved = []
    with (folder / "results.jsonl").open("x", encoding="utf-8") as log:
        for row in rows:
            row.pop("evidence", None)
            log.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
            log.flush()
            saved.append(row)
            print(f"{row['id']}  {row['outcome']}  {row['verdict']}", flush=True)
    _export(folder, saved)
    return folder


def run(cases, *, judge=False, label=""):
    """Live requests use the same v4 backend and trace fields as the wallet."""
    checked = _cases(cases)
    # A bare benchmark prompt can use its answer key. Never apply it to a
    # differently scoped question or replace a tester's own expectations.
    keys = {_key(c["question"], c["card"]): c for c in golden_cases()}
    for case in checked:
        match = keys.get(_key(case["question"], case["card"]))
        if (match and case["must_refuse"] is None and not case["expected_docs"]
                and not case["evidence"]):
            case.update({k: v for k, v in match.items() if k not in ("id", "question")})
    return _save((_ask(case, judge) for case in checked), label or "live")


def _key(question, card):
    return (" ".join(question.casefold().split()), card)


def import_traces(path=TRACE_DIR, *, cases=None, label=""):
    """Review local files without loading the model or sending another request."""
    path = Path(path)
    files = [path] if path.is_file() else sorted(path.glob("*.json"))
    if not files:
        raise ValueError("No traces found. Ask a new question with AI_FINANCE_EVAL=1 first.")
    cases = golden_cases() if cases is None else _cases(cases)
    refs = {}
    for case in cases:
        pair = _key(case["question"], case["card"])
        if pair in refs:
            raise ValueError(f"Ambiguous answer key. {refs[pair]['id']} and {case['id']} "
                             "use the same question and selected card. Keep one row per pair.")
        refs[pair] = case
    rows, used = [], set()
    for i, f in enumerate(files, 1):
        t = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(t, dict) or t.get("schema_version") != 1 or not t.get("question") or (
                t.get("outcome") not in {"answered", "error", "refused", "invalid_citations"}):
            raise ValueError(f"{f.name} is not an Ask My Cards trace.")
        t = {k: t[k] for k in ("schema_version", "started_at", "question", "selected_card",
                               "effective_card", "settings", "documents", "outcome", "reason", "answer",
                               "cited", "keyword", "semantic", "merged", "reranked", "seconds",
                               "sent_to_model", "timings") if k in t}
        match = refs.get(_key(t["question"], t["selected_card"]))
        base = match["id"] if match else f"trace-{i:03}"
        key, n = base, 1
        while key in used:
            n += 1
            key = f"{base}-{n}"
        used.add(key)
        case = match or _case({"question": t["question"], "card": t["selected_card"]}, i)
        row = {**case, **t, "id": key, "trace_file": f.name, "source": "trace"}
        row.update(score(row))
        rows.append(row)
    return _save(rows, label or "traces")


def list_runs():
    return sorted((p.parent for p in RUNS.glob("*/results.jsonl") if p.stat().st_size), reverse=True)


def read_run(folder):
    folder = Path(folder)
    reviews = folder / "reviews.json"
    manual = json.loads(reviews.read_text(encoding="utf-8")) if reviews.exists() else {}
    rows = []
    with (folder / "results.jsonl").open(encoding="utf-8") as log:
        for line in log:
            row = json.loads(line)
            if row["id"] in manual:
                row.update(manual[row["id"]])
            # Apply current deterministic checks to older runs without changing the raw trace.
            row.update(score(row))
            rows.append(row)
    return rows


def review(folder, id, verdict, notes=""):
    """Keep the original result immutable. Refresh the CSV and summary after review."""
    folder = Path(folder)
    rows = read_run(folder)
    if verdict not in {"Pass", "Partial", "Fail", "Blocked", "Unrated"}:
        raise ValueError("Choose Pass, Partial, Fail, Blocked or Unrated.")
    if not any(r["id"] == id for r in rows):
        raise ValueError("Unknown question ID.")
    path = folder / "reviews.json"
    reviews = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    reviews[id] = {"manual_verdict": verdict, "notes": notes,
                   "reviewed_at": datetime.now(timezone.utc).isoformat()}
    _json(path, reviews)
    _export(folder, read_run(folder))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--question", action="append", help="ask one question, repeat for several")
    group.add_argument("--questions", type=Path, help="run a CSV, TXT or YAML question file")
    group.add_argument("--golden", action="store_true", help="run all benchmark questions")
    group.add_argument("--traces", nargs="?", type=Path, const=TRACE_DIR, help="import app traces offline")
    group.add_argument("--report", type=Path, help="inspect a saved run offline")
    p.add_argument("--label", default="", help="short name for a new run")
    p.add_argument("--judge", action="store_true", help="extra paid calls for live answers")
    p.add_argument("--card", choices=CARDS, help="optional scope for --question")
    p.add_argument("--key", type=Path, help="optional answer key for --traces")
    p.add_argument("--compare", type=Path, help="previous run folder to compare")
    args = p.parse_args()
    if args.judge and (args.report or args.traces):
        p.error("The model judge is only available for new live questions.")
    if (args.card and not args.question) or (args.key and not args.traces):
        p.error("Use --card with --question and --key with --traces.")
    try:
        if args.traces:
            folder = import_traces(args.traces, cases=load_cases(args.key) if args.key else None, label=args.label)
        elif args.report:
            folder = args.report
        else:
            if args.golden:
                cases = golden_cases()
            elif args.questions:
                cases = load_cases(args.questions)
            else:
                cases = [{"question": q, "card": args.card} for q in args.question]
            folder = run(cases, judge=args.judge, label=args.label)
        rows = read_run(folder)
        if len(rows) == 1:
            from show_trace import show
            show(rows[0], False)
        stats = summary(rows)
        print(f"Passed {stats['passed']} of {stats['graded']} graded. "
              f"{stats['unrated']} unrated, {stats['blocked']} blocked, {stats['total']} total.")
        print(f"Correct refusals {stats['correct_refusals']}/{stats['expected_refusals']} expected. "
              f"Wrong refusals {stats['wrong_refusals']}. Invalid citations {stats['invalid_citations']}. "
              f"Card scope failures {stats['scope_failures']}.")
        if stats["mrr_scored"]:
            print(f"Hit@5 {stats['evidence_hit_rate']:.1%} on {stats['evidence_scored']} questions. "
                  f"Evidence@5 {stats['evidence_found']}/{stats['evidence_total']} quotes. "
                  f"MRR {stats['mrr']:.2f}.")
        if stats["faithful_scored"]:
            print(f"Fully supported {stats['faithful_rate']:.1%} on {stats['faithful_scored']} answers. "
                  f"Claim support {stats['claim_support_rate']:.1%} on {stats['claims_scored']} claims.")
        if stats["correctness_scored"]:
            print(f"Correctness {stats['mean_correctness']:.2f}/5 on {stats['correctness_scored']} answers.")
        print(f"Run folder: {folder}")
        if args.compare:
            print(json.dumps(compare(rows, read_run(args.compare)), indent=2, ensure_ascii=False))
        # Missing judge output can leave a valid answer with only a partial set of scores.
        blocked = [r["id"] for r in rows if r["outcome"] == "error"]
        judge_issues = [r["id"] for r in rows if r.get("judge_error")]
        if blocked:
            print(f"Requests blocked for {', '.join(blocked)}. See reason in results.csv.", file=sys.stderr)
        if judge_issues:
            print(f"Judge results missing or incomplete for {', '.join(judge_issues)}. "
                  "Answers saved. See judge_error in results.csv.", file=sys.stderr)
        if blocked or judge_issues:
            return 1
    except (ValueError, OSError, ImportError, KeyError) as exc:
        p.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
