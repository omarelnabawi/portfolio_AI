---
slug: gen-ai-ticket-api
title: Nabawi LLM API - support-ticket generation service (GPT-2 proof of concept)
repo: https://github.com/omarelnabawi/Gen_AI_Fundamintal
status: Proof of concept
last_push: 2026-08
stack: [Python, FastAPI, PyTorch (CPU), Hugging Face Transformers, Pydantic]
---
## What it is
A FastAPI service meant to classify support tickets (category, sentiment, priority, summary) with an LLM. The current version uses the base GPT-2 model purely to prove that the whole request-to-response pipeline works end to end.

## What is built (verified in the repository)
- **Model lifecycle**: model and tokenizer are loaded once at start-up through FastAPI's `lifespan` and kept in `app.state`, not reloaded per request.
- **Own text-generation loop** (`controllers/generate.py`) with hand-written decoding strategies in `controllers/decoding.py`: temperature scaling, top-k, top-p and next-token selection.
- **Typed API**: Pydantic request/response schemas, input validation (empty prompt returns 400), a versioned route (`/Nabawi_LLM/v1/generate_text`).
- **CPU-only setup** documented for WSL2/conda, with a detailed Arabic walkthrough of the request flow.

## Known limits (stated in the README)
GPT-2 base is not instruction-tuned, so the output is raw text rather than structured JSON. The plan is to swap in an instruction-tuned model.
