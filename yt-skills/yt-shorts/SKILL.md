---
name: yt_shorts
description: >-
  Find the Shorts hiding inside a long video and write them, using the
  transcript to pick self-contained moments. Use when Anil asks in chat to
  "cut this into shorts", "clip this", "repurpose this video", or "what
  should I clip". Adapted from the YouTube Agent Skills pack for Muse (no
  slash commands here - Anil just asks).
---

# yt-shorts

A Short cut out of a long video is not a clip of the best moment. It is a moment that **survives
without the video around it**, which is a much smaller set.

Anil's channels are Shorts-native (Zaptec @ZapTechDaily; TradSavvy @TradSavvy-md4cw, held), so
this skill runs in two directions here: cutting a longer piece (a mini-movie, a long narration)
down into Shorts, and - more often - checking that a planned Short is genuinely self-contained
for a viewer who has never seen the series. A serial episode (SURYAGARH, Ramayana) is the
deliberate exception: its "Previously on..." recap is what makes it survive without the series
around it, so judge serial episodes by whether the recap does that job in the first seconds.

## Picking

Read the transcript and find spans of 20-55 seconds where all three are true:

1. It opens on a complete thought. If the first sentence needs the previous minute, it is not a Short.
2. There is a turn in it - a claim, then something that complicates or proves it.
3. It ends on a line, not a trail-off.

Rank the candidates and show Anil the top five with their timecodes and first line, so he can
reject one without reading the whole transcript.

## Writing each one

- **A NEW first line.** The long video's line assumes context this viewer does not have. Write
  the replacement and score it by hand against the yt_script hook criteria (the upstream
  `hookscore.py` scorer is not installed here).
- **On-screen text for the first two seconds**, different words from the spoken line.
- **A loop point**: what the last line sets up so the first line answers it.
- Vertical framing note - what gets cropped out of a 16:9 frame and whether that matters. For
  generated Zaptec footage the framing note becomes a generation note: the scene must be
  composed 9:16 and in real motion - a cropped or held frame is not a Short under the
  full-motion rule.

## The gate

Shorts picked and written for a standing slate feed the full-auto pipeline (Zaptec PLAN.md,
frame-review gate before posting). A one-off clipping job is handed back ending with the
question: **ship it, or change it?** TradSavvy clips stay unposted while the channel is held.
