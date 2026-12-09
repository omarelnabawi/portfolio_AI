import re

from app.chunking import build_chunks
from app.index import BM25
from app.textnorm import arabic_ratio, normalize_arabic, tokenize


def test_chunk_ids_unique_and_nonempty(settings):
    chunks = build_chunks(settings.profile_dir)
    assert len(chunks) > 20
    assert len({c.id for c in chunks}) == len(chunks)
    assert all(c.text.strip() for c in chunks)


def test_no_private_data_in_chunks(settings):
    blob = "\n".join(c.text for c in build_chunks(settings.profile_dir))
    assert not re.search(r"\+?\d[\d\s-]{9,}", blob), "phone-like number leaked"
    assert "github.com/omarelnabawi/expertech" not in blob.lower()
    assert "password" not in blob.lower()


def test_expertech_is_concept_only(settings):
    chunks = [c for c in build_chunks(settings.profile_dir) if c.id.startswith("expertech")]
    assert chunks and all("github.com" not in c.text.lower() for c in chunks)


def test_arabic_normalization():
    assert normalize_arabic("أَحْمَد") == normalize_arabic("احمد")
    assert arabic_ratio("ايه هو RAG") > 0.3
    assert arabic_ratio("what is RAG") == 0
    assert "rag" in tokenize("What is RAG?")


def test_bm25_ranks_matching_doc_first():
    bm = BM25([["groq", "gemini", "router"], ["lung", "xray"], ["ocr", "engines"]])
    s = bm.scores(["lung", "xray"])
    assert s.argmax() == 1


def test_search_finds_right_project(index):
    hits = index.search(["Which OCR engines were compared?"], k=4)
    assert any("ocr-comparison" in h.chunk.id for h in hits)
    hits = index.search(["Tell me about the Personal Assistant project"], k=4)
    assert any("personal-assistant" in h.chunk.id for h in hits)


def test_save_load_roundtrip(index, tmp_path):
    from app.embeddings import HashingEmbedder
    from app.index import HybridIndex
    index.save(tmp_path)
    loaded = HybridIndex.load(tmp_path, HashingEmbedder())
    assert loaded is not None and len(loaded.chunks) == len(index.chunks)
    assert HybridIndex.load(tmp_path / "missing", HashingEmbedder()) is None
