"""Rules for signed-in users, kept free of network code so they can be tested.

  - which prompt to serve next (never one the user has seen)
  - session number and position within the session
  - which prompts were skipped or discarded just before a recording
  - the daily cap window (midnight to midnight, New York time)

  - whether a transcribed recording is usable at all

Rules come from HANDOFF.md decisions 19-25.
"""

import random
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fillers import words_from_response
from metrics import is_sound

NY = ZoneInfo("America/New_York")
SESSION_GAP = timedelta(minutes=30)  # a new session starts after 30 min with no recording
DAILY_CAP = 20                       # recordings a day per signed-in account
BASELINE_SIZE = 10                   # first 10 recordings: no numbers shown
FAMILIES = ("describe", "narrate", "argue", "invent", "explain")
COUNTS_TOWARD_CAP = ("sent", "rejected")  # each one cost a transcription
SKIP_EVENTS = ("skipped", "discarded")

# Unusable audio, checked after transcription (decisions 21 and 25)
MIN_WORDS = 15                           # fewer spoken words than this can't be measured
MIN_WORDS_PER_S, MAX_WORDS_PER_S = 0.8, 5.0  # outside this, the transcript is implausible
UNUSABLE_MESSAGES = {
    "not_english": "SoundSmarter works in English only, so that recording wasn't analysed. Please record again in English.",
    "too_few_words": "That recording had too few words to analyse. Please record again and keep talking for at least 30 seconds.",
    "implausible_rate": "That recording couldn't be analysed reliably. Please record again.",
}


def unusable_reason(response: dict) -> str | None:
    """Why a transcribed recording can't be used, or None if it can.

    A rejected recording stores no row and shows no numbers. It still cost a
    transcription, so it counts toward the daily cap (a 'rejected' event).
    """
    language = (response.get("language") or "").lower()
    if language and not language.startswith("en"):  # the service detects the language itself
        return "not_english"
    words = [w for w in words_from_response(response) if not is_sound(w.get("word", ""))]
    if len(words) < MIN_WORDS:
        return "too_few_words"
    start, end = words[0].get("start"), words[-1].get("end")
    if start is None or end is None or end <= start:
        return "implausible_rate"
    if not MIN_WORDS_PER_S <= len(words) / (end - start) <= MAX_WORDS_PER_S:
        return "implausible_rate"
    return None


def parse_time(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def day_start_utc(now: datetime | None = None) -> str:
    """Midnight New York time today, as a UTC timestamp string for the database."""
    now = (now or datetime.now(timezone.utc)).astimezone(NY)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight.astimezone(timezone.utc).isoformat()


def seen_prompt_ids(events: list[dict]) -> set[str]:
    """Prompts the user has used up. Any event counts, with one exception.

    A prompt whose recording was rejected as unusable, and which the user has not
    since recorded properly or skipped, is not used up: the user is owed another
    go at it (decision 21), so it can be served again.
    """
    finished = {e["prompt_id"] for e in events if e.get("event") in ("sent",) + SKIP_EVENTS}
    rejected = {e["prompt_id"] for e in events if e.get("event") == "rejected"}
    return {e["prompt_id"] for e in events} - (rejected - finished)


def choose_prompt(prompts: list[dict], events: list[dict], recordings: list[dict],
                  family: str | None = None, rng: random.Random | None = None) -> dict | None:
    """Pick the next prompt, or None if every approved prompt has been seen.

    prompts:    approved prompts (what RLS lets the user read)
    events:     the user's prompt events; any event means "seen" (never served twice)
    recordings: the user's recordings, oldest first (for keeping families even)
    family:     after a skip or discard, stay in this family if it has prompts left

    Baseline (the first BASELINE_SIZE recordings, 2 per family): where a family
    has an image prompt, its two recordings are one text and one image, in
    either order. Otherwise both are text.
    """
    rng = rng or random.Random()
    seen = seen_prompt_ids(events)
    unseen = [p for p in prompts if p["id"] not in seen]
    if not unseen:
        return None

    def pick(fam: str) -> dict:
        pool = [p for p in unseen if p["family"] == fam]
        if len(recordings) < BASELINE_SIZE:
            done = {r.get("mode", "text") for r in recordings if r["family"] == fam}
            has_image = any(p.get("mode", "text") == "image" for p in pool)
            wanted = [m for m in (("text", "image") if has_image else ("text",)) if m not in done]
            narrowed = [p for p in pool if p.get("mode", "text") in wanted]
            pool = narrowed or pool  # nothing left in the wanted mode: any prompt in the family will do
        return rng.choice(pool)

    if family:
        if any(p["family"] == family for p in unseen):
            return pick(family)
        # that family has run out for this user: fall through to the normal rotation

    # Rotate families so counts stay even: the family with the fewest recordings
    # goes next; never the same family twice in a row if another is tied.
    open_families = {p["family"] for p in unseen}  # a family with nothing left stops being served
    done = {f: 0 for f in open_families}
    for r in recordings:
        if r["family"] in done:
            done[r["family"]] += 1
    fewest = min(done.values())
    tied = sorted(f for f, n in done.items() if n == fewest)
    last = recordings[-1]["family"] if recordings else None
    if len(tied) > 1 and last in tied:
        tied.remove(last)
    return pick(rng.choice(tied))


# The numbers compared against a user's own baseline (owner, 2026-11-22)
COMPARED = ("fillers_per_100", "filled_share_delay", "mid_pauses_per_100", "speaking_rate_wpm", "prep_s")


def _average(recordings: list[dict], metric: str) -> tuple[float | None, int]:
    """(average, how many recordings had the number). Rows stored before metrics v2 lack most of them."""
    values = [r["metrics"][metric] for r in recordings if (r.get("metrics") or {}).get(metric) is not None]
    return (round(sum(values) / len(values), 3) if values else None), len(values)


# The five numbers on the Speech Patterns page, in the order shown (HANDOFF decision 30)
PATTERN_METRICS = ("speaking_rate_wpm", "delay_s_per_min", "filled_share_delay", "pause_length_s", "prep_s")
ROLLING = 5  # each trend line is the average of the last 5 recordings


def trend(recordings: list[dict], metric: str) -> dict:
    """One metric's trend line: every recording as change relative to the metric's baseline average.

    recordings: oldest first, each with "n" (its number), "baseline" (True for a baseline
    recording) and metrics. A change of 0.1 means 10% above the baseline average, which
    is how metrics in different units share one chart.
    Each point: the recording's own value, its change, and the rolling change (the average
    of the last ROLLING recordings that have the number, fewer at the start).
    No points when the baseline average is missing or zero: change can't be worked out.
    """
    base, _ = _average([r for r in recordings if r["baseline"]], metric)
    if not base:
        return {"baseline": base, "points": []}
    points, window = [], []
    for r in recordings:
        value = (r.get("metrics") or {}).get(metric)
        if value is None:
            continue
        window = (window + [value])[-ROLLING:]
        points.append({"n": r["n"], "value": value, "change": round(value / base - 1, 3),
                       "rolling": round(sum(window) / len(window) / base - 1, 3)})
    return {"baseline": base, "points": points}


def averages(recordings: list[dict]) -> dict:
    """The all-time average of each Speech Patterns metric: what the page's row and the results' "Compare to Average" show."""
    return {m: _average(recordings, m)[0] for m in PATTERN_METRICS}


def patterns(recordings: list[dict]) -> dict:
    """The Speech Patterns page's averages and trends. Just {"ready": False} until the baseline is complete.

    recordings: the user's recordings, oldest first, each with family and metrics.
    The first BASELINE_SIZE are the baseline. Worked out for all recordings together
    ("all") and for each family, text and image together.
      averages[scope][metric]: the all-time average of each recording's own number
      trends[scope]: {"recordings": [{"n", "baseline"}, ...] in order (the chart's left-to-right positions),
                      "metrics": {metric: trend(...)}}
    """
    if len(recordings) < BASELINE_SIZE:
        return {"ready": False}
    numbered = [{**r, "n": i + 1, "baseline": i < BASELINE_SIZE} for i, r in enumerate(recordings)]
    scopes = {"all": numbered, **{f: [r for r in numbered if r["family"] == f] for f in FAMILIES}}
    return {
        "ready": True,
        "averages": {scope: averages(rs) for scope, rs in scopes.items()},
        "trends": {scope: {"recordings": [{"n": r["n"], "baseline": r["baseline"]} for r in rs],
                           "metrics": {m: trend(rs, m) for m in PATTERN_METRICS}}
                   for scope, rs in scopes.items()},
    }


def baseline_for(recordings: list[dict], family: str) -> dict | None:
    """The user's baseline numbers for one family (text and image together), for the results page.

    None during baseline (the first BASELINE_SIZE recordings show no numbers at all).
    """
    if len(recordings) <= BASELINE_SIZE:
        return None
    mine = [r for r in recordings[:BASELINE_SIZE] if r["family"] == family]
    return {metric: _average(mine, metric)[0] for metric in COMPARED}


def session_slot(last_recording: dict | None, now: datetime) -> tuple[int, int]:
    """(session_no, position_in_session) for a recording made now."""
    if not last_recording:
        return 1, 1
    if now - parse_time(last_recording["created_at"]) < SESSION_GAP:
        return last_recording["session_no"], last_recording["position_in_session"] + 1
    return last_recording["session_no"] + 1, 1


def skipped_before(events: list[dict]) -> list[str]:
    """Prompt ids skipped or discarded since the user's last saved recording.

    A rejected attempt saves nothing, so it doesn't clear the list: the skips made
    before it still belong to the recording that is finally saved.
    """
    out = []
    for e in sorted(events, key=lambda e: e["created_at"]):
        if e["event"] == "sent":
            out = []
        elif e["event"] in SKIP_EVENTS:
            out.append(e["prompt_id"])
    return out
