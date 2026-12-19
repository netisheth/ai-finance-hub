"""Validate the saved demo without Streamlit, issuer documents or API credentials."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

from demo_examples import SUGGESTIONS, lookup


class SavedExamples(unittest.TestCase):
    def test_each_suggestion_has_a_scoped_display_reply(self):
        cards = ["Chase Sapphire Preferred", "Amex Gold", "Citi Double Cash", "Discover it"]
        self.assertEqual(len(SUGGESTIONS), 5)
        for scope, prompts in enumerate(SUGGESTIONS, start=-1):
            self.assertIn(len(prompts), (2, 3))
            self.assertEqual(len(set(prompts)), len(prompts))
            for question in prompts:
                with self.subTest(scope=scope, question=question):
                    reply = lookup(question, scope)
                    self.assertIsNotNone(reply)
                    if "refusal" in reply:
                        self.assertEqual(set(reply), {"refusal", "reason", "card"})
                        self.assertEqual(reply["card"], cards[scope] if scope >= 0 else "Citi Double Cash")
                        self.assertEqual(reply["refusal"], "Not in the documents.")
                        self.assertTrue(reply["reason"])
                        continue
                    self.assertEqual(set(reply), {"answer", "card", "sources"})
                    sources = reply["sources"]
                    self.assertTrue(sources)
                    markers = {int(n) for n in re.findall(r"\[(\d+)\]", reply["answer"])}
                    self.assertEqual(markers, set(range(1, len(sources) + 1)))
                    for n, source in enumerate(sources, 1):
                        self.assertEqual(set(source), {"n", "card", "title", "page", "quote", "cited"})
                        self.assertEqual(source["n"], n)
                        self.assertTrue(source["cited"])
                        self.assertTrue(source["quote"])
                        self.assertIn(source["card"], cards)
                        if scope >= 0:
                            self.assertEqual(source["card"], cards[scope])
                            self.assertEqual(reply["card"], cards[scope])
                        if source["page"] is not None:
                            self.assertGreater(source["page"], 0)
                        else:
                            self.assertRegex(source["title"], r"^Saved evaluation · Q\d{2}$")
                            qid = source["title"].split()[-1].lower()
                            golden = (ROOT / "evals/golden_set.yaml").read_text(encoding="utf-8")
                            entry = golden.split(f"- id: {qid}\n", 1)[1].split("- id:", 1)[0]
                            self.assertIn(source["quote"], entry.split("reference_answer:")[0])

    def test_recording_and_opportunity_shortcuts(self):
        fee, refusal = SUGGESTIONS[0][:2]
        self.assertEqual(fee, "Which card has no foreign transaction fee?")
        self.assertEqual([s["page"] for s in lookup(fee, -1)["sources"]], [21, 5])
        self.assertEqual(refusal, "What trip delay coverage does the Citi Double Cash have?")
        self.assertIn("refusal", lookup(refusal, -1))
        self.assertEqual(lookup(refusal, -1), lookup(refusal, 2))
        self.assertEqual(SUGGESTIONS[3][0], "How does Citi Double Cash earn 2%?")

    def test_complete_matches_only(self):
        question = SUGGESTIONS[0][0]
        self.assertEqual(lookup("  " + question.upper() + "\n", -1), lookup(question, -1))
        self.assertIsNone(lookup(question + " And is there a bonus?", -1))
        self.assertIsNone(lookup(SUGGESTIONS[3][0], 1))
        self.assertIsNone(lookup(None, -1))
        for scope in [False, True, None, -2, 4, 0.0, "0"]:
            self.assertIsNone(lookup(question, scope))

    def test_no_shared_mutable_response(self):
        question = SUGGESTIONS[0][0]
        first = lookup(question, -1)
        first["id"] = "one session"
        first["sources"][0]["quote"] = "changed"
        second = lookup(question, -1)
        self.assertNotIn("id", second)
        self.assertNotEqual(first["sources"], second["sources"])


if __name__ == "__main__":
    unittest.main()
