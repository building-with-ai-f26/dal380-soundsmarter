# SoundSmarter — Handoff

*As of 2026-12-10 (Build 5; see the Build 5 note under Scope) · living document · first written 2026-11-05*

## Context

SoundSmarter is an app that records 30–60 seconds of spontaneous speech, analyzes it, and returns measured metrics.

**Where things stand (2026-11-23).** Build 3 is live at https://soundsmarter-demo.onrender.com/: accounts with consent, 206 prompts in five prompt types, Send or Discard, unusable-audio rejection, stored metrics (version 3), and a 10-recording baseline with a baseline table. The current decisions are 12–29 under **Decisions made**, the dated note under the **Roadmap**, and the open items under **Questions for design**. The Product Page (`docs/index.html`) carries the current PRD; `SECURITY.md` carries the Build 3 security audit.

**How to read the older sections.** Target user, Problem, Before / after, The finished loop, Pipeline, Metrics spec, Session record and Technical choices were written on 2026-11-05, before any code existed. They are kept as the original design. Where a later dated note or numbered decision differs, the later one wins. The recommendation, acoustic features and AI-written feedback described there have not been built.

This file began as the handoff for the coding agent implementing build 1. It fixes the product decisions, defines the metrics, and names the technical choices with their trade-offs. Items under **Decisions made** are settled. Items under **Open questions** are not — ask rather than pick. Provenance is marked throughout: what the product owner stated vs. what was proposed in design discussion and not yet confirmed.

**How this file is maintained.** This is the single source of truth; git history holds every version. Product decisions are made in design review and by the owner. The coding agent merges approved changes, builds, and never changes product decisions on its own. Anything it needs decided goes under **Questions for design** at the end.

## Scope (current, 2026-11-23)

*Owner, 2026-11-23. Brings this file in line with the PRD on the Product Page (`docs/index.html`, design-review copy merged in PR #11). Where an older section of this file differs, this section wins.*

- **What it is** (owner's words, 2026-11-23): SoundSmarter is an app that listens to human speech and provides a metric analysis of speech patterns given specific prompt types. It measures fillers and pauses across five prompt types, sets a personal baseline, and tracks each new recording against it.
- **Measuring, not changing** (owner, 2026-11-23): "the scope is not changing user behavior. its measuring user behavior, including changes." The app shows the data and does not claim a change; what a user reads into a trend is up to them. "A pause should replace a filler" and "Pause instead of 'like'" are both out of scope. *(The same day, at the owner's direction, the idea was taken out of six places in the sections written on 2026-11-05: the Target user comparison, the Before / after row for fillers, the Metrics spec note on the ratio, the sample `focus` and `recommendation` in the session-record example, and the Ideas considered row. Git history holds the old wording.)*
- **Target user:** speakers who want to develop awareness of their spontaneous speech patterns through metric analysis. Not for language learners.
- **Non-goals:** a recommendation based on the metrics; grammar correction, vocabulary and pronunciation; clinical or diagnostic use; languages other than English.
- **Still in scope, no build assigned:** acoustic analysis (pitch, loudness, tone: decision 3); audio prompts; telling a filler use of a word from an ordinary one.
- **To build next** (owner, 2026-11-23; each is under Questions for design): a definitions page; account deletion (Build 4). Built on branch `review-followups`, not yet live: filled share on the results page; the baseline compared by prompt type; the "Next Recording" button after Send; the landing button leading to sign-in.
- **Accuracy:** um and uh counts were re-checked on 2026-11-23 with the app's own settings (no forced language) on the four test C recordings: the same counts as test C, 18 of 18 on the three normal recordings, and English detected on all four (`experiments/stt-compare/RESULTS.md`). One speaker; phone recordings converted to WAV, not the browser's. Pauses, filled share, repairs and rates are not yet checked against a hand count. A test on 15 hand-counted recordings is planned (`experiments/stt-compare/hand-count/`) and will replace test C.
- **What defines a speech pattern** (owner, 2026-11-23, from the research): three groups, tracked separately. **Delays**: pauses and fillers. A filler with a pause, a pause with a filler, filler + pause + filler, or pause + filler + pause is one single Delay. **Other disfluencies**: repeated words, cut-offs and the like. **Word usages**: quotatives, discourse markers and similar. "uh um" back to back is two fillers and one Delay. The same word repeated ("I I I went") is a single repair with a single length, not individual repeats. The results build-out (Build 4) is built on this. It differs from metrics version 3, where back-to-back fillers count as two (decision 26); the count changes when the build-out is built, as a new metrics version.
- **Riskiest assumption** (owner, confirmed 2026-11-23): that people will complete 10 responses to provide a baseline. The worry is getting real test data before user fatigue sets in.
- **Build 4 test** (owner, 2026-11-23): 4 users brought to baseline without coaching, due 2026-11-30 noon. Also due then: account deletion, password reset, email confirmation and the consent wording. Until then testers need a sign-up code the owner assigns in person, so these are not a concern for this week. *(Result, owner, 2026-12-08: 8 schoolmates outside the class, each given a sign-up code and told to create an account and record to the baseline, reached it without coaching (counted in Supabase, confirmed in PostHog). Where they struggled: the sign-up code taken for a password (the first testers, on 2026-11-22, before PR #16); the numbers on the Account page and the results page. Fixes: PR #16, PR #18 (decision 30), PR #19 (decision 31). Owner's conclusion: ten recordings before any number is a chore and the prompts aren't engaging, so SoundSmarter will not be pursued as a real product beyond the class. Did not ship in Build 4: the accuracy test, account deletion (moved to Build 5), password reset, email confirmation, the consent wording.)* *(Build 5, owner, 2026-12-08 to 12-10: the video is a 90-second animated ad made with Claude, not a walkthrough of the live app; rollback to PR #18 and back, each live in under a minute; Render auto-deploy left off, since deploys come from the deploy hook; PR #21 reuses one Supabase connection for reads, and the prompt request went from about 2.8 s to about 0.6 s by the owner's browser timing; account deletion left out of Build 5; the PRD is final.)*
- *(Retired 2026-11-30: the demo version was removed, decision 15a.)* **Demo visitors** (owner, 2026-11-23): no unusable-audio or language checks for them; if they send bad audio they get no use from it. The demo code, the shared daily limit, the 2 MB limit and the prepaid wallet are what protect the bill. The unresearched reference facts are removed from the analysis screen.

## Target user

Build 1 targets young professionals, fluent English speakers, who speak under pressure: conversations with executives, interviews, presentations, moments when nerves show up as fillers and rushed starts. It is not for language learners.

- **Testers for build 1:** the owner and test user 1 (a young professional who gives presentations and gets nervous speaking).
- Filler words and prep time are the starting focus.

- Grammar correction and pronunciation/accent scoring are out of scope. Those features pull toward the ESL market (ELSA, Speak) and change the prompts, the feedback tone, and the technical stack.
- Nearest native-speaker comparables are public-speaking coaches like Yoodli and Orai. SoundSmarter's intended difference: short daily spontaneous reps, filled share (the share of delays that are filled) as the core metric, trend tracking, and acoustic "music of speech" feedback that goes beyond transcript analysis. *(Changed 2026-11-23 by the owner: was "filler-to-pause substitution as the core metric". Telling users to replace a filler with a pause is out of scope.)*
- Objective mapping (dinner party vs. office vs. classroom) is deferred. Build 1 treats every user the same.

## Problem

Speakers rarely get measured feedback on how they speak, so they can't track improvement.

- Starting metrics: filler words, pauses, and prep time.
- The research behind speech metrics is still developing. Metrics will be added or revised as it does.

## Before / after

Sustained use should move a user from unaware to self-correcting on a handful of specific behaviors.

| Behavior | Before | After |
| --- | --- | --- |
| Crutch word | Doesn't know they have one | Knows the word and its rate; watches it fall across sessions |
| Fillers | Fills every gap with um / like / you know | Knows their filled share: how many of their delays are filled and how many are left silent, and how that moves across sessions |
| Pace | Rushes, especially the first sentence | Speaking rate inside a conversational band; slows by pausing, not by dragging |
| Starting | Talks immediately, usually "so, um…" | Takes a beat; prep time is visible and treated as normal |
| Delivery | Monotone or trailing off, unaware of either | Hears where volume dropped or pitch flattened, on specific words |
| Feedback loop | None | One recommendation per recording, carried into the next prompt; a trend line per metric |

## Roadmap (Builds 1–5)

Each build is due Monday at noon, New York time.

| Build | Class asks for | SoundSmarter |
| --- | --- | --- |
| **1 · Nov 9** — Intent + throwaway prototype | PRD v1, one local interaction | Prompt (fixed bank of 5) → record → transcribe (fillers kept) → filler count. Disposable is fine. |
| **2 · Nov 16** — Plan + smallest real local version + PostHog | Riskiest part, architecture, budget | Real stack (web + Python + SQLite); session records persisted; speaking rate + prep time (moved from build 1); pauses + filler-to-pause ratio; LLM classification of lexical fillers; PostHog installed. Start collecting and hand-labeling 10–15 recordings (owner + pod member) for build 4 evals. Tests the top risk: filler detection accuracy. |
| **3 · Nov 23** — Build the core in small changes | The core product | Accounts with consent; stored records on Supabase; the prompt engine (206 prompts, five prompt types, text and image); Send or Discard; unusable-audio rejection; the full metric set; a 10-recording baseline and a baseline table. Security audit. |
| **4 · Nov 30** — Test: domain evals or user replays | Evidence it works | Test build: 4 users brought to baseline without coaching (owner, 2026-11-23). Accuracy test: 15 hand-counted recordings against the app's numbers, sent with the app's settings. Results build-out. Account deletion, password reset, email confirmation, consent wording. |
| **5 · Dec 7** — Ship | Live URL + 2-minute video | To be set after Build 4. (The live URL has existed since Nov 9.) |

*Changed 2026-11-23 by the owner (design review for the Build 3 Product Page, `docs/index.html`):*
- **Build 3 as shipped** is accounts, stored records, the prompt engine and the baseline (decisions 12–29), not the Build 3 row above. Acoustic features and the per-recording recommendation are put off; no build is assigned to them.
- **Riskiest assumption** is now baseline completion: that a speaker will record 10 responses before seeing a number. Test: count the accounts that reach 10 recordings. Not yet tested. Accurate detection is carried from Build 2: pause and filled-share numbers have not been checked against a hand count.
- **Need state:** speakers who say "um" and "uh" or pause when speaking off-the-cuff don't know how often they do it, or how it shifts with what they are asked to talk about. One recording can't show a pattern.
- **Success test:** a signed-in user completes the 10 baseline recordings without help and sees the baseline table.
- **New non-goals:** clinical or diagnostic use; languages other than English.
- **Reconciled 2026-11-23 by the owner:** the target user is the Product Page's ("speakers who want to develop awareness of their spontaneous speech patterns", PRD 2026-11-16). **Target user** below is the original and no longer applies. See **Scope**.

*Changed 2026-11-23 by the owner (after the weekly review of 2026-11-23, kept on the owner's machine, not in the repo):* rows 3, 4 and 5 of the table above were rewritten. Row 3 was "Acoustic features (pitch, loudness); one recommendation per recording carried into the next prompt; trends within prompt type". Row 4 was "Evals: hand-labeled recordings (collected from build 2) vs. app counts for fillers and pauses; tester sessions". Row 5 was "Cloud deploy; crutch word and vocabulary features if time allows".

### Build 1 detail (due Nov 9)

A throwaway prototype: the smallest working interaction.

0. **Intro screen.** Before Start, show (owner-written, verbatim): "SoundSmarter listens to you talk!" then: 1. Click Start. A prompt appears and recording begins right away. 2. Start answering immediately, in a natural, full voice. 3. Be specific with your answers. It helps the quality of feedback! 4. You can stop after 30 seconds, or keep going until the 60-second limit. Do not tell the user that fillers are counted.
1. **Prompt.** Show one prompt from a fixed bank of 5 (hard-coded; owner-written, listed below). If the user doesn't like it, they can skip to the next prompt in the bank (cycling back to the first after the fifth). Skipping discards the current recording and starts a fresh one with the new prompt.
2. **Record.** Recording starts at prompt reveal. Stop is greyed out (no countdown label) until 30 s, then the user can stop; hard stop at 60 s. Skip works at any time.
3. **Transcribe.** Deepgram (Nova-2, English) with `filler_words=true` and word-level timestamps. Build 1 is built to Deepgram.
4. **Show the filler count:** "uh" and "um" only, as detected by Deepgram, as a total plus a breakdown (e.g. "um ×4, uh ×2").

**Build 1 prompt bank** (owner-written or owner-approved, 2026-11-05, revised 2026-11-09; use verbatim; mix of two- and three-beat is fine for build 1; shown in random order):

1. Which social media platform do you like most, and why? Which do you like the least?
2. Tell me about the best Halloween costume you ever wore. What did you dress as most recently?
3. What would you do on your ideal day off? It could even be your birthday if you want to have a party.
4. Who was your first favorite musician or band? What did you love about them? Who are you listening to these days?
5. What do you remember about meeting your oldest friend for the first time? What do you remember from the last time you spent time with them?
6. What TV or movie character would your friends say you most closely resemble? If you could choose one TV or movie character to hang out with, who would it be?
7. If Olympic medals were given out for anything, what 'sport' would you medal in? Eating pizza? Making up funny lyrics to popular songs? Building with AI? What actual Olympic sport would you want to compete in?
8. What’s the farthest from home you’ve ever been? What do you remember most clearly about the first day there?
9. Describe the house or apartment you grew up in. If you could walk through it right now, which room would you go to first, and why that one?
10. If you had to live in one season for the rest of your life, which one? What would you miss most from the other three?
11. Explain something you’re weirdly good at: a party trick, a shortcut, a household fix. How did you get good at it, and how would you teach it?
12. Describe a tradition your family or friends have that would sound strange to an outsider. How did it start?

*Changed 2026-11-09 by the owner:* shared online demo pulled forward from build 5 for the Nov 10 demo: invite-code links, 3 recordings per code, 30 recordings per day across all codes, "N responses left" shown. Prompt bank grown from 5 to 12 and shown in random order (5 → 12: 3 owner-written, 5 proposed in Claude Cowork and owner-approved). Dropped "If you could learn any skill overnight…": hard to answer, lacks specificity. Live at https://soundsmarter-demo.onrender.com/ (Render free tier; ~30 s cold start).

*Changed 2026-11-08 by the owner:* added the intro screen and 30 s minimum after test user 1 didn't know what to do on the first screen. Target user broadened from MBA students to young professionals; test user 1 replaces the pod member.

*Changed 2026-11-07 by the owner:* build 1 counts only "uh" and "um" as detected by Deepgram. Deepgram also flags yes/no sounds (mhmm, mm-mm, uh-uh, uh-huh, nuh-uh); these are not counted. Nothing else (no "er", "like", "you know"); scope follows what the tool reliably does.

*Changed 2026-11-05 by the owner:* speaking rate and prep time moved to build 2 to keep build 1 focused on the riskiest assumption, filler detection.

**Prep time** (build 2) = prompt reveal → first spoken word, measured after the fact from the transcript's first word timestamp. Shown neutrally ("you took 1.4 s"), never as a score.

Not in build 1: speaking rate, prep time, prompt generation (beyond the fixed bank), acoustic features, LLM classification of lexical fillers, the recommendation, trends, persistence across sessions, the iterate loop.

## Build 2 front end (shipped design, 2026-11-15)

Decided by the owner in design review, 2026-11-15. Reference implementation: `design/mockups/2026-11-15-frontend-mockup.html` (static; the dark state-switcher bar at the bottom and the click-to-scrub recording bar are mockup chrome and do not ship). Five pages, desktop-first; a mobile pass comes later. All quoted user-facing copy is owner-written; use verbatim.

**Visual system.** Paper `#fdfcfa`, ink `#222`, purple `#4a2a7d` (flat accent: numbers, primary buttons, fill bar — never a gradient), yellow `#ffd21e` (marks fillers), maya blue `#73c2fb` (marks silent pauses; value boxes). Type: Archivo Narrow 700 (Google Fonts), fallback "Helvetica Neue", Arial. On every page after the landing, a 6 px rule under the header: left half yellow, right half blue. Logo assets: `design/logo/` (SVG plus 1024 and 512 PNG).

1. **Landing.** Large logo, then "SoundSmarter", then "A self-improvement tool that listens to you speak and helps you communicate your thoughts more fluidly and confidently." Purple OK button. No header chrome on this page. *(Changed 2026-11-23 by the owner: the app tracks metrics and does not promise improvement. The line is now "A tool that listens to you speak and tracks your speech metrics.")*
2. **Start.** Headline "Record A Response". Instruction on two lines: "A prompt will appear and recording will begin." / "At least 30 seconds of audio are needed." Purple START button, centered, enlarged.
3. **Record.** Prompt large. Soft fill bar represents 0–60 s, no numerals; thin purple tick at the 30 s mark; at 30 s a blue check appears above the tick and Stop becomes enabled; Skip works at any time; hard stop at 60 s advances to Analyze.
4. **Analyze.** Button top-center, greyed: "Analyzing (n)" counting down from 10, flipping to purple "Results" when analysis returns — the countdown number shows immediately, and the flip follows actual completion, sooner or later than the 10. Below, three reference lines: "Most common filler words:" with the list on the next line in yellow boxes (um, uh, like, you know, so, I mean, actually, basically, kind of, sort of, right, well, okay, just, literally); "Average filler words per 100 spoken words:" with **2.6** in a blue box (Bortfeld et al. 2001, conversational task); "Average prep time (pause before beginning to speak):" with **1.5 seconds** in a blue box. On-page note: "Filler word list and prep time average are placeholders, not yet research-sourced." *(Changed 2026-11-23 by the owner: the three reference lines and the placeholder note are removed. Signed-in users get no countdown; see Questions for design, "After Send".)*
5. **Results.** Left: light-grey card with purple border — filler count in purple beside "Fillers", under it yellow boxes "N Ums" / "N Uh" (plural only when the count is greater than 1). To the right, vertically centered against the card: blue boxes "N fillers per 100 words" and "N seconds prep time". Then Playback (button plus progress bar), then "Transcription (N words)" with fillers highlighted yellow and silent pauses as blue duration chips, legend beneath. Bottom: purple button "Record Next Response (N left)" — the invite-code responses-left count lives here now.

Cut from the build 2 results page by the owner, 2026-11-15: the recommendation line, the fillers-by-recording trend chart, the standalone responses-left line, and pauses, filler-to-pause ratio, hitches and words per minute as displayed numbers. The metrics spec still computes and stores all metrics; this list only governs what build 2 displays.

*Build details, owner, 2026-11-15:*
- **Silent pause** = a gap of **450 ms** or more between words. Blue chips may appear after most sentences; that's intended, as each speaker's baseline (disfluency is personal).
- **Word count** ("Transcription (N words)") includes fillers. **Fillers per 100 words** = fillers ÷ non-filler words × 100.
- **Prep time** = prompt reveal → first sound, a filler included.
- If the 10 s countdown runs out before results are ready, the button reads **"Analyzing...(a bit longer)"**. In testing, results usually arrive in about 2–10 s.
- **Plurals:** plural unless the count is exactly 1, so "0 Ums", "1 Uh", "3 Ums".
- Desktop-first, but kept usable on phones.
- **Invite codes:** no per-code recording limit. One code can be reused by tester after tester; the daily cap across all codes still protects the bill (`TAKES_PER_CODE` unset or 0; `DAILY_CAP`, default 30). So the next-response button has no "(N left)" unless a per-code limit is set.
- Playback plays the recording from the browser's memory; audio isn't uploaded anywhere but the speech service.

**Placeholders needing research** (owner-acknowledged): the most-common-fillers list is the lexical-filler lexicon plus common additions, unranked and unsourced; the 1.5 s prep-time average is invented. A primary-source pass (recent disfluency research, common fillers, disfluency-rate change over the last 30 years) is planned; 2.6 per 100 words is already sourced.

## The finished loop (complete by build 3)

The product is the loop and nothing else: **prompt → record → listen → analyze → metrics → recommendation → iterate.**

1. **Prompt.** Show one prompt with structure built in — three beats, e.g. "Tell me about your last weekend: where you were, one thing that happened, how you felt about it." Each prompt is tagged by type (narrative, opinion, explanation). If the previous recording produced a recommendation, the prompt states it as this recording's focus.
2. **Record.** Recording starts when the prompt is revealed. The clock starts at the first detected word. Progress is a soft fill bar with no numerals; hard stop at 60 s; the user may stop early.
3. **Listen.** Play the recording back. The user hears themselves before seeing numbers. *(Changed 2026-11-15 by the owner: playback lives on the results screen, above the transcription; the analysis wait shows reference facts instead. Hearing the recording before seeing numbers is no longer guaranteed.)*
4. **Analyze.** Speech-to-text with disfluencies preserved and word-level timestamps, in parallel with acoustic feature extraction from the raw audio. Align the two on timestamps.
5. **Metrics.** Compute the Metrics spec deterministically in code. Show per-recording values and the trend across prior recordings of the same prompt type.
6. **Recommendation.** One LLM call sees the transcript, the per-phrase feature table, and the metrics; it returns filler classifications, two or three vocabulary suggestions, delivery notes tied to specific words, and exactly one recommendation.
7. **Iterate.** Persist the session record. The next prompt carries the recommendation as its focus.

Not in the finished loop: objective mapping / onboarding by use case, grammar, pronunciation scoring, mid-recording prompts, LLM-generated follow-up questions, multi-user accounts (unless the demo requires them).

## Pipeline

Two parallel passes over the audio — transcript and acoustics — aligned on timestamps, with deterministic metrics in code and the LLM narrating on top.

```
audio → [ speech-to-text ∥ acoustic features ] → align → metrics (code) → LLM → session record → next prompt → (loop)
```

```mermaid
flowchart LR
    A["Audio<br/>recorded from prompt reveal"] --> S["Speech-to-text<br/>disfluencies kept, word timestamps"]
    A --> F["Acoustic features<br/>F0, RMS envelope, silences"]
    S --> AL["Align on word timestamps<br/>per-phrase feature table"]
    F --> AL
    AL --> M["Metrics in code<br/>deterministic, never from the LLM"]
    M -->|transcript + table + metrics| L["LLM narrates<br/>classifies fillers, vocab, one recommendation"]
    L --> R["Session record<br/>one JSON per recording; trends read it"]
    R --> N["Next prompt<br/>carries the recommendation"]
    N -->|next recording| A
```

The transcript and the acoustic pass never see each other until alignment. Everything numeric is computed before the LLM is called. The loop closes when the next prompt carries the recommendation.

## Metrics spec

Every number comes from code, never from the LLM. All rates are normalized to speaking time; trend comparisons are made only within prompt type; acoustic measures are reported relative to the user's own prior recordings, never as absolutes.

| Metric | Definition | Notes |
| --- | --- | --- |
| Prep time (ms) | Prompt reveal → first word onset | Stored and shown, framed neutrally. Never a penalty. |
| Speaking rate (WPM) | Words ÷ time from first word to end, pauses included | A band, not a floor. Commonly cited conversational range is roughly 140–160 WPM; treat as a starting default. |
| Articulation rate (WPM) | Words ÷ voiced time, pauses excluded | Ratio to speaking rate shows whether a slowdown came from pausing (intended) or dragging syllables. |
| Rate over time | Speaking rate in sliding windows (suggest 5 s) | Catches rushing, especially at the start. |
| Filler count / rate | Vocalized (um, uh, er) + lexical (like, you know, sort of, kind of, basically, actually, right?) per minute of speaking time | Vocalized fillers come from the STT disfluency flag. Lexical fillers are real words and need context classification by the LLM ("I like jazz" vs. "it was, like, fine"). |
| Top words | Most frequent words per recording, stopwords excluded | Feeds crutch-word detection and vocabulary suggestions. |
| Crutch word | The non-content word that recurs most across sessions | Computed per recording; surfaced as "your crutch" only once stable across N recordings (suggest N = 5). One recording is noise. |
| Pauses | Count, mean, max duration of silences ≥ threshold (suggest 300 ms, tunable) | Split by position: boundary (between clauses or thoughts) vs. hesitation (mid-clause). Position comes from word timestamps plus clause boundaries in the transcript. |
| Filler-to-pause ratio | Fillers ÷ (fillers + hesitation pauses) | Headline metric. Built as filled share (decision 26): the share of delays that are filled. |
| Hitches | Restarts, repeated words ("I— I went"), false starts | From the disfluency transcript, not the audio. |
| Pitch | F0 mean, range, variability per phrase; terminal-rise flag on declaratives (uptalk) | Relative to the user's baseline. Range is personal. |
| Loudness | RMS energy envelope; trailing-off at phrase ends; dynamic range | Relative within the recording. Mic and room make absolute dB meaningless. |
| Ended cleanly | Stopped early vs. hit cutoff; landed vs. trailed off | From end-of-recording energy and the transcript's last clause. |

## Session record

One JSON object per recording is the contract between every part of the app: the recorder writes timing and audio, the analysis pipeline writes transcript, acoustic features, and metrics, the LLM writes analysis, and the UI and trend charts only read. Shape is a proposal; field names are the agent's to settle.

```json
{
  "session_id": "uuid",
  "user_id": "string",
  "created_at": "ISO-8601",
  "prompt": {
    "id": "p_017",
    "type": "narrative | opinion | explanation",
    "text": "Tell me about your last weekend: ...",
    "focus": null
  },
  "timing": {
    "reveal_ms": 0,
    "first_word_ms": 1420,
    "end_ms": 38900,
    "stopped_early": true,
    "prep_ms": 1420
  },
  "audio": { "uri": "...", "sample_rate": 16000, "duration_ms": 38900 },
  "transcript": {
    "provider": "deepgram | assemblyai",
    "text": "so, um, last weekend ...",
    "words": [
      { "w": "so", "start_ms": 1420, "end_ms": 1610, "conf": 0.98, "filler": "lexical" },
      { "w": "um", "start_ms": 1700, "end_ms": 2050, "conf": 0.91, "filler": "vocalized" },
      { "w": "last", "start_ms": 2400, "end_ms": 2600, "conf": 0.99, "filler": null }
    ]
  },
  "acoustic": {
    "frame_ms": 10,
    "f0_hz": ["...per frame, null when unvoiced"],
    "rms": ["...per frame"],
    "phrases": [
      {
        "start_ms": 1420, "end_ms": 6800,
        "wpm": 172, "f0_mean": 118, "f0_range": 41, "rms_mean": 0.21,
        "pause_before_ms": 0, "terminal_rise": false
      }
    ]
  },
  "metrics": {
    "prep_ms": 1420,
    "speaking_wpm": 148,
    "articulation_wpm": 171,
    "wpm_windows": [172, 160, 141, 133, 139, 150, 146],
    "fillers": { "vocalized": 4, "lexical": 6, "per_min": 16.0 },
    "top_words": [["like", 5], ["weekend", 3]],
    "pauses": { "count": 7, "mean_ms": 480, "max_ms": 1100, "boundary": 4, "hesitation": 3 },
    "filler_to_pause": 0.77,
    "hitches": 2,
    "pitch": { "f0_mean": 121, "f0_range": 58, "terminal_rises": 2 },
    "loudness": { "dynamic_range": 0.34, "trailing_off": 3 },
    "ended_cleanly": true
  },
  "analysis": {
    "model": "...",
    "crutch_candidates": ["like"],
    "vocab_suggestions": [ { "said": "really good", "try": "memorable" } ],
    "delivery_notes": [
      { "word_index": 41, "note": "Volume dropped and rate rose through 'and then we tried the'." }
    ],
    "recommendation": null
  }
}
```

The `filler` field on each word is written by the LLM classification step, not by the STT, so the transcript can be re-classified without re-transcribing. Trend charts read `metrics` only.

## Technical choices

Each option lists what it buys and what it costs. **Lean** is the suggested starting point, not a decision.

### Speech-to-text

*Changed 2026-11-15 by the owner:* speech-to-text moves to **[CrisperWhisper 2.0](https://github.com/nyrahealth/CrisperWhisper)** (verbatim mode, word timestamps) from Build 2, called through Nyra's hosted API ([docs](https://docs.nyra-labs.com/quickstart); $0.90 per audio hour; prepaid wallet), not self-hosted. The owner tried the online demo and it caught every filler. Test C (Deepgram Nova-2 vs. CrisperWhisper 2.0 vs. ElevenLabs Scribe v3, against hand counts) runs as evidence, not as the deciding test. Open: commercial terms of the API, and Deepgram's future role (see Questions for design).

*Test C results, 2026-11-15* (4 phone recordings, one speaker; details in `experiments/stt-compare/RESULTS.md`):
- On the three normal recordings (18 hand-counted fillers): Deepgram Nova-2 caught 13 (72%); CrisperWhisper 2.0 and Scribe v3 caught all 18.
- Deepgram dropped the opening filler on a phone recording too, so the leading-filler problem is the Deepgram model, not the browser. Its first-word time was 2 s late (4.00 s vs. 2.00 s), which would have overstated prep time.
- No service tells a filler "um" from "um" said as a word ("an um"); CrisperWhisper also invented one filler ("clear M sound" → "[UM] sound"). Handle with the AI classification step (owner: AI for classification is fine). Rare in normal speech.
- CrisperWhisper's per-token labels (repetition, cut-off, correction) worked, which supplies the Hitches metric directly.
- Scribe v3 tied CrisperWhisper on counts and has a commercial license; CrisperWhisper stays the pick for its labels and timing accuracy. Scribe is the fallback candidate.

**Deepgram, Nova family, `filler_words=true`** — [docs](https://developers.deepgram.com/docs/filler-words)
- Upsides: one flag; word timestamps standard; fast. Documented token set: uh, um, mhmm, mm-mm, uh-uh, uh-huh, nuh-uh.
- Downsides: English only. Only those 7 tokens — "like", "you know" still need classification. Deepgram's own pages disagree on which models support it (Nova-3 vs. Flux); test on the exact model.
- Lean: **try first.**

**AssemblyAI, `disfluencies: true`** — [docs](https://assemblyai.com/docs/sdk-references/js/pre-recorded-audio)
- Upsides: comparable; recent timestamp-accuracy work on Universal-3 Pro.
- Downsides: word timestamps are opt-in in the current SDK (`timestamps=True`) at a small latency cost. Their README says parameter names have changed — fetch [llms.txt](https://assemblyai.com/docs/llms.txt) before writing code.
- Lean: alternate.

**OpenAI Whisper API**
- Upsides: cheap, familiar.
- Downsides: strips um/uh by default; prompting to keep them is unreliable; word timestamps are a separate option. Undermines the defining feature.
- Lean: no.

**[CrisperWhisper](https://github.com/nyrahealth/CrisperWhisper) (open source)**
- Upsides: verbatim mode built for disfluencies; word timestamps; self-hosted, no per-call cost.
- Downsides: needs a GPU and ops. More setup than build 1 wants.
- Lean: if cost or privacy matters later.

### Acoustic features

**parselmouth (Praat bindings, Python)**
- Upsides: phonetics-research standard for F0 and intensity; robust pitch tracking.
- Downsides: Praat semantics have a learning curve.
- Lean: **use for F0 and intensity.**

**librosa**
- Upsides: easy; `pyin` for F0, RMS envelope, windowing.
- Downsides: `pyin` is slow; pitch less precise than Praat.
- Lean: fine for RMS and windows.

**openSMILE / eGeMAPS feature set**
- Upsides: 88 curated paralinguistic features — someone already picked what matters.
- Downsides: hard to explain to a user; overkill for build 1.
- Lean: later.

### Pause detection

**Gaps between STT word timestamps**
- Upsides: no extra dependency; already aligned to words.
- Downsides: timestamp error is tens of ms; fine at a 300 ms threshold, not below.
- Lean: **first.**

**VAD (silero-vad, webrtcvad) on the audio**
- Upsides: independent of STT; catches breaths and noise.
- Downsides: extra dependency; needs its own alignment.
- Lean: if word gaps prove noisy.

### LLM role

**One structured call** — transcript + feature table + metrics → JSON (filler classification, vocab, delivery notes, one recommendation)
- Upsides: one round trip; one prompt to tune; cheap.
- Downsides: classification and coaching share a prompt; it gets long.
- Lean: **start here.**

**Two calls** — classify fillers, then coach
- Upsides: cleaner classification; reusable.
- Downsides: double latency and cost.
- Lean: only if classification quality suffers.

### Audio-native LLM (model listens to the clip directly)

- Upsides: tone commentary with zero feature engineering; demos well.
- Downsides: opaque, non-reproducible, no number to plot week over week, can't anchor to a word.
- Lean: side experiment, not the pipeline.

### Pronunciation (deferred)

**Azure Speech pronunciation assessment, Speechace**
- Upsides: phoneme-level scoring.
- Downsides: separate integration; pulls toward ESL framing. Cheap proxy if ever needed: STT low-confidence words.
- Lean: not build 1.

### Client

**Web app: browser `MediaRecorder` → upload → server**
- Upsides: no app store; one codebase; demo-friendly.
- Downsides: Chrome records WebM/Opus — transcode server-side to 16 kHz mono WAV before feature extraction. Safari quirks. Mic-permission UX.
- Lean: **web.**

### First-word detection

**Post hoc from STT's first word timestamp**
- Upsides: accurate; no live logic.
- Downsides: no live clock start during recording.
- Lean: **use for the stored `prep_ms`.**

**Client-side energy threshold or silero-vad (WASM)**
- Upsides: live UI cue.
- Downsides: false triggers on breath and room noise.
- Lean: only for the UI cue, never for the metric.

### Backend

**Python (FastAPI or similar)**
- Upsides: native home for parselmouth and librosa.
- Lean: **Python.**

**Node**
- Upsides: matches a JS front end.
- Downsides: would shell out to Python for acoustics anyway.
- Lean: no.

### Storage

**SQLite with a JSON column per session record; audio on local disk**
- Upsides: zero ops for build 1.
- Downsides: migrate to Postgres and object storage if multi-user.
- Lean: **build 2.**

Before writing any provider call, confirm flag names and model support against the provider's current docs; both STT providers' documentation has moved recently.

## Ideas considered

| Idea | Status | Why |
| --- | --- | --- |
| Filler words as the defining feature | Adopted | Owner's call. STT stripping is solved by a provider flag; lexical fillers need LLM classification. |
| Vocabulary as the second feature | Adopted, sequenced to build 5 | Owner's call. Second in priority, built after the filler/pause core. Definition still open (see Open questions). |
| Acoustic "music of speech": hitches, volume, tone | Adopted | Owner's call. Done with signal processing on the raw audio, not a model. |
| Grammar analysis | Deferred | Pulls toward the ESL market; spoken grammar is full of fragments and restarts, so an LLM over-flags. |
| Pronunciation / accent scoring | Deferred | A transcript can't do it; needs a phoneme-level API. Frame as clarity, not accent, if revisited. |
| Timer starts at first word | Adopted | Owner's call. Recording starts at prompt reveal so the lead-in "so, um…" is captured. |
| Visible countdown with numerals | Rejected | Produces rushing. Soft fill bar, hard stop at 60 s. |
| Mid-recording prompts | Rejected | On-screen text while speaking causes hitches and restarts — the app would be generating the artifact it measures. |
| Structure built into the prompt (three beats) | Adopted | Hands the speaker a plan before the first word; natural 30–45 s arc. |
| Follow-up question between recordings | Deferred to build 2 | Closer to real conversation. Templated per prompt first; LLM-generated from the transcript later. |
| Prompt tagging by type; trends within type | Adopted | Prompt difficulty is a confound; narrative produces fewer fillers than opinion or explanation. |
| Crutch word surfaced only once stable | Adopted | Three "likes" in one recording is noise; the same word across five recordings is a crutch. |
| Filler-to-pause ratio as headline metric | Adopted | Shows how a speaker's delays split between filled and silent. Built as filled share. |
| Exactly one recommendation per recording, carried into the next prompt | Dropped 2026-11-23 (was Adopted) | A non-goal: the app measures and does not recommend. See **Scope**. |
| Allow stopping early; track ended-cleanly | Adopted | Ending cleanly vs. trailing off is a skill. |
| Audio-native LLM listening to the clip | Side experiment | A vibe, not a number. Compare against hand-rolled features; don't build the pipeline on it. |
| Objective mapping / onboarding by use case | Deferred | Owner's call: post-build-1. |

## Decisions made

The first list is settled and should not be relitigated. The second list is proposals the owner has read and not objected to; treat them as the working plan and flag — don't silently change — any you disagree with.

**Stated by the owner**

1. Target user is young professionals (fluent English speakers) who speak under pressure. Testers: the owner and test user 1. *(Changed 2026-11-08; was MBA students + one pod member. Changed 2026-11-10 by the owner: "native" → "fluent". Fillers are a nerves-and-habit problem, not a language problem; still not for language learners.)* *(Changed 2026-11-23 by the owner: the target user is the PRD's, "speakers who want to develop awareness of their spontaneous speech patterns through metric analysis". See **Scope**.)*
2. Filler words are the defining feature; vocabulary is second in priority and scheduled for build 5 if time allows. *(Changed 2026-11-23 by the owner: vocabulary is a non-goal. See **Scope**.)*
3. The app analyzes the acoustic "music" of speech — hitches, volume, tone — beyond transcript-plus-LLM. *(2026-11-23, owner: still in scope. Put off; no build assigned.)*
4. Metrics are computed per recording and tracked over time: words per minute, fillers per minute, repetition of fillers and most-used words (the crutch), pause metrics.
5. The timer does not start until the first word is spoken; preparation time is part of the skill.
6. Continuous flow of speech is the essential UI problem: good prompts, natural progression of thought, structure set up before speaking.
7. Objective mapping (who the user is speaking to) is deferred.
8. The finished loop is prompt → record → listen → analyze → metrics → recommendation → iterate, and nothing more. *(Changed 2026-11-23 by the owner: the recommendation is a non-goal. The loop as built is account → prompt → record → Send or Discard → analyze → baseline → results. See **Scope**.)*
9. Builds follow the roadmap above; build 1 (due Nov 9) is prompt (fixed bank of 5) → record → transcribe → filler count. *(Changed 2026-11-05: speaking rate and prep time moved to build 2.)* *(Changed 2026-11-23: rows 3 to 5 of the roadmap rewritten to match what shipped and what is planned.)*
10. Prep time = prompt reveal → first spoken word, from the STT first-word timestamp; framed neutrally.
11. The build 2 front end ships the five-page design of 2026-11-15 (see **Build 2 front end** below). No built-in education in build 2: no recommendation line, no trend chart on results.
12. **Build 3 storage (2026-11-21):** hosted Postgres on Supabase replaces SQLite (proposed decision 11 below). Two projects: `soundsmarter-dev` (local `.env`) and `soundsmarter-prod` (Render). Schema lives in `prototype/db/migrations/`, run in dev first, then prod. RLS on every table; each user reads and adds only their own rows. *(Changed 2026-11-22 by the owner: each user reads only their own rows and can no longer add rows. Only the server adds prompt events and recordings, using Supabase's secret key after checking who the user is, so every stored recording is one the server measured. Migrations `002_server_writes.sql` and `003_server_grants.sql` (both must run; without 003 the server cannot save). Needs `SUPABASE_SECRET_KEY` in `.env` and on Render. The consent check for recordings (decision 14) is now made by the server, not by a database rule. From review finding 1. Before paying for a transcription the server checks that it can save: it goes ahead only on the one answer a healthy database gives, and otherwise tells the user nothing was sent (strict since 2026-11-22, owner's call).)*
13. **Sign-in (2026-11-21):** email + password, email confirmation off (Supabase's built-in mailer only reaches team addresses). No password reset for now.
14. **What is stored per recording (2026-11-21):** metrics and the full transcription response (words + timestamps), so metrics can be recomputed. No audio. A recording is saved only after the user accepts the consent notice at sign-up.
15. *(Retired 2026-11-30, see decision 15a.)* **Demo-code visitors (2026-11-21):** keep the instant-results flow; nothing is saved for them. Records exist only for signed-in users. *(Changed 2026-11-23: they no longer land in it. The landing button leads to sign-in, and the demo is the smaller "Use the demo version" button there. Results are still instant and nothing is saved.)*
15a. **Demo version removed (owner, 2026-11-30).** After the Build 3 grade asked for a per-visitor limit in `access.py`, the owner retired the code-only demo instead, for security and spam: its shared daily limit was counted in memory and reset whenever the server restarted. Every recording now needs an account (one sign-up code per account and email, 20 recordings a day, counted in the database). `access.py` was deleted; the landing notice now reads "This app records your voice…" (owner). Earlier notes in this file that mention demo-code visitors describe the app before this date.
16. **Build 3 scope (2026-11-21, owner):** decisions 16–24 supersede `design/2026-11-21-build3-brief.md` wherever they differ.
17. **Consent (2026-11-21):** consent is required to create an account; no consent, no account. Decision 14 stands: every signed-in recording stores metrics and the full transcription response, no audio.
18. **English only (2026-11-21):** stated before sign-up and before the first recording. *(2026-11-22: the line is also on the Account page beside the record button, so signed-in users see it before every recording.)* *(Changed 2026-12-01 by the owner: on the Speech Patterns page the line moves to the footer beside Sign out, and it is shown on the record screen before the first recording. See decision 30.)*
19. **Baseline (2026-11-21):** the first 10 recordings, 2 per prompt type, prompt types interleaved. During baseline the user gets playback and transcript, no numbers. After the 10th, the baseline map appears. From the 11th on, each result is shown against the user's baseline for that prompt type. *(Changed 2026-12-08 by the owner: from the 11th, the results page compares a recording with the user's all-time averages, the same ones the Speech Patterns page shows, and only when the user opens "Compare to Average". The prompt-type baseline is no longer shown there. See decision 31.)*
20. **Send or Discard (2026-11-21):** nothing goes to transcription until the user confirms. After stopping, the user chooses Send or Discard. Discard gives a new prompt from the same prompt type, costs nothing, and is recorded like a skip.
21. **Unusable audio (2026-11-21):** caught before a row is saved: no numbers, nothing stored, a re-record message. Before upload: too little sound or bad input level. After transcription: too few words, implausible words per second, or non-English text. *(Built 2026-11-22, Slice B, owner's calls: the checks apply to signed-in users; demo-code visitors keep the instant flow. Before upload, the browser rejects a recording that is 85% or more near-silent, or more than 1% clipped; nothing is sent and it does not count toward the daily cap. After transcription, the server rejects fewer than 15 words, a rate outside 0.8 to 5 words per second, or a language other than English; it stores a `rejected` event, which counts toward the cap, and no recording row. In both cases the user records the same prompt again. A rejected recording uses no baseline slot.)* *(Fixed 2026-11-22 after the third review: a prompt whose recording was rejected is not used up, so if the user has already moved on it can be served again later; and a rejected attempt no longer clears the list of prompts skipped before the recording that is finally saved.)*
22. **Prompt engine (2026-11-21):**
    - Five prompt types: Describe, Narrate, Argue, Invent, Explain. Three modes: text, image, audio. Explain has no audio.
    - Sources: `design/2026-11-21-prompts-text-draft.csv` and `design/2026-11-21-audio-stimuli-draft.csv`. Only rows the owner marks approved are served.
    - Prompts and stimuli live in the database. Each stimulus carries its license and credit. A prompt whose stimulus file is missing is never served.
    - A user never sees the same prompt twice. Skips and discards count as seen.
    - Each recording stores: prompt id, prompt type, mode, variant, stimulus id, position in the session, and prompts skipped or discarded before it.
    - For audio prompts, prep time runs from the end of the clip.
23. **Metrics stored per recording (2026-11-21):**
    - Fillers, repetitions, cut-offs, mid-sentence pauses, sentence-end pauses, speaking rate, articulation rate, prep time.
    - Repairs: each unbroken run of cutoff, disfluent and repetition tokens.
    - CrisperWhisper "correction" count: stored, never displayed.
    - Raw counts by form for the word list in `design/2026-11-21-word-list-and-prompt-guidelines.md` (tiers 1 and 2), with a word-list version number.
    - *(Built 2026-11-22, Slice B. Metrics version 2 and word-list version 2; rows stored earlier stay version 1, with no backfill. Code: `prototype/metrics.py`, `prototype/wordlist.py`. Readings the owner approved: the labels come from the speech service's own alignment list; a filler ends a repair run; word-list counts are raw, every use of the form, so "like" includes "I like dogs" and the "like" inside "I feel like"; the filler number shown to the user is still um and uh only, and er, erm and ah are counted by form but not shown. The results page is unchanged.)*
    - *(Metrics version 3, 2026-11-22, after the third review: sentence ends and filled share changed as noted under decisions 25 and 26. Rows stored as version 2, a few test recordings on dev, keep their numbers; no backfill.)*
24. **Pages (2026-11-21):** in the current style: sign-up with consent, sign-in, account, baseline map, trends within prompt type. *(Built 2026-11-22, Slice B, smallest version: no new page and no chart. After the 10th recording the Account page shows one table above the list. Rows are prompt type and mode. Columns are fillers per 100 words, filled share (by count), mid-sentence pauses per 100 words, speaking rate and prep time. Each cell shows the baseline value, then the average since baseline with the number of recordings in it. From the 11th recording the results page shows the user's baseline for that prompt type and mode beside fillers per 100 words and prep time, the two numbers on the cards that have one. The baseline is the user's first 10 recordings. Recordings stored before metrics version 2 have no filled share, mid-sentence pause or speaking rate numbers, so those cells show a dash.)* *(Changed 2026-11-23 by the owner: the table has one row per prompt type, text and image together. From the 11th recording the results page also shows filled share, as "N% filled share", with the baseline beside it.)* *(Changed 2026-12-01 by the owner: the Account page and its table are replaced by the Speech Patterns page, decision 30.)*
25. **Build 3 follow-ups (2026-11-21, owner):**
    - **Scope:** text and image prompts this build; audio prompts and the baseline/trends pages after, if time runs out. Baseline uses text and image prompts.
    - **Comparisons** (baseline map, results vs. baseline, trends) are by prompt type × mode. *(Changed 2026-11-23 by the owner: comparisons are by prompt type only, so each baseline number is an average of two recordings. By prompt type and mode, six of the eight groups held a single recording. The baseline still takes one text and one image recording where a prompt type has images (decision 28). Mode is still stored with every recording. Nothing stored changes: the baseline is worked out when the page loads.)*
    - **A prompt type that runs out** of unseen prompts for a user stops being served to that user.
    - **Session:** a new session starts after 30 minutes with no recording (for "position in the session").
    - **Language:** transcription is no longer forced to English; a recording the service detects as non-English is rejected as unusable.
    - **Background sending:** after Send, the next prompt starts automatically, with no extra click, while the previous recording is analysed in the background. *(Changed 2026-11-22 by the owner; was an optional "next prompt" link.)* *(Changed 2026-11-23 by the owner: after Send a "Next Recording" button is ready at once; the next recording does not start by itself. See Questions for design, "After Send".)*
    - **Send/Discard** applies to signed-in users; demo-code visitors keep the instant flow.
    - **Sign-up** needs a personal sign-up code supplied by the owner, separate from the existing demo codes. Codes live in a Supabase table (`signup_codes`); a database check at sign-up rejects a missing or used code, so the publishable key alone can't create accounts. One code = one account.
    - **Caps:** 20 recordings a day per signed-in account (sent + rejected both count). Demo codes keep the current shared daily cap, unchanged.
    - **Image stimuli:** see decision 28. *(Changed 2026-11-22 by the owner; was single scenes from museum open-access collections.)*
    - **Account deletion:** not in Build 3; a known gap.
    - **Copy:** consent: "SoundSmarter stores the transcript, word timings and metrics of every recording sent. Audio is not stored. ☐ I agree." English only: "SoundSmarter works in English only. Recordings in other languages are not analysed."
    - **Prompt approval:** the owner reviews `design/prompt-review/index.html` (built from the CSVs) and approves in chat; the agent edits the CSV `status` column and regenerates the database seed.
    - **Stimulus files** live in a public Supabase Storage bucket in each project.
    - **Definitions:** speaking rate = non-filler words per minute, first word start to last word end; articulation rate = the same minus silent pauses of 450 ms or more; a sentence-end pause follows a word ending in `.`, `?` or `!`; otherwise it is mid-sentence. *(Changed 2026-11-22 by the owner, metrics version 3: a sentence ends at a word ending in `.`, `?` or `!` in what was said or in the speech service's tidied version of it, because the service often drops the full stop from the spoken words when a filler follows. A filler sitting at the boundary does not hide it: the pause after "chimneys. um" is a sentence-end pause. Confirmed as they stand: speaking rate counts cut-off fragments and repeated words as words ("it's about the noise you make"); articulation rate is kept as defined.)*
    - **Unusable audio thresholds:** fewer than 15 words; speaking rate outside 0.8–5 words per second; mostly near-silent or clipping (browser level check).
26. **Filled share (2026-11-21):** filled delays ÷ (filled + silent delays). Silent delays are mid-sentence pauses of 450 ms or more; a filler with an adjacent pause counts as one filled delay. Stored in two versions: by count and by time. The map shows the count version, per prompt type. *(Built 2026-11-22. By time: seconds spent in filled delays, meaning each filler plus any pause touching it, divided by that plus the seconds of silent mid-sentence pauses. A pause that touches a filler belongs to the filled delay and is not counted as silent.)* *(Changed 2026-11-22 by the owner, metrics version 3: silent delays are all silent pauses of 450 ms or more that touch no filler, at sentence ends as well as mid-sentence. Back-to-back fillers ("uh um") are two filled delays.)* *(Changed 2026-12-01 by the owner: the version shown is by time, within delay time. See decision 30, second review.)*
27. **Prompt voice (2026-11-22, owner):**
    - Prompts sound warm and human, and speak to the user as "you". The "no second person" rule covers app copy only, never prompts.
    - Easy to talk about, difficult to describe: easy to take on emotionally, demanding in word choice. Ordinary discomfort (a group project, speaking to a crowd) is fine; the user can skip.
    - Every question in a prompt must be one a person would sensibly ask. No question with an obvious answer ("what goes on in a kitchen").
    - No fixed sentence pasted onto every prompt in a prompt type.
    - Stakes and constraints make a prompt answerable: a situation that gives a reason to answer (a prize, a guest, a choice of one) and a limit that gives the answer a shape, without boxing the speaker in.
    - The number of beats is not fixed. It depends on what is being asked: a simple first beat (a kitchen is a kitchen) needs less thought, so the prompt can carry more.
    - Invent / text / before ("Tell the story that ends this way") is retired as unwieldy. Hypotheticals ("If you had to...") replace it, as Invent / text / whatif.
    - Argue: a plain question, no "Argue for or against:" lead-in, and not necessarily two-sided. A question with a range of answers gives more leeway ("How many days is ideal to work in office or on-site?"). A header shown above every argue prompt, not part of each prompt, says what is wanted: "Make your case. Be specific." for text, "Make your case for either. Be specific." for image pairs. *(Changed 2026-11-22 by the owner; was "Give at least two reasons.")*
    - Invent / text / after *(provisional; see Questions for design)*: a line of fiction followed by a question about it. The user engages with the fictional world inventively and is not asked to continue the story in its narrative voice. Most small stories need a named character to anchor to; ones about an environment, an organism or a system (a town, a street, an orchestra) do not. ("Maryanne opened the top drawer of the old desk, and found a carefully folded note." Who wrote it, and what did it say?)
    - Explain / procedure: just "Explain how...", with "you" where it reads naturally. No instruction about steps or common mistakes; the speaker decides how to teach it.
    - This overrides rules 2 and 10 in §B3 of `design/2026-11-21-word-list-and-prompt-guidelines.md`.
28. **Image prompts (2026-11-22, owner):** replaces the "Image stimuli" bullet in decision 25.
    - An image must carry 30-60 seconds of speech. Anything answerable in one sentence is out.
    - No busy classic paintings.
    - Invent images show an action between at least two parties, so the speaker can give each one's motives. Each person has a specific, readable expression (a surprised diner, a stressed cyclist); blank smiles are out, because eyes lock on faces.
    - Argue images are two pictures side by side, competing or adjacent, each item's name underneath. They are simple line drawings with a few flat colors, as far from a photorealistic generated look as possible.
    - Build 3 images are generated, for Argue, Invent and Describe. Wikimedia Commons later. Invent and Describe use generated photographs for this build only, as a stopgap; the owner does not like the look.
    - Every image is square, so it stays readable on a phone. No legible text or logos, no recognizable people or places, nothing distressing.
    - Made with OpenAI GPT Image 2.5 Sunburst through OpenRouter (`design/stimuli/generate_images.py`; every image, its generation prompt and its cost are logged in `design/stimuli/generated.csv`). License "generated", credit "Generated image".
    - Build 3 set: 12 argue pairs, 6 invent scenes, 12 describe scenes (`design/2026-11-22-stimuli-image.csv`, `design/2026-11-22-prompts-image.csv`). Files live in each project's `stimuli` bucket.
    - An image prompt has no text of its own. A header line per prompt type and mode says what is wanted. Invent / image: "What's going on here? What will happen next?" (owner, 2026-11-22). Describe / image: "What do you notice about this picture?" (owner, 2026-11-22). Argue / image: "Make your case for either. Be specific."
    - Baseline (decision 19): where a prompt type has an approved image prompt, its two recordings are one text and one image, in either order. Otherwise two text.
    - Prep time for an image prompt starts when the image has finished loading: the record screen appears, and recording starts, only then.
    - Before serving an image prompt the server checks its files are in the bucket; if one is missing the prompt is not served.
    - An image prompt counts as seen only once its pictures have loaded in the browser, which then tells the server. A picture that fails to load, or takes more than 15 seconds, does not use the prompt up. *(Owner, 2026-11-22.)*
29. **Build 3 approvals (2026-11-22, owner):** from the owner's prompt review (`design/prompt-review/index.html`; his notes and rewordings are in `design/2026-11-22-prompt-review-comments.md`). Everything not denied or held back is approved.
    - Approved: all 30 image prompts, and 176 text prompts. 206 in all. The owner reworded 23 text prompts in the review.
    - Denied, configuration conflict (asks for two different tasks, against rule 1; list and reasons in `design/2026-11-22-rule1-conflicts.md`): `des-t-13`, `des-t-14`, `des-t-15`, `des-t-30`, `des-t-38`, `des-t-39`, `des-t-46`, `nar-t-36`, `inv-t-52`, `inv-t-64`. Three others were fixed by the owner and approved: `des-t-01`, `des-t-25`, `des-t-41`. ("What does it look like, and where did it come from?" counts as a conflict: a description, then a recount.)
    - Denied, bad prompt: `des-t-16`, `des-t-48`.
    - Denied until the next build: Invent / text / after, `inv-t-01` to `inv-t-25` (story snippets, to be reshaped).
    - Held back: `des-t-03` and `exp-t-03`.
    - The 16 borderline prompts and the 7 argue prompts that ask for several answers stay approved, flagged on the review page.
30. **Speech Patterns page (2026-12-01, owner):** the Account page becomes the "Speech Patterns" page: a record of what has been tracked. It replaces the Account page of decision 24 and its baseline table. Where the agent had to choose, the choice is under Questions for design, "Speech Patterns page".
    - **Header row** (above the yellow and blue rule): logo left, account email right. A small light-blue badge in the centre: "Baseline complete" once 10 baseline recordings exist, otherwise "N responses needed for baseline!". The daily-count badge is removed. The daily limit is shown only on the record button, once it is reached.
    - **Below the rule:** page title "Speech Patterns" left; "Record another response" button right.
    - **Averages box** (no section heading):
      - One row of five stats, centred, thin vertical rules between them, no cards. Order: Average pace (wpm), Average pauses per 100 words, Average prep time, Average delay time per minute (seconds of silence per minute), Average filled share.
      - Filled share is the flagship: purple, bolder, yellow underline.
      - Values are all-time averages. No caption about the time window.
      - Clicking a label opens a one-line definition under the row; clicking again closes it.
      - A centred yellow tab hangs under the box: "Separate by Prompt Type". It turns purple when open and reveals a table with a "Prompt type" column (Describe, Narrate, Argue, Invent, Explain) and the same five metrics. Dark, readable text.
    - **Trends box** (no section heading):
      - One overlaid line chart. Each metric has its own colour: Pace green, Pauses orange-red, Prep time amber, Delay time pink, Filled share purple.
      - Metric checkboxes along the top use coloured squares as the legend. Only Filled share is ticked by default. One metric must always stay ticked.
      - Light-blue "Baseline" key top right; the baseline recordings are shaded the same blue on the chart. No axis numbers, no "Baseline" or "Latest" text inside the chart.
      - Each line is a 5-recording rolling average, thick stroke, plotted as change relative to that metric's own baseline average, so different units can share one chart.
      - When exactly one metric is ticked, gray dots show the individual recordings. Hovering a dot shows "#24 · 8%". The tooltip flips left near the right edge. The dots are hidden when two or more metrics are ticked.
      - Centred yellow tabs under the box: Average, Describe, Narrate, Argue, Invent, Explain. The selected tab is purple. *(Agent's note: the Average tab puts every prompt type on one line. Until now comparisons were made within a prompt type only: Metrics spec, decision 25, proposed decision 8.)*
    - **Latest Responses list:**
      - Heading "Latest Responses" left; "N total · N today" right.
      - Newest first. Each row reads: "#30  [prompt text, or image name(s) as 'Book / Television']  ·  37 seconds  ·  98 words". No prompt type, no timestamp.
      - Clicking a row expands it to show total time, prep time, delay time, filled share, total words, total fillers, fillers per 100 words. *(Reordered the same day; see the second review below.)*
    - **English-only notice:** moves to the footer next to Sign out, and onto the record screen before the first recording. Changes decision 18.
    - **Pause / delay:** a silence of 0.45 s or longer, anywhere in the response. *(Corrected by the owner the same day: his notes said 0.5 s, and "the spec with .5s is wrong"; 0.45 s is what has been used throughout, decisions 25 and 26, and it stays the figure for every calculation.)* Metrics version 4 only adds numbers (delay time, filled share by time, pause length, total time); nothing already stored is defined differently.
    - **Owner's review of the first build (2026-12-01):**
      - During the baseline the page shows no numbers and nothing else (decision 19 stands): one line saying averages and trends appear after 10 recordings, and each row in the list shows its number and prompt only.
      - No line for the baseline level on the chart.
      - The chart is slimmer: a thinner line, smaller dots, less height.
      - Latest Responses shows the 5 latest, with a "Show all" expander.
      - Approved: "Record a response" when there are no recordings yet ("Record another response" after the first; at the daily limit the button is greyed out and reads "Daily limit reached (20)"); the link on the other signed-in screens is labelled "Speech Patterns".
      - **Delay time counts fillers** (owner: "fillers are part of delays"): the seconds of every silence of 0.45 s or longer plus the seconds spent saying um and uh. Prep time is not in it. This matches Scope, where a Delay is a pause or a filler.
      - **The five definitions, owner's wording:** Pace: "Articulated words per minute from the first word to the last. Fillers are not counted, and time includes pauses." Pauses per 100 words: "Silences of .45s or longer, for every 100 words spoken." Prep time: "Time from prompt appearance to first spoken sound." Delay time per minute: "Total time of silence or filler words in each minute of spoken responses. Does not include prep time." Filled share: "Total percentage of speaking delay spent using filler words and not silence."
      - Footer: the English-only line centred, Sign out bottom right.
    - **Owner's second review (2026-12-01): the metrics shown change.**
      - The five, in this order: Pace, Delay time per minute, Filled share (in the middle), Pause length, Prep time. No "Average" in the labels; it goes in the descriptions, which the owner is re-editing.
      - **Pauses per 100 words is removed** (owner: "its not useful. pause length is far better"). **Pause length** is the average length of a recording's pauses (silences of 0.45 s or longer, mid-sentence and sentence-end together), then averaged over recordings. A recording with no pause has none and is left out.
      - **Filled share is by time** (owner: "it should be share by time. this is whats important. everyone delays."): of a recording's delay time, the share spent saying fillers and not in silence. Filler seconds ÷ (filler seconds + seconds of every silence of 0.45 s or longer). Stored as `filled_share_delay`. Changes decision 26, where the count version was the one shown. The agent switched the results page's "N% filled share" box and its baseline to the same number, so the two pages do not show two different figures under one name. The older count and time versions are still stored. The owner is working on this in Claude Design, and it will affect the metrics shown.
      - **Delays, fillers and pauses are about time** (owner, after seeing it in his dev view: "this is about tracking how we spend our speaking time"). "We will not use counts anymore" is about filled share only; the by-time filled share stays on the results page too. Counts are not banned: the filler count stays as extra information in a response's expanded row, and a planned "like" counter will use counts. The expanded row is two rows of three: Total time, Total words, Prep time; then Delay time, Total fillers (a count), Filled share (by time). Fillers per 100 words is no longer in it. Pause length, owner's wording: "Average length of pauses in speaking, minimum .45s." The other four descriptions are his wording with "Average" added at the front.
    - **After the fresh-pi review (2026-12-01; 11 findings, `design/2026-12-01-review-speech-patterns.md`):**
      - "N today" in the Latest Responses heading is the count the daily limit uses: recordings sent today, rejected ones included (owner: "match dialy limit").
      - **What is shown for older recordings differs from what is stored.** Earlier notes (decision 23) say rows stored under an older metrics version "keep their numbers; no backfill". That is still true of the database. On the page, and in the baseline beside a new result, an older recording is shown with today's definitions, worked out from its transcription. If one cannot be worked out, it is shown with its stored numbers.
      - **Working the numbers out on every page load is temporary** (owner: "this is for design but it hsouldnt download every time"). Every recording stored before version 4 has its transcription fetched and recalculated on each load of the page and after each new recording, which grows with the account. The fix, rewriting the stored numbers once, is a data change on both projects; scoped with the slow-loading work for 2026-12-07. *(2026-12-08, owner: the wait after "Record Next Response" is the priority, and the owner thinks the database calls cause it. Built in PR #21: the server reuses one connection to Supabase for reads instead of opening a new one per call; writes still open their own. That covers part of the slow-loading work. Not done: rewriting the stored numbers, running calls side by side, smaller prompt images. The owner times the `prompt` request in the browser before and after.)*

31. **Results page in the Speech Patterns style (2026-12-08, owner; designed in Claude).** It replaces the Build 2 cards. Where the agent had to choose, the choice is under Questions for design, "Results page".
    - **During the baseline:** no change (decision 19). Playback and the transcription, no numbers.
    - **After the baseline:**
      - **Title row:** "#N" and the prompt text on the left. An image prompt is shown by its picture's name, and a pair as "Book / Television", the same as the Speech Patterns list. Under it: "M seconds · W words". On the right: a "Record Next Response" button. There is no other record button on the page.
      - **One stat row of three**, styled like the Speech Patterns row: Pace, Filled share (the flagship), Pause length. They show this recording's own values. Clicking a label opens its definition: the Speech Patterns wording without "Average".
      - **A centred yellow tab hangs under the row: "Compare to Average".** It turns purple when open and shows "Average N" under each value. These are the same all-time averages the Speech Patterns page shows.
      - **Playback**, when the audio is still in the browser.
      - **Transcript:** silent pauses as blue chips and fillers in yellow, with a key under it. There is no "Transcription" heading and no count above it.
      - **Removed:** the Fillers / Ums / Uhs box and the blue boxes (fillers per 100 words, prep time and filled share, each with its baseline beside it). There is no chart.
    - **Owner's answers (2026-12-08):**
      - Pause length keeps "Average" in its definition on the results page ("Average length of pauses in speaking, minimum .45s."), because a recording's number is the average of its pauses. Pace and Filled share drop it.
      - The button reads "Record Next Response", capitalised, both during and after the baseline.
      - At the daily limit, the results page's record button is greyed out and reads "Daily limit reached (20)", the same as on Speech Patterns.
      - Older recordings do not open on the results page from the Speech Patterns list. Not to be built.

**Proposed, not yet objected to**

1. Two WPM figures: speaking rate and articulation rate.
2. Lexical fillers classified by the LLM with context; vocalized fillers from the STT flag.
3. Crutch word shown only once stable across N recordings.
4. Pauses split by position; filler-to-pause ratio as the headline metric. *(2026-11-23: the ratio is built as filled share, decision 26. The owner wants it on the results page; see Questions for design.)*
5. Recording starts at prompt reveal; prep time stored and framed neutrally.
6. No numeric countdown; soft fill bar; hard stop at 60 s; stopping early allowed.
7. Structure inside the prompt; no mid-recording prompts.
8. Prompts tagged by type; trends compared within type.
9. Exactly one recommendation per recording, carried into the next prompt as its focus. *(Dropped 2026-11-23: a non-goal.)*
10. Numbers come from code; narration comes from the LLM. *(2026-11-23: numbers still come from code. There is no narration; the recommendation is a non-goal.)*
11. Web client, Python backend, SQLite from build 2 (build 1 is a throwaway).

## Open questions

Raise these rather than resolve them.

**Product**

- [ ] Vocabulary feature (build 5): precision suggestions ("really good" → a specific word), a lexical-diversity score, or tracking whether suggested words get used in later recordings? Only the last one creates a habit loop; it also needs the most sessions to show anything.
- [ ] Prompt bank (build 1 uses a fixed bank of 5; prompt generation later): how many prompts, who writes them, how many per type. The three-beat structure needs to be consistent across the bank or the metrics drift.
- [ ] Listen before metrics: is playback mandatory before the numbers appear, or optional?
- [ ] Playback: raw audio, or with fillers and delay pauses highlighted on a waveform?
- [x] Multi-user accounts, or single-user for the demo? *Multi-user with sign-in, 2026-11-21 (decision 13).*
- [ ] Is a particular LLM provider required for the recommendation call?

**Tuning defaults (proposed values, all adjustable)**

- [ ] Pause threshold: 300 ms.
- [ ] Crutch stability: N = 5 recordings.
- [ ] Speaking-rate band: roughly 140–160 WPM as the starting default.
- [ ] Lexical filler lexicon: like, you know, sort of, kind of, basically, actually, right?, so (sentence-initial), I mean.
- [ ] Rate-over-time window: 5 s.
- [ ] Hard stop: 60 s; minimum recording length before analysis runs: suggest 10 s.

**Technical**

- [ ] STT provider: Deepgram first, AssemblyAI as alternate — confirm on a real sample that fillers and word timestamps both come back on the chosen model.
- [ ] Clause boundaries for pause position: from STT punctuation, or a light parse? STT punctuation is cheaper and probably enough.

## Questions for design

Added by the coding agent for the next design review. Resolved items move into **Decisions made**.

- [ ] **Speech Patterns page** (decision 30, 2026-12-01). What the owner's notes left open, and what the agent built in the meantime:
  - **Recordings stored before metrics version 4** lack the new numbers (delay time, filled share by time, pause length, total time). *Built:* nothing stored is changed. When the page loads, the server works the numbers out again from the stored transcription (decision 14) for any recording with an older metrics version. The same is done for the baseline shown on the results page. Should the stored numbers be rewritten instead? That is a change to data on both projects, for the owner to run. (Answers "Averages across metrics versions" below for now.)
  - **"Anywhere in the response":** does the silence before the first word count as a pause? *Built:* no. A pause is a silence between two words, mid-sentence or at a sentence end; the silence before the first word is prep time and is shown on its own.
  - **Delay time per minute, divided by what?** *Built:* seconds of delay (silence and fillers) ÷ minutes from the start of the first word to the end of the last, the same stretch of time pace uses.
  - **Total time:** no audio is stored, so the length of the recording is not known. *Built:* from the prompt appearing to the end of the last word. Silence after the last word is not in it.
  - **How an average is taken:** *Built:* the plain average of each recording's own number, the baseline recordings included. A recording with no filler and no pause has no filled share and is left out of that one average.
  - **The tooltip "#24 · 8%":** the recording's own number, or its change from the baseline? *Built:* its own number in the metric's unit ("#24 · 8%", "#24 · 142 wpm"). The dot sits at that recording's change from the baseline.
  - **A baseline average of zero or none** (no filler in any baseline recording gives a filled share of 0%): change relative to zero cannot be worked out. *Built:* that metric's line is not drawn, and a line under the chart says so.
  - **A prompt type's tab:** *Built:* only that prompt type's recordings, in order. The baseline is its 2 baseline recordings, and the rolling average runs over that prompt type's recordings only. On every tab the first four points average fewer than 5 recordings.
  - **English-only line "before the first recording":** *Built:* at the top of the record screen while the account has no saved recording, and not after. The other reading is the first recording of every visit.
  - **Header on the other screens:** *Built:* the badge and the email appear on the Speech Patterns page only. 
  - **Page width:** *Built:* this page is wider than the others (about 980 px against 640 px) so five stats fit in one row. On a phone the stats wrap.

- [ ] **Results page** (decision 31, 2026-12-08). What the spec left open, and what the agent built in the meantime:
  - **Which averages:** *Built:* the all-time averages with this recording included, the same numbers the Speech Patterns page shows straight after it. The server sends them with the results, so opening the tab needs no wait.
  - **A value that doesn't exist:** a recording with no pause has no pause length, and one with no filler and no pause has no filled share. *Built:* a dash, as on Speech Patterns. An average with nothing in it is also a dash.
  - *Answered 2026-12-08 (see decision 31): pause length's definition, the button's wording, the daily limit, and opening older recordings.*
  - **Page width:** *Built:* the normal width (640 px), since three stats fit. Speech Patterns is wider.
  - **The prompt-type baseline on the server:** the results no longer show it, but the server still sends it. *Built:* left in place to keep the change small; it can be removed with its tests later.
  - **The 10th recording** completes the baseline and still shows the baseline view. Numbers start from the 11th, as before.
  - **Two recordings sent close together** (from the review of PR #19): whether a result shows the baseline view is decided when it is sent. If the 10th is still being analysed when the 11th is sent, the 11th opens in the baseline view, with no numbers. This was already so before decision 31. Fix it, or leave it?

- [ ] **To build, from the weekly review** (owner, 2026-11-23; the review file is kept on the owner's machine, not in the repo):
  - **Filled share on the results page.** It is the headline metric (Ideas considered; decision 26) and appeared only in the Account table. *Built 2026-11-23 on branch `review-followups`: a third blue box, "N% of delays filled" (owner's approval of the agent's wording), with the prompt type baseline beside it from the 11th recording. "No delays" when a recording has no filler and no silent pause. Shown to demo-code visitors too.* *Until the results build-out, the number still counts each filler as its own delay (metrics version 3), not a chain of fillers and pauses as one.* *Changed the same day after the fresh-pi review (owner: "fix finding 4 with proper verbiage"): the box reads "N% filled share", or "No fillers or silent pauses", so the label does not claim the one-chain-one-Delay count before it is built.*
  - **Words** (owner, 2026-11-23): "prompt type" replaces "family", and "delay" replaces "hesitation" (the term in the research), throughout HANDOFF, the README and the Product Page. A filled delay is an um or uh; a silent delay is a silent pause. Not changed: "hesitation" in the sections of this file written on 2026-11-05, the dated files in `design/`, and names inside the code and the database (`family`, `filled_hesitations`, `silent_hesitations`), which stay as stored.
  - **Speed-talking minigame** (owner, 2026-11-23): 30 seconds describing your surroundings, as many articulated words as possible; a high score, competitive between users. It "doesnt tell users what good speech is. its about speaking fast." Minigame recordings never count toward the baseline, the averages or any results number. "its a minigame. a side quest. just for fun." Its own task, due 2026-11-30 noon; design brief still to be written.
  - **Prompt engine work** (owner, 2026-11-23): a Build 4 step. It includes the review of the 16 borderline prompts and the 7 Argue prompts that ask for several answers, against rule 1 (one task per prompt).
  - **Results build-out** (owner, 2026-11-23; scoped to Build 4, with the redo of the Account table): show repetitions and cut-offs, which are stored and not shown today. The owner's likely shape: group everything into "disfluencies" for one overall trend line, with detail the user can click into to see exactly what they are doing. Each baseline number stays one average across the prompt type's recordings; no low and high. To settle in the design: how the grouped total is counted, so that a filler with a pause beside it, or a run of repeated words, is not counted twice. *(Owner, later the same day: the grouping is Delays, other disfluencies, and word usages; see **Scope**. Any chain of fillers and pauses that touch is one Delay, which settles the first double-counting question.)*
  - **The "corrections" count** (owner, 2026-11-23): left as it is until the hand-counted recordings show what a real correction looks like. In the four test C recordings it mostly counted full stops the speech service added. Stored, never shown.
  - **Spec-kit files removed** (owner, 2026-11-23): `.specify/` and `.pi/prompts/speckit.*`, unused since 2026-11-05. Git history keeps them.
  - **A definitions page:** what each number means, in plain terms. Copy to be drafted from this file's definitions for the owner to mark up.
  - **After Send** (decision 25 and the owner's note after testing Slice B, both 2026-11-22). *Built 2026-11-23 on branch `review-followups`, for signed-in users: no countdown; a "Next Recording" button is ready at once and the sent recording is analysed in the background; a second button opens its results (or transcript, during baseline) when they are ready. The next recording does not start by itself: recording begins the moment a prompt appears, so the speaker chooses when. Confirmed by the owner, 2026-11-23: the button is correct, and it replaces decision 25's "starts automatically, with no extra click". Demo-code visitors keep the countdown.*
  - **Landing button and the way in** (owner, 2026-11-23; replaces his 2026-11-22 note about labelling the OK button as the demo). The demo is not what people should use. The big landing button reads "Record New Response" and opens the sign-in page. Under the sign-in form: "Create Account", then a smaller "Use the demo version" button, which still needs a demo code. *Built 2026-11-23 on branch `review-followups`. The "Sign in · Create account" links on the landing page were removed, since the button now leads to both (confirmed by the owner, 2026-11-23).*
  - **Account deletion** (Build 4, not before: the owner needs the stored data this week): a delete button on the Account page with an "are you sure" step. It deletes the account and every stored transcript, recording row and prompt event. Needs a migration and a server route; the browser still never writes to the database (AGENTS rule 11).
  - **Accuracy test on the current build:** 15 hand-counted recordings (`experiments/stt-compare/hand-count/`), sent with the app's own settings (no forced language) and run through `metrics.py`. Replaces test C as the evidence; test C forced English.

- [ ] **Invent story snippets need reshaping** (owner, 2026-11-22): the Invent / text / after prompts (`inv-t-01` to `inv-t-25`, a line of fiction plus a question) are not working. They are denied for Build 3 and move to the next build. The owner will work out the principles more systematically before another pass; his first rewordings of five of them (`inv-t-03`, `06`, `07`, `08`, `11`) are saved in the CSV. The hypotheticals (Invent / text / whatif) are good and stay.
- [ ] **Owner's design notes after testing Slice B** (2026-11-22), for the next build:
  - The analysis screen still shows the stale, unresearched facts (the common-filler list, "2.6 fillers per 100 words", "1.5 seconds" prep time). Replace or remove them. *(Removed 2026-11-23 on branch `review-followups`; owner: "the unresearched facts can be removed from the analysis screen.")*
  - Signed-in users should not have to click the "Next prompt while this one is analysed" link. After Send, show a "Next recording" button and no analysis countdown. The countdown can stay for demo-code visitors. (Decision 25 already says the next prompt should start with no extra click; the app does not do that yet.) *(Built 2026-11-23 as a "Next Recording" button; see "After Send" above.)*
  - The Account page needs work, the baseline table included.
- [ ] **Which word count the too-slow / too-fast check uses** (third review, 2026-11-22; owner to revisit with design): a recording is rejected if its rate is outside 0.8 to 5 words per second. The code counts every spoken word, fillers included. Decision 25 defines "speaking rate" as non-filler words. Counting non-filler words only would reject more slow, filler-heavy recordings: one of the owner's own test recordings (about 0.75 non-filler words a second, 0.9 with fillers) would be rejected. Which count should the check use?
- [ ] **Known gaps left open for the test period** (first review, findings 4 to 8; owner's calls 2026-11-22):
  - **Each text prompt request uses up a prompt** (finding 8): reloading, leaving for the Account page or a failed microphone start spends a text prompt for good. Not a problem with 176 text prompts approved. For the next build. (Image prompts were fixed: they count as seen only once their pictures load.)
  - **The server does not check that a prompt was served before accepting a recording for it** (finding 5): "never the same prompt twice" is enforced by the page only. Fine while testing; move the rule to the server at some point.
  - **No rate limit of our own on sign-up and sign-in** (finding 6): every attempt reaches Supabase from the server's single address, so Supabase's per-address limits are shared by all users. Fine while testing; needed before the app goes truly public. Supabase's limits as set on 2026-11-22: 360 sign-ups and sign-ins an hour, 360 token requests an hour, 1,800 token refreshes an hour, each per address.
  - **A failed "who is this user?" check signs the user out and loses the recording** (finding 7): accepted for now. Losing one recording is tolerable; watch for it happening repeatedly. The page records a `signed_out_forced` event in PostHog whenever it signs a user out on its own, so repeats can be counted. Likely causes: a Supabase incident, Supabase rate limiting, or a paused project.
  - **The daily cap can be exceeded by simultaneous sends** (finding 4): fixed 2026-11-23 in PR #12, after the security review rated it High. The server now handles one transcription at a time per account, so each is counted before the next is checked. *(Was "ignored", owner's call 2026-11-22.)*
- [ ] **Which sounds count as a filler inside the metrics** (fourth review, 2026-11-22): the pause and filled-share arithmetic treats only um and uh as fillers, matching the number shown to the user. Er, erm and ah are counted by form but otherwise treated as ordinary words, so a pause beside "er" counts as silent. Should they count as fillers there too?
- [ ] **Averages across metrics versions** (fourth review, 2026-11-22): the baseline table averages a user's rows whatever their metrics version. Only the owner's dev test recordings span versions 1 to 3; prod starts at version 3. If a definition changes again after real users have recordings, decide whether old rows are recomputed or left out.
- [ ] **Word forms in context** (owner, 2026-11-22): the stored word-list counts are raw (every "like", whatever its use). Telling a filler use from an ordinary one is for the next build, in the context layer.
- [x] **Rule 1, one task per prompt** (owner, 2026-11-22): many of the reworded prompts ask for two things, which rule 1 in §B3 of the guidelines forbids; decision 27 did not override it. The owner decides in the pending prompt review whether rule 1 goes or the prompts change. Conflicts are listed in `design/2026-11-22-rule1-conflicts.md`. *Applied 2026-11-22 in decision 29: rule 1 stays; 10 prompts denied for it and 3 fixed. Still open as its own question: the 16 borderline prompts and the 7 Argue prompts that ask for several answers stay approved.*
- [ ] **A header for every prompt type** (owner, 2026-11-22): each prompt type will get a line above the prompt saying what kind of response is wanted. Wording to be decided. Argue (text and image) and the Invent and Describe image prompts have one so far.
- [ ] **Image and audio prompt wording** (owner, 2026-11-22): the old on-screen templates ("Describe this picture. Say what is happening and what stands out.") were deleted as not good. Image prompts now use header lines (decision 28). Audio wording is still to be written.
- [ ] **Invent and Describe images** (owner, 2026-11-22): the generated photographs are a stopgap. Find an alternative to the photorealistic look.

- [ ] **Numbers, not AI text** (owner, 2026-11-15): minimize AI-generated text feedback; show the user numbers; a numbers-first look is a core design element, away from the "AI slop" look (after trying Yoodli, which drops fillers and gives generic AI feedback). *Owner, same day:* AI for **classification** is fine (e.g. "like" as filler vs. verb); AI-written **feedback prose** is what to minimize. This conflicts with the finished loop step 6 (LLM writes vocabulary suggestions, delivery notes and the recommendation) and Proposed decision 10 ("narration comes from the LLM"). Design to propose what survives, e.g. the recommendation becomes a templated line driven by the numbers.

- [ ] **Next-build ideas for a research-backed design discussion** (owner, 2026-11-17). Owner is gathering the research; discuss with Claude in research context before anything is built.
  - **Scoping page up front:** ask what the user wants help with before any prompt. Conflicts with the deferred objective mapping (Target user) and PRD out-of-scope #2.
  - **Prompt types, including visual prompts:** the user responds to a non-text impetus, e.g. describe a picture or animation; say what is happening, has happened, or will happen.
  - **Short, shifting prompts to create instability:** instead of one 30 s prompt, 6 × 10 s or 4 × 15 s responses with quickly changing prompts. Needs research on time pressure, task switching and prompt type vs. filler/pause rate. Leads: Christenfeld 1995; picture-description tasks ("Cookie Theft") in speech research; cognitive load and filler rate.
  - **Famous speakers on the analysis page:** show SoundSmarter results for famous speakers. Scripted speeches (e.g. Churchill) show few fillers, so they aren't a like-for-like comparison; unscripted moments compare better: press conferences (JFK, Obama), talk shows (Carson, Cavett), live debates (Buckley–Vidal 1968), Prime Minister's Questions. Film clips raise copyright questions; public-domain material is safer.
  - **Scope: do fewer fillers make a better speaker?** Obama is widely seen as an excellent speaker yet says "uh" often when unscripted; Clark & Fox Tree 2002 treat um/uh as signals listeners use. Wit is content; SoundSmarter measures delivery only. The PRD's goal is awareness, not "eliminate fillers"; a famous-speaker comparison could undercut that unless it includes great speakers with high filler counts. Owner's questions: who are the great spontaneous speakers? Is it rapier wit? How do you define it?
  - **More prompt modes and task types** (owner, 2026-11-17): **audio prompts** (play a short clip, the user describes it), alongside text and visual. Task types: describe something; give an opinion; estimate or reason something through; solve a puzzle aloud; continue a story from a given opening; more to come. Question: does filler/pause rate differ by mode and task type?
  - **Terminology:** in competitive speech, "extemporaneous" = prepared, delivered without a script; "impromptu" = little or no prep. SoundSmarter is closer to impromptu, but the docs say extemporaneous. *(Resolved 2026-11-23 by the owner: the word is "spontaneous", replaced throughout the docs. "Extemporaneous" does not mean the same thing.)*

- [ ] **Fail states: bad audio** (owner, 2026-11-17): no design yet for when the app gets poor audio. Owner tested in a loud room with several people talking at once; the app returned metrics as normal on a transcript that started readable, then broke down into fragments and mixed languages (excerpt: "sv delleissant Fell timber ... incred incred76 incred norms¿ 원래 careg") and other people's speech. Design needs guidelines for:
  - **Detection:** how the app knows the audio is bad (e.g. low transcription confidence, non-English or garbled words, more than one speaker, background noise level).
  - **Prevention:** e.g. a mic or room check before recording.
  - **Response:** what the user sees, e.g. hold back the metrics, warn alongside them, or ask for a re-record in a quieter place.
  - **Other fail states to cover in the same pass:** silence or near-silence, too short, mic blocked (already handled), transcription service down or slow.

- [ ] **Next build: proposed work** (owner, 2026-11-17). Differs from the Build 3 roadmap row (acoustic features, one recommendation per recording, trends within prompt type); design to decide what Build 3 is.
  - **Evaluate CrisperWhisper output:** what it returns beyond words and timestamps (e.g. per-word confidence) and which metrics that makes possible.
  - **Expand the filler list:** er, ah, erm, like, well, so, you know, and other common ones. "Like", "well", "so" and "you know" are also real words, so they need classification (filler vs. real use); this ties to "Numbers, not AI text" (AI for classification is fine).
  - **Track more metrics** and build them into a **speech-pattern profile** per user.
  - **Sign-in and a real database with row-level security (RLS)**, leaving the shared demo. RLS is a database feature (Postgres, e.g. Supabase), not SQLite, so this reopens decision 11 (SQLite).
  - **User profile + scoping:** who the user is and what they want to accomplish. Choices to be research-based.
  - **Per-user cap on CrisperWhisper calls** (replaces or adds to the shared daily cap).
  - **Profile page:** establishes the user's speech-pattern profile, then shows trends over time.
  - **Does practice change speech?** Decide how to measure whether a user's metrics change across sessions or within a practice session, and what counts as a real change vs. noise.

- [x] **What is SoundSmarter?** (owner, 2026-11-17): a consumer self-improvement product, or a tool that builds a research repository on the circumstances under which people's filler and pause use changes (text vs. visual vs. audio prompts; describe vs. opinion vs. estimate vs. puzzle)? Or both: the consumer app as the data source. The answer shapes consent, data storage, the profile and the metrics. *Answered 2026-11-23 by the owner: "SoundSmarter is an app that listens to human speech and provides a metric analysis of speech patterns given specific prompt types." See **Scope**.*

- [ ] **Evaluate content, not just delivery?** (owner, 2026-11-17; to explore in design/research before anything is built). "Sounding smart" is also what you say. Owner is unsure it fits the scope. Options, roughly from most to least defensible:
  - **Structure of the response:** was the question answered? Was a reason given? Closer to interview training; may be out of scope.
  - **Vocabulary suggestions:** easy to build; unclear whether it belongs.
  - **Speaking well on an unfamiliar subject** ("how to talk about books you haven't read"): probably out of scope.
  - Caveat: only some content can be shown to be right or wrong. Also touches "Numbers, not AI text", since content feedback tends to be AI-written prose.

- [x] **Leading filler is never counted** (owner, Build 1 testing, every recording): the "uhh"/"umm" at the very start of a recording is missing from both the count and the transcript. *Resolved 2026-11-15 by test C:* the Deepgram model drops it (it happened on a phone recording too, no browser involved); CrisperWhisper and Scribe v3 both caught it. Fixed by the move to CrisperWhisper. Browser clipping not fully ruled out until test A/B runs.
- [ ] **Standard A/B test for the underlying tech** (owner, 2026-11-08): test every audio or speech-to-text choice the same way, as a matter of course, not just Deepgram. Proposed protocol:
  - **A. Simultaneous capture:** record the same recording on the phone and in the browser at the same time; compare counts. Isolates browser recording settings (e.g. noise suppression).
  - **B. Fixed playback:** play one phone recording into the app in Brave, Chrome and Safari; compare counts. Isolates the browser.
  - **C. Provider comparison:** send the same saved recordings straight to each speech-to-text option (Deepgram Nova-2 / Nova-3, AssemblyAI, Whisper) in code, no microphone involved; compare counts against the owner's hand count. Isolates the model.
  - Reuse the same small set of hand-counted recordings each time; it can grow into the Build 4 eval set.
