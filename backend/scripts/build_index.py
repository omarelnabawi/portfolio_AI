#!/usr/bin/env python3
"""Build and save the retrieval index from profile/.   Run from backend/:  python -m scripts.build_index"""
from app.chunking import build_chunks
from app.config import get_settings
from app.embeddings import make_embedder
from app.index import HybridIndex


def main() -> None:
    s = get_settings()
    chunks = build_chunks(s.profile_dir)
    index = HybridIndex.build(chunks, make_embedder(s.embedder, s.embedding_model))
    index.save(s.index_dir)
    print(f"indexed {len(chunks)} chunks with {index.embedder.name} -> {s.index_dir}")


if __name__ == "__main__":
    main()
