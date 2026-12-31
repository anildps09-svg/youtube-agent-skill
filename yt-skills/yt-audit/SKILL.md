---
name: yt_audit
description: >-
  Audit a YouTube channel end to end - packaging, consistency, the first
  fifteen seconds, and what to fix first. Use when Anil asks in chat to
  "audit my channel", "why isn't my channel growing", "review my videos",
  or pastes a channel URL. Adapted from the YouTube Agent Skills pack for
  Muse (no slash commands here - Anil just asks).
---

# yt-audit

An audit that lists twenty problems is a way of avoiding the one that matters. This ends in ONE fix.

## Channel context (read first)

This is for Anil's AI-generated Shorts channels, not a human filming themselves:

- **Zaptec (@ZapTechDaily)** - cozy anime + mythology serials (SURYAGARH, Ramayana),
  full-motion only (no still-image beats, ever), auto-posts ~7 AM / 7 PM CT.
  Production rules live in `~/workspace/youtube/zaptechdaily/PLAN.md` - the audit
  checks against those rules, it does not replace them.
- **TradSavvy (@TradSavvy-md4cw)** - stock-news Shorts, currently HELD. An audit
  can diagnose it, but nothing posts there until Anil releases the hold.

## Before you write

1. Read `~/workspace/youtube/voice.md` if it exists. That is the channel voice profile: who the
   narration is talking to, how it actually talks, the words it never uses, what it will not
   claim. If it does not exist, take **three of the channel's own videos**, read their scripts,
   infer the voice, and write the file. A script in the wrong voice is worse than no script.
2. Never invent a number, a result or a source. If a figure would strengthen it and you do not have
   one, ask for it or write the line without it.

## What to look at, in this order

1. **The last ten titles, as a set.** Read them as a list, the way the channel page shows them. Do
   they promise different things? Lint them by hand against the yt_package rules (length,
   duplication, vagueness - character counts and truncation checks done manually; the upstream
   `title.py` linter is not installed here). A channel where every title is the same shape has a
   format problem, not a title problem.
2. **The thumbnails / cover frames, at feed size.** Shrink them. What survives? If three of them
   are unreadable at that size, that is the fix and nothing else matters yet. For Shorts, judge
   the first frame and the burned-in hook text the same way.
3. **The first fifteen seconds of the three most recent.** Read the narration scripts and score
   the hooks by hand against the yt_script hook criteria (formula fit, specificity, open loop -
   the upstream `hookscore.py` scorer is not installed here). This is where most channels lose.
4. **Upload rhythm.** Not frequency - CONSISTENCY. Six videos in one week and then nothing for a
   month is worse than one a fortnight forever. For Zaptec, check the twice-daily slate actually
   went out both runs.
5. **The retention shape**, if it can be exported. Use the yt_retention skill.

## What to hand back

- The single biggest fix, named, with what to do this week.
- Three things that are already working, so they do not break them. Be specific; "your energy is
  good" is not an observation.
- What NOT to do yet, and why.

Never open an audit with praise you do not mean, and never end one with a list of twenty things.

## The gate

An audit is advice, not a publish action - nothing in this skill posts anything. Hand back the
finished audit and end with the question: **ship it, or change it?** (For changes that fall inside
the channels' standing full-auto slate rules, Anil's Dec 2026 full-auto instruction governs
posting; an audit's recommendations are decisions for him, not auto-applied edits.)
