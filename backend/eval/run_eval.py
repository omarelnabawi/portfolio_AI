#!/usr/bin/env python3
"""Retrieval eval.   From backend/:   python -m eval.run_eval [--k 6] [--calibrate]
Use EMBEDDER=fastembed (default) for the real numbers; EMBEDDER=hashing is an offline stand-in."""
import argparse
import statistics
from pathlib import Path

import yaml

from app.chunking import build_chunks
from app.config import get_settings
from app.embeddings import make_embedder
from app.index import HybridIndex


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=6)
    ap.add_argument("--calibrate", action="store_true", help="suggest MIN_DENSE_SCORE from in-scope vs out-of-scope scores")
    args = ap.parse_args()

    s = get_settings()
    index = HybridIndex.build(build_chunks(s.profile_dir), make_embedder(s.embedder, s.embedding_model))
    questions = yaml.safe_load((Path(__file__).parent / "questions.yml").read_text(encoding="utf-8"))

    stats = {"en": [0, 0], "ar": [0, 0]}
    in_scores, out_scores = [], []
    for item in questions:
        hits = index.search([item["q"]], k=args.k)
        top_dense = max(h.dense for h in hits)
        if item.get("expect") == "none":
            out_scores.append(top_dense)
            print(f"[out ] {top_dense:.3f}  {item['q']}")
            continue
        want = item["expect_source"]
        ok = any(want in h.chunk.source or want in h.chunk.id for h in hits)
        stats[item["lang"]][0] += ok
        stats[item["lang"]][1] += 1
        in_scores.append(top_dense)
        print(f"[{'ok' if ok else 'MISS'} ] {top_dense:.3f}  {item['q']}" + ("" if ok else f"   got: {[h.chunk.id for h in hits[:3]]}"))

    print(f"\nembedder: {index.embedder.name}   k={args.k}")
    for lang, (hit, total) in stats.items():
        print(f"hit@{args.k} {lang}: {hit}/{total}")
    if args.calibrate and in_scores and out_scores:
        print(f"in-scope top dense:  min {min(in_scores):.3f}  median {statistics.median(in_scores):.3f}")
        print(f"out-of-scope top dense: max {max(out_scores):.3f}  median {statistics.median(out_scores):.3f}")
        if max(out_scores) < min(in_scores):
            print(f"suggested MIN_DENSE_SCORE ~ {(max(out_scores) + min(in_scores)) / 2:.3f}")
        else:
            print("scores overlap: a single threshold would cut real questions; keep MIN_DENSE_SCORE=0 and rely on the prompt.")


if __name__ == "__main__":
    main()
