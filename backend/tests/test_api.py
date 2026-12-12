import json

from fastapi.testclient import TestClient

from app.config import Settings
from app.llm import LLMNotConfigured, LLMRouter, LLMUnavailable
from app.main import create_app


class FakeLLM(LLMRouter):
    def __init__(self, settings, mode="ok"):
        super().__init__(settings)
        self.mode = mode

    def providers(self):
        return [("fake", "m")] if self.mode != "none" else []

    async def stream(self, messages, max_tokens=None):
        if self.mode == "none":
            raise LLMNotConfigured("no key")
        if self.mode == "down":
            raise LLMUnavailable("down")
        self.last_messages = messages
        for p in ["I built ", "it."]:
            yield p

    async def complete(self, messages, max_tokens=80):
        return "personal assistant project"


def client(settings, index, mode="ok", **over):
    s = Settings(_env_file=None, embedder="hashing", query_rewrite="off", **over)
    return TestClient(create_app(s, FakeLLM(s, mode), index))


def events(resp):
    out = []
    for block in resp.text.strip().split("\n\n"):
        ev, data = block.split("\n", 1)
        out.append((ev[7:], json.loads(data[6:])))
    return out


def test_health_and_meta(settings, index):
    with client(settings, index) as c:
        h = c.get("/health").json()
        assert h["status"] == "ok" and h["llm_configured"] is True
        assert "key" not in json.dumps(c.get("/meta").json()).lower()


def test_chat_event_order(settings, index):
    with client(settings, index) as c:
        evs = events(c.post("/chat", json={"message": "What is MINI-RAG?"}))
    names = [e for e, _ in evs]
    assert names[0] == "sources" and names[-1] == "done" and "token" in names
    assert "".join(d["text"] for e, d in evs if e == "token") == "I built it."


def test_message_too_long(settings, index):
    with client(settings, index) as c:
        assert c.post("/chat", json={"message": "x" * 501}).status_code == 422
        assert c.post("/chat", json={"message": "   "}).status_code == 422


def test_rate_limit(settings, index):
    with client(settings, index, rate_limit_per_minute=2) as c:
        codes = [c.post("/chat", json={"message": "hi"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_daily_cap(settings, index):
    with client(settings, index, daily_request_cap=1) as c:
        assert c.post("/chat", json={"message": "hi"}).status_code == 200
        assert c.post("/chat", json={"message": "hi"}).status_code == 429


def test_llm_not_configured_is_friendly(settings, index):
    with client(settings, index, mode="none") as c:
        evs = events(c.post("/chat", json={"message": "hi"}))
    assert evs[-1][0] == "error" and evs[-1][1]["code"] == "llm_not_configured"


def test_llm_down(settings, index):
    with client(settings, index, mode="down") as c:
        assert events(c.post("/chat", json={"message": "hi"}))[-1][1]["code"] == "llm_unavailable"


def test_history_is_trimmed_and_context_is_grounded(settings, index):
    s = Settings(_env_file=None, embedder="hashing", query_rewrite="off")
    llm = FakeLLM(s)
    with TestClient(create_app(s, llm, index)) as c:
        hist = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}"} for i in range(12)]
        c.post("/chat", json={"message": "Tell me about OCR", "history": hist})
    msgs = llm.last_messages
    assert sum(m["content"].startswith("m") for m in msgs) <= s.max_history_messages
    assert msgs[0]["role"] == "system" and msgs[-1]["role"] == "user"


def test_min_dense_refusal(settings, index):
    with client(settings, index, min_dense_score=0.99) as c:
        evs = events(c.post("/chat", json={"message": "What is the capital of France?"}))
    assert evs[-1][1]["refused"] is True


def test_done_event_carries_emotion(settings, index):
    with client(settings, index) as c:
        evs = events(c.post("/chat", json={"message": "What is MINI-RAG?"}))
    assert evs[-1][1]["emotion"] in {"smile", "serious", "confident", "apologetic"}


def test_pick_emotion_rules():
    from app.rag import pick_emotion
    assert pick_emotion("hi", "Hello!", False) == "smile"
    assert pick_emotion("x", "anything", True) == "apologetic"
    assert pick_emotion("LangGraph?", "Not in production yet; it is in progress.", False) == "serious"


def test_boots_without_gemini_key(tmp_path):
    from app.main import load_index
    s = Settings(_env_file=None, embedder="gemini", google_api_key="", index_dir=tmp_path / "idx")
    idx = load_index(s)
    assert idx.embedder.name == "hashing" and len(idx.chunks) > 20
