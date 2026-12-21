import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.notify import NotifyFailed, NotifyNotConfigured, send_email
from tests.test_api import FakeLLM


class Mailer:
    def __init__(self, exc=None):
        self.sent, self.exc = [], exc

    async def __call__(self, subject, text, reply_to=None):
        if self.exc:
            raise self.exc
        self.sent.append({"subject": subject, "text": text, "reply_to": reply_to})


def make(index, mailer, **over):
    s = Settings(_env_file=None, embedder="hashing", query_rewrite="off", **over)
    return TestClient(create_app(s, FakeLLM(s), index, mailer=mailer))


CONTACT = {"name": "Sara", "email": "sara@example.com", "subject": "Hello\nBcc: x@y.z", "message": "Nice work"}


def test_contact_sends_with_reply_to_and_single_line_subject(index):
    m = Mailer()
    r = make(index, m).post("/contact", json=CONTACT)
    assert r.status_code == 200 and r.json() == {"ok": True}
    assert m.sent[0]["reply_to"] == "sara@example.com"
    assert "\n" not in m.sent[0]["subject"] and "Sara <sara@example.com>" in m.sent[0]["text"]


def test_contact_rejects_bad_email_and_long_fields(index):
    c = make(index, Mailer())
    assert c.post("/contact", json={**CONTACT, "email": "not-an-email"}).status_code == 422
    assert c.post("/contact", json={**CONTACT, "message": "x" * 2001}).status_code == 422


def test_honeypot_returns_ok_without_sending(index):
    m = Mailer()
    assert make(index, m).post("/contact", json={**CONTACT, "website": "http://spam"}).json() == {"ok": True}
    assert m.sent == []


def test_contact_rate_limited(index):
    c = make(index, Mailer(), contact_per_10min=2)
    codes = [c.post("/contact", json=CONTACT).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_daily_cap(index):
    c = make(index, Mailer(), contact_daily_cap=1)
    assert [c.post("/contact", json=CONTACT).status_code for _ in range(2)] == [200, 429]


def test_not_configured_and_failure_are_friendly(index):
    assert make(index, Mailer(NotifyNotConfigured("x"))).post("/contact", json=CONTACT).status_code == 503
    assert make(index, Mailer(NotifyFailed("x"))).post("/contact", json=CONTACT).status_code == 502


def test_share_chat_requires_consent_and_history(index):
    c = make(index, Mailer())
    h = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
    assert c.post("/share-chat", json={"email": "a@b.co", "history": h}).status_code == 422
    assert c.post("/share-chat", json={"email": "a@b.co", "consent": True, "history": []}).status_code == 422
    assert c.post("/share-chat", json={"email": "bad", "consent": True, "history": h}).status_code == 422


def test_share_chat_sends_transcript(index):
    m = Mailer()
    h = [{"role": "user", "content": "Are you available?"}, {"role": "assistant", "content": "From January 2027."}]
    r = make(index, m).post("/share-chat", json={"name": "Ali", "email": "ali@example.com", "consent": True, "history": h})
    assert r.status_code == 200
    assert "Visitor: Are you available?" in m.sent[0]["text"] and m.sent[0]["reply_to"] == "ali@example.com"


async def test_send_email_payload_and_errors():
    seen = {}

    def handler(req):
        seen["auth"], seen["body"] = req.headers["authorization"], json.loads(req.content)
        return httpx.Response(200, json={"id": "1"})

    s = Settings(_env_file=None, resend_api_key="k")
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
        await send_email(s, "Hi\nthere", "body", reply_to="v@x.io", client=c)
    assert seen["auth"] == "Bearer k" and seen["body"]["reply_to"] == "v@x.io" and seen["body"]["subject"] == "Hi there"
    assert seen["body"]["to"] == ["omarelnabawi@gmail.com"]
    with pytest.raises(NotifyNotConfigured):
        await send_email(Settings(_env_file=None, resend_api_key=""), "s", "t")
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(422))) as c:
        with pytest.raises(NotifyFailed):
            await send_email(s, "s", "t", client=c)
