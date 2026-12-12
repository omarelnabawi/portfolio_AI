---
slug: edu-saas
title: EDU_SAAS (Mu'allim) - Arabic lesson-grounded tutor
repo: https://github.com/omarelnabawi/EDU_SAAS
status: Demo-ready MVP, in active development
last_push: 2026-12
stack: [Python, FastAPI, SQLAlchemy, Alembic, Next.js, TypeScript, Docker, Supabase auth (wired), pytest, Spec Kit]
---
## What it is
An Arabic-first educational platform for Egyptian preparatory-stage students. A student opens an approved lesson and chats with an AI tutor that is restricted to the lesson text; questions outside the lesson are politely declined and redirected. The first MVP feature ships one seeded lesson (the 1973 October War).

## What is built (verified in the repository)
- **Backend** (FastAPI, modular: identity, curriculum, conversations, tutor) with SQLAlchemy models and three Alembic migrations (academic identity, curriculum content, conversations).
- **Frontend** (Next.js + TypeScript): login, lesson list, lesson page and conversation page.
- **Tutor provider abstraction**: an offline mock/extractive provider for demos and a generic OpenAI-compatible client with bounded retries and exponential backoff on HTTP 429, 5xx and timeouts. Replies carry a grounding label (`sourced`, `generated`, `declined_redirect`, `fictional_labelled`).
- **Conversation memory**: persisted conversations, rolling summaries, sessions, and a learning-profile write.
- **Security**: JWT handling with JWKS verification paths, rate limiting, CORS tests, and a guard that blocks the development login outside dev mode.
- **Quality**: roughly 80 backend tests (unit, integration, contract) and a handful of frontend tests; scripts for seeding, a smoke API run, and performance measurement; Docker and Docker Compose files.
- **How it was built**: the project owner (Omar) wrote the product brief and approved every specification and version; implementation was carried out by AI coding agents (OpenCode as implementer, Claude Code as planner/reviewer) under written rules in `AGENTS.md` and per-version hand-off documents, with tests as the acceptance gate. This is a spec-driven, agent-assisted workflow, not hand-written code.
- **Process**: spec-driven development with Spec Kit - a project constitution, two feature specs (student text learning, academic administration), plans, tasks, verification notes, an AI evaluation rubric, a decisions log and a versioned roadmap.

## Not built yet / open items (stated in the repo's own docs)
Supabase authentication and a real AI provider are wired but not yet verified against live services; the demo uses SQLite, dev login and the mock tutor. Only one lesson is seeded and it is not curriculum-approved. Vector retrieval is discussed in the planning documents but is not in the backend code; grounding currently uses the lesson text itself.
