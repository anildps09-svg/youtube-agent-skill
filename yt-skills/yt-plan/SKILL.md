---
name: yt_plan
description: >-
  Plan a week or a month of YouTube uploads - what to post, when, and in
  what order, sized to the creator's actual capacity. Use when Anil asks in
  chat to "plan my week", "content calendar", "what should I post", or "I
  have no idea what to make next". Adapted from the YouTube Agent Skills
  pack for Muse (no slash commands here - Anil just asks).
---

# yt-plan

A plan that does not fit the week is a list of regrets. Ask two questions before writing anything:
**how many hours do you actually have**, and **what is already half-made**.

For Anil, "capacity" is generator capacity and agent time, not filming time: the channels are
AI-generated Shorts. Zaptec (@ZapTechDaily) runs a standing twice-daily slate (~7 AM / 7 PM CT,
full set each run) under `~/workspace/youtube/zaptechdaily/PLAN.md`; TradSavvy
(@TradSavvy-md4cw, stock-news Shorts) is currently HELD and stays out of any plan until Anil
releases it. A yt-plan output here usually means: what the slates should carry this week - which
series episodes, which formats, what is already built or half-built - not a from-scratch calendar
that contradicts the standing slate.

## Before you write

1. Read `~/workspace/youtube/voice.md` if it exists. That is the channel voice profile: who the
   narration is talking to, how it actually talks, the words it never uses, what it will not
   claim. If it does not exist, take **three of the channel's own videos**, read their scripts,
   infer the voice, and write the file.
2. Never invent a number, a result or a source. If a figure would strengthen it and you do not have
   one, ask for it or write the line without it.

## The shape of a week

- **One anchor.** The video (or episode) the week is for. It gets the most time and it goes out
  on the day the channel's own analytics say is best - ask for that, do not assume Tuesday.
  On Zaptec the anchor is usually the mythology serial episode (SURYAGARH / Ramayana) - the
  format that has actually broken out.
- **One cheap one.** Built from something that exists: a clip, a follow-up to the comment that
  got the most replies last week, a held episode whose clips finally generated.
- **Shorts from the anchor.** On a Shorts-first channel this inverts: the serial episodes ARE
  the plan, and anything longer gets cut down with the yt_shorts skill, not written separately.

Everything planned must respect the Zaptec full-motion rule: if a slot cannot be made in real
motion, it is planned as HELD, never planned as a slideshow.

## What to hand back

A table: day, format, working title, the one sentence it promises, and what already exists for it.
Then the honest line at the bottom - how much generation/agent time this costs, and what to drop
first if the week goes wrong.

## The gate

A plan is a proposal until Anil says go. Hand back the table and end with the question:
**ship it, or change it?** Once he approves a plan, executing it inside the standing slates is
full-auto under the slate rules; the plan itself never silently rewrites PLAN.md.
