---
name: yt_viral
description: >-
  Find what is actually working in the user's niche on YouTube and rank it
  by how far each video beat its own channel, then name the formula. Use when
  Anil asks in chat "what's working right now", "find viral videos in my
  niche", "why did this blow up", for competitor research, or a swipe file.
  Adapted from the YouTube Agent Skills pack for Muse (no slash commands
  here - Anil just asks).
---

# yt-viral

Raw view counts rank channel size, not ideas. This ranks by **multiple over each channel's own
median**, which is the only version of the question that is about the video.

For Anil the niches are: mythology / epic serial storytelling and cozy anime Shorts (Zaptec
@ZapTechDaily), and stock-market news Shorts (TradSavvy @TradSavvy-md4cw, held - research for
it is fine, posting is not). A finding only counts if it is makeable inside the channel's real
constraints: AI-generated, full-motion only on Zaptec, English narration, ~60-second Shorts.

## Collecting the input

You need at least **four videos per channel** or a median means nothing - skip any channel with
fewer and say you did. Collect from public listings: the channel's public videos page, search
results, or a manual list Anil supplies, in this shape:

```json
[{"channel":"...","title":"...","views":412000,"url":"...","duration":613}]
```

**Read, do not scrape.** Public listings only, never a logged-in session, never the user's own
account credentials. (The upstream pack computed the ranking with a bundled `swipe.py`; it is
not installed here - compute each channel's median and each video's multiple over it yourself,
and show the arithmetic for the top five.)

## Reading the output

The multiple is the signal. The formula line is a judgement about the TITLE, matched against
the hook-formula families the yt_script skill uses - it is not a claim about why the video
worked, and you should say so when you present it.

What to hand back: the top five with their multiples, the formula each used, and the ONE structural
thing they share. Then the harder line - which of those Anil could actually make this week, in
the channel's voice, with the generators he has.

## The gate

Research publishes nothing. Hand back the ranked list and end with the question:
**ship it, or change it?** Anything he picks becomes a script through the yt_script skill and
posts only through the channel's standing slate rules.
