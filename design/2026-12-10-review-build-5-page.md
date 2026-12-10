I found 12 problems. Most claims I checked hold up; a few are wrong or missing a source, and some required pieces are missing.

**What checks out:**
- **Tests:** they pass at 86, as the page says.
- **PR #21:** the claims match its body, the code comments in `supa.py` and the review file: one connection is reused for reads, writes are never retried, and the review found 14 problems with 10 fixed and no way for users' data to mix.
- **Rollback:** the screenshot shows the rollback to PR #18 (5121f00) and the times 12:07–12:08 and 12:08–12:09.
- **Deploy hook:** the hook ran for PR #21's merge (GitHub Actions log, 05:24 UTC).
- **"On Render since Nov. 9":** HANDOFF line 111 backs this up.
- **Token totals:** the totals add up. Counting by message time I get 23.47M and 79K, close to the 23.6M and 80K claimed.
- **Links and images:** PR links #16–#19 and #21 load, the Drive link loads (titled `soundsmarter-90s-ad.mp4`), and both images exist and are real PNGs. I didn't check that the video plays signed out or in the embed.
- **Privacy:** visitor IP addresses are redacted in the logs screenshot. No emails, IP addresses or keys are in the diff text. Neither image has creator metadata.

**Findings**

1. **The token method in the commit message doesn't match the number.** It says "sessions started in this repo folder, from 2026-12-08 16:16:51 UTC". Counting that way gives only about 0.7M tokens. The 23.6M figure only comes out when each message is counted by its own timestamp in that window. The method text should say that.
2. **The secrets claim is too strong.** The page and commit say the only key-like string in git history is the `.env.example` placeholder. Placeholders (`sb_publishable_replace…`, `sb_secret_rep…`, `sk-or-v1-repl…`) also appear in the tests (`test_signed_in.py`, `test_supa_connection.py`) and `db/check_direct_write.py`. The commit message also leaves out the real PostHog key (the page does mention it).
3. **The speed figures don't say how small the sample was.** The page gives "about 2.8 to about 0.6 seconds" with the Network-tab method but doesn't say it's a few clicks each. The PR's Gaps line does. Neither the raw timings nor the result are recorded in the repo. HANDOFF decision 30 still says "The owner times … before and after" with no result.
4. **The rollback times have no time zone.** The 12:07–12:09 times are local time (ET, judging by the Dec. 8 merge times in UTC), but the page doesn't say so.
5. **"2 hours" has no source,** unlike the token figures. AGENTS.md rule 12 asks for one.
6. **"No new spend" isn't checked for Dec. 8–10.** The Nyra balance of $8.49 is from Dec. 8 and wasn't rechecked; PR #20 had the same gap. The Gaps line doesn't mention it.
7. **"Nyra is the only paid service" is too broad.** OpenRouter was paid in Build 3 ($1.77, shown in the cost box). It should say "the only paid service the app calls".
8. **HANDOFF.md wasn't updated.** The header still says "As of 2026-12-08 (Build 4)" and "Where things stand" is dated 2026-11-23. There are no dated notes for the product calls in this PR: PRD final, the video being an ad, the rollback result, auto-deploy left off. AGENTS.md Shipping step 9 asks for these.
9. **The `build-5` tag doesn't exist yet** (AGENTS.md rule 8 and Shipping step 9). The PR doesn't say it comes after the merge.
10. **The Build 5 entry doesn't cover parts of the class template** (`journal/build-05-ship.md`):
    - The video is 90 seconds and an ad, while the brief asks for a "Live Product & 2-Minute Video". The PR flags this.
    - There's no three-item security/cost/reliability pre-mortem naming the files involved.
    - There's no podmate critique.
    - There's no agent spend in dollars.
11. **The rollback screenshot shows Render IDs** (service `srv-dbp28…` and deploy `dep-dc7hag…`). They aren't secrets on their own, but they weren't redacted the way the IP addresses were in the logs image. The secrets check describes searching code and history, not images.
12. **Minor page issues:**
    - The Product Showcase status says "Build 5 live", but PRs #16–#19 are Build 4 work; only #21 is Build 5.
    - The new `.video` CSS lines are indented differently from the rest of the stylesheet.
