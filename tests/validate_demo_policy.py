"""Public demo boundary tests. All network and model calls are simulated."""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import demo_policy as policy
import hub
from household import load_demo


class State(dict):
    __setattr__ = dict.__setitem__


class DemoPolicy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = load_demo()["cards"]

    def setUp(self):
        self.config = {
            "enable_live": True, "corpus_approved": True, "corpus_sha256": "a" * 64,
            "upstash_url": "https://demo-test.upstash.io", "upstash_token": "dummy-quota",
            "openrouter_api_key": "dummy-model", "voyage_api_key": "dummy-embed",
            "pinecone_api_key": "dummy-index",
        }
        self.state = State()
        self.secrets = {"public_demo": self.config}
        self.ask = self.mock("demo_live.ask")
        self.ask.return_value = {"answer": "Example [1].", "card": "Citi Double Cash",
                                 "refused": False, "sources": [
            {"n": 1, "card": "Citi Double Cash", "doc": "citi_dc_terms", "page": 1,
             "score": 0.8, "cited": True, "text": "Public example."},
            {"n": 2, "card": "Citi Double Cash", "doc": "citi_dc_terms", "page": 2,
             "score": 0.7, "cited": False, "text": "Do not send uncited text."}]}
        self.quota = self.mock("requests.post")
        self.quota.return_value = self.counter(1)
        self.budget = self.mock("requests.get")
        self.key = {"limit": 5, "limit_remaining": 4.50, "limit_reset": "monthly"}
        self.budget.return_value = SimpleNamespace(status_code=200, json=lambda: {"data": self.key})
        self.mock("streamlit.secrets", self.secrets)
        self.mock("streamlit.session_state", self.state)

    def mock(self, *args):
        p = patch(*args)
        self.addCleanup(p.stop)
        return p.start()

    @staticmethod
    def counter(n):
        return SimpleNamespace(status_code=200, json=lambda: [{"result": n}, {"result": 1}])

    def submit(self, token="a", **changes):
        request = {"id": token, "question": "Can I earn rewards?", "scope": 2, **changes}
        return policy.handle(request, self.cards)

    def test_live_needs_explicit_complete_setup(self):
        for field in list(self.config):
            value = self.config.pop(field)
            self.assertFalse(policy.options()["live"], field)
            self.assertEqual(self.submit()["mode"], "notice")
            self.config[field] = value
        for field, invalid in (("enable_live", "yes"), ("corpus_approved", 1),
                               ("upstash_url", "https://test.upstash.io.attacker.invalid"),
                               ("daily_limit", 0), ("daily_limit", 11), ("daily_limit", True),
                               ("corpus_sha256", "abc")):
            with patch.dict(self.config, {field: invalid}):
                self.assertFalse(policy.options()["live"])
        self.secrets.clear()
        self.assertEqual(self.submit(live=True, remaining=100)["mode"], "notice")
        self.assertEqual(self.submit(question=policy.demo_examples.SUGGESTIONS[3][0])["mode"], "example")
        self.ask.assert_not_called()
        self.quota.assert_not_called()
        self.budget.assert_not_called()

    def test_unlimited_exhausted_or_improperly_reset_key_blocks_retrieval(self):
        for invalid in ({"limit": None}, {"limit": 6}, {"limit": True}, {"limit_remaining": 0},
                        {"limit_reset": "weekly"}, {"limit_reset": "daily"},
                        {"limit_remaining": "unlimited"}, {"limit_remaining": float("nan")}):
            with self.subTest(invalid=invalid), patch.dict(self.key, invalid):
                self.state.clear()
                self.assertEqual(self.submit()["notice"], policy.UNAVAILABLE)
        self.ask.assert_not_called()
        self.state.clear()
        self.key.update(limit_reset=None, limit=1, limit_remaining=0.50)
        self.assertEqual(self.submit()["mode"], "live")

    def test_budget_outage_preserves_examples_without_sending_questions(self):
        self.budget.side_effect = [TimeoutError("private"), SimpleNamespace(status_code=401),
                                   SimpleNamespace(status_code=200, json=lambda: {"data": {}})]
        for i in range(3):
            self.assertEqual(self.submit(str(i))["notice"], policy.UNAVAILABLE)
        self.assertEqual(self.submit(question=policy.demo_examples.SUGGESTIONS[3][0])["mode"], "example")
        self.assertEqual(self.budget.call_count, 3)
        self.assertEqual(self.quota.call_count, 3)
        self.ask.assert_not_called()

    def test_private_or_malformed_input_never_leaves_the_app(self):
        for text in ("", "a" * 301, ["bad"], None, "Credit 4000 0000 0000 0002?",
                     "My email is example@test.invalid", "My SSN is 123-45-6789"):
            self.assertEqual(self.submit(question=text)["mode"], "notice")
        for scope in (None, True, 4, -2, "1"):
            self.assertEqual(self.submit(scope=scope)["mode"], "notice")
        self.ask.assert_not_called()
        self.quota.assert_not_called()

    def test_no_secrets_or_history_in_component_or_redis(self):
        self.assertTrue(policy.options()["live"])
        self.assertEqual(set(policy.options()), {"live", "remaining", "suggestions"})
        result = self.submit(history=["private"], transactions=["private"], daily_limit=900)
        self.assertEqual(result["mode"], "live")
        self.assertEqual(result["remaining"], 4)
        self.assertNotIn("dummy", json.dumps([policy.options(), result]))
        self.assertNotIn("uncited", json.dumps(result))
        self.ask.assert_called_once_with("Can I earn rewards?", "Citi Double Cash", policy.live_config())
        self.budget.assert_called_once_with("https://openrouter.ai/api/v1/key",
            headers={"Authorization": "Bearer dummy-model"}, timeout=5, allow_redirects=False)
        url, = self.quota.call_args.args
        args = self.quota.call_args.kwargs
        self.assertEqual(url, self.config["upstash_url"] + "/multi-exec")
        self.assertFalse(args["allow_redirects"])
        key = args["json"][0][1]
        self.assertRegex(key, r"^ai-finance-hub:demo:\d{4}-\d{2}-\d{2}$")
        self.assertEqual(args["json"], [["INCR", key], ["EXPIRE", key, 172800]])

    def test_clear_replay_and_extra_requests_cannot_restore_allowance(self):
        for i in range(5):
            self.assertEqual(self.submit(str(i))["remaining"], 4 - i)
            self.assertEqual(self.submit(str(i))["mode"], "notice")
        self.state.update(finance_workspace={"id": "clear", "clear": True}, last_reply={"answer": "old"})
        hub.on_question(Mock())
        self.assertNotIn("last_reply", self.state)
        self.assertEqual(self.submit("sixth", remaining=5)["mode"], "notice")
        self.assertEqual(self.submit(question=policy.demo_examples.SUGGESTIONS[3][0])["mode"], "example")
        self.assertEqual(self.ask.call_count, 5)
        self.assertEqual(self.quota.call_count, 5)

    def test_new_session_still_requires_a_shared_reservation(self):
        self.quota.side_effect = [self.counter(10), self.counter(11)]
        self.assertEqual(self.submit()["mode"], "live")
        self.state.clear()
        self.assertEqual(self.submit()["remaining"], 0)
        self.assertEqual(self.submit("next")["mode"], "notice")
        self.assertEqual(self.submit(question=policy.demo_examples.SUGGESTIONS[3][0])["mode"], "example")
        self.assertEqual(self.ask.call_count, 1)
        self.assertEqual(self.budget.call_count, 1)
        self.assertEqual(self.quota.call_count, 2)

    def test_no_unmetered_fallback_on_redis_failure(self):
        self.quota.side_effect = [TimeoutError("private"), self.counter(-1), self.counter("1"),
                                  SimpleNamespace(status_code=429), SimpleNamespace(status_code=200, json=lambda: [])]
        for i in range(5):
            self.assertEqual(self.submit(str(i))["notice"], policy.UNAVAILABLE)
        self.assertEqual(policy.remaining(), 5)
        self.ask.assert_not_called()

    def test_billable_failures_are_counted_and_safe(self):
        self.ask.side_effect = RuntimeError("Do not expose provider details")
        result = self.submit()
        self.assertEqual(result["notice"], policy.UNAVAILABLE)
        self.assertNotIn("provider details", json.dumps(result))
        self.assertEqual(result["remaining"], 4)
        self.assertEqual(self.submit(question=policy.demo_examples.SUGGESTIONS[3][0])["remaining"], 4)
        self.ask.assert_called_once()

    def test_component_rerun_does_not_resend(self):
        handler = Mock(return_value={"id": "same"})
        self.state.finance_workspace = {"id": "same", "question": "Anything?", "scope": -1}
        with patch.object(hub, "public_sample", return_value={"cards": self.cards}):
            hub.on_question(handler)
            hub.on_question(handler)
        handler.assert_called_once()


if __name__ == "__main__":
    unittest.main()
