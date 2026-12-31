---
name: yt_seo
description: >-
  Write the description, tags and search-facing text for a YouTube video,
  aimed at the query a real person types. Use when Anil asks in chat to
  "write my description", "tags", "SEO", "help this video get found", or
  "nobody is finding this". Adapted from the YouTube Agent Skills pack for
  Muse (no slash commands here - Anil just asks).
---

# yt-seo

Search is a smaller lever than packaging and a bigger one than people think for evergreen videos.
For a video aimed at the subscriber feed, say so and spend the effort on the yt_package skill
instead. Most of Anil's output is Shorts (Zaptec @ZapTechDaily; TradSavvy @TradSavvy-md4cw,
held), where the feed, not search, does the work - say that plainly when he asks for SEO on a
Short, and put the effort into the title and first description lines instead.

## Before you write

1. Read `~/workspace/youtube/voice.md` if it exists. That is the channel voice profile: who the
   narration is talking to, how it actually talks, the words it never uses, what it will not
   claim. If it does not exist, take **three of the channel's own videos**, read their scripts,
   infer the voice, and write the file.
2. Never invent a number, a result or a source. If a figure would strengthen it and you do not have
   one, ask for it or write the line without it.

## The description

- **Standing rule, never broken: https://dropinkshop.com is the first line of every Zaptec and
  TradSavvy description** (set 2026-11-16; it is clickable on YouTube). The search-facing text
  starts immediately under it.
- **The first two lines after the link are the only ones anyone reads.** They show above
  "...more" and they are the search snippet. Say what the video gives them, in the words they
  would have typed.
- Then the resource or next-episode pointer, if there is one, so it is above the fold.
- Then chapters, for long-form only (the yt_chapters skill writes them).
- Then the long version: what is covered, who it is for, what it assumes. For a serial episode:
  series name, episode number, and the previous episode's hook line.

## Tags, honestly

Tags are a weak signal and YouTube has said so. Use them for disambiguation - spellings, the
names, the abbreviations people actually type - and stop. Fifteen is plenty. A wall of tags is not
a strategy and stuffing unrelated ones is against the terms.

## The query test

Before handing anything over, write the three search queries this video should win, and check the
title and first two description lines contain the words in those queries. If they do not, the
problem is the title, not the description.

## The gate

Description/tag text written for a standing slate posts under that slate's full-auto rules. A
one-off rewrite of an existing video's text is handed back ending with the question:
**ship it, or change it?**
