"""Deterministic tests for the signed-in rules in records.py (no network)."""

import random
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import records  # noqa: E402

PROMPTS = [{"id": f"{f[:3]}-{n}", "family": f} for f in records.FAMILIES for n in range(3)]


def test_never_serves_a_seen_prompt():
    seen = [{"prompt_id": p["id"]} for p in PROMPTS if p["id"] != "arg-2"]
    assert records.choose_prompt(PROMPTS, seen, [])["id"] == "arg-2"
    assert records.choose_prompt(PROMPTS, seen + [{"prompt_id": "arg-2"}], []) is None


def test_families_stay_even_and_never_repeat_back_to_back():
    rng = random.Random(1)
    events, recs = [], []
    for _ in range(10):  # the baseline: 2 per family
        p = records.choose_prompt(PROMPTS, events, recs, rng=rng)
        if recs:
            assert p["family"] != recs[-1]["family"]
        events.append({"prompt_id": p["id"]})
        recs.append({"family": p["family"]})
    counts = {f: sum(r["family"] == f for r in recs) for f in records.FAMILIES}
    assert set(counts.values()) == {2}


def test_baseline_is_one_text_and_one_image_where_a_family_has_images():
    prompts = [{"id": f"{f[:3]}-t{n}", "family": f, "mode": "text"} for f in records.FAMILIES for n in range(4)]
    prompts += [{"id": f"{f[:3]}-i{n}", "family": f, "mode": "image"} for f in ("describe", "argue") for n in range(4)]
    for seed in range(20):  # the order within a family is random, so try many runs
        rng = random.Random(seed)
        events, recs = [], []
        for _ in range(records.BASELINE_SIZE):
            p = records.choose_prompt(prompts, events, recs, rng=rng)
            events.append({"prompt_id": p["id"]})
            recs.append({"family": p["family"], "mode": p["mode"]})
        modes = {f: sorted(r["mode"] for r in recs if r["family"] == f) for f in records.FAMILIES}
        assert modes["describe"] == modes["argue"] == ["image", "text"]
        assert modes["narrate"] == modes["invent"] == modes["explain"] == ["text", "text"]


def test_a_skip_during_baseline_keeps_the_mode_still_owed():
    prompts = [{"id": f"des-t{n}", "family": "describe", "mode": "text"} for n in range(3)]
    prompts += [{"id": f"des-i{n}", "family": "describe", "mode": "image"} for n in range(3)]
    recs = [{"family": "describe", "mode": "text"}]  # text is done, so image is owed
    events = [{"prompt_id": "des-t0"}, {"prompt_id": "des-i0"}]  # des-i0 was skipped
    for seed in range(10):
        p = records.choose_prompt(prompts, events, recs, family="describe", rng=random.Random(seed))
        assert p["mode"] == "image" and p["id"] != "des-i0"


def test_skip_stays_in_family_until_it_runs_out():
    events = [{"prompt_id": "des-0"}, {"prompt_id": "des-1"}]
    assert records.choose_prompt(PROMPTS, events, [], family="describe")["id"] == "des-2"
    events.append({"prompt_id": "des-2"})
    p = records.choose_prompt(PROMPTS, events, [], family="describe")
    assert p["family"] != "describe"  # describe has run out: stop serving it


def test_session_slot():
    now = datetime(2026, 11, 22, 12, 0, tzinfo=timezone.utc)
    assert records.session_slot(None, now) == (1, 1)
    recent = {"created_at": "2026-11-22T11:40:00+00:00", "session_no": 3, "position_in_session": 4}
    assert records.session_slot(recent, now) == (3, 5)
    old = {**recent, "created_at": "2026-11-22T11:29:00Z"}
    assert records.session_slot(old, now) == (4, 1)


def test_skipped_before_resets_at_each_recording():
    events = [
        {"prompt_id": "a", "event": "skipped", "created_at": "2026-11-22T10:00:00Z"},
        {"prompt_id": "b", "event": "sent", "created_at": "2026-11-22T10:01:00Z"},
        {"prompt_id": "c", "event": "served", "created_at": "2026-11-22T10:02:00Z"},
        {"prompt_id": "c", "event": "discarded", "created_at": "2026-11-22T10:03:00Z"},
        {"prompt_id": "d", "event": "skipped", "created_at": "2026-11-22T10:04:00Z"},
    ]
    assert records.skipped_before(list(reversed(events))) == ["c", "d"]


def test_day_starts_at_new_york_midnight():
    late = datetime(2026, 11, 22, 3, 0, tzinfo=timezone.utc)  # 10pm on the 21st in New York
    assert records.day_start_utc(late) == "2026-11-21T05:00:00+00:00"


def test_real_recordings_from_test_c_are_usable():
    import json
    folder = Path(__file__).parent.parent.parent / "experiments" / "stt-compare" / "results" / "crisper"
    files = sorted(folder.glob("*.json"))
    if not files:  # the owner's own recordings; kept out of git, so absent on a fresh copy
        import pytest
        pytest.skip("no local test C results")
    for f in files:
        assert records.unusable_reason(json.loads(f.read_text())) is None, f.name


def rec(family, mode, **metrics):
    return {"family": family, "mode": mode, "metrics": metrics}


def ten_baseline_recordings():
    """2 per family; describe and argue get one text and one image."""
    recs = []
    for f in records.FAMILIES:
        second = "image" if f in ("describe", "argue") else "text"
        recs += [rec(f, "text", fillers_per_100=4.0, prep_s=1.0, speaking_rate_wpm=120.0),
                 rec(f, second, fillers_per_100=6.0, prep_s=2.0, speaking_rate_wpm=140.0)]
    return recs


def test_no_patterns_until_the_baseline_is_complete():
    assert records.patterns(ten_baseline_recordings()[:9]) == {"ready": False}
    assert records.baseline_for(ten_baseline_recordings(), "describe") is None  # the 10th shows no numbers


def test_averages_are_all_time_overall_and_by_family():
    recs = ten_baseline_recordings() + [
        rec("describe", "text", prep_s=0.5, speaking_rate_wpm=100.0),
        rec("narrate", "text", prep_s=1.0),  # no speaking rate stored: left out of that average
    ]
    avg = records.patterns(recs)["averages"]
    assert list(avg) == ["all", *records.FAMILIES]
    assert avg["all"]["prep_s"] == 1.375                 # (10 x 1.5 + 0.5 + 1.0) / 12, baseline recordings included
    assert avg["describe"]["speaking_rate_wpm"] == 120.0  # 120, 140 and 100
    assert avg["narrate"]["speaking_rate_wpm"] == 130.0
    assert avg["argue"]["filled_share_delay"] is None     # never stored


def test_trend_is_a_rolling_average_of_change_from_the_baseline():
    later = [rec("describe", "text", prep_s=v) for v in (3.0, 3.0, 3.0, 3.0, 3.0, 0.75)]
    out = records.patterns(ten_baseline_recordings() + later)["trends"]
    everything = out["all"]
    assert [r["n"] for r in everything["recordings"]] == list(range(1, 17))
    assert [r["baseline"] for r in everything["recordings"]] == [True] * 10 + [False] * 6
    prep = everything["metrics"]["prep_s"]
    assert prep["baseline"] == 1.5                       # ten recordings of 1.0 and 2.0
    first, fifteenth, last = prep["points"][0], prep["points"][14], prep["points"][15]
    assert (first["n"], first["value"], first["change"], first["rolling"]) == (1, 1.0, -0.333, -0.333)
    assert fifteenth["rolling"] == 1.0                   # five recordings of 3.0: double the baseline
    assert (last["change"], last["rolling"]) == (-0.5, 0.7)  # (3 + 3 + 3 + 3 + 0.75) / 5 = 2.55, against 1.5
    # one family's tab: only its recordings, against its own two baseline recordings
    describe = out["describe"]
    assert [r["n"] for r in describe["recordings"]] == [1, 2, 11, 12, 13, 14, 15, 16]
    assert sum(r["baseline"] for r in describe["recordings"]) == 2
    assert describe["metrics"]["prep_s"]["points"][2]["rolling"] == 0.333  # (1 + 2 + 3) / 3 = 2.0, against 1.5


def test_no_trend_line_when_the_baseline_average_is_zero_or_missing():
    recs = [rec("describe", "text", filled_share_delay=0.0, prep_s=1.0) for _ in range(10)]
    recs.append(rec("describe", "text", filled_share_delay=0.5, prep_s=1.0))
    metrics = records.patterns(recs)["trends"]["all"]["metrics"]
    assert metrics["filled_share_delay"] == {"baseline": 0.0, "points": []}   # change from zero can't be worked out
    assert metrics["speaking_rate_wpm"] == {"baseline": None, "points": []}   # never stored
    assert len(metrics["prep_s"]["points"]) == 11


def test_results_baseline_is_the_average_of_the_family():
    recs = ten_baseline_recordings() + [rec("argue", "image", fillers_per_100=9.0, prep_s=3.0)]
    base = records.baseline_for(recs, "argue")
    assert (base["fillers_per_100"], base["prep_s"]) == (5.0, 1.5)  # the text and the image baseline recording together
    assert records.baseline_for(recs, "nonesuch")["fillers_per_100"] is None  # no baseline for that family


def test_a_rejected_attempt_does_not_wipe_earlier_skips():
    events = [
        {"prompt_id": "a", "event": "skipped", "created_at": "2026-11-22T10:00:00Z"},
        {"prompt_id": "b", "event": "served", "created_at": "2026-11-22T10:01:00Z"},
        {"prompt_id": "b", "event": "rejected", "created_at": "2026-11-22T10:02:00Z"},
    ]
    assert records.skipped_before(events) == ["a"]  # the re-recorded "b" still knows "a" was skipped before it


def test_a_rejected_prompt_can_be_served_again_until_it_is_recorded_or_skipped():
    prompts = [{"id": "des-0", "family": "describe"}]
    events = [{"prompt_id": "des-0", "event": "served"}, {"prompt_id": "des-0", "event": "rejected"}]
    assert records.choose_prompt(prompts, events, [])["id"] == "des-0"
    for finished in ("sent", "skipped", "discarded"):
        assert records.choose_prompt(prompts, events + [{"prompt_id": "des-0", "event": finished}], []) is None
    assert records.choose_prompt(prompts, events[:1], []) is None  # merely served: used up, as before
