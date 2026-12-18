"""Exercise the wallet adapter and v4 guardrails without any provider or local issuer files."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "app"), str(ROOT / "notebooks/learn")]

import ask_backend as backend
import ask_ui
import lab
from household import load_demo


class AskMyCards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = load_demo()["cards"]

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raw = Path(tmp.name)
        for name in ask_ui.ISSUER_FILES:
            (self.raw / name).write_text("placeholder", encoding="utf-8")

        # Patch the service boundaries, leaving the real card detector, prompt,
        # citation gate, refusal logic and response formatter in the call path.
        self.model = Mock()
        self.model.invoke.return_value.content = "Example [1]."
        pipeline = patch.object(backend, "_pipeline", return_value=(lab, self.model))
        self.pipeline = pipeline.start()
        self.addCleanup(pipeline.stop)
        passages = [
            (0.81762, {"card": "Citi Double Cash", "doc": "citi_dc_agreement",
                       "page": 5, "text": "Cited\n  test passage."}),
            (0.667, {"card": "Citi Double Cash", "doc": "citi_dc_terms",
                     "page": 8, "text": "Uncited text stays on the server."}),
        ]
        retrieve = patch.object(lab, "retrieve", return_value=passages)
        self.retrieve = retrieve.start()
        self.addCleanup(retrieve.stop)
        self.event = {"id": "test-turn", "question": "Which card has no foreign transaction fee?", "scope": -1}

    def handle(self, **overrides):
        return ask_ui.handle({**self.event, **overrides}, self.cards, raw=self.raw)

    def test_only_question_and_selected_product_reach_backend(self):
        for scope, product in enumerate([None, *[c["corpus"] for c in self.cards]], start=-1):
            with self.subTest(scope=scope), patch.object(backend, "ask", wraps=backend.ask) as ask:
                self.handle(scope=scope, question="  What is covered?  ",
                            transactions=["private"], history=["previous question"], spend=12345)
                ask.assert_called_once_with("What is covered?", product)
                self.retrieve.assert_called_with("What is covered?", 5, 20, product, per_card=False)
                prompt = self.model.invoke.call_args.args[0]
                self.assertEqual(prompt[0], ("system", lab.RULES_V2))
                self.assertNotIn("private", str(prompt))
                self.assertNotIn("previous question", str(prompt))

    def test_any_card_allows_detection_and_preserves_source_numbers(self):
        result = self.handle(question="Does Citi Double Cash charge an annual fee?")
        self.assertEqual(result["id"], "test-turn")
        self.assertEqual(result["card"], "Citi Double Cash")
        self.assertEqual(result["answer"], "Example [1].")
        self.assertEqual(result["sources"][0], {
            "n": 1, "card": "Citi Double Cash", "title": "Card agreement", "page": 5,
            "score": 0.818, "cited": True, "quote": "Cited test passage.",
        })
        second = result["sources"][1]
        self.assertEqual(second["n"], 2)
        self.assertFalse(second["cited"])
        self.assertEqual(second["quote"], "")
        self.assertNotIn("Uncited text", json.dumps(result))

    def test_invalid_inputs_never_reach_pipeline(self):
        for question in [None, "", " \n ", [], "x" * 1801]:
            self.assertIn("error", self.handle(question=question))
        for scope in [None, False, True, -2, 4, "2", 1.0]:
            self.assertIn("error", self.handle(scope=scope))
        unsupported = [{"corpus": "Unrelated product"}]
        self.assertIn("error", ask_ui.handle({**self.event, "scope": 0}, unsupported, self.raw))
        self.pipeline.assert_not_called()

    def test_missing_documents_are_a_setup_error(self):
        result = ask_ui.handle(self.event, self.cards, self.raw / "missing")
        self.assertEqual(set(result), {"id", "error"})
        self.assertIn("data/corpus/raw", result["error"])
        self.pipeline.assert_not_called()

    def test_setup_and_network_errors_are_not_refusals(self):
        self.pipeline.side_effect = backend.SetupProblem("Install the required package.")
        self.assertEqual(self.handle(), {"id": "test-turn", "error": "Install the required package."})
        self.pipeline.side_effect = ConnectionError("private provider diagnostics")
        result = self.handle()
        self.assertEqual(set(result), {"id", "error"})
        self.assertNotIn("private provider diagnostics", json.dumps(result))

    def test_weak_evidence_stops_before_generation(self):
        question = "What trip delay coverage does the Citi Double Cash have?"
        passage = self.retrieve.return_value[0][1]
        for passages in [[], [(0.41, passage)], [(0.44999, passage)]]:
            self.retrieve.return_value = passages
            result = self.handle(question=question)
            self.retrieve.assert_called_with(question, 5, 20, "Citi Double Cash", per_card=False)
            self.assertEqual(result["card"], "Citi Double Cash")
            self.assertEqual(result["refusal"], "I couldn’t verify this in the saved Citi Double Cash documents.")
            self.assertIn("contact the issuer", result["reason"])
            self.assertNotIn("threshold", json.dumps(result))
        self.model.invoke.assert_not_called()
        self.retrieve.return_value = [(0.45, passage)]
        self.assertEqual(self.handle(question=question)["answer"], "Example [1].")
        self.model.invoke.assert_called_once()

    def test_bad_citations_and_refused_drafts_are_withheld(self):
        for draft in ["Missing citation.", "Invalid [0].", "Out of range [3].", "Mixed [1][99].",
                      backend.REFUSAL + " Additional untrusted content."]:
            with self.subTest(draft=draft):
                self.model.invoke.return_value.content = draft
                result = self.handle()
                self.assertEqual(set(result), {"id", "card", "refusal", "reason"})
                self.assertIsNone(result["card"])
                self.assertNotIn(draft, json.dumps(result))
                if draft.startswith(backend.REFUSAL):
                    self.assertIn("saved card documents", result["refusal"])
                else:
                    self.assertIn("citations", result["refusal"])

    def test_display_scope_follows_effective_filter_on_answers_and_refusals(self):
        question = "What does Amex Gold cover?"
        citi = next(i for i, card in enumerate(self.cards) if card["corpus"] == "Citi Double Cash")
        for scope, text, expected in [
            (-1, "Compare Amex Gold and Citi Double Cash.", None),
            (-1, question, "Amex Gold"),
            (citi, question, "Citi Double Cash"),
        ]:
            for draft in ["Answer [1].", backend.REFUSAL, "No citations."]:
                with self.subTest(scope=scope, question=text, draft=draft):
                    self.model.invoke.return_value.content = draft
                    result = self.handle(scope=scope, question=text)
                    self.assertEqual(result["card"], expected)
                    self.assertEqual(result["card"], self.retrieve.call_args.args[3])


if __name__ == "__main__":
    unittest.main()
