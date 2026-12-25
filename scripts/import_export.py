"""Build data/runs.json from the archive Strava emails you (My Account > Download).

    python scripts/import_export.py export_123.zip
    python scripts/import_export.py activities.csv --tz Asia/Kolkata
"""
import argparse
import csv
import io
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from runs_file import is_run, make_run, save

DATE_FORMATS = ("%b %d, %Y, %I:%M:%S %p", "%d %b %Y, %H:%M:%S", "%Y-%m-%d %H:%M:%S")


def read_text(path):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.split("/")[-1] == "activities.csv"]
            if not names:
                sys.exit("There is no activities.csv in that zip.")
            return z.read(names[0]).decode("utf-8-sig")
    return path.read_text(encoding="utf-8-sig")


def number(text):
    return float((text or "0").replace(",", "") or 0)


def parse_date(text):
    text = text.replace("\u202f", " ").replace("Sept", "Sep").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    sys.exit(f"Could not read this date: {text!r}. Is your Strava account set to English?")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", type=Path)
    p.add_argument("--tz", default="Asia/Kolkata", help="your time zone (dates in the export are in UTC)")
    args = p.parse_args()
    tz = ZoneInfo(args.tz)

    rows = list(csv.reader(io.StringIO(read_text(args.file))))
    if not rows:
        sys.exit("That file is empty.")
    header = [h.strip() for h in rows[0]]

    def columns(name):
        return [i for i, h in enumerate(header) if h == name]

    for name in ("Activity Date", "Activity Type", "Distance", "Moving Time", "Elevation Gain"):
        if not columns(name):
            sys.exit(f"Column {name!r} is missing. Is your Strava account set to English?")
    # The export has two Distance columns: first in km or miles, then in metres.
    if len(columns("Distance")) < 2:
        sys.exit("Expected two Distance columns, so the unit is unclear. Nothing was written.")
    day, kind = columns("Activity Date")[0], columns("Activity Type")[0]
    metres, moving, climb = (columns(n)[-1] for n in ("Distance", "Moving Time", "Elevation Gain"))

    runs = []
    for row in rows[1:]:
        if len(row) < len(header) or not is_run(row[kind]):
            continue
        local = parse_date(row[day]).replace(tzinfo=timezone.utc).astimezone(tz)
        runs.append(make_run(local.date().isoformat(), number(row[metres]), number(row[moving]), number(row[climb])))
    if not runs:
        sys.exit("No runs found in that file. Nothing was written.")

    paces = sorted(r["pace_s_per_km"] for r in runs if r["pace_s_per_km"])
    if paces and not 120 <= paces[len(paces) // 2] <= 1800:
        sys.exit("The paces look wrong, so the distance unit may have changed. Nothing was written.")
    save(runs, "strava-export")


if __name__ == "__main__":
    main()
