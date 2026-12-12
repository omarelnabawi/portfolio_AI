"""Hybrid retrieval: dense (FAISS inner product) + BM25, fused with reciprocal-rank fusion."""
from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import faiss
import numpy as np

from app.chunking import Chunk
from app.embeddings import Embedder
from app.textnorm import tokenize


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = docs
        self.tf = [Counter(d) for d in docs]
        self.len = np.array([len(d) for d in docs], dtype="float32")
        self.avg = float(self.len.mean()) if len(docs) else 0.0
        df: Counter = Counter()
        for d in docs:
            df.update(set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def scores(self, query: list[str]) -> np.ndarray:
        s = np.zeros(len(self.docs), dtype="float32")
        for t in set(query):
            idf = self.idf.get(t)
            if idf is None:
                continue
            for i, tf in enumerate(self.tf):
                f = tf.get(t, 0)
                if f:
                    s[i] += idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return s


@dataclass
class Hit:
    chunk: Chunk
    score: float        # fused (RRF) score, only for ordering
    dense: float        # best cosine similarity over the query texts
    bm25: float


class HybridIndex:
    def __init__(self, chunks: list[Chunk], embedder: Embedder, vectors: np.ndarray):
        self.chunks, self.embedder = chunks, embedder
        self.vectors = vectors
        self.faiss = faiss.IndexFlatIP(vectors.shape[1])
        self.faiss.add(vectors)
        self.bm25 = BM25([tokenize(f"{c.title} {c.text}") for c in chunks])

    @classmethod
    def build(cls, chunks: list[Chunk], embedder: Embedder) -> "HybridIndex":
        return cls(chunks, embedder, embedder.embed([f"{c.title}. {c.text}" for c in chunks]))

    # ---- persistence ----
    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "chunks.json").write_text(json.dumps([c.to_dict() for c in self.chunks], ensure_ascii=False))
        np.save(directory / "vectors.npy", self.vectors)
        (directory / "meta.json").write_text(json.dumps({"embedder": self.embedder.name, "n": len(self.chunks)}))

    @classmethod
    def load(cls, directory: Path, embedder: Embedder) -> "HybridIndex | None":
        try:
            meta = json.loads((directory / "meta.json").read_text())
            if meta["embedder"] != embedder.name:
                return None
            chunks = [Chunk(**d) for d in json.loads((directory / "chunks.json").read_text())]
            return cls(chunks, embedder, np.load(directory / "vectors.npy"))
        except (OSError, KeyError, ValueError):
            return None

    # ---- search ----
    def search(self, queries: list[str], k: int = 6) -> list[Hit]:
        """`queries` = the user's question plus, optionally, an English rewrite of it."""
        n = len(self.chunks)
        qv = getattr(self.embedder, "embed_query", self.embedder.embed)(queries)
        sims, ids = self.faiss.search(qv, n)
        dense = np.full(n, -1.0, dtype="float32")
        for row_s, row_i in zip(sims, ids):
            dense[row_i] = np.maximum(dense[row_i], row_s)
        bm = self.bm25.scores(tokenize(" ".join(queries)))

        def ranks(scores: np.ndarray) -> dict[int, int]:
            order = np.argsort(-scores, kind="stable")
            return {int(i): r for r, i in enumerate(order)}

        rd, rb = ranks(dense), ranks(bm)
        fused = {i: 1 / (60 + rd[i]) + (1 / (60 + rb[i]) if bm[i] > 0 else 0.0) for i in range(n)}
        top = sorted(fused, key=fused.get, reverse=True)[:k]
        return [Hit(self.chunks[i], fused[i], float(dense[i]), float(bm[i])) for i in top]
