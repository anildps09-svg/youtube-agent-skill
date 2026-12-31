# Zaptec Agent — the live YouTube agent for @ZapTechDaily

This folder is the deployed agent for Anil's Zaptec channel. It is an original
adaptation of the youtube-agent-skill pack (forked in this repo), rewritten for
Zaptec's fully automated Shorts pipeline.

- `SKILL.md` — the live skill the daily runs follow: full-auto posting rules,
  the 21-formula hook gate, title/first-frame packaging checks, comment-reply
  batches (approval-first), the weekly viral outlier scan, and Agnes AI video
  generation (primary, with fallback) via the custom.agnes-ai connector.

Deployed: loaded as the `zaptec_yt_agent` custom skill in Anil's Muse
workspace, where the Zaptec morning/evening runs apply it on every video.
Pushed here 2026-12-24 so the live agent lives in Anil's own repo.
