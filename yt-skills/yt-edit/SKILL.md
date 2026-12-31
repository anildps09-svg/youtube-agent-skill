---
name: yt_edit
description: >-
  Turn a recording or narration transcript into an edit decision list - dead
  air, filler cues and retakes, with timecodes. Use when Anil asks in chat to
  "edit this", "cut the dead space", "tighten this video", or to shorten
  footage from a transcript. Adapted from the YouTube Agent Skills pack for
  Muse (no slash commands here - Anil just asks).
---

# yt-edit

An edit decision list from a timestamped transcript. It prints the cuts. The cuts then get
applied in the build/render step.

For Anil's channels the "recording" is usually generated narration + generated clips (Zaptec
@ZapTechDaily, AI Shorts; TradSavvy @TradSavvy-md4cw), so read "transcript" as the narration
script with timings or a caption file from the finished video. The same three finds apply -
dead air between narration beats is the Shorts equivalent of a rambling take, and it is where
the full-motion rule bites: a gap is never covered by holding a still frame (Zaptec is
full-motion only); it is cut, or the beat is regenerated as motion.

No transcript yet? Ask for one, or produce one first - Whisper / faster-whisper transcription
of the finished file, or the caption track YouTube generates, all work. Do not guess at timings.

## What to find (working the transcript by hand)

The upstream pack automated this scan (`deadair.py`); that tool is not installed here, so work
the timestamped transcript cue by cue yourself and mark:

- **DEAD** - gaps longer than ~0.5s of silence (tune the floor to the video's pace), trimmed
  from the MIDDLE so both sides keep a breath. Cutting flush against speech is what makes a
  tightened take sound gasping.
- **FILLER** - cues that are nothing but "um", "so yeah", "basically".
- **REPEAT** - a sentence restarted. Compare against the last cue that was actually speech, not
  the literal previous cue, because most retakes have an "um" between the two attempts.

## What this will not do

It does not touch media. It has no opinion about the visuals. A 40% cut on the report is a 40%
cut of SPEECH, and if the video has a long silent visual beat in it that number is wrong - check
the report against the footage before you trust the runtime at the bottom.

## The gate

The decision list itself publishes nothing. Hand back the cut list with timecodes and end with
the question: **ship it, or change it?** Applying the cuts inside a channel's standing
production slate follows that slate's rules in its PLAN.md (Zaptec posts full-auto once the
file passes the frame-review gate).
