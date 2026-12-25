"""Shared by both data scripts: turns one run into a record and saves the file."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "runs.json"
RUN_TYPES = {"run", "trailrun", "virtualrun"}


def is_run(kind):
    return (kind or "").replace(" ", "").lower() in RUN_TYPES


def make_run(date, distance_m, moving_time_s, elevation_m):
    """date is the local day as YYYY-MM-DD. The start time and place are left out on purpose."""
    distance_m = float(distance_m or 0)
    moving_time_s = int(float(moving_time_s or 0))
    pace = round(moving_time_s / (distance_m / 1000)) if distance_m > 0 else None
    return {
        "date": date,
        "distance_m": round(distance_m, 1),
        "moving_time_s": moving_time_s,
        "pace_s_per_km": pace,
        "elevation_m": round(float(elevation_m or 0), 1),
    }


def save(runs, source, path=None):
    """Write the file only if the runs changed. Returns True if it was written."""
    path = Path(path or os.environ.get("RUNS_FILE") or DEFAULT_PATH)
    runs = sorted(runs, key=lambda r: (r["date"], r["distance_m"]), reverse=True)
    if path.exists():
        old = json.loads(path.read_text())
        if old.get("source") == source and old.get("runs") == runs:
            print(f"No change: {len(runs)} runs.")
            return False
    body = {
        "source": source,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runs": runs,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(body, indent=1) + "\n")
    tmp.replace(path)
    print(f"Saved {len(runs)} runs.")
    return True
