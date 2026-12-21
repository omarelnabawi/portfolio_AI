"""FastAPI app: POST /chat streams a grounded answer as Server-Sent Events."""
from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
import re

from pydantic import BaseModel, Field

from app.chunking import build_chunks
from app.config import Settings, get_settings
from app.embeddings import embedder_from_settings
from app.index import HybridIndex
from app.llm import LLMRouter
from app.notify import NotifyFailed, NotifyNotConfigured, one_line, send_email
from app.rag import RagService
from app.security import DailyCap, SlidingWindowLimiter

logging.basicConfig(level=logging.INFO, format='{"t":"%(asctime)s","lvl":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}')
log = logging.getLogger("api")


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = Field(default_factory=list, max_length=20)


EMAIL_RE = re.compile(r"^[^@\s<>\"']{1,64}@[^@\s<>\"']{1,190}\.[A-Za-z]{2,}$")


class ContactRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: str = Field(max_length=254)
    subject: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=2000)
    website: str = ""  # honeypot: real visitors never see or fill this


class ShareChatRequest(BaseModel):
    name: str = Field(default="", max_length=80)
    email: str = Field(max_length=254)
    consent: bool = False
    history: list[Turn] = Field(default_factory=list, max_length=20)
    website: str = ""


def load_index(settings: Settings) -> HybridIndex:
    try:
        embedder = embedder_from_settings(settings)
    except RuntimeError as e:  # e.g. EMBEDDER=gemini but no GOOGLE_API_KEY yet: boot with the offline embedder
        log.warning("%s - falling back to the offline hashing embedder (weak Arabic retrieval)", e)
        from app.embeddings import HashingEmbedder
        embedder = HashingEmbedder()
    index = HybridIndex.load(settings.index_dir, embedder)
    if index is None:
        log.info("building index from %s", settings.profile_dir)
        try:
            index = HybridIndex.build(build_chunks(settings.profile_dir), embedder)
        except Exception as e:  # embedding API unavailable/rate-limited: stay up with the offline embedder
            log.warning("embedding failed (%s) - using the offline hashing embedder", e)
            from app.embeddings import HashingEmbedder
            index = HybridIndex.build(build_chunks(settings.profile_dir), HashingEmbedder())
        try:
            index.save(settings.index_dir)
        except OSError as e:  # read-only file system on some hosts: keep it in memory
            log.warning("could not persist index: %s", e)
    return index


def sse(event: dict) -> str:
    return f"event: {event['event']}\ndata: {json.dumps(event['data'], ensure_ascii=False)}\n\n"


def create_app(settings: Settings | None = None, llm: LLMRouter | None = None, index: HybridIndex | None = None,
               mailer=None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.index = index or load_index(settings)
        app.state.llm = llm or LLMRouter(settings)
        app.state.rag = RagService(settings, app.state.index, app.state.llm)
        log.info("ready: %d chunks, llm providers: %s", len(app.state.index.chunks),
                 [f"{p}/{m}" for p, m in app.state.llm.providers()] or "none")
        yield

    app = FastAPI(title="Omar El Nabawi - portfolio assistant", version="0.5.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type"])
    limiter, cap = SlidingWindowLimiter(settings.rate_limit_per_minute), DailyCap(settings.daily_request_cap)
    contact_limiter = SlidingWindowLimiter(settings.contact_per_10min, window=600)
    contact_cap = DailyCap(settings.contact_daily_cap)
    mail = mailer or (lambda subject, text, reply_to=None: send_email(settings, subject, text, reply_to))

    def client_ip(request: Request) -> str:
        fwd = request.headers.get("x-forwarded-for")
        return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")

    @app.get("/health")
    async def health():
        return {"status": "ok", "chunks": len(app.state.index.chunks), "llm_configured": app.state.llm.configured}

    @app.get("/meta")
    async def meta():
        return {"embedder": app.state.index.embedder.name, "persona": settings.persona,
                "providers": [f"{p}/{m}" for p, m in app.state.llm.providers()],
                "max_message_chars": settings.max_message_chars}

    @app.post("/chat")
    async def chat(body: ChatRequest, request: Request):
        message = body.message.strip()
        if not message:
            return JSONResponse({"detail": "Empty message."}, status_code=422)
        if len(message) > settings.max_message_chars:
            return JSONResponse({"detail": f"Message too long (max {settings.max_message_chars} characters)."}, status_code=422)
        wait = limiter.check(client_ip(request))
        if wait:
            return JSONResponse({"detail": "Too many requests, please slow down.", "retry_after": round(wait)},
                                status_code=429, headers={"Retry-After": str(round(wait) or 1)})
        if not cap.allow():
            return JSONResponse({"detail": "Daily limit reached, please come back tomorrow."}, status_code=429)

        history = [t.model_dump() for t in body.history]

        async def events():
            async for ev in app.state.rag.answer(message, history):
                yield sse(ev)

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    async def deliver(request: Request, subject: str, text: str, reply_to: str):
        """Shared guard + send for /contact and /share-chat. Never logs the visitor's text or email."""
        wait = contact_limiter.check(client_ip(request))
        if wait:
            return JSONResponse({"detail": "Too many messages, please try again later."}, status_code=429,
                                headers={"Retry-After": str(round(wait) or 1)})
        if not contact_cap.allow():
            return JSONResponse({"detail": "Daily message limit reached, please email me directly."}, status_code=429)
        try:
            await mail(subject, text, reply_to)
        except NotifyNotConfigured:
            return JSONResponse({"detail": "Messages are not enabled yet, please email me directly."}, status_code=503)
        except NotifyFailed as e:
            log.warning("email send failed: %s", e)
            return JSONResponse({"detail": "Could not send the message, please email me directly."}, status_code=502)
        return {"ok": True}

    @app.post("/contact")
    async def contact(body: ContactRequest, request: Request):
        if body.website.strip():  # bot: pretend success, send nothing
            return {"ok": True}
        email = body.email.strip()
        if not EMAIL_RE.match(email):
            return JSONResponse({"detail": "Please enter a valid email address."}, status_code=422)
        name = one_line(body.name, 80)
        text = f"From: {name} <{email}>\n\n{body.message.strip()}\n\n(sent from the portfolio contact form)"
        return await deliver(request, f"[Portfolio] {one_line(body.subject, 120)}", text, email)

    @app.post("/share-chat")
    async def share_chat(body: ShareChatRequest, request: Request):
        if body.website.strip():
            return {"ok": True}
        if not body.consent:
            return JSONResponse({"detail": "Consent is required to send the conversation."}, status_code=422)
        email = body.email.strip()
        if not EMAIL_RE.match(email):
            return JSONResponse({"detail": "Please enter a valid email address."}, status_code=422)
        if not body.history:
            return JSONResponse({"detail": "There is no conversation to send."}, status_code=422)
        name = one_line(body.name, 80) or "A visitor"
        lines = [f"{'Visitor' if t.role == 'user' else 'Assistant'}: {t.content.strip()}" for t in body.history]
        transcript = "\n\n".join(lines)[:8000]
        text = (f"{name} <{email}> chose to send this conversation from the portfolio assistant.\n\n{transcript}")
        return await deliver(request, f"[Portfolio chat] {name}", text, email)

    return app


app = create_app()
