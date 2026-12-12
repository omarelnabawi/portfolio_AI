import pytest

from app.chunking import build_chunks
from app.config import Settings
from app.embeddings import HashingEmbedder
from app.index import HybridIndex


@pytest.fixture(scope="session")
def settings():
    return Settings(_env_file=None, embedder="hashing", groq_api_key="", google_api_key="")


@pytest.fixture(scope="session")
def index(settings):
    return HybridIndex.build(build_chunks(settings.profile_dir), HashingEmbedder())
