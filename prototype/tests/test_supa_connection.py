"""The shared Supabase connection (Build 5): reused, per-request identity, no cookies."""

import asyncio
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).parent.parent))

from supa import Supa, SupaError  # noqa: E402


def make(handler):
    seen = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)
    return Supa("https://x.supabase.co", "sb_publishable_test", httpx.MockTransport(record), secret="sb_secret_test"), seen


def test_one_client_is_reused_across_calls():
    s, _ = make(lambda r: httpx.Response(200, json=[]))

    async def go():
        await s.select("token-a", "prompts", {})
        first = s._http
        await s.select("token-a", "prompts", {})
        return first, s._http
    first, second = asyncio.run(go())
    assert first is second


def test_each_call_builds_its_own_users_headers():
    """Two users' calls at once: each request carries its own token. (MockTransport skips the real
    pool; the pool itself keeps nothing between requests: HTTP/1.1, no cookies, no default headers.)"""
    s, seen = make(lambda r: httpx.Response(200, json=[]))

    async def go():
        await asyncio.gather(*(s.select(t, "recordings", {}) for t in ["token-a", "token-b", "token-a", "token-b"]))
    asyncio.run(go())
    assert sorted(r.headers["authorization"] for r in seen) == ["Bearer token-a"] * 2 + ["Bearer token-b"] * 2


def test_a_cookie_from_one_reply_is_never_sent_with_another_request():
    def handler(r):
        return httpx.Response(200, json=[], headers={"Set-Cookie": "session=user-a; Path=/"})
    s, seen = make(handler)

    async def go():
        await s.select("token-a", "prompts", {})
        await s.select("token-b", "prompts", {})
    asyncio.run(go())
    assert "cookie" not in seen[1].headers


def test_closing_the_client():
    s, _ = make(lambda r: httpx.Response(200, json=[]))

    async def go():
        await s.select("token-a", "prompts", {})
        await s.aclose()
        return s._http
    assert asyncio.run(go()) is None


def test_a_read_on_a_closed_connection_is_tried_once_more():
    tries = []

    def handler(r):
        tries.append(1)
        if len(tries) == 1:
            raise httpx.RemoteProtocolError("Server disconnected without sending a response.")
        return httpx.Response(200, json=[{"id": 1}])
    s, _ = make(handler)
    assert asyncio.run(s.select("token-a", "prompts", {})) == [{"id": 1}] and len(tries) == 2


def test_a_write_is_never_sent_twice():
    """A failed write (e.g. saving a paid recording) is reported, not retried: a retry could save it twice."""
    tries = []

    def handler(r):
        tries.append(1)
        raise httpx.RemoteProtocolError("Server disconnected without sending a response.")
    s, _ = make(handler)

    async def go():
        try:
            await s.insert_as_server("recordings", {"user_id": "u1"})
        except SupaError as e:
            return e.status
    assert asyncio.run(go()) == 502 and len(tries) == 1


def test_writes_do_not_use_the_shared_client():
    s, _ = make(lambda r: httpx.Response(201, json=[]))
    asyncio.run(s.insert_as_server("prompt_events", {"user_id": "u1"}))
    assert s._http is None


def test_the_server_closes_the_shared_client_when_it_shuts_down(monkeypatch):
    from fastapi.testclient import TestClient
    import server
    s, _ = make(lambda r: httpx.Response(200, json=[]))
    monkeypatch.setattr(server, "supa", s)
    with TestClient(server.app) as c:
        c.get("/")
        c.portal.call(s.select, "token-a", "prompts", {})
        client = s._http
        assert client is not None and not client.is_closed
    assert client.is_closed and s._http is None
