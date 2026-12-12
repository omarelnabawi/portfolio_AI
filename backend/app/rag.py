"""The answer pipeline: (optional) query rewrite -> hybrid retrieval -> guard -> grounded streaming answer."""
from __future__ import annotations

import logging
import re
from collections.abc import AsyncIterator

from app.config import Settings
from app.index import Hit, HybridIndex
from app.llm import LLMNotConfigured, LLMRouter, LLMUnavailable
from app.prompt import REFUSAL_AR, REFUSAL_EN, REWRITE_SYSTEM, build_messages
from app.textnorm import arabic_ratio

log = logging.getLogger("rag")


_GREETING = re.compile(r"\b(hi|hello|hey|thanks?|thank you)\b|^(مرحبا|اهلا|أهلا|السلام|شكرا|شكراً)", re.I)
_HONEST = re.compile(r"not (built|in production)|in progress|planned|not yet|لسه|قيد|لم يتم", re.I)


def pick_emotion(question: str, answer: str, refused: bool) -> str:
    """Rule-based expression tag for the avatar (no extra LLM call)."""
    if refused or re.search(r"don't have (that|information)|معنديش|ليست عندي", answer, re.I):
        return "apologetic"
    if _GREETING.search(question.strip()):
        return "smile"
    if _HONEST.search(answer):
        return "serious"
    if re.search(r"tests?|built|حاصل|اختبار", answer, re.I):
        return "confident"
    return "smile"


def clean_history(history: list[dict], limit: int) -> list[dict]:
    kept = [{"role": m["role"], "content": str(m["content"])[:600]}
            for m in history if m.get("role") in ("user", "assistant") and str(m.get("content", "")).strip()]
    return kept[-limit:]


class RagService:
    def __init__(self, settings: Settings, index: HybridIndex, llm: LLMRouter):
        self.s, self.index, self.llm = settings, index, llm

    async def _queries(self, question: str) -> list[str]:
        mode = self.s.query_rewrite
        wants = mode == "on" or (mode == "auto" and arabic_ratio(question) > 0.3)
        if not wants or not self.llm.configured:
            return [question]
        try:
            rewritten = await self.llm.complete(
                [{"role": "system", "content": REWRITE_SYSTEM}, {"role": "user", "content": question}], max_tokens=60)
        except (LLMNotConfigured, LLMUnavailable) as e:
            log.warning("query rewrite skipped: %s", e)
            return [question]
        rewritten = rewritten.strip().splitlines()[0][:200] if rewritten.strip() else ""
        return [question, rewritten] if rewritten else [question]

    def retrieve(self, queries: list[str]) -> list[Hit]:
        return self.index.search(queries, k=self.s.top_k)

    async def answer(self, question: str, history: list[dict]) -> AsyncIterator[dict]:
        """Yields {"event": "sources"|"token"|"done"|"error", "data": {...}}."""
        queries = await self._queries(question)
        hits = self.retrieve(queries)
        arabic = arabic_ratio(question) > 0.3

        if hits and self.s.min_dense_score > 0 and max(h.dense for h in hits) < self.s.min_dense_score:
            yield {"event": "sources", "data": []}
            yield {"event": "token", "data": {"text": REFUSAL_AR if arabic else REFUSAL_EN}}
            yield {"event": "done", "data": {"refused": True, "emotion": "apologetic"}}
            return

        seen, sources = set(), []
        for h in hits[:4]:
            if h.chunk.title not in seen:
                seen.add(h.chunk.title)
                sources.append({"title": h.chunk.title, "source": h.chunk.source})
        yield {"event": "sources", "data": sources}

        messages = build_messages(self.s.persona, hits, clean_history(history, self.s.max_history_messages), question)
        answer = ""
        try:
            async for piece in self.llm.stream(messages):
                answer += piece
                yield {"event": "token", "data": {"text": piece}}
        except LLMNotConfigured:
            yield {"event": "error", "data": {"code": "llm_not_configured",
                                              "message": "The assistant is not configured yet (no model key)."}}
            return
        except LLMUnavailable:
            yield {"event": "error", "data": {"code": "llm_unavailable",
                                              "message": "The assistant is temporarily unavailable. Please try again."}}
            return
        yield {"event": "done", "data": {"refused": False, "emotion": pick_emotion(question, answer, False)}}
