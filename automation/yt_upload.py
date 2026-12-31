#!/usr/bin/env python3
"""YouTube Data API v3 upload module for the Zaptec e2e pipeline.

Resumable upload (videos.insert) for Shorts. Python stdlib only.

Auth: OAuth2 refresh-token flow. Credentials live in yt-oauth.json NEXT
TO THIS SCRIPT:
    {"client_id": "...", "client_secret": "...", "refresh_token": "..."}
Create that file once with yt_oauth_setup.py (one-time Google consent).
If yt-oauth.json is absent or incomplete this module prints
{"status": "NOT CONFIGURED", ...} and exits 3 — it never fabricates
credentials and never prompts.

Quota guard: one videos.insert costs 1,600 quota units against the
default 10,000 units/day project quota -> at most ~6 uploads/day.
Usage is tracked in yt-upload-state.json next to this script; when the
day's budget cannot cover another insert, the module prints
{"status": "QUOTA QUEUED", ...} and exits 4 WITHOUT uploading, so the
caller keeps the item in e2e-post-queue.json for a later run. (A
different project quota can be recorded as "daily_unit_budget" in
yt-oauth.json.)

Usage:
  python3 yt_upload.py --file VIDEO.mp4 --title T --description D
                       [--tags a,b,c] [--privacy public|unlisted|private]
                       [--category 24]
Prints exactly one JSON line on stdout:
  {"status": "uploaded", "video_id": "...", "url": "..."}
  {"status": "NOT CONFIGURED", "detail": "..."}
  {"status": "QUOTA QUEUED", "detail": "..."}
  {"status": "error", "detail": "..."}
Exit codes: 0 uploaded, 3 not configured, 4 quota queued, 1 error.
"""
import argparse, http.client, json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "yt-oauth.json")
STATE = os.path.join(HERE, "yt-upload-state.json")
TOKEN_URL = "https://oauth2.googleapis.com/token"
INIT_URL = ("https://www.googleapis.com/upload/youtube/v3/videos"
            "?uploadType=resumable&part=snippet,status")
UNITS_PER_UPLOAD = 1600
DEFAULT_DAILY_BUDGET = 10000
CHUNK = 8 * 1024 * 1024


def emit(status, exit_code, **kw):
    print(json.dumps({"status": status, **kw}, ensure_ascii=False))
    sys.exit(exit_code)


def load_config():
    if not os.path.exists(CONFIG):
        emit("NOT CONFIGURED", 3,
             detail=f"{CONFIG} not found — run yt_oauth_setup.py once "
                    "(one-time Google consent) to create it")
    try:
        cfg = json.load(open(CONFIG))
    except Exception as e:
        emit("NOT CONFIGURED", 3, detail=f"{CONFIG} unreadable: {e}")
    missing = [k for k in ("client_id", "client_secret", "refresh_token")
               if not cfg.get(k)]
    if missing:
        emit("NOT CONFIGURED", 3,
             detail=f"{CONFIG} missing fields: {', '.join(missing)}")
    return cfg


def today_ct():
    return datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d")


def load_state():
    try:
        st = json.load(open(STATE))
    except Exception:
        st = {}
    if st.get("date") != today_ct():
        st = {"date": today_ct(), "uploads": 0, "units": 0}
    return st


def save_state(st):
    json.dump(st, open(STATE, "w"), indent=1)


def refresh_access_token(cfg):
    data = urllib.parse.urlencode({
        "client_id": cfg["client_id"],
        "client_secret": cfg["client_secret"],
        "refresh_token": cfg["refresh_token"],
        "grant_type": "refresh_token",
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["access_token"]


def initiate(token, metadata, size):
    req = urllib.request.Request(INIT_URL, method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/json; charset=UTF-8")
    req.add_header("X-Upload-Content-Type", "video/mp4")
    req.add_header("X-Upload-Content-Length", str(size))
    req.data = json.dumps(metadata).encode()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            loc = r.headers.get("Location")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"initiate failed HTTP {e.code}: "
                           + e.read().decode(errors="replace")[:300])
    if not loc:
        raise RuntimeError("initiate returned no Location header")
    return loc


def put_chunk(session_url, token, data, start, total):
    """One raw PUT (http.client, so a 308 Resume Incomplete is a status,
    not a redirect urllib would try to follow)."""
    u = urllib.parse.urlparse(session_url)
    conn_cls = (http.client.HTTPSConnection if u.scheme == "https"
                else http.client.HTTPConnection)
    conn = conn_cls(u.hostname, u.port or (443 if u.scheme == "https" else 80),
                    timeout=900)
    path = u.path + (("?" + u.query) if u.query else "")
    conn.request("PUT", path, body=data, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "video/mp4",
        "Content-Length": str(len(data)),
        "Content-Range": f"bytes {start}-{start + len(data) - 1}/{total}",
    })
    r = conn.getresponse()
    body = r.read()
    status = r.status
    conn.close()
    return status, body


def upload_chunks(token, session_url, path, size):
    sent = 0
    with open(path, "rb") as f:
        while sent < size:
            chunk = f.read(min(CHUNK, size - sent))
            if not chunk:
                break
            status, body = put_chunk(session_url, token, chunk, sent, size)
            if status in (200, 201):
                return json.loads(body or b"{}")
            if status == 308:  # Resume Incomplete -> chunk accepted, continue
                sent += len(chunk)
                continue
            raise RuntimeError(f"upload failed HTTP {status}: "
                               + body.decode(errors="replace")[:300])
    raise RuntimeError("upload stream ended without a completion response")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--description", default="")
    ap.add_argument("--tags", default="")
    ap.add_argument("--privacy", default="public",
                    choices=["public", "unlisted", "private"])
    ap.add_argument("--category", default="24")
    args = ap.parse_args()

    if not os.path.exists(args.file):
        emit("error", 1, detail=f"file not found: {args.file}")
    cfg = load_config()
    budget = int(cfg.get("daily_unit_budget", DEFAULT_DAILY_BUDGET))
    st = load_state()
    if st["units"] + UNITS_PER_UPLOAD > budget:
        emit("QUOTA QUEUED", 4,
             detail=f"daily quota budget spent ({st['units']}/{budget} units, "
                    f"{st['uploads']} uploads today) — item stays queued")
    try:
        token = refresh_access_token(cfg)
    except Exception as e:
        emit("error", 1, detail=f"token refresh failed: {e}")
    size = os.path.getsize(args.file)
    metadata = {
        "snippet": {
            "title": args.title[:100],
            "description": args.description[:5000],
            "tags": [t.strip() for t in args.tags.split(",") if t.strip()],
            "categoryId": args.category,
        },
        "status": {
            "privacyStatus": args.privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    try:
        session = initiate(token, metadata, size)
        body = upload_chunks(token, session, args.file, size)
    except Exception as e:
        emit("error", 1, detail=str(e))
    st["uploads"] += 1
    st["units"] += UNITS_PER_UPLOAD
    save_state(st)
    vid = body.get("id", "")
    emit("uploaded", 0, video_id=vid,
         url=f"https://youtube.com/shorts/{vid}" if vid else "")


if __name__ == "__main__":
    main()
