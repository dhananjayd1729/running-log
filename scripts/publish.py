"""Put the site on GitHub Pages and switch on the hourly update.

    python3 scripts/publish.py

Run setup.py first. Needs git and the GitHub command line tool (https://cli.github.com),
signed in once with:  gh auth login
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from keys_file import NAMES, read_keys

SITE = Path(__file__).resolve().parent.parent
REPO = "running-log"


def run(*command, send=None, check=True):
    done = subprocess.run(command, cwd=SITE, input=send, capture_output=True, text=True)
    if check and done.returncode:
        sys.exit(f"This step failed: {' '.join(command[:3])}\n{(done.stderr or done.stdout).strip()}")
    return done


def main():
    for tool, where in (("git", "https://git-scm.com"), ("gh", "https://cli.github.com")):
        if not shutil.which(tool):
            sys.exit(f"Install {tool} first: {where}")
    if run("gh", "auth", "status", check=False).returncode:
        sys.exit("Sign in to GitHub first. Run: gh auth login")
    source = json.loads((SITE / "data" / "runs.json").read_text())["source"]
    if source == "sample":
        sys.exit("The page still has made-up runs. Run python3 scripts/setup.py first.")
    hourly = source == "strava-api"  # an archive from Strava needs no keys and no hourly update
    keys = read_keys() if hourly else {}

    print("This makes your run dates, distances, times and elevation public.")
    if hourly:
        print("Strava's API rules say this data may be shown only to you, so Strava could switch off your API access.")
    if input("Type yes to publish: ").strip().lower() != "yes":
        sys.exit("Nothing was published.")

    user = json.loads(run("gh", "api", "user").stdout)
    full = f"{user['login']}/{REPO}"
    if not (SITE / ".git").exists():
        run("git", "init")
        run("git", "symbolic-ref", "HEAD", "refs/heads/main")
    # Stop before anything is uploaded if the keys file would go with it
    if run("git", "check-ignore", "-q", "keys.txt", check=False).returncode or \
            run("git", "ls-files", "keys.txt").stdout.strip():
        sys.exit("keys.txt is not protected by .gitignore. Nothing was uploaded.")
    run("git", "add", "-A")
    if run("git", "status", "--porcelain").stdout.strip():
        run("git", "-c", f"user.name={user['login']}",
            "-c", f"user.email={user['id']}+{user['login']}@users.noreply.github.com",
            "commit", "-m", "Update site")

    run("gh", "auth", "setup-git")
    if run("git", "remote", "get-url", "origin", check=False).returncode:
        run("gh", "repo", "create", full, "--public")
        run("git", "remote", "add", "origin", f"https://github.com/{full}.git")
    for name in NAMES if hourly else ():
        run("gh", "secret", "set", name, "--repo", full, send=keys[name])  # sent privately, never printed

    if run("git", "ls-remote", "--heads", "origin", "main").stdout.strip():
        run("git", "-c", f"user.name={user['login']}",
            "-c", f"user.email={user['id']}+{user['login']}@users.noreply.github.com",
            "pull", "--rebase", "-X", "theirs", "origin", "main")
    pushed = run("git", "push", "-u", "origin", "main", check=False)
    if pushed.returncode:
        hint = "\nRun this, then try again: gh auth refresh -s workflow" if "workflow" in pushed.stderr else ""
        sys.exit(f"The upload failed.\n{pushed.stderr.strip()}{hint}")

    if run("gh", "api", f"repos/{full}/pages", check=False).returncode:
        run("gh", "api", "-X", "POST", f"repos/{full}/pages", "-f", "build_type=workflow")
    run("gh", "workflow", "run", "update.yml", "--repo", full)
    print(f"Done. In a few minutes your site is at https://{user['login'].lower()}.github.io/{REPO}/\n"
          f"Progress: https://github.com/{full}/actions")


if __name__ == "__main__":
    main()
