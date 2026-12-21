import json

import httpx
import pytest

from app.config import Settings
from app.llm import LLMNotConfigured, LLMRouter, LLMUnavailable, ThinkStripper

MSG = [{"role": "user", "content": "hi"}]


def sse_groq(*pieces):
    body = "".join(f"data: {json.dumps({'choices': [{'delta': {'content': p}}]})}\n\n" for p in pieces)
    return body + "data: [DONE]\n\n"


def sse_gemini(*pieces):
    return "".join(f"data: {json.dumps({'candidates': [{'content': {'parts': [{'text': p}]}}]})}\n\n" for p in pieces)


def router(handler, **kw):
    s = Settings(_env_file=None, llm_max_retries=0, **kw)
    return LLMRouter(s, client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


async def collect(r):
    return "".join([p async for p in r.stream(MSG)])


async def test_not_configured():
    r = router(lambda req: httpx.Response(200), groq_api_key="", google_api_key="")
    assert not r.configured
    with pytest.raises(LLMNotConfigured):
        await collect(r)


async def test_groq_streams():
    r = router(lambda req: httpx.Response(200, text=sse_groq("Hel", "lo")), groq_api_key="k", groq_models="m1")
    assert await collect(r) == "Hello"


async def test_429_falls_to_next_model_then_gemini():
    calls = []

    def handler(req):
        calls.append(str(req.url))
        if "groq" in str(req.url):
            return httpx.Response(429)
        return httpx.Response(200, text=sse_gemini("from ", "gemini"))

    r = router(handler, groq_api_key="k", groq_models="m1,m2", google_api_key="g")
    assert await collect(r) == "from gemini"
    assert sum("groq" in c for c in calls) == 2


async def test_bad_model_400_is_skipped():
    def handler(req):
        if "groq" in str(req.url):
            return httpx.Response(404)
        return httpx.Response(200, text=sse_gemini("ok"))

    r = router(handler, groq_api_key="k", groq_models="gone", google_api_key="g")
    assert await collect(r) == "ok"


async def test_all_fail_raises_unavailable():
    r = router(lambda req: httpx.Response(500), groq_api_key="k", groq_models="m1", google_api_key="g")
    with pytest.raises(LLMUnavailable):
        await collect(r)


def test_think_stripper_removes_reasoning_across_chunks():
    t = ThinkStripper()
    out = t.feed("Hi <thi") + t.feed("nk>secret</thi") + t.feed("nk> there") + t.flush()
    assert "secret" not in out and "think" not in out
    assert out.replace("  ", " ").strip() == "Hi there"


async def test_empty_answer_falls_to_next_model():
    def handler(req):
        if "m1" in req.content.decode():
            return httpx.Response(200, text=sse_groq())  # no content at all
        return httpx.Response(200, text=sse_groq("ok"))

    r = router(handler, groq_api_key="k", groq_models="m1,m2")
    assert await collect(r) == "ok"
