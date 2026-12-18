"""Exercise the public Q&A adapter without secrets, network calls or issuer files."""

import copy
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import demo_live as live


class PublicIndex(unittest.TestCase):
    def setUp(self):
        self.lab = live._lab()
        self.chunks = []
        docs = sorted(live.DOCS)
        for i in range(425):
            doc = docs[i % len(docs)]
            self.chunks.append({"id": f"{doc}-p1-{i}", "doc": doc, "card": self.lab.CARD[doc.split("_")[0]],
                                "page": 1, "text": f"Example terms for {doc} in passage {i}"})
        self.digest = live._fingerprint(self.chunks)
        self.records = {}
        for chunk in self.chunks:
            meta = chunk.copy()
            key = meta.pop("id")
            meta["page"] = 1.0  # Pinecone numbers can be floats
            self.records[key] = {"id": key, "metadata": meta}
        self.matches = [{"id": self.chunks[0]["id"], "score": 0.8, "metadata": {"text": "changed"}}]
        mock = patch("demo_live.requests.request", side_effect=self.request)
        self.transport = mock.start()
        self.addCleanup(mock.stop)

    def request(self, method, url, *, params, json, headers, timeout, allow_redirects):
        self.assertFalse(allow_redirects)
        self.assertEqual(timeout, (3, 8))
        self.assertEqual(method, "POST" if url.endswith("/query") else "GET")
        if url == "https://api.pinecone.io/indexes/ask-my-cards":
            data = {"host": "example.svc.test.pinecone.io"}
        elif url.endswith("/vectors/list"):
            start = int(params["paginationToken"] or 0)
            keys = sorted(self.records)[start:start + 100]
            data = {"vectors": [{"id": key} for key in keys]}
            if start + 100 < len(self.records):
                data["pagination"] = {"next": str(start + 100)}
        elif url.endswith("/vectors/fetch"):
            data = {"vectors": {key: self.records[key] for key in params["ids"]}}
        elif url.endswith("/query"):
            self.assertFalse(json["includeMetadata"])
            self.assertEqual(json["namespace"], "learn")
            data = {"matches": self.matches}
        else:
            self.fail("Unexpected endpoint")
        return SimpleNamespace(status_code=200, json=lambda: data)

    def index(self):
        return live._ReviewedIndex("dummy", self.digest, self.lab.CARD)

    def query(self, index, card=None):
        return index.query(vector=[0.5], top_k=20, namespace="learn", include_metadata=True,
                           filter={"card": {"$eq": card}} if card else None)

    def test_numeric_order_and_only_local_verified_text(self):
        index = self.index()
        self.assertEqual(list(index.by_id.values()), self.chunks)
        match = self.query(index).matches[0]
        self.assertEqual(match.metadata, self.chunks[0])
        with self.assertRaises(ValueError):
            self.query(index, "Discover it")
        self.matches[0]["id"] = "unknown-p1-425"
        with self.assertRaises(KeyError):
            self.query(index)

    def test_snapshot_rejects_changes_and_unexpected_documents(self):
        original = copy.deepcopy(self.records)
        for change in ({"text": "changed text"}, {"card": "Other"}, {"doc": "other_doc"},
                       {"page": 1.5}, {"personal": "unreviewed"}):
            with self.subTest(change=change):
                self.records = copy.deepcopy(original)
                self.records[self.chunks[0]["id"]]["metadata"].update(change)
                with self.assertRaises(ValueError):
                    self.index()
        self.records = original
        self.records["extra-record"] = original[self.chunks[0]["id"]]
        with self.assertRaises(ValueError):
            self.index()
        self.records.pop("extra-record")
        self.records.pop(self.chunks[0]["id"])
        with self.assertRaises(ValueError):
            self.index()

    def test_unexpected_index_host_and_api_errors_stop_loading(self):
        self.transport.side_effect = None
        self.transport.return_value = SimpleNamespace(status_code=200, json=lambda: {"host": "wrong.invalid"})
        with self.assertRaises(ValueError):
            self.index()
        self.transport.assert_called_once()
        self.transport.return_value = SimpleNamespace(status_code=429)
        with self.assertRaises(RuntimeError):
            self.index()
        self.assertEqual(self.transport.call_count, 2)

    @unittest.skipUnless(all(find_spec(name) for name in ("rank_bm25", "voyageai", "langchain_openai")),
                         "Install the public demo dependencies to exercise v4")
    def test_v4_with_fake_providers(self):
        self.addCleanup(live._pipeline.clear)
        live._pipeline.clear()
        config = dict(corpus_sha256=self.digest, voyage_api_key="dummy", openrouter_api_key="dummy",
                      pinecone_api_key="dummy", llm_model="test")
        with patch("voyageai.Client") as voyage, patch("langchain_openai.ChatOpenAI") as llm:
            vo = voyage.return_value
            vo.embed.return_value.embeddings = [[1.0]]
            vo.rerank.return_value.results = [SimpleNamespace(index=0, relevance_score=0.82)]
            llm.return_value.invoke.return_value.content = "Example [1]."
            result = live.ask("Example terms for Amex Gold?", None, config)
            self.assertFalse(result["refused"])
            self.assertEqual(result["card"], "Amex Gold")
            self.assertEqual(result["answer"], "Example [1].")
            self.assertEqual(vo.rerank.call_args.kwargs["top_k"], 5)
            self.assertEqual(self.lab.S, {})
            vo.rerank.return_value.results[0].relevance_score = 0.42
            self.assertTrue(live.ask("Example terms?", "Amex Gold", config)["refused"])
            llm.return_value.invoke.assert_called_once()
            vo.embed.reset_mock()
            vo.embed.side_effect = TimeoutError
            with self.assertRaises(TimeoutError):
                live.ask("Example terms?", "Amex Gold", config)
            vo.embed.assert_called_once()


if __name__ == "__main__":
    unittest.main()
