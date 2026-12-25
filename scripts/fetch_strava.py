"""Pull all your runs from the Strava API into data/runs.json.

Needs STRAVA_CLIENT_ID, STRAVA_CLIENT_SECRET and STRAVA_REFRESH_TOKEN in the
environment. Uses only the Python standard library.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

from runs_file import is_run, make_run, save

# Strava is moving to https://api-v3.strava.com (available from 4 January 2027).
# To switch, set STRAVA_API_BASE; no code change needed.
API_BASE = (os.environ.get("STRAVA_API_BASE") or "https://www.strava.com/api/v3").rstrip("/")
TOKEN_URL = os.environ.get("STRAVA_TOKEN_URL") or "https://www.strava.com/oauth/token"
PER_PAGE = 200


def request_json(url, data=None, token=None):
    req = urllib.request.Request(url)
    if data is not None:
        req.data = urllib.parse.urlencode(data).encode()
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        hints = {
            400: "Check the client ID, client secret and refresh token.",
            401: "The token was refused. It needs the activity:read scope (see README).",
            403: "Strava refused access. Check that your subscription is active.",
            429: "Rate limit reached. The next run will try again.",
        }
        sys.exit(f"Strava answered {e.code}. {hints.get(e.code, 'Try again later.')}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach Strava: {e.reason}")


def refresh_tokens(client_id, secret, refresh):
    """Swap the refresh token for a working access token. Strava may also send a new refresh token."""
    return request_json(TOKEN_URL, data={
        "client_id": client_id,
        "client_secret": secret,
        "refresh_token": refresh,
        "grant_type": "refresh_token",
    })


def get_activities(token):
    page = 1
    while True:
        query = urllib.parse.urlencode({"page": page, "per_page": PER_PAGE})
        batch = request_json(f"{API_BASE}/athlete/activities?{query}", token=token)
        if not batch:
            return
        yield from batch
        page += 1


def fetch_runs(token):
    """All your runs, except the ones set to Only You."""
    runs = []
    for a in get_activities(token):
        if not is_run(a.get("sport_type") or a.get("type")):
            continue
        if a.get("private") or a.get("visibility") == "only_me":
            continue
        runs.append(make_run(
            a["start_date_local"][:10],
            a.get("distance"),
            a.get("moving_time"),
            a.get("total_elevation_gain"),
        ))
    return runs


def main():
    names = ("STRAVA_CLIENT_ID", "STRAVA_CLIENT_SECRET", "STRAVA_REFRESH_TOKEN")
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        sys.exit("Missing: " + ", ".join(missing))
    client_id, secret, refresh = (os.environ[n].strip() for n in names)
    answer = refresh_tokens(client_id, secret, refresh)
    if answer.get("refresh_token") not in (None, refresh):
        # The new token is never printed, because Action logs can be public.
        print("::warning::Strava issued a new refresh token. If the next run fails, "
              "run setup.py and then publish.py again on your computer.")
    save(fetch_runs(answer["access_token"]), "strava-api")


if __name__ == "__main__":
    main()
