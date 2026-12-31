---
name: yt_script
description: >-
  Write a YouTube video script from a raw idea - hook options off 21
  formulas, scored, then the full spoken script with the retention beats
  marked. Use whenever Anil wants a video script, a hook, an opening line,
  "what should I say", "write my next video", or is about to generate a video
  and does not have the first fifteen seconds yet. Adapted from the YouTube
  Agent Skills pack for Muse (no slash commands here - Anil just asks).
---

# yt-script

One idea into a script somebody finishes.

On Anil's channels the script is a **narration script for generated video**, not lines for a
person on camera: Zaptec (@ZapTechDaily - cozy anime + mythology serials, English narration,
full-motion only) and TradSavvy (@TradSavvy-md4cw - stock-news Shorts, currently held; news
only, never financial advice). Every beat's `[ON SCREEN: ...]` line is a generation prompt in
waiting: it must describe a real moving scene, because a beat that can only be a still is a
gate fail under the Zaptec full-motion rule and the video is held, not posted.

Do not eyeball the hook. The upstream pack scored hooks with a bundled tool (`hookscore.py`);
that tool is not installed here, so score by hand against the same discipline: formula fit,
a specific name/number, an open question the viewer cannot close, and a promise the video can
actually keep. Say the scores are hand-scored when you present them.

## Before you write

1. Read `~/workspace/youtube/voice.md` if it exists. That is the channel voice profile: who the
   narration is talking to, how it actually talks, the words it never uses, what it will not
   claim. If it does not exist, take **three of the channel's own videos**, read their scripts,
   infer the voice, and write the file. A script in the wrong voice is worse than no script.
2. Never invent a number, a result or a source. If a figure would strengthen it and you do not have
   one, ask for it or write the line without it. (TradSavvy: figures come from the news item
   itself, verified - never from memory.)

## The shape

**The first 15 seconds is the whole job.** It does three things or the video leaks: confirm the
click the title promised, open a question the viewer cannot close, and prove the payoff exists.
On a ~60-second Short, compress: the hook is the first line, the turn lands by second 10, and
the payoff IS the cliffhanger or the closing beat.

1. **Hook.** Write FIVE against the 21 hook formulas (the formula list ships with the upstream
   pack and is not bundled here - work from the formula families: direct question, number-led,
   negation, confession, mid-action opening, prophecy/tease, contrast, and the rest as they fit),
   score them by hand, keep the top two, and show Anil both with their scores. Never hand over
   one hook.
2. **The turn** (0:15-0:45; on a Short, the next two beats). Say what the video is going to do,
   in one sentence, and start doing it. No channel intro, no "before we get started", no
   subscribe pitch. Those are the single most common cause of the 0:30 cliff. (Zaptec serials
   open with the "Previously on..." recap instead - that is the channel's established exception,
   and it earns its place by re-opening last episode's question.)
3. **The body.** One idea per beat. Mark each beat with what is ON SCREEN, not just what is
   said - narration over nothing changing is a podcast with pictures.
4. **The payoff.** Deliver the thing the hook promised, explicitly, and say that you are
   delivering it. For a serial episode the payoff is the revelation the episode was building
   to - followed immediately by the cliffhanger question that opens the next one.
5. **The close.** One ask. Not three. (Zaptec's standing close is the follow-for-the-series
   line; keep it to that one.)

## What to hand back

- the two best hooks with their scored panels
- the script, beat by beat, with `[ON SCREEN: ...]` on every beat
- the runtime estimate at 150 words per minute
- one line naming which formula the winning hook used and why it fits this idea

## The gate

Scripts written for the standing slates feed the full-auto pipeline (Zaptec PLAN.md rules,
frame-review gate before posting). A one-off script outside the slate is handed back ending
with the question: **ship it, or change it?** TradSavvy scripts stay unposted while the channel
is held, whatever their quality.
