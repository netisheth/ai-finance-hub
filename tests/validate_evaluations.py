"""Exercise the evaluator offline. Never use a real index, key or model."""
import csv
import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / p) for p in ("scripts", "app", "notebooks/learn")]
import ask_backend
import evaluate_cards as ev
import lab
from issuer_files import ISSUER_FILES


class Evaluations(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(ev, "RUNS", self.tmp / "runs"))
        self.enterContext(redirect_stdout(io.StringIO()))
        self.model = Mock(model_name="fixture")
        self.model.invoke.return_value = SimpleNamespace(content="Example [1].", usage_metadata={})
        self.enterContext(patch.object(ask_backend, "_pipeline", return_value=(lab, self.model)))
        self.ch = dict(id="a", card="Amex Gold", doc="amex_gold_terms", page=1,
                       text="private passage containing the annual limit")
        self.enterContext(patch.dict(lab.S, chunks=[self.ch]))
        self.search = self.enterContext(patch.object(lab, "retrieve", return_value=[(0.91, self.ch)]))
        self.judge = self.enterContext(patch.object(lab, "openrouter")).return_value
        self.example = dict(question="What is the limit?", reference_answer="An annual limit.",
                            evidence=["annual limit", "different passage"], expected_docs=["amex_gold_terms"])

    def test_benchmark_and_files(self):
        cases = ev.golden_cases()
        self.assertEqual((len(cases), sum(q["must_refuse"] for q in cases)), (20, 3))
        self.assertEqual(sum(len(q["evidence"]) for q in cases), 44)
        path = self.tmp / "cases.csv"
        path.write_text("question,card,expected_docs,must_refuse\nFee?,citi,one|two,false\n")
        q = ev.load_cases(path)[0]
        self.assertEqual((q["card"], q["expected_docs"], q["must_refuse"]),
                         ("Citi Double Cash", ["one", "two"], False))
        path = path.with_suffix(".txt")
        path.write_text("Question one?\n\nQuestion two?")
        self.assertEqual(len(ev.load_cases(path)), 2)
        with self.assertRaises(ValueError):
            ev.run(["Fine?", {"question": "Bad card?", "card": "Unknown"}])
        self.search.assert_not_called()

    def test_custom_file_and_exact_benchmark_match(self):
        example = ev.load_cases(ROOT / "evals/example_questions.csv")
        self.assertEqual([q["must_refuse"] for q in example], [False, False, True, None])
        q = ev.golden_cases()[3]["question"]
        matched, other = ev.read_run(ev.run([q, {"question": q, "card": "amex"}]))
        self.assertTrue(matched["reference_answer"])
        self.assertFalse(other["reference_answer"])

    def test_extended_suite_is_separate_and_uses_known_evidence(self):
        cases = ev.load_cases(ROOT / "evals/extended_checks.yaml")
        original = ev.golden_cases()
        self.assertEqual((len(cases), sum(q["must_refuse"] for q in cases)), (24, 6))
        keys = {ev._key(q["question"], q["card"]) for q in cases}
        self.assertEqual(len(keys), 24)
        self.assertTrue(keys.isdisjoint(ev._key(q["question"], q["card"]) for q in original))
        self.assertEqual({d for q in cases for d in q["expected_docs"]},
                         {Path(name).stem for name in ISSUER_FILES})
        known = {phrase for q in original for phrase in q["evidence"]}
        for q in cases:
            with self.subTest(q=q["id"]):
                self.assertTrue(q["reference_answer"])
                self.assertEqual(bool(q["expected_docs"]), not q["must_refuse"])
                self.assertEqual(bool(q["evidence"]), not q["must_refuse"])
                self.assertTrue(known.issuperset(q["evidence"]))
                scoped = q["card"] or lab.detect_card(q["question"])
                if scoped:
                    self.assertTrue(all(lab.CARD[doc.split("_")[0]] == scoped for doc in q["expected_docs"]))

    def test_fully_graded_metrics_match_step7(self):
        # Vary passage rank, missing quotes, judge scores and claims. No provider calls.
        gold = ev.golden_cases()
        previous, rows = {}, []
        for i, q in enumerate(gold):
            texts = ["unrelated"] * 5
            if q["evidence"] and i % 4:
                texts[i % 5] = q["evidence"][0]
            record = dict(refused=q["must_refuse"], retrieved=[{"text": t} for t in texts])
            if not record["refused"]:
                record.update(claims=[{"supported": True}, {"supported": bool(i % 3)}],
                              faithful=bool(i % 3), correctness=i % 5 + 1)
            previous[q["id"]] = record
            row = dict(**q, **record, outcome="refused" if record["refused"] else "answered",
                       answer="Example [1].", cited=[1], reranked=[{"doc": "test"}] * 5)
            row.update(ev.score(row, texts))
            rows.append(row)
        with patch.dict(lab.S, gold=gold):
            baseline = lab.score(previous, dict(name="test", prompt="v2", card_filter=True,
                                                min_score=.45, k=5, per_card=False))
        result = ev.summary(rows)
        for old, new in [("hit@k", "evidence_hit_rate"), ("evidence@k", "evidence_coverage"),
                         ("mrr", "mrr"), ("faithful", "faithful_rate"),
                         ("claim_support", "claim_support_rate"), ("correctness", "mean_correctness"),
                         ("comparison_correctness", "comparison_correctness")]:
            self.assertEqual(baseline[old], round(result[new], 2), new)
        self.assertEqual((result["mrr_scored"], result["evidence_total"]), (17, 44))
        self.assertEqual(result["correct_refusals"], 3)
        self.assertIsNone(ev.summary([])["mrr"])

    def test_live_backend_and_judge(self):
        self.judge.invoke.side_effect = [
            SimpleNamespace(content='{"claims":[{"claim":"a","supported":true}]}'),
            SimpleNamespace(content='{"score":4,"missing":["detail"]}')]
        folder = ev.run([self.example], judge=True)
        row, = ev.read_run(folder)
        self.assertEqual((row["verdict"], row["correctness"], row["faithful"]), ("Pass", 4, True))
        self.assertTrue(row["doc_hit"] and row["evidence_hit"])
        self.assertEqual(row["evidence_recall"], .5)
        self.assertEqual(self.search.call_count, 1)
        self.assertEqual(self.judge.invoke.call_count, 2)
        self.assertNotIn("private passage", (folder / "results.jsonl").read_text())
        self.assertEqual(ev.summary([row])["evidence_coverage"], .5)

    def test_no_reference_no_invented_grade(self):
        self.judge.invoke.return_value.content = '{"claims":[{"claim":"x","supported":true}]}'
        row, = ev.read_run(ev.run(["My custom question?"], judge=True))
        self.assertEqual(self.judge.invoke.call_count, 1)
        self.assertTrue(row["faithful"])
        self.assertEqual(row["verdict"], "Unrated")
        self.assertIsNone(ev.summary([row])["pass_rate"])

    def test_bad_judge_is_not_a_failed_answer(self):
        self.judge.invoke.return_value.content = "malformed"
        row, = ev.read_run(ev.run([self.example], judge=True))
        self.assertTrue(row["judge_error"])
        self.assertEqual((row["verdict"], row["outcome"]), ("Unrated", "answered"))

    def test_report_separates_incomplete_judging_from_blocked_requests(self):
        self.judge.invoke.side_effect = [
            SimpleNamespace(content='{"claims":[]}'),
            SimpleNamespace(content='{"score":5,"missing":[]}'),
        ]
        folder = ev.run([{**self.example, "id": "x12"}], judge=True)
        saved = (folder / "results.jsonl").read_bytes()
        with patch.object(sys, "argv", ["evaluate_cards.py", "--report", str(folder)]), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(ev.main(), 1)
        self.assertIn("1 unrated, 0 blocked", out.getvalue())
        self.assertIn("Correctness 5.00/5", out.getvalue())
        self.assertIn("x12", err.getvalue())
        self.assertIn("judge", err.getvalue().lower())
        self.assertNotIn("blocked", err.getvalue().lower())
        self.assertEqual((folder / "results.jsonl").read_bytes(), saved)
        self.assertEqual(self.search.call_count, 1)
        self.assertEqual(self.judge.invoke.call_count, 2)

    def test_report_names_blocked_question_without_blame_on_judge(self):
        self.search.side_effect = ConnectionError("private provider diagnostics")
        folder = ev.run([{"id": "q01", "question": "What is covered?"}], judge=True)
        with patch.object(sys, "argv", ["evaluate_cards.py", "--report", str(folder)]), \
                redirect_stderr(io.StringIO()) as err:
            self.assertEqual(ev.main(), 1)
        self.assertIn("q01", err.getvalue())
        self.assertIn("blocked", err.getvalue().lower())
        self.assertNotIn("judge", err.getvalue().lower())
        self.assertNotIn("private", err.getvalue())
        self.judge.invoke.assert_not_called()

    def test_wrong_card_cannot_pass_on_judge_or_human_grade(self):
        self.judge.invoke.side_effect = [
            SimpleNamespace(content='{"claims":[{"claim":"a","supported":true}]}'),
            SimpleNamespace(content='{"score":5,"missing":[]}')]
        # This fixture returns Amex evidence for a Citi-only question.
        folder = ev.run([{**self.example, "card": "citi"}], judge=True)
        row, = ev.read_run(folder)
        self.assertTrue(row["citations_valid"] and row["faithful"])
        self.assertFalse(row["scope_valid"])
        self.assertEqual(row["verdict"], "Fail")
        ev.review(folder, row["id"], "Pass")
        self.assertEqual(ev.read_run(folder)[0]["verdict"], "Fail")
        self.assertEqual(ev.summary([row])["scope_failures"], 1)

    def test_detected_scope_includes_early_results_and_excludes_inventory(self):
        row = dict(outcome="refused", reason="weak evidence", must_refuse=True,
                   selected_card=None, effective_card="Citi Double Cash",
                   documents=[self.ch], reranked=[dict(doc="citi_dc_agreement")])
        self.assertTrue(ev.score(row)["scope_valid"])
        self.assertEqual(ev.score(row)["verdict"], "Pass")
        row["keyword"] = [self.ch]
        row.update(ev.score(row))
        self.assertEqual(row["verdict"], "Fail")
        self.assertEqual(ev.summary([row])["correct_refusals"], 0)
        row.update(selected_card="Amex Gold", keyword=[], reranked=[])
        self.assertFalse(ev.score(row)["scope_valid"])

    def test_conflicting_keys_are_rejected_before_writing(self):
        (self.tmp / "request.json").write_text(json.dumps(
            dict(schema_version=1, selected_card=None, question="My balance?", outcome="refused")))
        cases = [dict(id="a", question="My balance?", must_refuse=True),
                 dict(id="b", question="  MY   BALANCE? ", must_refuse=False)]
        for order in (cases, cases[::-1]):
            with self.assertRaisesRegex(ValueError, "Ambiguous answer key"):
                ev.import_traces(self.tmp, cases=order)
        self.assertFalse(ev.list_runs())
        self.search.assert_not_called()

    def test_import_is_offline_scoped_and_preserves_attempts(self):
        q = ev.golden_cases()[3]
        for i, card in enumerate([None, None, "Citi Double Cash"]):
            trace = dict(schema_version=1, question=q["question"], selected_card=card,
                         outcome="answered", answer="Example [1]", cited=[1],
                         reranked=[dict(doc="citi_dc_agreement", page=5)])
            (self.tmp / f"{i}.json").write_text(json.dumps(trace))
        folder = ev.import_traces(self.tmp)
        rows = ev.read_run(folder)
        self.assertEqual([r["id"] for r in rows], ["q04", "q04-2", "trace-003"])
        self.assertFalse(rows[-1]["reference_answer"])
        self.assertEqual(len(ev.compare(rows, rows[:2])), 1)
        stats = ev.summary(rows)
        self.assertEqual((stats["doc_scored"], stats["evidence_scored"], stats["graded"]), (2, 0, 0))
        self.search.assert_not_called()
        self.model.invoke.assert_not_called()
        self.judge.invoke.assert_not_called()

    def test_manual_review_updates_exports_preserving_original(self):
        folder = ev.run([self.example])
        before = (folder / "results.jsonl").read_bytes()
        ev.review(folder, "test-001", "Partial", "=formula")
        row, = ev.read_run(folder)
        self.assertEqual((row["verdict"], row["evidence_recall"]), ("Partial", .5))
        self.assertEqual((folder / "results.jsonl").read_bytes(), before)
        self.assertEqual(json.loads((folder / "summary.json").read_text())["partial"], 1)
        with (folder / "results.csv").open() as f:
            saved = next(csv.DictReader(f))
            self.assertEqual(saved["notes"], "'=formula")
        self.assertEqual(ev.list_runs(), [folder])
        self.judge.invoke.assert_not_called()

    def test_errors_are_not_refusals(self):
        self.search.side_effect = [[], [], [(0.8, self.ch)], ConnectionError("private failure")]
        self.model.invoke.return_value.content = "invalid [99]"
        folder = ev.run([{"question": "A?", "must_refuse": True}, self.example,
                         {"question": "B?", "must_refuse": True}, "Another?"])
        rows = ev.read_run(folder)
        self.assertEqual([r["verdict"] for r in rows], ["Pass", "Fail", "Fail", "Blocked"])
        report = ev.summary(rows)
        self.assertEqual((report["graded"], report["wrong_refusals"], report["correct_refusals"],
                          report["invalid_citations"], report["errors"]), (3, 1, 1, 1, 1))
        self.assertNotIn("private failure", (folder / "results.jsonl").read_text())


if __name__ == "__main__":
    unittest.main()
