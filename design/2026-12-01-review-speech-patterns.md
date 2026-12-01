I found 11 problems. None is a blocker, and there are no secrets in the diff. `uv run pytest` passes with 69 tests, as the PR body says. I ran it in a way that doesn't create cache files, and the working tree is still clean.

**Findings**

1. **Medium: a bad old recording can show an error after a recording was saved.** In `server.py`, `current_recordings()` recalculates the numbers for every recording stored under an older metrics version, and nothing catches an error there. It also runs inside `/transcribe` after the new row is inserted. So one old transcription that the current `compute()` can't handle breaks the whole Speech Patterns page. It also makes a recording that was saved come back as an error, and the user may record again, which uses another of the 20 daily slots. No test feeds in a version 1 or 2 transcription, or a broken one.

2. **Medium: every page load and every recording re-fetches and recalculates all older rows.** Every prod row today is version 3, so each `/api/patterns` call and each `/transcribe` downloads every old transcription (the large JSON) and recalculates it. That slows the record-then-results step and grows with the size of the account. The PR body doesn't mention it, and it's only listed as an open question in HANDOFF.

3. **Medium: the change on the results page isn't in the PR body.** The "N% filled share" box and its baseline switch from the count version (`filled_share_count`) to the time version (`filled_share_delay`), through `COMPARED` and `fillResults`. That changes a number users already see. It is recorded in HANDOFF decision 30, but the Goal and Verified lines don't mention it.

4. **Medium: no test covers that results-page change.** `baseline_for` with `filled_share_delay` and the server's `baseline` response are untested. The existing results-baseline tests only check `fillers_per_100` and `prep_s`.

5. **Low: the recalculation test doesn't check the filter.** The test fake returns any row that has a transcription and ignores the `metrics_version=neq.4` filter. So the test would still pass if the real query were wrong, for example if it returned no rows or every row.

6. **Low: older recordings now show different numbers from the stored ones.** Recalculating replaces the whole metrics object for version 1–3 rows, so the page and the results-page baseline show today's definitions, not what was stored. Earlier HANDOFF notes say older rows "keep their numbers; no backfill." What's built doesn't contradict the database, but it changes what users see for old recordings. The only flag is under Questions for design.

7. **Low: HANDOFF lists a number that isn't built.** Decision 30 and the Questions entry say metrics version 4 adds "all pauses per 100 words". The code adds `pauses`, `pause_s` and `pause_length_s` instead, and the second review dropped pauses per 100 words.

8. **Low: "N today" and the daily limit count different things.** `/api/patterns` counts recordings saved today. The cap and `/api/me` count `sent` plus `rejected` events. A user can see "18 today" next to a greyed-out "Daily limit reached (20)".

9. **Low: the phone layout also changes the other screens.** The new rule under 520 px (`.wm-logo span { display: none; }`) hides the "SoundSmarter" name on every screen, not just Speech Patterns. This is untested, and the PR's Gaps line covers widths under 520 px.

10. **Low: gaps in edge-case checks.**
    - The exact 0.45 s boundary isn't tested; the test tries 0.4 and 0.5.
    - A metric with only one point would draw a single-point line, which shows nothing.
    - The JavaScript for the chart, the tabs and the checkboxes has no automated test. It was only checked by eye in headless Brave.

11. **Low: README.md and docs/index.html are out of date.** They still describe the old Account page. The PR's Gaps line admits this, but AGENTS rule 10 says to keep the Product Page current, so it is still open before the merge.

The Goal line matches what was built, apart from the unlisted results-page change in finding 3. No table, policy or grant changed, so skipping the access checks is reasonable.
