"""Exercise opt-in traces offline through the same adapter as the wallet."""
from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "app"), str(ROOT / "notebooks/learn")]

import ask_backend as backend
import ask_ui
import eval_trace
import lab


class EvaluationTrace(unittest.TestCase):
    def setUp(self):
        self.raw = Path(self.enterContext(TemporaryDirectory()))
        (self.raw / "amex_gold_terms.pdf").touch()
        self.directory = self.raw / "traces"
        self.enterContext(patch.object(eval_trace, "TRACE_DIR", self.directory))

        # The keyword and vector rankings disagree. Keep real fusion, filtering,
        # citation checks and prompt handling, with local stand-ins for providers.
        chunks = [
            dict(id=key, card=lab.CARD[key], doc=doc, page=1, text="private passage " + key)
            for key, doc in [("amex", "amex_gold_terms"), ("citi", "citi_dc_agreement"),
                             ("csp", "csp_rewards_terms")]
        ]
        bm25, self.index, self.vo, self.llm = Mock(), Mock(), Mock(), Mock()
        bm25.get_scores.return_value = np.array([2, 3, 1])
        self.index.query.return_value.matches = [SimpleNamespace(id="amex", metadata=chunks[0], score=0.8)]
        self.vo.embed.return_value = SimpleNamespace(embeddings=[[0.5]], total_tokens=1)
        self.vo.rerank.return_value.results = [SimpleNamespace(index=1, relevance_score=0.9),
                                               SimpleNamespace(index=0, relevance_score=0.7)]
        self.llm.model_name = "test-model"
        self.llm.invoke.return_value = SimpleNamespace(content="Example [2].", usage_metadata={})
        self.enterContext(patch.dict(lab.S, chunks=chunks, bm25=bm25, index=self.index, vo=self.vo))
        self.enterContext(patch.object(lab, "call_with_retry", new=lambda fn, *a, **kw: fn(*a, **kw)))
        self.enterContext(patch.object(backend, "_pipeline", return_value=(lab, self.llm)))

    def ask(self, question="Which card has no foreign transaction fee?", scope=-1, enabled=True):
        event = dict(id="request", question=question, scope=scope, history=["private history"],
                     transactions=["private household data"])
        with patch.object(eval_trace, "ENABLED", enabled):
            return ask_ui.handle(event, [{"corpus": "Amex Gold"}], raw=self.raw)

    def trace(self):
        files = list(self.directory.glob("*.json"))
        self.assertEqual(len(files), 1)
        if os.name == "posix":
            self.assertEqual(files[0].stat().st_mode & 0o077, 0)
        raw = files[0].read_text(encoding="utf-8")
        self.assertNotIn("private", raw)
        return json.loads(raw)

    def test_broad_search_tracks_ranks_without_changing_answer(self):
        if "AI_FINANCE_EVAL" not in os.environ:
            self.assertFalse(eval_trace.ENABLED)
        baseline = self.ask(enabled=False)
        self.assertFalse(self.directory.exists())
        self.assertEqual(self.ask(), baseline)
        row = self.trace()
        self.assertEqual(row["question"], "Which card has no foreign transaction fee?")
        self.assertGreaterEqual(row["seconds"], 0)
        self.assertEqual(row["outcome"], "answered")
        self.assertEqual(row["answer"], "Example [2].")
        self.assertIsNone(row["effective_card"])
        self.assertEqual(len(row["documents"]), 3)
        for stage, ids in {"keyword": ["citi", "amex", "csp"], "semantic": ["amex"],
                           "merged": ["amex", "citi", "csp"], "reranked": ["citi", "amex"]}.items():
            self.assertEqual([p["id"] for p in row[stage]], ids, stage)
        self.assertEqual(row["reranked"][1]["score"], 0.7)
        self.assertEqual(row["cited"], [2])
        self.assertTrue(row["sent_to_model"])
        self.assertEqual(self.index.query.call_count, 2)
        self.assertEqual(self.llm.invoke.call_count, 2)

    def test_detected_card_and_weak_evidence(self):
        self.vo.rerank.return_value.results = [SimpleNamespace(index=0, relevance_score=0.41)]
        self.ask("What does Amex Gold cover?")
        row = self.trace()
        self.assertIsNone(row["selected_card"])
        self.assertEqual(row["effective_card"], "Amex Gold")
        self.assertEqual([p["id"] for p in row["keyword"]], ["amex"])
        self.assertEqual(self.index.query.call_args.kwargs["filter"], {"card": {"$eq": "Amex Gold"}})
        self.assertEqual(row["outcome"], "refused")
        self.assertEqual(row["reason"], "weak evidence")
        self.assertFalse(row["sent_to_model"])
        self.llm.invoke.assert_not_called()

    def test_invalid_citations_never_persist_rejected_draft(self):
        self.llm.invoke.return_value.content = "private invalid draft [99]"
        self.ask()
        self.assertEqual(self.trace()["outcome"], "invalid_citations")

    def test_model_refusal_is_distinct_from_weak_evidence(self):
        self.llm.invoke.return_value.content = lab.REFUSAL + " private rejected draft"
        self.ask()
        row = self.trace()
        self.assertEqual(row["outcome"], "refused")
        self.assertEqual(row["reason"], "AI refused")
        self.assertTrue(row["sent_to_model"])

    def test_provider_failure_keeps_scope_without_diagnostics(self):
        self.index.query.side_effect = ConnectionError("private provider diagnostics")
        self.assertIn("error", self.ask(scope=0))
        row = self.trace()
        self.assertEqual(row["selected_card"], "Amex Gold")
        self.assertEqual(row["outcome"], "error")
        self.assertEqual([p["id"] for p in row["keyword"]], ["amex"])
        self.assertNotIn("semantic", row)

    def test_unwritable_directory_does_not_break_the_answer(self):
        self.directory.touch()
        question = "Which card supports my private test?"
        with self.assertLogs(eval_trace.logger, level="WARNING") as logs:
            self.assertEqual(self.ask(question)["answer"], "Example [2].")
        self.assertNotIn(question, "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()
