"""Embedders. `fastembed` is the real multilingual model; `hashing` is an offline stand-in for tests."""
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


def make_embedder(kind: str, model_name: str) -> Embedder:
    if kind == "hashing":
        return HashingEmbedder()
    if kind == "fastembed":
        return FastEmbedEmbedder(model_name)
    raise ValueError(f"unknown embedder: {kind}")
