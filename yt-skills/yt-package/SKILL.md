---
name: yt_package
description: >-
  Write and lint the title and thumbnail for a YouTube video as one pairing,
  checking truncation, duplication and vagueness before publish. Use when Anil
  asks in chat for "title ideas", "what should I call this", "thumbnail text",
  "my CTR is bad", packaging, or to rename or repackage an existing video.
  Adapted from the YouTube Agent Skills pack for Muse (no slash commands
  here - Anil just asks).
---

# yt-package

The title and the thumbnail are ONE unit. Writing them separately is why most packaging fails: the
thumbnail repeats the title, and half the click surface says the same thing twice.

For Anil's channels (Zaptec @ZapTechDaily - AI-generated cozy anime + mythology Shorts;
TradSavvy @TradSavvy-md4cw - stock-news Shorts, currently held), a Short's "thumbnail" is its
first frame plus burned-in hook text, and for any long-form upload it is the real thumbnail.
The pairing rules below apply to both. Packaging never changes the full-motion rule: a package
is words and a brief, never a still substituted for a motion beat.

## Before you write

1. Read `~/workspace/youtube/voice.md` if it exists. That is the channel voice profile: who the
   narration is talking to, how it actually talks, the words it never uses, what it will not
   claim. If it does not exist, take **three of the channel's own videos**, read their scripts,
   infer the voice, and write the file.
2. Never invent a number, a result or a source. If a figure would strengthen it and you do not have
   one, ask for it or write the line without it.

## Rules to enforce, and why

Lint every title by hand against these (count the characters yourself; the upstream `title.py`
linter is not installed here):

- **60 characters** is where desktop search truncates, **40** is a mobile home feed. Both are
  reported because they fail differently: a desktop cut loses the tail, a mobile cut can lose the
  subject.
- **The thumbnail must not repeat the title.** Different words, same promise.
- **Three words maximum on the thumbnail.** At feed size a fourth word is a grey smear.
- **A number, a name or a date** beats every adjective available to you.
- **Two all-caps words is the ceiling** before a title reads as spam.

## Write ten, keep two

Generate ten titles, lint them all by hand, show Anil the top three with their scores and the
specific issue on each. For the winner, write the thumbnail brief: the expression (for Zaptec,
the character's face/moment in the first frame), the framing, the three words, and what the
background has to do to hold contrast at feed size.

Descriptions are not packaging's job, but one standing rule touches every Zaptec/TradSavvy
upload and is never broken for a title's sake: **https://dropinkshop.com is the first line of
the description.**

## The gate

Packaging prepared inside a channel's standing slate posts under that slate's full-auto rules
(Zaptec PLAN.md). A one-off repackage of an existing video - above all a top performer like
SURYAGARH Ep 20 - is a decision for Anil: hand back the winner and end with the question:
**ship it, or change it?**
