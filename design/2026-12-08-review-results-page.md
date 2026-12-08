I found 9 problems. I made no changes. Two are worth fixing before merge: #1 is a real bug and #2 means the tests prove less than the PR says. No secrets turned up in the diff.

**Bugs**

1. **The page can say "not saved" when the recording was saved.** In `prototype/server.py`, `/transcribe` now makes three more database calls *after* it saves the recording: the prompt's name, the averages and today's count. If any of them fails, the server returns an error. The page then shows "Error: …", or if the user has moved on, "Previous response wasn't saved". In fact the recording is stored and counts toward today's limit. There is no test for this.

2. **The tests' fake database never adds the new recording, so the "#N" and "no averages during baseline" checks are misleading.**
   - The fake keeps `fake.recordings` unchanged after the save. With 9 recordings already stored, the test expects `n == 9` and no averages.
   - On the real database the new recording is included, so the server would return `n = 10`, and the averages are already filled in at 10 recordings.
   - The same goes for the 11-recording test: it expects `n == 11`, but live it would be 12.
   - So nothing tests that "#N" matches the number on the Speech Patterns list, and the test "no averages during baseline" passes only because of the fake.

3. **The greyed-out button at the daily limit isn't tested.** The cap test sets 19 recordings today, so `today < daily_cap` and the button stays live. The fake doesn't count the new recording, so nothing runs the case where today reaches the cap. The PR's comment admits the real count differs from the fake. That leaves only the screenshot with made-up data as evidence.

4. **The limit check can miss a recording.** The count is taken from "sent" events. If the recording saves but its "sent" event doesn't (a case the code already allows), the count is one short. The button stays live at the limit and the next try gets a 429 error. This is an edge case and only partly new.

**Paths nobody has tested**

5. **The front end has no automated tests.** That covers the stat row, the definition text (dropping "Average" from Pace and Filled share but keeping it for Pause length), the "Compare to Average" toggle, hiding playback, and hiding the heading. All of it was checked once in a headless browser with made-up data. The owner hasn't tried the final version (the PR's Gaps line says so).

6. **The prompt's name has no tests for its fallbacks.** These are: no picture linked, the picture missing, or the picture having no title (each should show "Picture"). The new code also repeats the naming logic from `/api/patterns` rather than sharing it. If one copy changes and the other doesn't, the two pages will name the same prompt differently, against decision 31 ("the same as the Speech Patterns list").

7. **A recording can be shown in the wrong view.** Whether a recording gets the baseline view is decided before it's sent, from a count that may be out of date. If the user sends #10, moves on, and sends #11 while #10 is still processing, #11 opens in the baseline view with no numbers. This was already the case before this branch, but decision 31 makes "numbers from the 11th" more visible. Not tested.

**Doesn't fully match the Goal line**

8. **There's no way to measure whether the fix worked.** The Goal is fixing "testers didn't understand the numbers". But opening "Compare to Average" or clicking a definition sends no PostHog event (`track(...)`), so the analytics can't show whether testers use the explanations. This matters for Build 4's evaluation.

9. **The server does more work than this needs** (minor). It works out all the averages *and* all the trends for every scope after each recording, but the page only uses the all-time averages. The PR's Gaps line mentions the slowdown but not that most of it isn't needed. The old prompt-type baseline is also still sent and still tested (`test_results_baseline_carries_filled_share_by_time`), though nothing shows it any more. That's acknowledged, but it's dead output.

**Checked and found fine:** decision 31's layout, the button wording, the definition wording, the 640 px width, the 10th recording keeping the baseline view, and HANDOFF decision 19's change note all match. The new title row is excluded from PostHog screen recordings, like the transcript.
