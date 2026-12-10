# RAG backend (v0.5)

Answers questions about Omar from `profile/` only. Hybrid retrieval (BM25 + dense FAISS, reciprocal-rank fusion) →
grounded prompt → streaming answer. LLM: **Groq first, Gemini fallback**. Streams over SSE.

## Keys (never committed)
Copy `.env.example` to `backend/.env` and fill `GROQ_API_KEY` and `GOOGLE_API_KEY`.
On Hugging Face Spaces: Settings → Variables and secrets → add them as **secrets**.
Without keys the API still runs and replies with a friendly "not configured" error event.

## Run
```bash
cd backend
pip install -e . pytest pytest-asyncio
python -m scripts.build_index          # builds backend/index from ../profile
uvicorn app.main:app --port 8000
curl -N localhost:8000/chat -H 'content-type: application/json' -d '{"message":"What is MINI-RAG?"}'
```

## API
- `POST /chat` `{message (≤500 chars), history[]}` → SSE events `sources`, `token`*, `done` | `error`
- `GET /health`, `GET /meta` (no secrets)
- Protection: per-IP rate limit, daily cap, CORS from `ALLOWED_ORIGINS` (set it to the portfolio origin in production).

## Tests and eval
```bash
python -m pytest                        # 22 tests, offline (LLM mocked, hashing embedder)
EMBEDDER=hashing python -m eval.run_eval          # offline stand-in only
python -m eval.run_eval --calibrate               # REAL numbers: needs the fastembed model download
```
**Status:** retrieval quality with the real multilingual model (especially Arabic) and live Groq/Gemini calls were
not verifiable in the build sandbox. Run the eval above once and set `MIN_DENSE_SCORE` from `--calibrate`.

## Docker (HF Spaces)
```bash
docker build -f backend/Dockerfile -t omar-rag .
```

## Deploy on Render (free plan)
1. Push this repo to GitHub with `render.yaml` on the branch Render will track.
2. Render dashboard → New → **Blueprint** → select the repo → Apply. Fill `GROQ_API_KEY` and `GOOGLE_API_KEY`.
3. Wait for the build (it downloads the embedding model once), then open `https://<service>.onrender.com/health`.
4. Put that URL in `config.js` (`chatApi`) in the repo root and publish the site.

Free-plan limits: the service sleeps after ~15 minutes idle (first reply then takes about a minute), and RAM is 512 MB.
If the service is killed for memory, set `EMBEDDER=hashing` to boot (much weaker Arabic retrieval) or move to a paid instance.
Hugging Face Docker Spaces need a PRO subscription, so `backend/hf-space/` is only a template for that case.
