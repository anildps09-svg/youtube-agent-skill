# Full Code Structure — Zaptec YouTube Automation

Mapped Dec 24, 2026. Six layers: the fork, the deployed agent, the video
generator connector, the channel workspace, the scheduled runs, and the
staged push.

## 1. The fork (Anil's GitHub)
`github.com/anildps09-svg/youtube-agent-skill` — fork of
Jakeschincariol/youtube-agent-skill (MIT).
```
youtube-agent-skill/
├── README.md
├── LICENSE
├── templates/
└── skills/            (11 upstream skills — reference only, not run as-is)
    ├── yt-script/     hook formulas (21) + script structure
    ├── yt-package/    title + thumbnail as one pair
    ├── yt-comment/    comment triage + replies
    ├── yt-viral/      outlier finder
    ├── yt-plan/  yt-seo/  yt-audit/
    ├── yt-edit/  yt-retention/  yt-chapters/  yt-shorts/
```

## 2. The deployed agent (what actually runs)
`~/workspace/custom-skills/zaptec_yt_agent/SKILL.md` — original adaptation,
loaded by every Zaptec run:
- §0 Full-auto directive (no per-video approvals; gate is the only checkpoint)
- §1 Hook gate — 21 formulas + 5 rules, folded into existing runs
- §2 Packaging check — title + first-frame as one pair (inside quality gate)
- §3 Comment replies — twice-weekly batches, approval-first, bait unanswered
- §4 Viral outlier scan — weekly, inside Monday's trend check
- §4B Reach rules (Dec 24) — first-2-seconds hook, loop design, searchable
  titles, series pull-through, 24-hour trend riding, Monday scoreboard
- §5 Not adapted — yt-edit/retention/chapters/shorts, yt-seo/plan/audit as
  separate jobs (no fit for generated Shorts)
- Agnes section — Agnes-first generation for ALL formats, queue fallback

## 3. Agnes AI connector (video generation)
`~/workspace/custom-connectors/custom.agnes-ai/`
```
├── CONNECTOR.md       API facts, limits (letterboxing), helper usage
├── connector.yaml
└── bin/agnes.py       commands: create | status | sample | make
                       (make = create + poll + download, any prompt)
```
Key lives only in the Secure Vault. Host: apihub.agnes-ai.com,
model agnes-video-2.5-flash, 720P, 9:16.

## 4. Channel workspace
`~/workspace/youtube/zaptechdaily/`
- `PLAN.md` — master pipeline: formats, quality gate, posting log, run notes
  (incl. the Dec 24–25 New York Christmas lean; SURYAGARH video rule)
- `SURYAGARH-SEASONS.md` + `SURYAGARH-COMPLETE-STORY.md` — series bible
- `build-*.py` — per-video build scripts; `assets/` — generated media
- `~/workspace/youtube/tradsavvy/PLAN.md` — TradSavvy (held since Dec 20)

## 5. Scheduled runs (crons)
- `zaptec-daily-short` — morning ~7 AM + evening ~7 PM CT: build → gate →
  post YouTube + TikTok (+ Instagram queue)
- `tiktok-spread-posting` — every 6h, up to 10 waiting videos
- `zaptec-weekly-channel-report` — Mondays ~9:49 AM CT: the reach scoreboard
- TradSavvy runs — HELD pending Anil's delete-scope answer

## 6. Staged push (waiting on Anil's token)
`~/workspace/youtube-agent-fork-push/zaptec-agent/` — SKILL.md + README.md +
this STRUCTURE.md, ready to push into the fork as the live code. Needs his
GitHub token once via the secure page (custom.github connector, sent
Dec 24, 2026).
