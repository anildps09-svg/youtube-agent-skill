#!/usr/bin/env python3
"""TikTok Content Posting API upload module for the Zaptec e2e pipeline.

PLATFORM FACT (read before changing): with TikTok's Content Posting
API, an app that has NOT passed TikTok's app audit can only create
posts with privacy level SELF_ONLY (visible only to the creator).
Posting publicly (PUBLIC_TO_EVERYONE) requires an audited app with the
video.publish scope approved for public posts. This module therefore
defaults to SELF_ONLY and sends PUBLIC_TO_EVERYONE only when
tt-oauth.json sets "audited": true; a --privacy request for public
posting on an unaudited app is clamped to SELF_ONLY and the clamp is
reported in the output JSON ("privacy_clamped": true).

Auth: OAuth2 refresh-token flow. Credentials live in tt-oauth.json NEXT
TO THIS SCRIPT:
    {"client_key": "...", "client_secret": "...",
     "refresh_token": "...", "audited": false}
Optional: "daily_cap": N — when set and today's count in
tt-upload-state.json reaches it, the module reports QUOTA QUEUED
(exit 4) without uploading. If tt-oauth.json is absent or incomplete
the module prints {"status": "NOT CONFIGURED", ...} and exits 3 — it
never fabricates credentials and never prompts.

Flow: refresh access token -> creator_info query (required by the API
before posting) -> video/init with source FILE_UPLOAD -> PUT the file
to the returned upload_url in chunks -> one status/fetch. Upload is
"uploaded" once TikTok accepts the bytes; publishing finishes
asynchronously on TikTok's side (publish_id + status are reported).

Usage:
  python3 tt_upload.py --file VIDEO.mp4 --title T
                       [--privacy SELF_ONLY|PUBLIC_TO_EVERYONE|...]
Prints exactly one JSON line on stdout. Exit codes: 0 uploaded,
3 not configured, 4 quota queued, 1 error.
"""
import argparse, http.client, json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "tt-oauth.json")
STATE = os.path.join(HERE, "tt-upload-state.json")
TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
CREATOR_INFO_URL = "https://open.tiktokapis.com/v2/post/publish/creator_info/query/"
INIT_URL = "https://open.tiktokapis.com/v2/post/publish/video/init/"
STATUS_URL = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"
MAX_CHUNK = 64 * 1024 * 1024  # TikTok chunk size must be 5 MB..64 MB


def emit(status, exit_code, **kw):
    print(json.dumps({"status": status, **kw}, ensure_ascii=False))
    sys.exit(exit_code)


def load_config():
    if not os.path.exists(CONFIG):
        emit("NOT CONFIGURED", 3,
             detail=f"{CONFIG} not found — complete the TikTok developer "
                    "app + OAuth setup once to create it")
    try:
        cfg = json.load(open(CONFIG))
    except Exception as e:
        emit("NOT CONFIGURED", 3, detail=f"{CONFIG} unreadable: {e}")
    missing = [k for k in ("client_key", "client_secret", "refresh_token")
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
        st = {"date": today_ct(), "uploads": 0}
    return st


def api_post(url, token, payload):
    req = urllib.request.Request(url, method="POST")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/json; charset=UTF-8")
    req.data = json.dumps(payload).encode()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{url.rsplit('/', 2)[-2]} HTTP {e.code}: "
                           + e.read().decode(errors="replace")[:300])


def check_api(resp, what):
    err = resp.get("error") or {}
    if err.get("code") not in (None, "ok"):
        raise RuntimeError(f"{what}: {err.get('code')} {err.get('message', '')}".strip())
    return resp.get("data") or {}


def refresh_access_token(cfg):
    data = urllib.parse.urlencode({
        "client_key": cfg["client_key"],
        "client_secret": cfg["client_secret"],
        "grant_type": "refresh_token",
        "refresh_token": cfg["refresh_token"],
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=data, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"token refresh HTTP {e.code}: "
                           + e.read().decode(errors="replace")[:300])
    if body.get("error"):
        raise RuntimeError(f"token refresh failed: {body.get('error')} "
                           f"{body.get('error_description', '')}".strip())
    if not body.get("access_token"):
        raise RuntimeError("token refresh returned no access_token")
    return body["access_token"]


def put_chunk(upload_url, data, start, total):
    u = urllib.parse.urlparse(upload_url)
    conn_cls = (http.client.HTTPSConnection if u.scheme == "https"
                else http.client.HTTPConnection)
    conn = conn_cls(u.hostname, u.port or (443 if u.scheme == "https" else 80),
                    timeout=900)
    path = u.path + (("?" + u.query) if u.query else "")
    conn.request("PUT", path, body=data, headers={
        "Content-Type": "video/mp4",
        "Content-Length": str(len(data)),
        "Content-Range": f"bytes {start}-{start + len(data) - 1}/{total}",
    })
    r = conn.getresponse()
    r.read()
    status = r.status
    conn.close()
    return status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--privacy", default=None,
                    help="SELF_ONLY (default) or PUBLIC_TO_EVERYONE "
                         "(audited apps only)")
    args = ap.parse_args()

    if not os.path.exists(args.file):
        emit("error", 1, detail=f"file not found: {args.file}")
    cfg = load_config()
    st = load_state()
    cap = cfg.get("daily_cap")
    if cap and st["uploads"] >= int(cap):
        emit("QUOTA QUEUED", 4,
             detail=f"daily_cap {cap} reached ({st['uploads']} uploads today) "
                    "— item stays queued")

    audited = bool(cfg.get("audited"))
    privacy = args.privacy or ("PUBLIC_TO_EVERYONE" if audited else "SELF_ONLY")
    clamped = False
    if privacy == "PUBLIC_TO_EVERYONE" and not audited:
        privacy = "SELF_ONLY"  # unaudited apps can only post privately
        clamped = True

    try:
        token = refresh_access_token(cfg)
        check_api(api_post(CREATOR_INFO_URL, token, {}), "creator_info")
        size = os.path.getsize(args.file)
        if size <= MAX_CHUNK:
            chunk_size, total_chunks = size, 1
        else:
            chunk_size = MAX_CHUNK
            total_chunks = size // chunk_size + (1 if size % chunk_size else 0)
        data = check_api(api_post(INIT_URL, token, {
            "post_info": {
                "title": args.title[:2200],
                "privacy_level": privacy,
                "disable_duet": False,
                "disable_stitch": False,
                "disable_comment": False,
                "video_cover_timestamp_ms": 3000,
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": size,
                "chunk_size": chunk_size,
                "total_chunk_count": total_chunks,
            },
        }), "video/init")
        publish_id, upload_url = data.get("publish_id"), data.get("upload_url")
        if not publish_id or not upload_url:
            raise RuntimeError(f"video/init returned no publish_id/upload_url: {data}")
        sent = 0
        with open(args.file, "rb") as f:
            while sent < size:
                chunk = f.read(min(chunk_size, size - sent))
                if not chunk:
                    break
                status = put_chunk(upload_url, chunk, sent, size)
                if status not in (200, 201, 206):
                    raise RuntimeError(f"chunk upload HTTP {status} at byte {sent}")
                sent += len(chunk)
        publish_status = None
        try:
            sdata = check_api(api_post(STATUS_URL, token,
                                       {"publish_id": publish_id}), "status/fetch")
            publish_status = sdata.get("status")
        except Exception:
            pass  # upload already accepted; status fetch is best-effort
    except Exception as e:
        emit("error", 1, detail=str(e))
    st["uploads"] += 1
    json.dump(st, open(STATE, "w"), indent=1)
    emit("uploaded", 0, publish_id=publish_id, privacy_level=privacy,
         privacy_clamped=clamped, publish_status=publish_status,
         note=("unaudited app: post is private (SELF_ONLY) until the app "
               "passes TikTok's audit" if privacy == "SELF_ONLY" else ""))


if __name__ == "__main__":
    main()
