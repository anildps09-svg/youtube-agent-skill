---
name: yt_chapters
description: >-
  Write YouTube chapters from a transcript, validated against YouTube's own
  rules so they actually render. Use when Anil asks in chat to "add chapters",
  "timestamps", or "break this video into sections". Adapted from the YouTube
  Agent Skills pack for Muse (no slash commands here - Anil just asks).
---

# yt-chapters

Chapters are a long-form tool. Most of Anil's output is Shorts (Zaptec
@ZapTechDaily, TradSavvy @TradSavvy-md4cw), where chapters do not apply - say
so if he asks for them on a Short. This skill earns its keep on any long-form
upload, compilation, or mini-movie cut.

## The rules, which are not optional

A chapter list that breaks any of these silently does not become chapters at all - the block just
sits in the description doing nothing:

- The first entry must be **00:00**.
- There must be **at least three**.
- Each must be **at least 10 seconds** long.

Check all three yourself before handing anything over, and say when a list is invalid rather
than letting him paste it. (The upstream pack automated this check in `chapters.py`; that tool
is not installed here, so the validation is done by hand against the rules above.)

## Finding the boundaries

Work from the transcript yourself: the real boundaries are the pauses the narration actually
took where the vocabulary shifts - a new topic's words replace the last topic's words. Mark
candidate boundaries at those shifts, drop any that would make a chapter under 10 seconds, and
keep the count sensible for the runtime (roughly one chapter per major section; ~8 is a good
target for a mid-length video).

## Retitle every line

Boundary-finding gives you topic words, and they are a draft. A chapter called "Thumbnails
Titles Packaging" is a placeholder. Rewrite each one as the promise of that section, in the
channel's voice (see `~/workspace/youtube/voice.md`), three to five words.

Chapters are also a retention diagnostic: if a section cannot be named in five words, it is two
sections or it is filler.

## The gate

Nothing here publishes by itself. Hand back the finished chapter block for the description and
end with the question: **ship it, or change it?** If the video is part of a channel's standing
full-auto slate, the slate's own posting rules in its PLAN.md govern; chapters prepared outside
a slate wait for Anil's word.
