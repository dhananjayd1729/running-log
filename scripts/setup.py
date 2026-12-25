"""Get your real runs and open your site on this computer.

    python3 scripts/setup.py

The first time, your browser asks you to approve access on Strava. After that,
run it again whenever you want the latest runs. Nothing is put online.
"""
import http.server
import os
import secrets
import sys
import threading
import urllib.parse
import webbrowser
from pathlib import Path

import fetch_strava
from keys_file import read_keys, save_refresh_token
from runs_file import save

SITE = Path(__file__).resolve().parent.parent
PORT = int(os.environ.get("PORT") or 8000)
HOME = f"http://localhost:{PORT}/"
AUTHORIZE_URL = "https://www.strava.com/oauth/authorize"

state = secrets.token_urlsafe(16)
answered = threading.Event()   # Strava has sent the browser back to us
result = {}                    # "code" or "error" from Strava
page = {"ready": False, "message": "Getting your runs from Strava…"}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE), **kwargs)

    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path == "/connected":
            return self.connected(dict(urllib.parse.parse_qsl(url.query)))
        if url.path in ("/", "/index.html") and not page["ready"]:
            return self.say(page["message"], reload="error" not in result)
        # Only the site itself is served, never keys.txt.
        path = urllib.parse.unquote(url.path)
        allowed = path in ("/", "/index.html", "/data/runs.json") or (
            path.startswith("/fonts/") and path.endswith(".woff2") and ".." not in path)
        if not allowed:
            return self.send_error(404)
        super().do_GET()

    def do_HEAD(self):
        self.send_error(405)

    def connected(self, q):
        if q.get("state") != state:
            return self.send_error(400, "Start again from the terminal")
        if not answered.is_set():
            if q.get("error") or not q.get("code"):
                result["error"] = "You didn't approve access on Strava. Run the script again to retry."
            elif "activity:read" not in q.get("scope", ""):
                result["error"] = "The box for viewing your activities was unticked. Run the script again and leave it ticked."
            else:
                result["code"] = q["code"]
            page["message"] = result.get("error", page["message"])
            answered.set()
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def say(self, message, reload):
        refresh = '<meta http-equiv="refresh" content="1">' if reload else ""
        body = (f'<!DOCTYPE html><meta charset="utf-8">{refresh}<title>Running log</title>'
                '<body style="background:#0c0d0e;color:#f3f1ed;font:1.25rem/1.5 system-ui;padding:15vh 8vw">'
                f"{message}").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def approve(keys):
    """Send you to Strava to approve access, then swap the code it returns for tokens."""
    link = AUTHORIZE_URL + "?" + urllib.parse.urlencode({
        "client_id": keys["STRAVA_CLIENT_ID"],
        "redirect_uri": HOME + "connected",
        "response_type": "code",
        "approval_prompt": "force",
        "scope": "activity:read",
        "state": state,
    })
    print("Click Authorize in your browser. If it didn't open, go to:\n" + link, flush=True)
    webbrowser.open(link)
    while not answered.wait(0.5):  # short waits, so Ctrl+C works on Windows
        pass
    if "error" in result:
        sys.exit(result["error"])
    return fetch_strava.request_json(fetch_strava.TOKEN_URL, data={
        "client_id": keys["STRAVA_CLIENT_ID"],
        "client_secret": keys["STRAVA_CLIENT_SECRET"],
        "code": result["code"],
        "grant_type": "authorization_code",
    })


def main():
    keys = read_keys()
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        sys.exit(f"Port {PORT} is in use. Close the other program (maybe this script in another window) and try again.")
    threading.Thread(target=server.serve_forever, daemon=True).start()

    first_time = not keys["STRAVA_REFRESH_TOKEN"]
    try:
        if first_time:
            tokens = approve(keys)
        else:
            tokens = fetch_strava.refresh_tokens(*keys.values())
        if tokens.get("refresh_token"):
            save_refresh_token(tokens["refresh_token"])
        save(fetch_strava.fetch_runs(tokens["access_token"]), "strava-api")
    except SystemExit as e:
        result["error"] = page["message"] = str(e)
        if first_time:
            threading.Event().wait(2)  # let the open browser tab show the message
        raise
    page["ready"] = True
    if not first_time:
        webbrowser.open(HOME)
    print(f"Your site is at {HOME}. Press Ctrl+C here to stop it.", flush=True)
    while True:
        threading.Event().wait(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
