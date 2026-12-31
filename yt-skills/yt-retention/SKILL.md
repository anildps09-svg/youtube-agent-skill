---
name: yt_retention
description: >-
  Read a YouTube Studio audience-retention export and find where viewers
  actually leave, then say what to change. Use when Anil asks in chat "why do
  people stop watching", "my retention is bad", pastes a retention chart or
  CSV, or asks to "fix my pacing". Adapted from the YouTube Agent Skills pack
  for Muse (no slash commands here - Anil just asks).
---

# yt-retention

The retention graph is the only honest feedback YouTube gives you. Almost nobody exports it.

Getting the file: Studio -> a video -> Analytics -> Engagement -> the audience-retention chart ->
the download icon -> "Audience retention". Anil supplies the export (or a screenshot of the
chart); read the CSV yourself - the upstream pack's `retention.py` analyser is not installed
here, so work the numbers directly: line the percentage curve up against the video's duration
and, when there is a narration script or transcript, against what is being said at each point.

For Anil's channels these are Shorts (Zaptec @ZapTechDaily; TradSavvy @TradSavvy-md4cw, held),
so read the curve in seconds, not minutes - on a 60-second Short the "first 30 seconds" below is
the first 5-10 seconds, and a cliff is a swipe-away moment, usually the opening frame or a
still-looking beat. Zaptec is full-motion only; a retention cliff that lands on a static beat is
a build problem, not a script problem, and should be reported as such.

## Three different problems

- **HOOK LEAK** - what is lost in the opening stretch (long-form: the first 30 seconds; under
  25% lost is healthy). This is always the first thing to fix and it is always the first fifteen
  seconds of script, never the edit.
- **CLIFFS** - single steep drops. A cliff is a moment: a topic change with no signposting, a
  sponsor read, a long setup. With the script/transcript beside the curve, name what was being
  said there, which is what makes the report actionable instead of interesting.
- **SLIDE** - the steady bleed across the middle. A flat slide is pacing. The fix is cutting, not
  rewriting.

## What to hand back

Name the single biggest leak and one change for it. Not a list of five. Then, only if asked, the
rest. And if the hook leak is healthy and the slide is flat, say the video is fine and the problem
is packaging - send him to the yt_package skill.

## The gate

A retention read is diagnosis, not a publish action. Hand back the finding and end with the
question: **ship it, or change it?** Fixes that land inside a channel's standing slate follow
that slate's rules (Zaptec PLAN.md); fixes to a live video's packaging are Anil's call.
