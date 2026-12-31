#!/usr/bin/env python3
"""Post the pending Instagram Reels backlog (Dec 25-26 slates) to @anilzaptech.
Deterministic script: verify-first against the live posts list, retries 0,
stops on IG daily limit. Run by hand or by cron; no agent needed.
Queue is oldest-first. Results: ig-backlog-2026-12-30-results.json
"""
import subprocess, json, os, sys, shutil

D = "/home/hatch/workspace/youtube/zaptechdaily"
ACCT = "17841478225265837"
RES = f"{D}/ig-backlog-2026-12-30-results.json"
LIMIT = int(os.environ.get("LIMIT", "0"))  # 0 = all

def load(fn):
    d = json.load(open(f"{D}/{fn}"))
    return d if isinstance(d, list) else (d.get("items") or d.get("videos") or [d])

queue = []  # [key, video_file, cover_path, caption]
def add(key, file, ig, cover, title, desc):
    queue.append([key, ig or file, cover, title + "\n" + desc])

# 1) Dec 25 morning verify-first pair
for i in load("manifest-morning-post-2026-12-25.json"):
    if i.get("key") in ("cozy-092", "discipline-086"):
        ig = i["file"].replace(".mp4", "-ig.mp4")
        add("dec25am-" + i["key"], i["file"], ig, i["cover"], i["title"], i["description"])
# 2) Dec 25 evening 14
for i in load("manifest-evening-post-2026-12-25.json"):
    if "cricket" in i.get("key", ""):
        continue
    add("dec25eve-" + i.get("key", "?"), i["file"], i.get("ig"), i.get("cover"), i["title"], i["description"])
# 3) Dec 26 morning Food 116
for i in load("manifest-morning-D-2026-12-26.json"):
    if i.get("id") == "food116":
        add("dec26-food116", i["file"], i["ig_file"], i["cover"], i["title"], i["description"])
# 4) Dec 26 evening 3 (posted YT/TT that night; IG copies made here as plain copies)
eve = [
    ("dec26eve-cozy-094", "video-094-snowy-mountain-village.mp4", "covers/video-094-snowy-mountain-village-cover.jpg",
     "The Morning After Christmas in a Snowy Mountain Village 🎄 #shorts",
     "The village wakes up quiet under fresh snow — warm windows, curling woodsmoke, and a frozen stream in the first light of dawn.\nFollow Zaptec for a calm cozy moment every day.\n#CozyAnime #VillageLife #PeacefulVibes #AnimeAesthetic #shorts"),
]
for i in load("manifest-evening-E1-2026-12-26.json"):
    if i.get("key") == "DISCIPLINE 088":
        eve.append(("dec26eve-discipline-088", "discipline-wolf-storm-2026-12-26.mp4", i["cover"], i["title"], i["description"]))
    if i.get("key") == "MYTHOLOGY 083":
        eve.append(("dec26eve-mythology-083", "mythology-vamana-steps-2026-12-26.mp4", i["cover"], i["title"], i["description"]))
for key, f, cov, t, desc in eve:
    add(key, f, f.replace(".mp4", "-ig.mp4"), cov, t, desc)

def posts_captions():
    r = subprocess.run(["/opt/hatch/bin/instagram-cli", "posts", "--account-id", ACCT],
                       capture_output=True, text=True, timeout=180)
    d = json.loads(r.stdout[r.stdout.index("{"):])
    return [(p.get("post_caption") or "")[:80] for p in d.get("posts", [])]

results = []
if os.path.exists(RES):
    results = json.load(open(RES))
done_keys = {r["key"] for r in results if r.get("status") in ("posted", "already-landed")}
try:
    caps = posts_captions()
except Exception:
    caps = []

posted_count = 0
for key, vf, cf, caption in queue:
    if key in done_keys:
        continue
    if LIMIT and posted_count >= LIMIT:
        break
    title = caption.split("\n")[0]
    if any(title[:40] in c for c in caps):
        results.append({"key": key, "status": "already-landed"})
        json.dump(results, open(RES, "w"), indent=1)
        continue
    video = f"{D}/{vf}"
    src = f"{D}/{vf.replace('-ig.mp4', '.mp4')}"
    if not os.path.exists(video) and os.path.exists(src):
        shutil.copyfile(src, video)  # IG copies are identical encodes
    cover = f"{D}/{cf}"
    if not os.path.exists(video):
        results.append({"key": key, "status": "missing-file"})
        json.dump(results, open(RES, "w"), indent=1)
        continue
    if not os.path.exists(cover):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "3", "-i", video,
                        "-frames:v", "1", "-q:v", "3", cover], timeout=120)
    if not os.path.exists(cover):
        results.append({"key": key, "status": "missing-cover"})
        json.dump(results, open(RES, "w"), indent=1)
        continue
    try:
        r = subprocess.run(["/opt/hatch/bin/instagram-cli", "post-feed", "--account-id", ACCT,
                            "--file", video, "--cover", cover, "--caption", caption, "--retries", "0"],
                           capture_output=True, text=True, timeout=620)
        out = (r.stdout or "") + (r.stderr or "")
        url = ""
        try:
            dd = json.loads(r.stdout[r.stdout.index("{"):])
            url = dd.get("url") or dd.get("post", {}).get("url", "")
        except Exception:
            pass
        status = "posted" if r.returncode == 0 else "failed"
        results.append({"key": key, "status": status, "url": url, "tail": out[-200:]})
        if status == "posted":
            posted_count += 1
        json.dump(results, open(RES, "w"), indent=1)
        if "429" in out or "Daily Limit" in out or "daily limit" in out.lower():
            results.append({"key": "STOP", "status": "daily-limit"})
            json.dump(results, open(RES, "w"), indent=1)
            break
        if status == "failed" and ("approval" in out.lower() or "egress" in out.lower()):
            results.append({"key": "STOP", "status": "approval-blocked", "tail": out[-200:]})
            json.dump(results, open(RES, "w"), indent=1)
            break
    except subprocess.TimeoutExpired:
        results.append({"key": key, "status": "timeout-verify-first"})
        json.dump(results, open(RES, "w"), indent=1)
        break
    try:
        caps = posts_captions()
    except Exception:
        pass

print(json.dumps(results, indent=1))
