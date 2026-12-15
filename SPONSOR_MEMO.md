# Sponsor Memo: SoundSmarter

**To:** Professor Grewell · **From:** Duncan Lindsay · **Date:** December 14, 2026
**Decision: Kill.** As scoped, SoundSmarter is a dead end, and the time is better spent building something else.

## What works

The app does what it set out to do. It gives a speaking prompt, records 30 to 60 seconds, transcribes it verbatim with every filler and pause kept, and tracks pace, delay time, filled share, pause length and prep time against a 10-recording personal baseline. 8 testers made 89 recordings, and 7 of 8 finished the baseline once I fixed the account-creation screen where they got stuck. It costs about 1¢ per recording to run. Cost and technology aren't why I'm stopping.

## Why I'm killing it

**1. The practice format is the deal killer.** Using it means stopping, picking up a phone, and talking to a prompt for a minute. That's a lot of friction for a small payoff, and I don't see how to make it easy enough that people come back on their own. Testers finished the baseline because I asked them to.

**2. People don't care that much about how they sound in everyday speech.** People do tell me it's a good idea. They want to cut their ums, uhs or likes, or they know they say "totally" too much. But that concern shows up around presentations and public speaking. That's prepared speech, and SoundSmarter measures spontaneous speech.

**3. Tracking without a goal doesn't do much.** The use cases people actually want are timeboxed and goal-driven: learning a language, losing an accent, preparing a speech. "Track your speech over time" without a clear reason to change it isn't one of them, and the product isn't scoped for any of the ones that are.

**4. The core bet was never tested, and testing it isn't worth a semester.** I never showed that seeing these numbers changes how someone speaks. The research I read describes how people produce fillers and how listeners judge them, but none of it tests feedback over repeated sessions. Running that study would only test the current format, and points 1 to 3 say the format is the problem.

**5. Opportunity cost.** The pieces that would add real dimension haven't been built: a context layer that judges *how* someone uses "like" and other crutch words, and an audio model for tone. Each is a meaningful build on top of a format I no longer believe in.

## What I'd revisit

If I came back to this, it would be a different product: an earbud app that runs alongside real conversations or phone calls, measuring speech over real stretches of time instead of 30-to-60-second bursts. The prompt families I built (Describe, Narrate, Argue, Invent, Explain) could become labels for what kind of talking a conversation was. That raises two hard problems. Recording real conversations means recording the other person too, which is a tough ask on consent. And an app-generated conversation partner would need a far more expensive voice model, which makes it too complex for now. As speech gets recorded continuously anyway, that version may get easier. The current one won't.

## What I'm keeping

The verbatim transcription pipeline, the metric code and the 206-prompt bank stay in the public repo. The lesson I'm taking forward is to find the person with an urgent, timeboxed need first, then build the measurement for them.
