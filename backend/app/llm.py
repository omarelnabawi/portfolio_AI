"""LLM access: Groq models in order, then Google Gemini. Streaming over plain HTTP (no vendor SDK).

Failure policy (same idea as the Personal_assistant router):
  - 429 / 5xx / timeout  -> retry the same model a bounded number of times, then try the next model
  - 400 / 401 / 403 / 404 -> misconfigured model or key: skip to the next model immediately
  - failure after tokens were already sent -> stop (cannot restart a half-sent answer)
Keys are read from settings (environment) only and never logged.
"""
from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator

import httpx

from app.config import Settings

log = logging.getLogger("llm")

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse"


class LLMNotConfigured(RuntimeError):
    """No provider key is set."""


class LLMUnavailable(RuntimeError):
    """Every provider failed."""


class ProviderError(RuntimeError):
    def __init__(self, message: str, retryable: bool):
        super().__init__(message)
        self.retryable = retryable


class ThinkStripper:
    """Removes <think>...</think> blocks (emitted by some reasoning models) from a token stream."""

    OPEN, CLOSE = "<think>", "</think>"

    def __init__(self) -> None:
        self.buf, self.inside = "", False

    def feed(self, piece: str) -> str:
        self.buf += piece
        out = ""
        while True:
            tag = self.CLOSE if self.inside else self.OPEN
            i = self.buf.find(tag)
            if i >= 0:
                if not self.inside:
                    out += self.buf[:i]
                self.buf = self.buf[i + len(tag):]
                self.inside = not self.inside
                continue
            keep = max((k for k in range(1, len(tag)) if self.buf.endswith(tag[:k])), default=0)
            if not self.inside:
                out += self.buf[: len(self.buf) - keep]
            self.buf = self.buf[len(self.buf) - keep:]
            return out

    def flush(self) -> str:
        out = "" if self.inside else self.buf
        self.buf = ""
        return out


def _classify(status: int) -> ProviderError:
    return ProviderError(f"HTTP {status}", retryable=status == 429 or status >= 500)


class LLMRouter:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None):
        self.s = settings
        self._client = client

    # ---- introspection (no secrets) ----
    def providers(self) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        if self.s.groq_api_key:
            out += [("groq", m) for m in self.s.groq_model_list]
        if self.s.google_api_key:
            out.append(("gemini", self.s.gemini_model))
        return out

    @property
    def configured(self) -> bool:
        return bool(self.providers())

    # ---- provider streams ----
    async def _groq(self, client: httpx.AsyncClient, model: str, messages: list[dict], max_tokens: int) -> AsyncIterator[str]:
        body = {"model": model, "messages": messages, "stream": True,
                "temperature": self.s.llm_temperature, "max_tokens": max_tokens}
        try:
            async with client.stream("POST", GROQ_URL, json=body,
                                     headers={"Authorization": f"Bearer {self.s.groq_api_key}"}) as r:
                if r.status_code >= 400:
                    raise _classify(r.status_code)
                async for line in r.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        return
                    try:
                        delta = json.loads(data)["choices"][0]["delta"].get("content")
                    except (KeyError, IndexError, ValueError):
                        continue
                    if delta:
                        yield delta
        except httpx.TimeoutException as e:
            raise ProviderError("timeout", retryable=True) from e
        except httpx.HTTPError as e:
            raise ProviderError(type(e).__name__, retryable=True) from e

    async def _gemini(self, client: httpx.AsyncClient, model: str, messages: list[dict], max_tokens: int) -> AsyncIterator[str]:
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                    for m in messages if m["role"] != "system"]
        body: dict = {"contents": contents,
                      "generationConfig": {"temperature": self.s.llm_temperature, "maxOutputTokens": max_tokens}}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        try:
            async with client.stream("POST", GEMINI_URL.format(model=model), json=body,
                                     headers={"x-goog-api-key": self.s.google_api_key}) as r:
                if r.status_code >= 400:
                    raise _classify(r.status_code)
                async for line in r.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    try:
                        parts = json.loads(line[5:].strip())["candidates"][0]["content"]["parts"]
                    except (KeyError, IndexError, ValueError):
                        continue
                    text = "".join(p.get("text", "") for p in parts)
                    if text:
                        yield text
        except httpx.TimeoutException as e:
            raise ProviderError("timeout", retryable=True) from e
        except httpx.HTTPError as e:
            raise ProviderError(type(e).__name__, retryable=True) from e

    # ---- public API ----
    async def stream(self, messages: list[dict], max_tokens: int | None = None) -> AsyncIterator[str]:
        attempts = self.providers()
        if not attempts:
            raise LLMNotConfigured("No LLM key configured (set GROQ_API_KEY and/or GOOGLE_API_KEY).")
        max_tokens = max_tokens or self.s.llm_max_tokens
        own = self._client is None
        client = self._client or httpx.AsyncClient(timeout=self.s.llm_timeout_seconds)
        errors: list[str] = []
        try:
            for provider, model in attempts:
                fn = self._groq if provider == "groq" else self._gemini
                for attempt in range(self.s.llm_max_retries + 1):
                    sent = False
                    strip = ThinkStripper()
                    try:
                        async for piece in fn(client, model, messages, max_tokens):
                            text = strip.feed(piece)
                            if text:
                                sent = True
                                yield text
                        tail = strip.flush()
                        if tail:
                            sent = True
                            yield tail
                        if not sent:  # some reasoning models spend the budget on hidden thinking and answer nothing
                            raise ProviderError("empty answer", retryable=False)
                        return
                    except ProviderError as e:
                        if sent:
                            raise LLMUnavailable("The answer was interrupted.") from e
                        errors.append(f"{provider}/{model}: {e}")
                        log.warning("LLM %s/%s failed (attempt %d): %s", provider, model, attempt + 1, e)
                        if e.retryable and attempt < self.s.llm_max_retries:
                            await asyncio.sleep(min(0.5 * 2 ** attempt, 4.0))
                            continue
                        break
            raise LLMUnavailable("All language-model providers failed: " + "; ".join(errors[-3:]))
        finally:
            if own:
                await client.aclose()

    async def complete(self, messages: list[dict], max_tokens: int = 80) -> str:
        return "".join([p async for p in self.stream(messages, max_tokens=max_tokens)]).strip()
