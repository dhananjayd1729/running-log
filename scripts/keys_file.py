"""Reads and updates keys.txt, which stays on your computer."""
import os
import sys
from pathlib import Path

NAMES = ("STRAVA_CLIENT_ID", "STRAVA_CLIENT_SECRET", "STRAVA_REFRESH_TOKEN")
PATH = Path(os.environ.get("KEYS_FILE") or Path(__file__).resolve().parent.parent / "keys.txt")


def read_keys():
    if not PATH.exists():
        sys.exit("keys.txt is missing. Copy it again from the zip.")
    keys = dict.fromkeys(NAMES, "")
    for line in PATH.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep and name.strip() in keys:
            keys[name.strip()] = value.strip().strip("\"'")
    if not keys["STRAVA_CLIENT_ID"] or not keys["STRAVA_CLIENT_SECRET"]:
        sys.exit("Open keys.txt, paste your Client ID and Client Secret after the = signs, save it, and run this again.")
    if not keys["STRAVA_CLIENT_ID"].isdigit():
        sys.exit("The Client ID in keys.txt should be a number. Check that the two keys aren't swapped.")
    return keys


def save_refresh_token(token):
    lines = PATH.read_text(encoding="utf-8-sig").splitlines()
    kept = [line for line in lines if line.partition("=")[0].strip() != "STRAVA_REFRESH_TOKEN"]
    PATH.write_text("\n".join(kept + [f"STRAVA_REFRESH_TOKEN={token}"]) + "\n", encoding="utf-8")
