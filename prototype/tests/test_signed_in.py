"""Signed-in flow through the server, with Supabase and the speech service faked.

Checks what gets stored for a recording, the daily cap, consent, and who writes:
reads carry the user's own token (so RLS applies); rows are added only by the
server, with its secret key and the user id it verified. No network.
"""

import json
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))

import server  # noqa: E402
from supa import Supa  # noqa: E402

PROMPT = {"id": "des-t-01", "family": "describe", "mode": "text", "variant": "place",
          "stimulus_id": None, "text": "Describe a kitchen."}
IMAGE_PROMPT = {"id": "arg-i-01", "family": "argue", "mode": "image", "variant": "pair",
                "stimulus_id": "img-arg-01", "text": ""}
STIMULUS = {"id": "img-arg-01", "kind": "pair", "files": ["img-arg-01-a.jpg", "img-arg-01-b.jpg"],
            "title": "Cat | Dog", "credit": "Generated image"}


def transcription(text: str, seconds: float, language: str = "en") -> dict:
    """A speech-service response for `text`, its words spread evenly over `seconds` (starting at 1 s)."""
    words = text.split()
    step = seconds / len(words)
    return {"language": language, "verbatim": {"text": text, "words": [
        {"word": (" " if i else "") + w, "start": round(1 + i * step, 2), "end": round(1 + (i + 0.8) * step, 2)}
        for i, w in enumerate(words)]}}


# One filler and 16 other words over 8 seconds: a usable recording
NYRA = transcription("[UM] the kitchen in the house I grew up in was small and yellow and always warm", 8)


class FakeSupabase:
    """Answers the handful of Supabase calls the server makes, and records them."""

    def __init__(self, sent_today=0):
        self.calls, self.inserted = [], []
        self.sent_today = sent_today
        self.consented = True
        self.key_works = True
        self.database_down = False
        self.recording_save_fails = False
        self.event_save_fails = False
        self.prompts = [PROMPT]
        self.files_in_bucket = set()
        self.recordings = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        path, q = request.url.path, dict(request.url.params)
        if path == "/auth/v1/user":
            ok = request.headers.get("authorization") == "Bearer user-token"
            return httpx.Response(200 if ok else 401, json={"id": "u1", "email": "a@b.c"})
        if path == "/auth/v1/signup":
            body = json.loads(request.content)
            if body["data"]["signup_code"] != "GOOD":
                return httpx.Response(500, json={"msg": "Database error saving new user"})
            return httpx.Response(200, json={"access_token": "t", "refresh_token": "r", "user": {"email": body["email"]}})
        if path.startswith("/storage/v1/object/public/stimuli/"):
            return httpx.Response(200 if path.rsplit("/", 1)[-1] in self.files_in_bucket else 400)
        table = path.rsplit("/", 1)[-1]
        if request.method == "POST" and self.database_down:
            if isinstance(self.database_down, tuple):  # (status, body): an odd but well-formed answer
                return httpx.Response(self.database_down[0], json=self.database_down[1])
            return httpx.Response(500, text="upstream connect error")
        if request.method == "POST" and not self.key_works:
            return httpx.Response(401, json={"message": "Invalid API key"})
        if request.method == "POST" and json.loads(request.content) == {}:  # the "does the key work?" check
            return httpx.Response(400, json={"code": "23502", "message": "null value in column"})
        if request.method == "POST" and table == "prompt_events" and self.event_save_fails:
            return httpx.Response(500, text="could not save")
        if request.method == "POST" and table == "recordings" and self.recording_save_fails:
            return httpx.Response(500, text="could not save")
        if request.method == "POST":
            self.inserted.append((table, json.loads(request.content)))
            if table == "prompt_events" and json.loads(request.content).get("event") in ("sent", "rejected"):
                self.sent_today += 1  # counted toward today's limit, as the database would
            return httpx.Response(201, json=[json.loads(request.content)])
        if table == "consents":
            return httpx.Response(200, json=[{"id": 1}] if self.consented else [])
        if table == "prompts":
            return httpx.Response(200, json=self.prompts)
        if table == "recordings" and "transcription" in q.get("select", ""):  # rows stored under an older metrics version
            other_than = q.get("metrics_version", "")  # "neq.4": only rows stored under another version
            assert other_than.startswith("neq."), "older rows must be asked for by metrics version"
            return httpx.Response(200, json=[r for r in self.recordings
                                             if "transcription" in r and str(r.get("metrics_version")) != other_than[4:]])
        if table == "recordings" and "metrics" in q.get("select", ""):
            return httpx.Response(200, json=self.recordings)
        if table == "stimuli":
            return httpx.Response(200, json=[STIMULUS])
        if table == "prompt_events" and "event" in q:  # the daily-cap count
            return httpx.Response(200, json=[{"id": i} for i in range(self.sent_today)])
        return httpx.Response(200, json=[])


@pytest.fixture
def fake(monkeypatch):
    f = FakeSupabase()
    monkeypatch.setattr(server, "supa", Supa("https://x.supabase.co", "sb_publishable_test", httpx.MockTransport(f),
                                               secret="sb_secret_test"))

    async def fake_nyra(audio, content_type):
        return NYRA
    monkeypatch.setattr(server, "send_to_nyra", fake_nyra)
    return f


def post_recording(client):
    return client.post("/transcribe", content=b"audio", headers={
        "Authorization": "Bearer user-token", "X-Prompt-Id": "des-t-01", "Content-Type": "audio/webm"})


def test_a_failed_save_is_not_counted_as_sent(fake):
    """If the recording row can't be saved, no "sent" event is written: the daily slot is kept."""
    fake.recording_save_fails = True
    r = post_recording(TestClient(server.app))
    assert r.status_code == 502
    assert fake.inserted == []


def test_a_saved_recording_stands_even_if_its_sent_event_fails(fake):
    fake.event_save_fails = True
    r = post_recording(TestClient(server.app))
    assert r.status_code == 200 and r.json()["saved"]
    assert [t for t, _ in fake.inserted] == ["recordings"]


def test_recordings_still_being_analysed_count_when_choosing_the_next_prompt():
    assert server.pending_recordings("describe:text,argue:image") == [
        {"family": "describe", "mode": "text"}, {"family": "argue", "mode": "image"}]
    assert server.pending_recordings("nonsense:text,describe:video,") == []
    assert server.pending_recordings(None) == []
    assert len(server.pending_recordings(",".join(["describe:text"] * 9))) == 3


def test_recording_is_stored_with_metrics_and_transcription_but_no_audio(fake):
    r = post_recording(TestClient(server.app))
    assert r.status_code == 200 and r.json()["saved"]
    tables = [t for t, _ in fake.inserted]
    assert tables == ["recordings", "prompt_events"]  # the recording is saved first, then counted
    assert fake.inserted[1][1]["event"] == "sent"
    row = fake.inserted[0][1]
    assert row["transcription"] == NYRA
    assert row["metrics"]["total"] == 1 and "tokens" not in row["metrics"]
    assert (row["session_no"], row["position_in_session"], row["prep_from"]) == (1, 1, "reveal")
    assert (row["metrics_version"], row["word_list_version"]) == (4, 2)
    assert row["metrics"]["speaking_rate_wpm"] and row["metrics"]["word_forms"]["tier1"]["um"] == 1
    assert not any(isinstance(v, (bytes, bytearray)) for v in row.values())


def test_reads_use_the_users_token_and_writes_use_the_server_key(fake):
    post_recording(TestClient(server.app))
    reads = [r for r in fake.calls if r.method == "GET"]
    writes = [r for r in fake.calls if r.method == "POST"]
    assert reads and len(writes) == 3  # the key check, the 'sent' event, the recording
    for req in reads:
        assert req.headers["apikey"] == "sb_publishable_test"
        assert req.headers["authorization"] == "Bearer user-token"
    for req in writes:
        assert req.headers["apikey"] == "sb_secret_test"
        assert req.headers["authorization"] == "Bearer sb_secret_test"


def test_rows_are_stamped_with_the_verified_user_not_one_the_browser_names(fake):
    c = TestClient(server.app)
    auth = {"Authorization": "Bearer user-token"}
    post_recording(c)
    assert c.get("/api/prompt", headers=auth).status_code == 200
    r = c.post("/api/prompt-event", headers=auth, json={"prompt_id": "des-t-01", "event": "skipped", "user_id": "someone-else"})
    assert r.status_code == 200
    assert [row["user_id"] for _, row in fake.inserted] == ["u1"] * 4


def test_no_consent_means_nothing_is_transcribed_or_stored(fake, monkeypatch):
    fake.consented = False

    async def must_not_run(audio, content_type):
        raise AssertionError("transcription ran without consent")
    monkeypatch.setattr(server, "send_to_nyra", must_not_run)
    assert post_recording(TestClient(server.app)).status_code == 403
    assert fake.inserted == []


def test_without_the_secret_key_nothing_is_transcribed_or_stored(fake, monkeypatch):
    server.supa.secret = ""

    async def must_not_run(audio, content_type):
        raise AssertionError("transcription ran although nothing could be saved")
    monkeypatch.setattr(server, "send_to_nyra", must_not_run)
    assert post_recording(TestClient(server.app)).status_code == 503
    assert TestClient(server.app).get("/api/prompt", headers={"Authorization": "Bearer user-token"}).status_code == 503
    assert fake.inserted == []


def test_a_broken_secret_key_stops_before_transcription(fake, monkeypatch):
    fake.key_works = False  # set, but wrong or revoked

    async def must_not_run(audio, content_type):
        raise AssertionError("transcription ran although nothing could be saved")
    monkeypatch.setattr(server, "send_to_nyra", must_not_run)
    r = post_recording(TestClient(server.app))
    assert r.status_code == 503 and "Nothing was sent" in r.json()["detail"]
    assert fake.inserted == []


def test_a_database_outage_stops_before_transcription(fake, monkeypatch):
    fake.database_down = True  # the key is fine, but the database can't answer properly

    async def must_not_run(audio, content_type):
        raise AssertionError("transcription ran although nothing could be saved")
    monkeypatch.setattr(server, "send_to_nyra", must_not_run)
    assert post_recording(TestClient(server.app)).status_code == 503
    # Well-formed answers that are not the healthy one also stop it: a list, "no permission", an unexpected success
    for status, body in [(400, ["not", "an", "object"]), (400, {"code": "42501"}), (200, {})]:
        fake.database_down = (status, body)
        assert post_recording(TestClient(server.app)).status_code == 503


def test_signed_out_requests_cannot_add_prompt_events(fake):
    c = TestClient(server.app)
    r = c.post("/api/prompt-event", headers={"Authorization": "Bearer nope"}, json={"prompt_id": "des-t-01", "event": "skipped"})
    assert r.status_code == 401
    assert fake.inserted == []


def test_daily_cap_blocks_before_any_transcription(fake):
    fake.sent_today = 20
    r = post_recording(TestClient(server.app))
    assert r.status_code == 429
    assert fake.inserted == []


def test_bad_token_is_refused(fake):
    r = TestClient(server.app).post("/transcribe", content=b"a", headers={"Authorization": "Bearer nope", "X-Prompt-Id": "x"})
    assert r.status_code == 401


def test_signup_needs_consent_and_a_valid_code(fake):
    c = TestClient(server.app)
    base = {"email": "a@b.c", "password": "longenough", "signup_code": "GOOD"}
    assert c.post("/api/signup", json={**base, "consent": False}).status_code == 400
    assert c.post("/api/signup", json={**base, "signup_code": "BAD", "consent": True}).status_code == 403
    ok = c.post("/api/signup", json={**base, "consent": True})
    assert ok.status_code == 200 and ok.json()["access_token"] == "t"


def test_an_image_prompt_comes_with_its_pictures_and_item_names(fake):
    fake.prompts = [IMAGE_PROMPT]
    fake.files_in_bucket = {"img-arg-01-a.jpg", "img-arg-01-b.jpg"}
    r = TestClient(server.app).get("/api/prompt", headers={"Authorization": "Bearer user-token"})
    assert r.status_code == 200 and r.json()["id"] == "arg-i-01"
    assert r.json()["images"] == [
        {"url": "https://x.supabase.co/storage/v1/object/public/stimuli/img-arg-01-a.jpg", "label": "Cat"},
        {"url": "https://x.supabase.co/storage/v1/object/public/stimuli/img-arg-01-b.jpg", "label": "Dog"}]
    assert r.json()["credit"] == "Generated image"
    # Not yet counted as seen: the page reports "served" once the pictures have loaded
    assert r.json()["confirm_served"] and fake.inserted == []
    ok = TestClient(server.app).post("/api/prompt-event", headers={"Authorization": "Bearer user-token"},
                                     json={"prompt_id": "arg-i-01", "event": "served"})
    assert ok.status_code == 200 and fake.inserted == [("prompt_events", {"user_id": "u1", "prompt_id": "arg-i-01", "event": "served"})]
    bad = TestClient(server.app).post("/api/prompt-event", headers={"Authorization": "Bearer user-token"},
                                      json={"prompt_id": "arg-i-01", "event": "sent"})
    assert bad.status_code == 400  # the page can never claim a recording was sent


def test_a_prompt_whose_file_is_missing_is_never_served(fake):
    fake.prompts = [IMAGE_PROMPT, PROMPT]
    fake.files_in_bucket = {"img-arg-01-a.jpg"}  # the second picture was never uploaded
    for _ in range(5):
        fake.inserted.clear()
        r = TestClient(server.app).get("/api/prompt", headers={"Authorization": "Bearer user-token"})
        assert r.status_code == 200 and r.json()["id"] == "des-t-01"
        assert [row["prompt_id"] for _, row in fake.inserted] == ["des-t-01"]  # the image prompt isn't marked as seen
    fake.prompts = [IMAGE_PROMPT]
    assert TestClient(server.app).get("/api/prompt", headers={"Authorization": "Bearer user-token"}).status_code == 404


def rejected(fake, monkeypatch, response):
    """Send a recording whose transcription comes back as `response`; return the server's answer."""
    async def fake_nyra(audio, content_type):
        return response
    monkeypatch.setattr(server, "send_to_nyra", fake_nyra)
    r = post_recording(TestClient(server.app))
    assert r.status_code == 200
    return r.json()


def test_unusable_recordings_store_no_row_and_count_toward_the_cap(fake, monkeypatch):
    cases = {
        "too_few_words": transcription("[UM] a kitchen I think", 3),
        "not_english": transcription(NYRA["verbatim"]["text"], 8, language="de"),
        "implausible_rate": transcription(NYRA["verbatim"]["text"], 1),    # 17 words in one second
    }
    for reason, response in cases.items():
        fake.inserted.clear()
        body = rejected(fake, monkeypatch, response)
        assert body["rejected"] and body["reason"] == reason and body["message"]
        assert "total" not in body and "fillers_per_100" not in body          # no numbers
        assert [(t, row["event"]) for t, row in fake.inserted] == [("prompt_events", "rejected")]  # no recordings row
        assert "rejected" in server.records.COUNTS_TOWARD_CAP


def test_a_slow_but_real_recording_is_not_rejected(fake, monkeypatch):
    body = rejected(fake, monkeypatch, transcription(NYRA["verbatim"]["text"], 20))  # 17 words in 20 s = 0.85 a second
    assert body.get("saved") and not body.get("rejected")


def test_transcription_is_not_forced_to_english():
    assert "language" not in server.NYRA_FIELDS


def eleven_recordings():
    old = [{"family": "describe", "mode": "text", "metrics": {"fillers_per_100": 4.0, "prep_s": 2.0}}] * 10
    return old + [{"family": "describe", "mode": "text", "metrics": {"fillers_per_100": 1.0, "prep_s": 1.0}}]


def test_from_the_eleventh_recording_results_carry_the_users_baseline(fake):
    fake.recordings = eleven_recordings()[:10]  # this one is the 10th: still baseline, no comparison
    assert post_recording(TestClient(server.app)).json()["baseline"] is None
    fake.recordings = eleven_recordings()
    body = post_recording(TestClient(server.app)).json()
    assert (body["baseline"]["fillers_per_100"], body["baseline"]["prep_s"]) == (4.0, 2.0)


def stored(n, **extra):
    """A saved recording as the database returns it, metrics already at the current version."""
    return {"id": f"r{n}", "created_at": f"2026-11-{n + 1:02d}T15:00:00+00:00", "prompt_id": "des-t-01",
            "family": "describe", "mode": "text", "metrics_version": server.METRICS_VERSION,
            "metrics": {"prep_s": 2.0, "word_count": 90, "duration_s": 40.0}, **extra}


def test_patterns_endpoint_shows_no_numbers_during_baseline(fake):
    c, auth = TestClient(server.app), {"Authorization": "Bearer user-token"}
    fake.recordings = [stored(n) for n in range(9)]
    body = c.get("/api/patterns", headers=auth).json()
    assert body["ready"] is False and "averages" not in body
    assert [r["n"] for r in body["recordings"]] == list(range(9, 0, -1))  # newest first, numbered from the oldest
    assert all(r["metrics"] is None for r in body["recordings"])
    assert body["recordings"][0]["prompt"] == "Describe a kitchen."
    assert c.get("/api/patterns").status_code == 401


def test_patterns_endpoint_after_baseline(fake):
    fake.prompts = [PROMPT, IMAGE_PROMPT]
    fake.recordings = [stored(n) for n in range(10)] + [stored(10, prompt_id="arg-i-01", family="argue")]
    body = TestClient(server.app).get("/api/patterns", headers={"Authorization": "Bearer user-token"}).json()
    assert body["ready"] and body["averages"]["all"]["prep_s"] == 2.0
    newest = body["recordings"][0]
    assert (newest["n"], newest["prompt"]) == (11, "Cat / Dog")  # an image pair is listed by its two names
    assert newest["metrics"]["duration_s"] == 40.0


def test_older_metrics_versions_are_worked_out_again_from_the_transcription(fake):
    """A row stored before metrics version 4 is shown with today's numbers; nothing is written back."""
    old = stored(0, metrics_version=3, metrics={"prep_s": 99.0}, transcription=NYRA)
    fake.recordings = [old] + [stored(n) for n in range(1, 10)]
    body = TestClient(server.app).get("/api/patterns", headers={"Authorization": "Bearer user-token"}).json()
    first = body["recordings"][-1]
    assert first["n"] == 1 and first["metrics"]["prep_s"] == 1.0  # NYRA's first word starts at 1 s
    assert "pause_length_s" in first["metrics"]
    assert not fake.inserted


def test_only_older_rows_are_recalculated(fake):
    """A current row keeps its stored numbers even if its transcription would give others."""
    current = stored(0, metrics={"prep_s": 99.0}, transcription=NYRA)
    fake.recordings = [current, stored(1, metrics_version=3, transcription=NYRA)] + [stored(n) for n in range(2, 10)]
    body = TestClient(server.app).get("/api/patterns", headers={"Authorization": "Bearer user-token"}).json()
    assert [r["metrics"]["prep_s"] for r in body["recordings"][-2:]] == [1.0, 99.0]  # newest first: #2 recalculated, #1 as stored


def test_an_old_recording_that_cannot_be_recalculated_keeps_its_stored_numbers(fake):
    """One unreadable old transcription doesn't break the page, or fail a recording that was just saved."""
    broken = stored(0, metrics_version=1, metrics={"prep_s": 7.0}, transcription={"verbatim": {"words": "not a list"}})
    fake.recordings = [broken] + [stored(n) for n in range(1, 10)]
    c = TestClient(server.app)
    r = c.get("/api/patterns", headers={"Authorization": "Bearer user-token"})
    assert r.status_code == 200 and r.json()["recordings"][-1]["metrics"]["prep_s"] == 7.0
    sent = post_recording(c)
    assert sent.status_code == 200 and sent.json()["saved"]


def test_results_baseline_carries_filled_share_by_time(fake):
    """The results page's filled share box is compared with the by-time number (decision 30)."""
    fake.recordings = [stored(n, metrics={"filled_share_delay": 0.2, "filled_share_count": 0.9}) for n in range(11)]
    body = post_recording(TestClient(server.app)).json()
    assert body["baseline"]["filled_share_delay"] == 0.2 and "filled_share_count" not in body["baseline"]
    assert 0 <= body["filled_share_delay"] <= 1  # this recording's own number, the one the box shows


def test_results_carry_the_title_row_and_no_averages_during_baseline(fake):
    """Decision 31: '#N' and the prompt for the title row; no averages until the baseline is complete.

    The fake database does not add the recording just sent to what it returns, so fake.recordings
    stands for every recording stored after the save, this one included: here it is the 9th."""
    fake.recordings = [stored(n) for n in range(9)]
    body = post_recording(TestClient(server.app)).json()
    assert (body["n"], body["prompt"], body["averages"]) == (9, "Describe a kitchen.", None)


def test_results_carry_the_same_averages_as_speech_patterns(fake):
    """'Compare to Average' shows the all-time averages the Speech Patterns page shows."""
    fake.recordings = [stored(n, metrics={"speaking_rate_wpm": 100 + n, "pause_length_s": 0.5,
                                          "filled_share_delay": 0.1 * (n % 2)}) for n in range(11)]
    c, auth = TestClient(server.app), {"Authorization": "Bearer user-token"}
    body = post_recording(c).json()
    assert body["averages"] == c.get("/api/patterns", headers=auth).json()["averages"]["all"]
    assert body["averages"]["speaking_rate_wpm"] == 105.0 and body["n"] == 11


def test_an_image_prompt_is_named_by_its_pictures_on_the_results(fake):
    fake.prompts = [IMAGE_PROMPT]
    body = TestClient(server.app).post("/transcribe", content=b"audio", headers={
        "Authorization": "Bearer user-token", "X-Prompt-Id": "arg-i-01", "Content-Type": "audio/webm"}).json()
    assert body["prompt"] == "Cat / Dog"


def test_results_carry_todays_count_so_the_button_can_grey_out_at_the_limit(fake):
    fake.sent_today = 18
    body = post_recording(TestClient(server.app)).json()
    assert (body["today"], body["daily_cap"]) == (19, server.records.DAILY_CAP)  # this recording counted
    body = post_recording(TestClient(server.app)).json()
    assert body["today"] == body["daily_cap"] == 20  # the 20th: the page greys the button out


def test_a_failed_lookup_after_the_save_still_returns_the_results(fake, monkeypatch):
    """Review finding 1: the recording is saved, so the page must not be told it wasn't."""
    calls = []
    async def counted(token):  # the daily-limit check before the save still works
        calls.append(1)
        if len(calls) > 1:
            raise RuntimeError("database hiccup")
        return 0
    monkeypatch.setattr(server, "today_count", counted)
    r = post_recording(TestClient(server.app))
    assert r.status_code == 200 and r.json()["saved"] and r.json()["today"] is None


def test_prompt_names_fall_back_to_picture():
    assert server.prompt_name({"text": "", "stimulus_id": None}, {}) == "Picture"
    assert server.prompt_name({"text": "", "stimulus_id": "s1"}, {}) == "Picture"  # picture not found
    assert server.prompt_name({"text": "", "stimulus_id": "s1"}, {"s1": None}) == "Picture"  # no title
    assert server.prompt_name({"text": "", "stimulus_id": "s1"}, {"s1": "Book | Television"}) == "Book / Television"
