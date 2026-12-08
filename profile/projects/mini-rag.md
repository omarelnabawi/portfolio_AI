---
slug: mini-rag
title: Mini RAG System
repo: https://github.com/omarelnabawi/MINI-RAG
status: In progress
last_push: 2026-10
stack: [Python, FastAPI, LangChain, MongoDB (Motor), Docker, Pydantic]
---
## What it is
A modular backend for the ingestion half of a Retrieval-Augmented Generation system, documented step by step in the README as per-lesson notes (tut_04 to tut_07), i.e. it follows a guided build-along structure rather than an original design.

## What is built (verified in the repository)
- **File upload API** (FastAPI): validates file type and size, creates the project folder if needed, and stores files under a unique cleaned name; failures return typed messages through enums.
- **Processing pipeline**: `Processcontroller` picks the right loader from the file extension and splits the content into chunks with LangChain's `RecursiveCharacterTextSplitter`.
- **Async persistence**: MongoDB through Motor, with Pydantic models for projects and data chunks (chunk id, text, metadata, order, project id) and a `ProjectModel` offering create / get-or-create / list.
- **Infrastructure**: a Docker Compose file for the MongoDB service, environment-based settings, and a Postman collection for the endpoints.
- Controller / model / route separation with base classes.

## Not built yet
Embeddings, a vector store, retrieval and answer generation are not in the published code; the configuration only contains placeholders for an LLM provider key.
