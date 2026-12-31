# Zaptec YouTube Agent — hook, packaging, comment and viral layer (adapted)

Adapted by Hana on 2026-12-23 from the open-source "YouTube Agent Skill" pack
(Jakeschincariol/youtube-agent-skill, MIT) at Anil's request: "Use this skill to
add automate with approval also so that I cannot use much token for meta."
This is an original adaptation for Anil's channels — it does not copy the pack's
files or scripts. It keeps the pack's two best ideas and wires them into the
automation Anil already runs:

1. **Approval-first**: the pack never publishes — every output ends in
   "ship it, or change it?" Here: anything NEW this skill produces (comment
   replies, pins) goes out only after Anil's tap. Routine already-approved
   posting runs are unchanged.
2. **Token-lean**: NO new daily runs. Every piece below folds into an existing
   run slot or a small batched job, reads only log deltas, and keeps state in
   small files. If a piece would need its own heavy run, it does not ship.

Channels: Zaptec (@ZapTechDaily) primary; TradSavvy (@TradSavvy-md4cw) uses the
hook + packaging parts only, and only while its posting hold is released.
Source of truth for formats and logs stays in
`~/workspace/youtube/zaptechdaily/PLAN.md` (and the TradSavvy PLAN.md).

## 0. FULL-AUTO DIRECTIVE (Anil, Dec 23, 2026 — supersedes the approval-first
framing for VIDEOS)

Anil: use both tools (this agent layer + the Agnes video generator) for all
videos, automated, with fewer tokens; "I could not give any approve — make it
auto post."

- The video pipeline runs end-to-end with NO per-video approvals: generate →
  hook/packaging layer → quality gate → auto-post to YouTube + TikTok (+
  Instagram queue) → report after the fact. This matches his standing
  auto-approval for routine posting (Nov 14, 2026). The quality gate is the
  only checkpoint, and it is automated: fail = rebuild or skip, never post.
- **Agnes generation goes through its API, never the browser** (browser
  generation is token-heavy and hit a CAPTCHA + a paste step the agent cannot
  do). API facts (from Agnes docs, verified Dec 23, 2026): base
  `https://apihub.agnes-ai.com/v1`; auth `Authorization: Bearer <key>`; create
  `POST /v1/videos` with model `agnes-video-2.5-flash` (free, $0/sec at time of
  writing), mode `text`; poll `GET /agnesapi?video_id=<id>&model_name=agnes-video-2.5-flash`
  until completed. Key lives in the custom.agnes-ai connector (Secure Vault) —
  never in files, code or chat. 720P output: upscale in the existing render
  step; Agnes clips must pass the SAME quality gate against the format's
  reference sample before posting — if Agnes quality fails the gate, the slot
  falls back to the current generator and the failure is reported, not posted.
  **Connector LIVE Dec 24, 2026** (Anil submitted the key through the secure
  page; first connector call verified — Agnes answered 503 queue-full, which
  proves the credential was carried). Runs call Agnes ONLY through the
  connector helper: `python3 ~/workspace/custom-connectors/custom.agnes-ai/bin/agnes.py create --prompt "<scene>" --seconds 12 --aspect 9:16 --size 720P`,
  then `... agnes.py status --video-id <id>` until completed, then download
  the MP4 URL from the status response. Full doc:
  ~/workspace/custom-connectors/custom.agnes-ai/CONNECTOR.md.
- Token-lean rules now apply pipeline-wide: scripts/API calls over browser
  steps wherever both exist; batch work; read deltas, not whole logs.
- **Scope (Anil, Dec 23, 2026): Agnes generates for ALL video formats** —
  cozy, mythology, stories, discipline, memes, ocean, comedy, mini-movies,
  Milo & Lulu, cricket, and the protein FOODS (foods need several Agnes clips
  per video, one per step, stitched in the existing render step so the
  step-caption rules still hold). SURYAGARH switched to VIDEO on
  2026-12-24 at Anil's direction ("videos, not images — emotion and epic,
  trending, like Game of Thrones pictures"): from Ep 37, episodes are built
  from Agnes-first generated clips (stitched), epic/emotional cinematic
  look, photorealistic; PLAN.md carries the full updated production rule.
  Ramayana keeps its established image-series style unless Anil explicitly
  says to switch it too.
- **Queue reality (verified Dec 23–24, 2026): Agnes's free queue can be FULL
  for long stretches** (60+ `video_queue_full` 503s across ~9 hours overnight,
  every key authenticating fine, zero successes; the older v2.0 model was also
  unavailable). So every run treats Agnes as primary-with-fallback:
  retry the create call on a spaced loop inside the run's time budget; if the
  queue never opens, that slot falls back to the current generator. The slate
  is never held hostage to the free queue. Report Agnes-vs-fallback counts in
  the run delivery so the pattern is visible.
- Comment replies (section 3) stay batched-approval for now: they speak
  publicly in Anil's voice, and his Dec 23 auto-post instruction was about
  videos. Flip them to full-auto only on his explicit word.

## 1. Hook gate (folds into every Zaptec/TradSavvy run — no extra cost)

Before a run finalizes titles and burned-in hook lines, check each hook against
the five rules and give it a named formula. A hook that fails is rewritten once,
in the run, before the quality gate.

Five rules:
- Confirm the title's promise in the first line/first seconds.
- One idea per hook — two promises keep neither.
- Specific beats big: a real number or named thing over "amazing/huge".
- Show the promised thing early (inside the first ~20 seconds).
- Never open with who we are or a subscribe pitch.

The 21 formulas (pick the 1–2 that fit the format; name them in the run log):
The Statistic · Someone Else's Result · The Mistake · Contrarian Flip ·
The Reveal · The Superlative · The Clock · I Tried It · The Question ·
Before and After · The Teardown · The Stack · The Warning · The List ·
The Receipt · The Insider · The Impossible Claim · The Comparison ·
The Origin · The Deadline · The Direct Address.

Natural fits for Zaptec's existing formats (starting points, not a cage):
- TradSavvy recaps: The Statistic (already the number-first hook rule) ·
  The Deadline on event days.
- Food: The Statistic (protein grams, only when verifiable — the channel's
  protein-honesty rule still governs) · The Clock ("5-minute…") when true.
- Discipline/mythology/story hooks: The Question · The Reveal · The Warning
  (only when the cost is real) · Someone Else's Result is BANNED here unless
  the result is a documented fact — never invent a number, result or source.
- Cozy/meme: keep the established styles; the gate only checks rule 1–3.

Honesty line (from the pack, kept): a hook score is a heuristic, not a
prediction of views. Never present it to Anil as a promise.

## 2. Packaging check (folds into the existing quality gate)

For each video, check title + first-frame/burned-in text AS ONE PAIR:
- They must not say the same thing twice (title carries the fact, frame text
  carries the feeling, or vice versa).
- Title must survive mobile truncation: the load-bearing words go in the
  first ~40 characters.
- No vague words standing alone ("amazing", "unbelievable") without a
  specific next to them.
This is three yes/no checks inside the gate the runs already do — no new step,
no new run.

## 3. Comment replies — NEW, batched, approval-first (the yt-comment adapt)

Zaptec gets comments across 800+ videos and currently answers none. This runs
TWICE a week (suggested: Tue + Fri, attached to the morning run's delivery —
never its own heavy run):

1. Read the newest ~30 comments on Zaptec via YouTube Studio (browser read,
   signed-in session). Do not reply to anything yet.
2. Triage into four piles and report the counts first:
   - **Questions** — answer them; note repeated questions as future video topics.
   - **Corrections** — if right, thank plainly; never argue an unchecked fact.
   - **Praise** — reply to a few, briefly, each one specific to their comment.
   - **Bait** — never reply. Say so and move on.
3. Draft replies: under 30 words each, answer in the first sentence, channel
   voice (warm, short; devotional greetings where the video is devotional),
   no emoji unless the thread already uses them, never promise a video that
   has not been agreed, never invent a number or fact.
4. Present the batch to Anil in ONE message with ONE options widget:
   post all / post only the questions / skip this batch. Name the ONE comment
   worth pinning (the question most viewers share, not the nicest one) and
   include it in the same approval.
5. Only after his tap: post the approved replies (+ the pin, + hearts on the
   answered ones) via YouTube Studio. Verify each posted reply is visible
   before logging it. Log date, counts, and how many posted in PLAN.md.
6. If Anil does not answer a batch, it dies — never carry drafts forward or
   post them later unapproved.

Hard limits: never post a comment, reply, heart or pin without that batch's
approval; never reply to bait; never use this on TradSavvy while its delete
hold is unresolved.

## 4. Viral outlier scan — weekly, folded into Monday's trend check

Once a week (Monday morning run's existing trend check, +5 minutes max):
list 3–5 recent videos in Zaptec's niches (cozy anime, Indian protein food,
mythology shorts) that are clearly outperforming their own channel's normal
views (outlier = big views on a small channel, not just big raw numbers).
For each: the hook formula it used (from the 21) and the one thing worth
borrowing — a format angle, never the footage, words or exact title.
Output is a short list inside Monday's morning delivery; it feeds the week's
picks. Public listings only; never log in as anyone; never scrape behind a
login.

## 4B. Reach rules — effective reach for the automation (Anil, Dec 24, 2026)

Posting is not reach. Every run applies these so the automation pushes for
views, not just uploads. All fold into the existing runs and gates — no new
jobs, no extra approvals.

1. **First 2 seconds decide.** The promised visual is on screen from frame
   one and the hook line lands inside 2 seconds. No slow fade-ins, no logos,
   no "welcome back". If the first 2 seconds could be swiped past, rebuild
   the opening before posting.
2. **Design for the loop.** Shorts get re-served when they rewatch. Endings
   connect back to the opening (the final beat mirrors or answers the first
   shot/line) so a loop feels seamless; no end cards, no dead air at the tail.
3. **Searchable titles.** The topic keyword a viewer would actually search
   ("Christmas village", "SURYAGARH", the dish name) sits inside the first
   ~40 characters of the title (extends §2). Hashtags stay at 3–5, topical,
   never a wall.
4. **Series pull-through.** Every SURYAGARH / Ramayana / Milo & Lulu episode
   ends on its cliffhanger PLUS a one-line next-episode tease in the
   description, and the run's pinned comment names the previous episode —
   returning viewers are the cheapest reach there is.
5. **Ride trends within 24 hours.** When the run's trend check finds a theme
   spiking in Zaptec's niches (a festival, a match, a viral format), that
   theme takes the cozy/comedy slot the SAME day, like the Dec 24–25 New York
   Christmas lean — trends older than a day are already spent.
6. **Measure or it didn't happen.** The Monday weekly channel report (cron
   zaptec-weekly-channel-report) is the reach scoreboard: 7-day views and
   subscriber change week over week. If 7-day views fall two Mondays in a
   row, the next morning run's trend check must say why in one line and shift
   the week's lead format toward the best recent outlier's format.

## 5. What was NOT adapted (and why)

- yt-edit / yt-retention / yt-chapters / yt-shorts: built for long talking-head
  videos and Studio retention exports. Zaptec is generated Shorts with a fixed
  pipeline — no fit, and each would add token-heavy runs.
- yt-seo / yt-plan / yt-audit as separate jobs: Zaptec's slate, descriptions
  and schedule are already fixed in PLAN.md. Their useful checks live in
  sections 1–2 above. A one-off channel audit can be run by hand in chat if
  Anil asks — it is not a recurring job.

## Token budget rules for this skill

- No new crons except, if Anil approves it, the twice-weekly comment batch
  attached to existing deliveries.
- Read log tails and state files, not whole PLAN.md, when checking status.
- One approval widget per batch; no per-item questions.
- Report in the run's normal delivery — no separate messages.
