"""Read the reviewed Step 4 index without uploading issuer files or opening a local .env.

For a local fingerprint only, run python app/demo_live.py from the repository root.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path
from time import monotonic
from types import SimpleNamespace

import requests
import streamlit as st

import ask_backend as backend
from issuer_files import ISSUER_FILES

DOCS = {Path(name).stem for name in ISSUER_FILES}
COUNT = 425
DEFAULT_MODEL = "anthropic/claude-sonnet-5.5"


def _lab():
    # lab.S and the notebook's retry policy must stay private to this entry point.
    spec = importlib.util.spec_from_file_location("demo_lab", backend.LAB_DIR / "lab.py")
    lab = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lab)
    return lab


def _fingerprint(chunks):
    if len(chunks) != COUNT or {chunk["doc"] for chunk in chunks} != DOCS:
        raise ValueError("Unexpected card document snapshot.")
    data = json.dumps(chunks, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


class _ReviewedIndex:
    """Bounded, read-only Pinecone calls. Only reviewed text can reach v4."""

    def __init__(self, key, expected_digest, cards):
        self.headers = {"Api-Key": key, "X-Pinecone-Api-Version": "2026-04"}
        self.host = "api.pinecone.io"
        host = self._request("/indexes/ask-my-cards")["host"]
        if not re.fullmatch(r"[a-zA-Z0-9.-]+\.pinecone\.io", host):
            raise ValueError("Unexpected index host.")
        self.host = host

        # Pinecone lists IDs lexicographically. BM25 ties depend on the original
        # numeric sequence used by lab.setup, including across page boundaries.
        chunks = sorted(self._records(cards), key=lambda c: int(c["id"].rsplit("-", 1)[1]))
        if _fingerprint(chunks) != expected_digest:
            raise ValueError("This snapshot differs from the approved local copy.")
        self.by_id = {c["id"]: c for c in chunks}

    def _request(self, path, *, body=None, **params):
        response = requests.request(
            "GET" if body is None else "POST", f"https://{self.host}{path}",
            headers=self.headers, params=params, json=body, timeout=(3, 8), allow_redirects=False,
        )
        if response.status_code != 200:
            raise RuntimeError("Card index unavailable.")
        return response.json()

    def _records(self, cards):
        cursor = None
        seen = set()
        deadline = monotonic() + 25
        while True:
            if monotonic() > deadline:
                raise TimeoutError("Index loading timed out.")
            page = self._request("/vectors/list", namespace="learn", limit=100, paginationToken=cursor)
            ids = [v["id"] for v in page["vectors"]]
            if not ids or len(seen) + len(ids) > COUNT:
                raise ValueError("Unexpected index size.")
            records = self._request("/vectors/fetch", namespace="learn", ids=ids)["vectors"]
            for key in ids:
                record = records[key]
                data = record["metadata"]
                doc, number, text = data["doc"], data["page"], data["text"]
                if (doc not in DOCS or data["card"] != cards[doc.split("_")[0]]
                        or type(number) not in (int, float) or number != int(number) or number < 1
                        or not isinstance(text, str) or not text.strip() or len(text) > 1200
                        or record["id"] != key or set(data) != {"doc", "card", "page", "text"}):
                    raise ValueError("Unexpected record.")
                seq = int(key.rsplit("-", 1)[1])
                if seq in seen or not 0 <= seq < COUNT or key != f"{doc}-p{int(number)}-{seq}":
                    raise ValueError("Unexpected record ID.")
                seen.add(seq)
                yield {**data, "page": int(number), "id": key}
            cursor = (page.get("pagination") or {}).get("next")
            if not cursor:
                break

    def query(self, *, vector, top_k, namespace, include_metadata, filter):
        body = {"vector": vector, "topK": top_k, "namespace": namespace, "includeMetadata": False}
        if filter:
            body["filter"] = filter
        matches = []
        for item in self._request("/query", body=body)["matches"]:
            chunk = self.by_id[item["id"]]  # reject new IDs, ignore any changed remote text
            if filter and chunk["card"] != filter["card"]["$eq"]:
                raise ValueError("Unexpected card in index results.")
            matches.append(SimpleNamespace(id=item["id"], score=item["score"], metadata=chunk))
        return SimpleNamespace(matches=matches)


@st.cache_resource(show_spinner=False, max_entries=1)
def _pipeline(pinecone_key, digest, voyage_key, openrouter_key, model):
    import voyageai
    from langchain_openai import ChatOpenAI
    from rank_bm25 import BM25Okapi

    lab = _lab()
    index = _ReviewedIndex(pinecone_key, digest, lab.CARD)
    chunks = list(index.by_id.values())
    lab.S.update(index=index, chunks=chunks, bm25=BM25Okapi([lab.tokenize(c["text"]) for c in chunks]),
                 vo=voyageai.Client(api_key=voyage_key, timeout=10, max_retries=0))
    # A busy service should return to examples immediately instead of sleeping in a notebook loop.
    lab.call_with_retry = lambda fn, *args, **kwargs: fn(*args, **kwargs)
    llm = ChatOpenAI(model=model, api_key=openrouter_key, base_url="https://openrouter.ai/api/v1",
                     temperature=0, timeout=25, max_retries=0, max_tokens=600)
    return lab, llm


def pipeline_for(config):
    return _pipeline(config["pinecone_api_key"], config["corpus_sha256"],
                     config["voyage_api_key"], config["openrouter_api_key"],
                     config.get("llm_model", DEFAULT_MODEL))


def ask(question: str, card: str | None, config: dict) -> dict:
    return backend.ask(question, card, pipeline=pipeline_for(config))


def local_digest():
    """Fingerprint the reviewed files in the current course checkout."""
    raw = Path("data/corpus/raw")
    if {p.name for p in raw.glob("*") if p.suffix in {".pdf", ".md"}} != set(ISSUER_FILES):
        raise SystemExit("Run from the repository root with exactly the nine approved files "
                         "in data/corpus/raw/. See app/issuer_files.py.")
    try:
        return _fingerprint(_lab().setup(connect=False)["chunks"])
    except ImportError:
        raise SystemExit("Install the local dependencies in notebooks/requirements.txt.") from None
    except Exception:
        raise SystemExit("Could not reproduce the nine-document, 425-passage snapshot locally.") from None


if __name__ == "__main__":
    print(f'corpus_sha256 = "{local_digest()}"')
