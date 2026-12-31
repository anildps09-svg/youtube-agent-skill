#!/usr/bin/env python3
"""Zaptec end-to-end posting pipeline — ONE code path for a whole run.

Replaces the agent-run morning/evening steps with deterministic code
(Anil's Dec 30, 2026 rule: everything automated in code, auto-approve,
auto-post; the agent only handles judgment exceptions).

Chain: PROBE -> GENERATE (held-priority queue, in sequence) -> GATE
(PSNR motion check in code) -> BUILD (staged build scripts) -> POST
(YouTube/TikTok/Instagram) -> REPORT (one JSON line in
e2e-pipeline-log.jsonl, same line printed).

Generation route: the built-in media generator ONLY, via
/opt/hatch/bin/media-generation. Agnes is REMOVED (PLAN.md, Dec 30,
2026) — this script never calls agnes.py.

Full-motion rule (PLAN.md, Dec 25, 2026): every story beat must be a
real generated motion clip. A beat whose frames ~4s apart score
PSNR > 26 dB median is a zoomed still, not motion -> the episode is
HELD, logged with the numbers, and never posted. No stills, no
hybrids, no retries on generator limit errors.

Usage:
  python3 e2e-pipeline.py --run morning|evening [--dry-run]

--dry-run: no generation calls, no builds, no posts, no log append.
The probe is stubbed; the gate still runs (read-only) on clips that
already exist on disk so the report shows the real on-disk state.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from datetime import datetime
from statistics import median
from zoneinfo import ZoneInfo

D = "/home/hatch/workspace/youtube/zaptechdaily"
GEN_CLI = "/opt/hatch/bin/media-generation"
IG_CLI = "/opt/hatch/bin/instagram-cli"
IG_ACCT = "17841478225265837"
LOG = f"{D}/e2e-pipeline-log.jsonl"
GEN_TIMEOUT_SECS = 1200
PSNR_FAIL_DB = 26.0  # median pair PSNR above this = still/zoompan, not motion

# ---------------------------------------------------------------------------
# Fixed character descriptions — word-for-word from PLAN.md. Never paraphrase.
# ---------------------------------------------------------------------------
AGNIVEER = ("a tall muscular young Indian prince with long black hair in a "
            "topknot, a short beard, a gold armlet on his right arm, and a "
            "crimson sash over bronze armor")
CHANDRIKA = ("a regal older Indian queen with silver-streaked black hair in a "
             "bun, a deep maroon silk saree with a gold border, heavy gold "
             "temple jewelry, and a calm iron gaze")
KINGDOM = ("a golden sandstone hill-fort palace above a wide river, war "
           "elephants, marigold banners, monsoon clouds")
RAMA = ("a noble young Indian prince with long black hair and a calm divine "
        "glow, a bow over his shoulder, in simple royal silk")
SITA = ("a radiant young Indian princess in a red and gold silk saree with "
        "temple jewelry, gentle and fearless")
LAKSHMANA = ("a devoted young Indian prince, Rama's younger brother, with a "
             "bow, ever at Rama's side")
HANUMAN = ("a mighty vanara warrior with a golden mace, a powerful build and "
           "devoted eyes")
RAVANA = ("a majestic demon king in dark gold royal robes, proud and "
          "terrible, shadowed hints of many faces in the smoke behind him")

CINE = ("photorealistic live-action film frame, natural light, real skin and "
        "cloth texture, dust and weather in the air, dynamic camera, hero "
        "front and full-frame, no text, no watermark")

LIMIT_CODES = ("video_daily_budget_exhausted", "video_hourly_limit_exceeded",
               "video_request_limit_exceeded")


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def now_ct():
    return datetime.now(ZoneInfo("America/Chicago")).isoformat(timespec="seconds")


def probe_file(path):
    """(duration, width, height) via ffprobe, or None."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=width,height", "-show_entries", "format=duration",
         "-of", "json", path], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        dur = float(d["format"]["duration"])
        st = (d.get("streams") or [{}])[0]
        return dur, st.get("width"), st.get("height")
    except Exception:
        return None


def clip_ok(path):
    """A generated clip counts as present if it exists, is >100 KB and probes."""
    return (os.path.exists(path) and os.path.getsize(path) > 100_000
            and probe_file(path) is not None)


def psnr_pair(path, t1, t2):
    """PSNR (dB) between the frames at t1 and t2 of a video. inf -> 999."""
    r = subprocess.run(
        ["ffmpeg", "-v", "info", "-ss", str(t1), "-i", path,
         "-ss", str(t2), "-i", path,
         "-filter_complex", "[0:v][1:v]psnr", "-f", "null", "-"],
        capture_output=True, text=True, timeout=300)
    m = re.search(r"average:([\d.]+|inf)", r.stderr)
    if not m:
        return None
    return 999.0 if m.group(1) == "inf" else float(m.group(1))


def gate_motion(path, pairs=((1.0, 5.0), (2.0, 6.0))):
    """Motion gate. Returns (median_psnr, [pair values]) or (None, []).

    Real generated motion scores ~10-20 dB (Ep 15/16/18/19 rebuild logs);
    zoomed stills score ~30+ dB. Fail line: median > PSNR_FAIL_DB.
    Pairs are clamped inside the clip's duration.
    """
    info = probe_file(path)
    if not info:
        return None, []
    dur = info[0]
    vals = []
    for t1, t2 in pairs:
        if t2 >= dur:
            t2 = max(0.5, dur - 0.6)
            t1 = max(0.0, t2 - 4.0)
        v = psnr_pair(path, t1, t2)
        if v is not None:
            vals.append(round(v, 1))
    return (round(median(vals), 1) if vals else None), vals


# ---------------------------------------------------------------------------
# Generation — the built-in media generator via its CLI. One call at a time.
# ---------------------------------------------------------------------------
class GenBlocked(Exception):
    """Generator refused with a limit/budget code — hard stop, no retries."""

    def __init__(self, code, detail=""):
        super().__init__(code)
        self.code = code
        self.detail = detail


def generate_clip(prompt, out_path):
    """One generation attempt. Moves the downloaded clip to out_path.

    Returns out_path on success. Raises GenBlocked on any limit code, or
    RuntimeError on other failures. Never retries.
    """
    tmp = tempfile.mkdtemp(prefix="e2e-gen-")
    try:
        cmd = [GEN_CLI, "--media-subagent-output-type", "video",
               "--orientation", "vertical",
               "--output-dir", tmp, "--timeout-secs", str(GEN_TIMEOUT_SECS),
               "--caller", "media.generation",
               prompt]
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=GEN_TIMEOUT_SECS + 120)
        payloads = []
        for fn in sorted(os.listdir(tmp)):
            if fn.endswith(".json"):
                try:
                    payloads.append(json.load(open(os.path.join(tmp, fn))))
                except Exception:
                    pass
        if not payloads and r.stdout:
            try:
                payloads.append(json.loads(r.stdout[r.stdout.index("{"):]))
            except Exception:
                pass
        blob = json.dumps(payloads) + (r.stdout or "") + (r.stderr or "")
        for code in LIMIT_CODES:
            if code in blob:
                raise GenBlocked(code)
        mp4s = [os.path.join(tmp, f) for f in sorted(os.listdir(tmp))
                if f.endswith(".mp4")]
        ok_payload = any('"status": "ok"' in json.dumps(p) or
                         '"status":"ok"' in json.dumps(p) for p in payloads)
        if mp4s and (ok_payload or payloads == []):
            src = max(mp4s, key=os.path.getsize)
            if not clip_ok(src):
                raise RuntimeError(f"generated file failed probe: {src}")
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            shutil.move(src, out_path)
            return out_path
        # Surface any structured error code from the payload.
        m = re.search(r'"code":\s*"([a-z0-9_]+)"', blob)
        raise RuntimeError(f"generator returned no clip"
                           + (f" (code: {m.group(1)})" if m else "")
                           + f"; cli rc={r.returncode}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# Held-priority queue. Order is the Dec 30, 2026 priority queue:
#   1. SURYAGARH Ep 16 rebuild beats 3-4 (build script staged)
#   2. Ramayana Ep 36 Clip B (Clip A + voice ready; build script staged
#      2026-12-30: ramayana-ep36-work/build_ramayana_ep36.py)
#   3. SURYAGARH Ep 38 beats (narration ready; build script staged
#      2026-12-30: ep38-work/build_ep38.py)
#   4. Daily slate (optional agent-supplied manifest — judgment step)
# ---------------------------------------------------------------------------
def held_items():
    ep16_desc = ""
    sf = f"{D}/suryagarh-ep16-rebuild-script-2026-12-26.txt"
    if os.path.exists(sf):
        ep16_desc = " ".join(open(sf).read().split())
    return [
        {
            "key": "suryagarh-ep16-rebuild",
            "beats": [
                {"name": "beat1", "path": f"{D}/ep16-rebuild-assets/beat1-ride-fallback.mp4",
                 "prompt": None},  # already on disk, gate-passed 2026-12-26
                {"name": "beat2", "path": f"{D}/ep16-rebuild-assets/beat2-refusal-fallback.mp4",
                 "prompt": None},  # already on disk, gate-passed 2026-12-26
                {"name": "beat3",
                 "path": f"{D}/ep16-rebuild-assets/beat3-challenge-fallback.mp4",
                 "prompt": ("Create a photorealistic live-action motion video, "
                            "vertical, about 10 seconds: at dawn below the towering "
                            "stone gates of a Rajgarh-style hill fort, "
                            + AGNIVEER + " stands straight on the imperial road "
                            "beside his horse, a white parley flag planted next to "
                            "him, and calls up to the garrison on the wall, "
                            "challenging their champion to single combat at dawn. "
                            "Camera: low-angle slow push-in, hero front and "
                            "full-frame; war elephants stir and marigold banners "
                            "stream behind him, monsoon clouds drift. " + CINE +
                            ". The hero never kneels or bows.")},
                {"name": "beat4",
                 "path": f"{D}/ep16-rebuild-assets/beat4-letter-fallback.mp4",
                 "prompt": ("Create a photorealistic live-action motion video, "
                            "vertical, about 10 seconds: on the high stone wall of "
                            "a Rajgarh-style hill fort at dawn, a stern older "
                            "imperial general with a grey-streaked beard in black "
                            "and gold armor smiles coldly and holds up a sealed "
                            "letter bearing a queen's seal, looking down toward "
                            "the gates far below. Camera: slow tracking shot "
                            "along the rampart, banners streaming in the wind, "
                            "the golden sandstone fort and wide river behind. "
                            + CINE + ".")},
            ],
            "build_script": f"{D}/ep16-rebuild-work/build_ep16_rebuild.py",
            "final_file": f"{D}/movie-suryagarh-ep16-rebuild-fullmotion-2026-12-26.mp4",
            "post": {"key": "suryagarh-ep16-rebuild",
                     "title": "SURYAGARH Episode 16: The Gates of Mahasamraj ⚔️ #shorts",
                     "description": (ep16_desc + "\nAn original animated series, "
                                     "created with AI. A new episode every day.\n"
                                     "#Suryagarh #animation #shortfilm #epic #shorts")},
        },
        {
            "key": "ramayana-ep36",
            "beats": [
                {"name": "clipA", "path": f"{D}/assets/ramayana-ep36-clipA-2026-12-26.mp4",
                 "prompt": None},  # already on disk (generated 2026-12-30)
                {"name": "clipB",
                 "path": f"{D}/assets/ramayana-ep36-clipB-2026-12-26.mp4",
                 "prompt": ("Create a photorealistic live-action motion video, "
                            "vertical, about 10 seconds: at dawn on the shore "
                            "before the towering golden gates of Lanka, " + RAMA +
                            " raises his bow at the head of a vast vanara army "
                            "advancing like a living sea; " + LAKSHMANA +
                            " marches at his side and " + HANUMAN + " leads the "
                            "van; the two hosts meet at the gates in the first "
                            "great clash, banners falling, spears ringing like "
                            "thunder. Camera: slow backward tracking shot ahead "
                            "of the advancing army, foreground warriors passing "
                            "close with parallax against the fortress walls. "
                            + CINE + ".")},
            ],
            # Build script staged 2026-12-30 (Ep 16 pattern):
            # ramayana-ep36-work/build_ramayana_ep36.py.
            "build_script": f"{D}/ramayana-ep36-work/build_ramayana_ep36.py",
            "final_file": f"{D}/ramayana-ep36-2026-12-26.mp4",
            "post": {"key": "ramayana-ep36",
                     "title": "RAMAYANA Episode 36: The Drums of War 🙏 #shorts",
                     "description": ("Previously in Ramayana: Angada carried Rama's "
                                     "last message of peace into Ravana's court, "
                                     "planted his foot where no rakshasa could move "
                                     "it, and was refused with pride. At dawn Rama "
                                     "declared war, the conches sounded, and over "
                                     "golden Lanka the great war drums answered as "
                                     "the vanara army advanced to the towering "
                                     "gates for the first clash.\nJai Shri Ram 🙏\n"
                                     "Follow Zaptec for a divine story every day.\n"
                                     "#ramayana #jaishreeram #sanatan #shorts")},
        },
        {
            "key": "suryagarh-ep38",
            "beats": [
                {"name": "beat1",
                 "path": f"{D}/ep38-assets/beat1-night-ride.mp4",
                 "prompt": ("Create a photorealistic live-action motion video, "
                            "vertical, about 10 seconds: on a moonless night "
                            "along a river road, " + AGNIVEER + " rides standing "
                            "tall in the saddle, torchlight on his face, his "
                            "sword still sheathed, racing through the dark "
                            "forest. Camera: tracking shot beside the hero at "
                            "gallop speed, trees and river flashing past with "
                            "parallax. " + CINE + ". The hero never kneels or "
                            "bows.")},
                {"name": "beat2",
                 "path": f"{D}/ep38-assets/beat2-council-chamber.mp4",
                 "prompt": ("Create a photorealistic live-action motion video, "
                            "vertical, about 10 seconds: inside a torchlit "
                            "council hall of " + KINGDOM + ", a heavy council "
                            "seal hangs above an open scroll, one lord's "
                            "trembling hand hovering over it, guided by another "
                            "hand hidden in shadow; " + CHANDRIKA + ", a "
                            "prisoner, speaks a last warning from the side of "
                            "the hall. Camera: slow push-in toward the seal and "
                            "the trembling hand, torch flames flickering. "
                            + CINE + ".")},
                {"name": "beat3",
                 "path": f"{D}/ep38-assets/beat3-great-doors.mp4",
                 "prompt": ("Create a photorealistic live-action motion video, "
                            "vertical, about 10 seconds: outside the great "
                            "doors of a torchlit council hall at night, a war "
                            "horn sounds and the massive doors shake on their "
                            "hinges, dust falling from the lintel, guards "
                            "stepping back in alarm. Camera: dramatic low-angle "
                            "shot, slow push-in on the shaking doors. " + CINE
                            + ".")},
            ],
            # Build script staged 2026-12-30 (Ep 16 pattern):
            # ep38-work/build_ep38.py; final_file matches its output name.
            "build_script": f"{D}/ep38-work/build_ep38.py",
            "final_file": f"{D}/movie-suryagarh-ep38-2026-12-26.mp4",
            "post": {"key": "suryagarh-ep38",
                     "title": "SURYAGARH Episode 38: The Night of the Betrayal ⚔️ #shorts",
                     "description": ("Previously on Suryagarh: the false signal was "
                                     "raised with the stolen banner; the Royal "
                                     "Council, believing the fort fell, stripped "
                                     "Agniveer of command and moved to press the "
                                     "council seal for Vikramdev; Chandrika, a "
                                     "prisoner, warned them in vain; Agniveer "
                                     "rides through the night toward the council. "
                                     "Agniveer races the falling seal through the "
                                     "dark, torchlight on his face, standing tall. "
                                     "Inside the hall, one lord's hand trembles "
                                     "above the scroll, guided by another hand "
                                     "hidden in shadow, while Chandrika speaks "
                                     "her last warning. Will Agniveer burst in "
                                     "before the seal falls, and whose hand truly "
                                     "guides it? An original animated series, "
                                     "created with AI. A new episode every day. "
                                     "#Suryagarh #animation #shortfilm #epic "
                                     "#shorts")},
        },
    ]


def slate_items(run, date_str):
    """Daily-slate generation jobs from an optional agent-written manifest:
    e2e-slate-<run>-<YYYY-MM-DD>.json — a list of
    {key, beats:[{name, path, prompt}], build_script, final_file,
     post:{key,title,description}}.
    Picking the slate is a judgment step; the pipeline only executes a
    manifest that is already on disk. Absent manifest -> no slate work.
    """
    fn = f"{D}/e2e-slate-{run}-{date_str}.json"
    if not os.path.exists(fn):
        return [], fn
    try:
        d = json.load(open(fn))
        return (d if isinstance(d, list) else d.get("items") or []), fn
    except Exception:
        return [], fn


# ---------------------------------------------------------------------------
# BUILD
# ---------------------------------------------------------------------------
def build_episode(item, report):
    """Run the staged build script and verify the final file.
    Returns the final file path on success, else None."""
    if item.get("build_script") is None:
        report["notes"].append(
            f"BUILD TODO {item['key']}: no staged build script on disk — "
            "clips generated + gated, episode stays unbuilt until one is staged")
        return None
    if not os.path.exists(item["build_script"]):
        report["notes"].append(
            f"BUILD FAIL {item['key']}: build script missing: {item['build_script']}")
        return None
    r = subprocess.run([sys.executable, item["build_script"]],
                       capture_output=True, text=True, timeout=1800, cwd=D)
    if r.returncode != 0:
        report["notes"].append(
            f"BUILD FAIL {item['key']}: build script rc={r.returncode}: "
            + (r.stderr or r.stdout)[-300:].replace("\n", " "))
        return None
    info = probe_file(item["final_file"]) if item.get("final_file") else None
    if not info:
        report["notes"].append(
            f"BUILD FAIL {item['key']}: final file missing/unreadable: {item['final_file']}")
        return None
    dur, w, h = info
    if not (55 <= dur <= 65 and w == 1080 and h == 1920):
        report["notes"].append(
            f"BUILD FAIL {item['key']}: final file {dur:.1f}s {w}x{h}, "
            "outside 55-65s / 1080x1920")
        return None
    # Gate the finished episode inside its story scenes (cards are stills
    # by design, so sample mid-file scene windows only).
    med, vals = gate_motion(item["final_file"], pairs=((12.0, 16.0), (38.0, 42.0)))
    if med is None or med > PSNR_FAIL_DB:
        report["gated_held"].append(
            {"item": item["key"], "beat": "final", "psnr_median": med, "pairs": vals})
        return None
    report["built"].append(item["key"])
    return item["final_file"]


# ---------------------------------------------------------------------------
# POST
# ---------------------------------------------------------------------------
def _hashtags(text):
    return [h.lstrip("#") for h in re.findall(r"#\w+", text or "")][:15]


def _run_upload_module(script, args, report, label):
    """Run an upload module CLI and parse its one-line JSON status."""
    try:
        r = subprocess.run([sys.executable, script] + args,
                           capture_output=True, text=True, timeout=1800, cwd=D)
    except Exception as e:
        report["notes"].append(f"POST {label}: module failed to run ({e})")
        return {"status": "error", "detail": str(e)}
    line = ""
    for ln in (r.stdout or "").strip().splitlines():
        if ln.strip().startswith("{"):
            line = ln.strip()
    try:
        return json.loads(line)
    except Exception:
        tail = ((r.stdout or "") + (r.stderr or ""))[-200:].replace("\n", " ")
        report["notes"].append(f"POST {label}: unparseable module output: {tail}")
        return {"status": "error", "detail": tail}


def post_youtube(item, final_file, dry_run, report):
    """YouTube upload via yt_upload.py (YouTube Data API v3, resumable
    videos.insert) when yt-oauth.json is configured — that file is
    created once by yt_oauth_setup.py (one-time Google consent). When
    it is absent, the video stays queued for the browser step
    (status todo-no-code-route), exactly as before this module existed.
    A spent daily API quota maps to status quota-queued: the item stays
    in e2e-post-queue.json and a later run retries it."""
    if not os.path.exists(f"{D}/yt-oauth.json"):
        return {"status": "todo-no-code-route"}
    res = _run_upload_module(
        f"{D}/yt_upload.py",
        ["--file", final_file,
         "--title", item["post"]["title"],
         "--description", item["post"]["description"],
         "--tags", ",".join(_hashtags(item["post"]["description"]))],
        report, "youtube")
    st = res.get("status", "error")
    if st == "uploaded":
        return {"status": "uploaded", "video_id": res.get("video_id")}
    if st == "NOT CONFIGURED":
        return {"status": "todo-no-code-route"}
    if st.startswith("QUOTA"):
        report["notes"].append(
            f"POST youtube {item['key']}: API daily quota spent — stays queued")
        return {"status": "quota-queued"}
    report["notes"].append(f"POST youtube {item['key']}: upload error {res}")
    return {"status": "error", "detail": st}


def post_tiktok(item, final_file, dry_run, report):
    """TikTok upload via tt_upload.py (Content Posting API, direct
    post) when tt-oauth.json is configured; otherwise queued as before.
    Platform fact: unaudited TikTok apps can only post SELF_ONLY
    (private) — public posting needs TikTok's app audit; the module
    handles and reports that itself."""
    if not os.path.exists(f"{D}/tt-oauth.json"):
        return {"status": "todo-no-code-route"}
    res = _run_upload_module(
        f"{D}/tt_upload.py",
        ["--file", final_file, "--title", item["post"]["title"]],
        report, "tiktok")
    st = res.get("status", "error")
    if st == "uploaded":
        return {"status": "uploaded", "publish_id": res.get("publish_id"),
                "privacy_level": res.get("privacy_level")}
    if st == "NOT CONFIGURED":
        return {"status": "todo-no-code-route"}
    if st.startswith("QUOTA"):
        report["notes"].append(
            f"POST tiktok {item['key']}: daily cap reached — stays queued")
        return {"status": "quota-queued"}
    report["notes"].append(f"POST tiktok {item['key']}: upload error {res}")
    return {"status": "error", "detail": st}


def queue_for_agent_post(item, final_file, report, pending=("youtube", "tiktok")):
    """Record a finished, gate-passed video in e2e-post-queue.json with
    the platforms still pending, so no upload step can silently lose
    it. An existing entry for the same file gets its pending list
    refreshed (e.g. YouTube uploaded via API, TikTok still pending)."""
    qf = f"{D}/e2e-post-queue.json"
    q = []
    if os.path.exists(qf):
        try:
            q = json.load(open(qf))
        except Exception:
            q = []
    for e in q:
        if e.get("file") == final_file:
            e["pending"] = list(pending)
            json.dump(q, open(qf, "w"), indent=1)
            return
    q.append({"key": item["key"], "file": final_file,
              "title": item["post"]["title"],
              "description": item["post"]["description"],
              "queued_at": now_ct(),
              "pending": list(pending)})
    json.dump(q, open(qf, "w"), indent=1)


def ig_posts_captions():
    r = subprocess.run([IG_CLI, "posts", "--account-id", IG_ACCT],
                       capture_output=True, text=True, timeout=180)
    d = json.loads(r.stdout[r.stdout.index("{"):])
    return [(p.get("post_caption") or "")[:80] for p in d.get("posts", [])]


def post_instagram(items, dry_run, report):
    """Verify-first Instagram posting, same discipline as
    ig-post-backlog-2026-12-30.py: check the live posts list before
    every post, retries 0, stop on daily limit / approval block /
    timeout (timeout = verify-first next run, never blind-retry)."""
    posted = []
    if dry_run:
        for item, _f in items:
            report["notes"].append(
                f"IG dry-run: would verify-first + post {item['key']}")
        return posted
    res_file = f"{D}/e2e-ig-results.json"
    results = []
    if os.path.exists(res_file):
        try:
            results = json.load(open(res_file))
        except Exception:
            results = []
    done = {r["key"] for r in results
            if r.get("status") in ("posted", "already-landed")}
    try:
        caps = ig_posts_captions()
    except Exception:
        caps = []
    for item, final_file in items:
        key = item["key"]
        if key in done:
            continue
        title = item["post"]["title"]
        caption = title + "\n" + item["post"]["description"]
        if any(title[:40] in c for c in caps):
            results.append({"key": key, "status": "already-landed"})
            json.dump(results, open(res_file, "w"), indent=1)
            continue
        ig_file = final_file.replace(".mp4", "-ig.mp4")
        if not os.path.exists(ig_file):
            shutil.copyfile(final_file, ig_file)  # IG copies are identical encodes
        cover = f"{D}/covers/{os.path.basename(final_file)[:-4]}-cover.jpg"
        if not os.path.exists(cover):
            os.makedirs(f"{D}/covers", exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "3", "-i",
                            ig_file, "-frames:v", "1", "-q:v", "3", cover],
                           timeout=120)
        if not os.path.exists(cover):
            results.append({"key": key, "status": "missing-cover"})
            json.dump(results, open(res_file, "w"), indent=1)
            continue
        try:
            r = subprocess.run([IG_CLI, "post-feed", "--account-id", IG_ACCT,
                                "--file", ig_file, "--cover", cover,
                                "--caption", caption, "--retries", "0"],
                               capture_output=True, text=True, timeout=620)
            out = (r.stdout or "") + (r.stderr or "")
            status = "posted" if r.returncode == 0 else "failed"
            results.append({"key": key, "status": status, "tail": out[-200:]})
            json.dump(results, open(res_file, "w"), indent=1)
            if status == "posted":
                posted.append(key)
            if "429" in out or "daily limit" in out.lower():
                report["notes"].append("IG STOP: daily limit")
                break
            if status == "failed" and ("approval" in out.lower()
                                       or "egress" in out.lower()):
                report["notes"].append("IG STOP: approval-blocked")
                break
        except subprocess.TimeoutExpired:
            results.append({"key": key, "status": "timeout-verify-first"})
            json.dump(results, open(res_file, "w"), indent=1)
            report["notes"].append(
                f"IG {key}: timeout — verify-first next run, not retried")
            break
        try:
            caps = ig_posts_captions()
        except Exception:
            pass
    return posted


# ---------------------------------------------------------------------------
# Main chain
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", choices=["morning", "evening"], required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    dry = args.dry_run
    date_str = datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d")

    report = {"ts": now_ct(), "run": args.run, "dry_run": dry,
              "generated": [], "gated_held": [], "built": [],
              "posted": {"yt": [], "tt": [], "ig": []},
              "blocked_reason": None, "notes": []}

    items = held_items()
    slate, slate_fn = slate_items(args.run, date_str)
    items += slate
    if not slate:
        report["notes"].append(
            f"slate: no manifest {os.path.basename(slate_fn)} — slate picks "
            "are an agent-judgment step, nothing generated for the slate")

    # ---- PROBE + GENERATE -------------------------------------------------
    # The probe IS the first missing generation: one attempt, no retries.
    # A limit error anywhere in generation stops all further generation.
    gen_blocked = None
    for item in items:
        if gen_blocked:
            break
        for beat in item["beats"]:
            if clip_ok(beat["path"]):
                continue
            if beat.get("prompt") is None:
                report["gated_held"].append(
                    {"item": item["key"], "beat": beat["name"],
                     "reason": "clip missing and no prompt recorded"})
                continue
            if dry:
                report["notes"].append(
                    f"DRY-RUN probe/generate stubbed: would generate "
                    f"{item['key']}/{beat['name']} -> "
                    f"{os.path.basename(beat['path'])}")
                gen_blocked = "dry-run"
                break
            try:
                generate_clip(beat["prompt"], beat["path"])
                report["generated"].append(
                    f"{item['key']}/{beat['name']}")
            except GenBlocked as e:
                gen_blocked = e.code
                report["blocked_reason"] = (
                    "BLOCKED: generator budget"
                    if e.code == "video_daily_budget_exhausted"
                    else f"BLOCKED: generator limit ({e.code})")
                break
            except Exception as e:  # other generator failure: hard stop too
                gen_blocked = "generator-error"
                report["blocked_reason"] = f"BLOCKED: generator error ({e})"
                break
    if report["blocked_reason"] and not report["generated"]:
        # Probe failed: exit cleanly, no partial work (per spec).
        emit(report, dry)
        return 0

    # ---- GATE + BUILD -----------------------------------------------------
    finished = []  # (item, final_file) ready to post
    for item in items:
        if not all(clip_ok(b["path"]) for b in item["beats"]):
            continue  # still held — missing beats
        held = False
        for beat in item["beats"]:
            med, vals = gate_motion(beat["path"])
            if med is None or med > PSNR_FAIL_DB:
                report["gated_held"].append(
                    {"item": item["key"], "beat": beat["name"],
                     "psnr_median": med, "pairs": vals})
                held = True
        if held:
            continue  # HELD: never built, never posted
        if item.get("final_file") and clip_ok(item["final_file"]):
            info = probe_file(item["final_file"])
            if info and 55 <= info[0] <= 65 and info[1] == 1080 and info[2] == 1920:
                report["built"].append(item["key"] + " (already built)")
                finished.append((item, item["final_file"]))
                continue
        if dry:
            report["notes"].append(
                f"DRY-RUN: {item['key']} beats complete + gate-passed; "
                "would run build script"
                if item.get("build_script") else
                f"DRY-RUN: {item['key']} beats complete + gate-passed; "
                "BUILD TODO (no staged build script)")
            continue
        final = build_episode(item, report)
        if final:
            finished.append((item, final))

    # ---- POST -------------------------------------------------------------
    for item, final_file in finished:
        if dry:
            report["notes"].append(
                f"DRY-RUN: would post {item['key']} (YT TODO, TT TODO, IG)")
            continue
        yt = post_youtube(item, final_file, dry, report)
        tt = post_tiktok(item, final_file, dry, report)
        if yt.get("status") == "uploaded":
            report["posted"]["yt"].append(item["key"])
        if tt.get("status") == "uploaded":
            report["posted"]["tt"].append(item["key"])
        pending = [name for name, res in (("youtube", yt), ("tiktok", tt))
                   if res.get("status") != "uploaded"]
        if pending:
            queue_for_agent_post(item, final_file, report, pending=pending)
            report["notes"].append(
                f"POST {item['key']}: queued for {'/'.join(pending)} "
                f"(yt={yt.get('status')}, tt={tt.get('status')}) "
                "— see e2e-post-queue.json")
    if finished:
        report["posted"]["ig"] = post_instagram(finished, dry, report)

    emit(report, dry)
    return 0


def emit(report, dry):
    line = json.dumps(report, ensure_ascii=False)
    if not dry:
        with open(LOG, "a") as f:
            f.write(line + "\n")
    print(line)


if __name__ == "__main__":
    sys.exit(main())
