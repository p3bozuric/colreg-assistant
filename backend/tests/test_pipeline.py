"""The preparation pipeline and the /chat endpoint, with the LLM and the
database replaced by fakes."""

import json

import pytest
from fastapi.testclient import TestClient

from src.graph import nodes, workflow
from src.api import routes
from src.main import app
from src.models.extraction import RuleExtraction
from src.services import chat_history

AUTH = {"Authorization": "Bearer test-api-key"}


@pytest.fixture
def fakes(monkeypatch):
    saved = []
    monkeypatch.setattr(nodes, "load_session_history", lambda session_id, limit=10: [])
    monkeypatch.setattr(nodes, "generate_sync_response", lambda prompt, **kw: "VALID")
    monkeypatch.setattr(
        nodes, "generate_structured_response",
        lambda prompt, schema, **kw: RuleExtraction(
            query_type="scenario", rules=["rule_15", "rule_15", "rule_999"],
            include_general=False, reasoning="crossing",
        ) if schema is RuleExtraction else None,
    )
    monkeypatch.setattr(nodes, "retrieve_relevant_rules", lambda **kw: ["rule_16", "rule_15"])
    monkeypatch.setattr(routes, "save_message", lambda *args: saved.append(args))

    async def fake_stream(messages, **kw):
        fake_stream.messages = messages
        for piece in ["Rule 15 applies; see also Rule 17. ", "[[VISUAL:sound-signal:danger-doubt]]"]:
            yield piece

    monkeypatch.setattr(routes, "generate_streaming_response", fake_stream)
    return {"saved": saved, "stream": fake_stream}


def _events(body: str) -> list[tuple[str, dict]]:
    events = []
    for block in body.strip().split("\n\n"):
        name, data = "message", None
        for line in block.split("\n"):
            if line.startswith("event: "):
                name = line[7:]
            elif line.startswith("data: "):
                data = json.loads(line[6:])
        events.append((name, data))
    return events


def test_context_merges_dedupes_and_ignores_unknown_rules(fakes):
    state = workflow.prepare_context("vessel on my starboard bow", "session-12345678")
    assert [r.id for r in state["matched_rules"]] == ["rule_15", "rule_16"]
    assert "Crossing Situation (Rule 15)" in state["rule_context"]
    assert "response" not in state


def test_invalid_query_gets_the_fallback_and_skips_the_rest(fakes, monkeypatch):
    monkeypatch.setattr(nodes, "generate_sync_response", lambda prompt, **kw: "INVALID")
    state = workflow.prepare_context("write me a poem about cats", "session-12345678")
    assert state["response"] == nodes.FALLBACK_RESPONSE
    assert "matched_rules" not in state


def test_context_is_capped(fakes, monkeypatch):
    monkeypatch.setattr(
        nodes, "generate_structured_response",
        lambda prompt, schema, **kw: RuleExtraction(
            query_type="general", rules=[f"rule_{n}" for n in range(1, 42)],
            include_general=False, reasoning="all",
        ),
    )
    state = workflow.prepare_context("everything", "session-12345678")
    assert len(state["matched_rules"]) == nodes.MAX_CONTEXT_RULES


def test_chat_requires_the_api_key():
    client = TestClient(app)
    assert client.post("/chat", json={"message": "hi"}).status_code in (401, 403)
    wrong = {"Authorization": "Bearer nope"}
    assert client.post("/chat", json={"message": "hi"}, headers=wrong).status_code == 401


@pytest.mark.parametrize("payload", [
    {"message": ""},
    {"message": "x" * 2001},
    {"message": "hi", "session_id": "short"},
    {"message": "hi", "session_id": "bad id with spaces"},
])
def test_chat_rejects_out_of_bounds_input(payload):
    assert TestClient(app).post("/chat", json=payload, headers=AUTH).status_code == 422


def test_chat_streams_answer_rules_and_visual(fakes):
    response = TestClient(app).post(
        "/chat", headers=AUTH,
        json={"message": "vessel on my starboard bow", "session_id": "session-12345678", "is_mobile": True},
    )
    assert response.status_code == 200
    events = _events(response.text)

    assert events[0][0] == "metadata"
    assert [r["id"] for r in events[0][1]["matched_rules"]] == ["rule_15", "rule_16"]
    assert ("visual", "sound-signal") in [(name, data.get("type")) for name, data in events]
    # Rule 17 was mentioned in the answer but not retrieved: it is sent as an extra.
    extras = [data["additional_rules"] for name, data in events if name == "metadata" and "additional_rules" in data]
    assert [r["id"] for r in extras[0]] == ["rule_17"]

    system_prompt = fakes["stream"].messages[0]["content"]
    assert "take early and substantial action to keep well clear" in system_prompt  # Rule 16 text
    assert fakes["saved"] == [
        ("session-12345678", "user", "vessel on my starboard bow"),
        ("session-12345678", "assistant", "Rule 15 applies; see also Rule 17. "),
    ]


def test_chat_does_not_leak_internal_errors(fakes, monkeypatch):
    async def broken_stream(messages, **kw):
        raise RuntimeError("secret upstream detail sk-123")
        yield ""

    monkeypatch.setattr(routes, "generate_streaming_response", broken_stream)
    response = TestClient(app).post("/chat", json={"message": "anchor lights?"}, headers=AUTH)
    assert "sk-123" not in response.text
    assert routes.GENERIC_ERROR in response.text


def test_history_returns_the_latest_messages_oldest_first(monkeypatch):
    calls = {}

    class Query:
        def select(self, *a): return self
        def eq(self, *a): return self
        def order(self, column, desc): calls["order"] = (column, desc); return self
        def limit(self, n): calls["limit"] = n; return self
        def execute(self):
            return type("R", (), {"data": [{"role": "assistant", "content": "new"}, {"role": "user", "content": "old"}]})

    monkeypatch.setattr(chat_history, "get_supabase", lambda: type("C", (), {"table": lambda self, name: Query()})())
    messages = chat_history.load_session_history("session-12345678", limit=2)
    assert calls == {"order": ("timestamp", True), "limit": 2}
    assert [m["content"] for m in messages] == ["old", "new"]
