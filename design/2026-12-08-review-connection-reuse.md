I found no way for one user's identity or data to reach another user's request. The real problems are about error handling and the Goal line, and one of them is High.

**What I checked and found clean**
- **Who a call is for:** each call carries its own `apikey` and `Authorization` header. The shared client has no default headers or login of its own, and the server-key writes override both headers on every call.
- **Cookies:** cookies are blocked (`DefaultCookiePolicy(allowed_domains=[])` blocks every domain). The test for this does fail if the setting is removed.
- **Connection state:** the client only uses plain HTTP/1.1 (the add-on for the newer HTTP/2 isn't installed), so each connection handles one request at a time. `request()` reads the whole reply before the connection is reused. Redirects aren't followed. Supabase doesn't tie a sign-in to a connection, so a reused connection carries nothing over.
- **Event loop:** `_client()` never pauses mid-check, so two requests can't both create a client at once.
- **Shutdown:** uvicorn finishes open requests before running the shutdown step, so `aclose()` doesn't cut off a live request. There are no background tasks or `on_event` handlers that the new `lifespan` would silently replace.
- **Errors reaching the browser:** every Supabase call path is wrapped by `supa_call`, so a 502 reaches the page cleanly.
- **Tests:** `uv run pytest` gives 82 passed, with no resource warnings.

**Findings**

1. **Stale connection: no retry, no log (Medium).** httpcore checks whether a pooled connection has expired or been closed before reusing it, but a race remains: Supabase can close the connection just as a request goes out. That raises `RemoteProtocolError` or `ReadError`, which becomes a generic 502 "Could not reach the account service." Safe reads (`select`, `user`, `file_exists`) aren't retried, even though one retry would be safe for them. This failure mode is new: before, every call opened a fresh connection.

2. **A paid recording can be lost or end up in doubt (High, made worse by this PR).** In `/transcribe`, Nyra has already been paid by the time `insert_as_server("recordings", …)` runs. If that write hits the stale-connection race, the user gets a 502 and the recording is lost. If the request reached Supabase but the reply didn't come back, the row may exist while the user is told it failed. Not retrying is correct here, because a retry could save the row twice. But neither the PR nor the code mentions this risk.

3. **The error is swallowed without a log line (Medium).** `_call` turns every `httpx.HTTPError` into the same 502 and logs nothing. In Render's logs you can't tell a stale connection from a Supabase outage or a timeout. That makes the new behaviour impossible to monitor after deploy.

4. **The speed-up is narrower than the Goal implies (Medium).**
   - httpx closes an idle connection after 5 seconds by default (`keepalive_expiry`), and the PR doesn't change that.
   - A user's clicks are usually more than 5 s apart, so the first Supabase call of nearly every request still pays a full new connection and handshake.
   - The saving is therefore "the 2nd to Nth call within one request," not every call. "Record Next Response" is the case most likely to start cold.

5. **The baseline doesn't measure what the Goal targets (Medium).** The only numbers in Verified are curl timings of `GET /` and a 404, and neither touches Supabase. HANDOFF line 561 also says each page load recalculates every pre-version-4 recording. That probably costs more than a handshake, and it is listed under "Not changed." There's a risk of measuring after deploy, seeing little change, and not knowing why.

6. **Closing the client isn't tied to the server's shutdown (Low).** `test_closing_the_client` calls `aclose()` directly and only checks `_http is None`. Nothing tests that the `lifespan` hook actually calls it, or that the old client ends up closed (`is_closed`). The clean shutdown was only seen manually on port 8012.

7. **Old clients are abandoned when the event loop changes (Low).** When the loop changes, the old client is replaced without being closed. In production uvicorn runs one loop per worker, so this doesn't apply there. In tests, each request through `TestClient(server.app)` without a `with` block runs on a new loop, so a new client is built every time. That's harmless with MockTransport, but it would leave real sockets open if a test or script ever used the real network. Also, `aclose()` doesn't reset `_http_loop` (harmless).

8. **The concurrency test doesn't test the real connection pool (Low).** `test_each_request_carries_its_own_users_token` runs on `httpx.MockTransport`, which skips the pool entirely. It proves headers are built per call, not that pooled connections keep users apart. That separation holds by design (see "Connection state" above), but the test name claims more than it checks.

9. **No test for the stale-connection path (Low).** Nothing simulates `RemoteProtocolError` or `PoolTimeout` to confirm the 502 mapping, or that the next call recovers on a fresh connection.

10. **There's a new way to hit the 20 s timeout (Low).** httpx caps the shared pool at 100 connections. If they're all busy, a call waits up to the 20 s timeout and then fails with `PoolTimeout`, shown as a 502. That's unlikely at class scale and only a problem under heavy load, but it didn't exist with one client per call.

11. **AGENTS.md rule 8: commit type (Low).** The commit and PR title use `perf:`. The allowed types are feat, fix, docs, chore, refactor, test.

12. **AGENTS.md section 3 is now out of date (Low).** The `tests/` line lists what the unit tests cover and doesn't include the new `test_supa_connection.py` (connection reuse).

13. **AGENTS.md rule 10 (Low, maybe out of scope for this PR).** There's no Product Page build-log entry for this Build 5 change.

14. **HANDOFF.md says nothing about this work (Low).** That's fine, since it isn't a product decision. But line 561 groups "slow-loading work" with rewriting the stored numbers, and this PR doesn't mention that it covers only part of that work.

Nothing was changed. The repo is checked out on `build-5-connection-reuse`.
