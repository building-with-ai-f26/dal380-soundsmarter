I found 16 problems with the `docs-build-4-page` branch (PR #20). I made no changes; the checkout and test run left the branch as it was.

**What checks out:** all links and images resolve. The four new images are real PNGs with no location or author metadata. The token arithmetic is right (9.6 + 30.5 + 90 + 74 = 204M), and so are the PR #19 review counts (9 findings, 6 fixed) and the two new PostHog event names. `uv run pytest` gives 78 passed, which matches the page.

**Claims that don't match the repo history or HANDOFF.md**

1. **The landing fix wasn't caused by testing.** The page says testers mistook the sign-up code for their password, and PR #16 fixed it. But PR #16 came out of the Nov 23 weekly review (`design/2026-11-23-weekly-review.md`, S5 and the Nov 22 note about the landing button). It merged at 20:31 ET on Nov 23, before the Build 4 test. Testers after that saw sign-in first. Either the testing happened before Nov 23 evening, which the repo doesn't record, or this cause-and-fix story is wrong.
2. **The success test was rewritten after the fact.** The page now says testers met it by seeing "the Speech Patterns page". That page shipped Dec 1 (PR #18), after the Nov 30 test deadline, so testers would have seen the old Account-page baseline table.
3. **8 testers vs 4.** HANDOFF (Scope, Roadmap row 4) still says "4 users brought to baseline". Nothing in the repo records 8 testers, that they were schoolmates, or that all 8 reached 10 recordings.
4. **HANDOFF.md isn't updated for Build 4.** It's still headed "As of 2026-11-23 (Build 3)". It doesn't record the test results or the call to stop pursuing SoundSmarter as a real product, though AGENTS.md says product calls go in HANDOFF's dated notes.
5. **PR #17 is left out.**
   - The status line lists only PRs #16, #18 and #19, but PR #17 (removing the demo) was also merged in the Build 4 period.
   - The Build 4 entry's fix (1) says "the demo moved to a smaller button", which is no longer true. It doesn't mention that PR #17 later removed the demo, though the new landing caption depends on that.
6. **Build 4's date doesn't match.** The Build Log heading says "Nov. 30, 2026 (submitted late)"; the README says "Build 4, Dec. 8, 2026 (submitted late)".
7. **Build 4 items from HANDOFF go unmentioned.** HANDOFF's Roadmap row 4 also lists a 15-recording accuracy test, account deletion, password reset, email confirmation and consent wording. The Build 4 entry doesn't say these slipped.
8. **The results mockup doesn't match decision 31.** It reads "Record next response"; decision 31 specifies "Record Next Response", capitalised. The caption also says "the live page follows it". Nobody has checked that: PR #19's Gaps say the owner never tried the final version.

**Numbers with no stated method (AGENTS rule 12)**

9. "8 testers… reached 10 recordings without coaching" appears in the Riskiest Assumption section, the User Evidence box and the Build 4 entry. It doesn't say where the count came from (Supabase rows, PostHog, observation).
10. "4 hours" has no method. It also looks low for three PRs plus running 8 testers and watching their replays.
11. "78 unit tests" has no source. It's correct, but PR #19's body says 76, so a reader can't reconcile the two without the review-fix commit.
12. **The spend figures are stale.**
    - "Cumulative Build Spend… $0.51 used" wasn't touched, even though about 80+ tester recordings ran through Nyra. At $0.90 per audio hour that's roughly $0.90 more.
    - "No new spend" was not checked against the wallet balance; PR #20's Gaps admit this.
    - Neither box says the figure is as of Build 3.

**Privacy and images**

13. **Whose transcript is in the results mockup?** `build4-results-design.png` shows a full real transcript ("War is a card game…"), labelled as recording #16 from the Speech Patterns screenshot. If that's a tester's account rather than yours, it publishes a tester's transcript, which session replay is set up to hide.
14. **The PostHog screenshot shows tester details.** `build4-posthog-replay.png` shows each session's country (a US flag), device and OS icons, session IDs and "6/7 minutes ago". It's country-level only, but it isn't needed.
15. **The replay screenshot shows an almost empty page.** It has no averages box and no trends, just the title, button and an empty Latest Responses heading. The caption presents it as a "baseline complete, Speech Patterns page" replay, but it reads as a broken or still-loading page.

**Process**

16. **Release steps aren't done.**
    - The Build 4 entry has no "what's next", which AGENTS rule 10 requires. No earlier entry has one either.
    - There's no `build-4` tag (only build-1 to build-3), and the README dropped its tag reference.

Findings 1–3 decide whether the Build 4 story itself is accurate, so they need your answer before anything else is fixed.
