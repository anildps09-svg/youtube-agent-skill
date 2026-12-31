#!/usr/bin/env python3
"""One-time OAuth consent setup for yt_upload.py (Zaptec e2e pipeline).

Run ONCE, interactively, when Anil is present for the Google sign-in:

  python3 yt_oauth_setup.py --client-secret-file /path/to/client_secret.json
  # or: python3 yt_oauth_setup.py --client-id ID --client-secret SECRET

It prints (and tries to open) the Google consent URL, waits on a
localhost loopback redirect for the authorization code, exchanges the
code for a refresh token, and writes yt-oauth.json (mode 600) next to
this script. The refresh token is never printed or logged.

If no OAuth client credentials are supplied, it prints the Google Cloud
Console setup instructions and exits 3 (NOT CONFIGURED) — nothing is
fabricated and no file is written.

One-time prerequisites (Google Cloud Console, Anil's Google account):
  1. Create a project, enable "YouTube Data API v3".
  2. OAuth consent screen: External, app name "Zaptec Uploader",
     add the scope .../auth/youtube.upload, add Anil as a test user.
  3. Create an OAuth client ID of type "Desktop app", download the
     client JSON, and pass it here with --client-secret-file.
"""
import argparse, http.server, json, os, sys, urllib.parse, urllib.request, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "yt-oauth.json")
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPE = "https://www.googleapis.com/auth/youtube.upload"

INSTRUCTIONS = """NOT CONFIGURED — no OAuth client credentials supplied.

One-time setup (about 5 minutes, in Anil's Google account):
  1. console.cloud.google.com -> create a project -> APIs & Services ->
     Library -> enable "YouTube Data API v3".
  2. APIs & Services -> OAuth consent screen: External, app name
     "Zaptec Uploader", add scope ".../auth/youtube.upload", add
     anildps09@gmail.com as a test user.
  3. APIs & Services -> Credentials -> Create credentials -> OAuth
     client ID -> type "Desktop app" -> Download JSON.
  4. Re-run:  python3 yt_oauth_setup.py --client-secret-file <that JSON>
     and approve the consent screen once. That writes yt-oauth.json,
     after which yt_upload.py (and the e2e pipeline) can upload with no
     further sign-ins. Note the default API quota allows ~6 uploads/day;
     a quota increase can be requested in the same console."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client-secret-file",
                    help="OAuth client JSON downloaded from Google Cloud Console")
    ap.add_argument("--client-id")
    ap.add_argument("--client-secret")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()

    cid, secret = args.client_id, args.client_secret
    if args.client_secret_file:
        try:
            d = json.load(open(args.client_secret_file))
            blob = d.get("installed") or d.get("web") or {}
            cid = cid or blob.get("client_id")
            secret = secret or blob.get("client_secret")
        except Exception as e:
            print(json.dumps({"status": "error",
                              "detail": f"client secret file unreadable: {e}"}))
            return 1
    if not cid or not secret:
        print(INSTRUCTIONS)
        print(json.dumps({"status": "NOT CONFIGURED",
                          "detail": "no OAuth client credentials supplied"}))
        return 3

    redirect = f"http://localhost:{args.port}/"
    url = AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": cid,
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
    })
    print("Open this Google consent URL and approve access:\n" + url, flush=True)
    try:
        webbrowser.open(url)
    except Exception:
        pass

    got = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" in q:
                got["code"] = q["code"][0]
            if "error" in q:
                got["error"] = q["error"][0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body><h2>Zaptec YouTube authorization "
                             b"received. You can close this tab.</h2></body></html>")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Waiting for the consent redirect on {redirect} ...", flush=True)
    while "code" not in got and "error" not in got:
        srv.handle_request()
    srv.server_close()
    if "code" not in got:
        print(json.dumps({"status": "error",
                          "detail": f"consent failed: {got.get('error', 'no code')}"}))
        return 1

    data = urllib.parse.urlencode({
        "code": got["code"],
        "client_id": cid,
        "client_secret": secret,
        "redirect_uri": redirect,
        "grant_type": "authorization_code",
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            tok = json.load(r)
    except Exception as e:
        print(json.dumps({"status": "error", "detail": f"code exchange failed: {e}"}))
        return 1
    if not tok.get("refresh_token"):
        print(json.dumps({"status": "error",
                          "detail": "no refresh_token in the token response — "
                                    "revoke any prior grant at "
                                    "myaccount.google.com/permissions and re-run"}))
        return 1

    payload = {"client_id": cid, "client_secret": secret,
               "refresh_token": tok["refresh_token"]}
    fd = os.open(OUT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(payload, f, indent=1)
    os.chmod(OUT, 0o600)
    print(json.dumps({"status": "configured", "path": OUT,
                      "note": "yt_upload.py is now active for the e2e pipeline"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
