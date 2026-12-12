# Build from the repo root:  docker build -f backend/Dockerfile -t omar-rag .
# Hugging Face Spaces (Docker SDK) listens on 7860.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 FASTEMBED_CACHE_PATH=/opt/fastembed
WORKDIR /srv/backend
COPY backend/pyproject.toml ./
RUN pip install fastapi "uvicorn[standard]" httpx pydantic pydantic-settings pyyaml numpy faiss-cpu fastembed
COPY backend/app ./app
COPY backend/scripts ./scripts
COPY profile /srv/profile
# Pre-download the embedding model and build the index at image build time (no cold-start download).
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')" \
 && python -m scripts.build_index
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
