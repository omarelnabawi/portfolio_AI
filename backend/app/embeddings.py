"""Embedders. `fastembed` = local multilingual model; `gemini` = Gemini API (tiny footprint); `hashing` = offline test stand-in."""
from __future__ import annotations

import hashlib
from typing import Protocol

import numpy as np

from app.textnorm import tokenize


class Embedder(Protocol):
    name: str
    dim: int

    def embed(self, texts: list[str]) -> np.ndarray:
        """Return L2-normalised float32 vectors, shape (n, dim)."""


def _normalise(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=1, keepdims=True)
    n[n == 0] = 1.0
    return (v / n).astype("float32")


class HashingEmbedder:
    """Bag of word + character-trigram hashes. Lexical only (no cross-language ability)."""

    def __init__(self, dim: int = 512):
        self.name, self.dim = "hashing", dim

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype="float32")
        for i, t in enumerate(texts):
            for tok in tokenize(t):
                feats = [tok] + [tok[j:j + 3] for j in range(max(0, len(tok) - 2))]
                for f in feats:
                    h = int.from_bytes(hashlib.blake2b(f.encode(), digest_size=4).digest(), "little")
                    out[i, h % self.dim] += 1.0 if f is tok else 0.35
        return _normalise(out)


class FastEmbedEmbedder:
    def __init__(self, model_name: str):
        from fastembed import TextEmbedding  # imported lazily: heavy, needs the model download

        self.name = f"fastembed:{model_name}"
        self._model = TextEmbedding(model_name)
        self.dim = len(next(iter(self._model.embed(["dimension probe"]))))

    def embed(self, texts: list[str]) -> np.ndarray:
        return _normalise(np.array(list(self._model.embed(texts)), dtype="float32"))


class GeminiEmbedder:
    """Multilingual embeddings from the Gemini API: no local model, so the backend stays tiny (fits 512 MB / serverless)."""

    URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"

    def __init__(self, api_key: str, model: str = "gemini-embedding-001", dim: int = 768, client=None):
        if not api_key:
            raise RuntimeError("EMBEDDER=gemini needs GOOGLE_API_KEY")
        import httpx

        self.name, self.dim, self._model, self._key = f"gemini:{model}:{dim}", dim, model, api_key
        self._client = client or httpx.Client(timeout=30)

    def _post(self, body: dict):
        import time

        for attempt, wait in enumerate((2, 6, 12, 0)):  # free tier rate-limits bursts (cold starts): back off on 429/5xx
            r = self._client.post(self.URL.format(model=self._model), json=body, headers={"x-goog-api-key": self._key})
            if r.status_code not in (429, 500, 502, 503) or not wait:
                break
            time.sleep(wait)
        r.raise_for_status()
        return r

    def _call(self, texts: list[str], task: str) -> np.ndarray:
        rows: list[list[float]] = []
        for i in range(0, len(texts), 100):  # API limit: 100 texts per batch
            batch = texts[i:i + 100]
            body = {"requests": [{"model": f"models/{self._model}", "content": {"parts": [{"text": t}]},
                                  "taskType": task, "outputDimensionality": self.dim} for t in batch]}
            r = self._post(body)
            rows += [e["values"] for e in r.json()["embeddings"]]
        return _normalise(np.array(rows, dtype="float32"))

    def embed(self, texts: list[str]) -> np.ndarray:  # documents
        return self._call(texts, "RETRIEVAL_DOCUMENT")

    def embed_query(self, texts: list[str]) -> np.ndarray:
        return self._call(texts, "RETRIEVAL_QUERY")


def make_embedder(kind: str, model_name: str, google_api_key: str = "") -> Embedder:
    if kind == "hashing":
        return HashingEmbedder()
    if kind == "fastembed":
        return FastEmbedEmbedder(model_name)
    if kind == "gemini":
        return GeminiEmbedder(google_api_key)
    raise ValueError(f"unknown embedder: {kind}")


def embedder_from_settings(s) -> Embedder:
    return make_embedder(s.embedder, s.embedding_model, s.google_api_key)
