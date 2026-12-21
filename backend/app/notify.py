"""Send a plain-text email to the site owner through the Resend HTTP API (no SMTP, so no header injection)."""
from __future__ import annotations

import httpx

from app.config import Settings

RESEND_URL = "https://api.resend.com/emails"


class NotifyNotConfigured(RuntimeError):
    pass


class NotifyFailed(RuntimeError):
    pass


def one_line(text: str, limit: int) -> str:
    """Collapse whitespace/newlines (subjects and names must stay on one line)."""
    return " ".join(text.split())[:limit]


async def send_email(settings: Settings, subject: str, text: str, reply_to: str | None = None,
                     client: httpx.AsyncClient | None = None) -> None:
    if not settings.resend_api_key:
        raise NotifyNotConfigured("RESEND_API_KEY is not set")
    payload: dict = {"from": settings.notify_from, "to": [settings.notify_to],
                     "subject": one_line(subject, 150), "text": text}
    if reply_to:
        payload["reply_to"] = reply_to
    own = client is None
    client = client or httpx.AsyncClient(timeout=15)
    try:
        r = await client.post(RESEND_URL, json=payload, headers={"Authorization": f"Bearer {settings.resend_api_key}"})
    except httpx.HTTPError as e:
        raise NotifyFailed(type(e).__name__) from e
    finally:
        if own:
            await client.aclose()
    if r.status_code >= 300:
        raise NotifyFailed(f"resend status {r.status_code}")
