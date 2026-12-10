"""The shared Supabase connection (Build 5): reused, per-request identity, no cookies."""

import asyncio
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).parent.parent))

from supa import Supa  # noqa: E402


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


def test_each_request_carries_its_own_users_token():
    """Two users at once on the shared client: each call goes out as its own user."""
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
