---
slug: personal-assistant
title: Personal Assistant AI Agent
repo: https://github.com/omarelnabawi/Personal_assistant-
status: In progress
last_push: 2026-10
stack: [Python, LangChain, Groq, Google Gemini, Pydantic Settings]
---
## What it is
A Python AI assistant built on LangChain whose core is a resilient multi-provider model router: it keeps answering even when a provider rate-limits or fails.

## What is built (verified in the repository)
- **Model router with fallback** (`controllers/model_router.py`): tries three Groq models in order (`openai/gpt-oss-20b`, `qwen3-32b`, `openai/gpt-oss-120b`) and moves to the next on rate-limit, bad-request or API errors. If every Groq model fails it falls back to Google Gemini (`gemini-2.0-flash`).
- **Typed configuration** (`helper/config.py`): `pydantic-settings` validates environment variables and parses the fallback model list.
- **Configurable system prompt** (`models/system_prompt.py`): a LangChain `PromptTemplate` with role and style parameters; it instructs the model to answer in the question's dominant language (Arabic/English) and to return a JSON object with the answer and the reasoning.
- A runnable entry point (`app.py`) and a README with setup steps and a routing diagram.

## Not built yet (planned / in progress)
The repository currently handles single-turn requests. Conversation memory, automatic summarisation, LangGraph orchestration, tool calling (web search, sandboxed file/device operations) and voice (speech-to-text / text-to-speech) are targets of the project and are not yet in the published code.
