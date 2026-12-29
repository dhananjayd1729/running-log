# Running log

A page of your runs, hosted on GitHub Pages. It reads `data/runs.json`. The file holds only the date, distance, time, pace and elevation of each run: no names, places or start times.

You need Python 3.9 or newer. On Windows, type `python` instead of `python3`.

## 1. Get your runs

1. Create an app at https://www.strava.com/settings/api with **Authorization Callback Domain** set to `localhost`. This needs a Strava subscription.
2. Open `keys.txt` and paste in your Client ID and Client Secret.
3. In this folder, run:

```
python3 scripts/setup.py
```

Your browser opens Strava. Click **Authorize**, and your site opens with your real runs. It is only on your computer. Run the same command again whenever you want the latest runs.

Runs set to "Only You" are left out. Followers-only runs are included.

## 2. Put it online

**Read this first.** Strava's [API Policy](https://www.strava.com/legal/api_policy) says data from the API may be shown only to the athlete it belongs to (2.3), and may not be kept for more than 7 days (6.2). A public page that keeps your run history doesn't fit either rule, even though the runs are yours. Strava can withdraw your API access for it. You can ask for permission at developers@strava.com.

If you want to go ahead, install the [GitHub command line tool](https://cli.github.com), then run:

```
gh auth login
python3 scripts/publish.py
```

It creates a public repo called `running-log`, stores your keys as GitHub secrets, switches on GitHub Pages and starts the hourly update. GitHub may email you about one failed run at the start, from before Pages was switched on. GitHub also sometimes starts hourly runs late.

After you change the page, run `publish.py` again.

**Never upload this folder through the GitHub website.** That would skip the rule that keeps `keys.txt` private. If your keys ever get out, make a new Client Secret on the Strava page above.

Strava is moving its API to a new address, available from 4 January 2027. To switch, add a variable called `STRAVA_API_BASE` with the value `https://api-v3.strava.com` in the repo, under **Settings > Secrets and variables > Actions > Variables**.

## Without the API

Strava can also email you an archive of your account (**Settings > My Account > Download your account**), with a limit on how often you can ask. To load it:

```
python3 scripts/import_export.py ~/Downloads/export_123.zip
```

The archive includes private runs. `publish.py` works with this too, and leaves the hourly update off.

## Change the daily grid

The colour steps are 5, 10 and 15 km. To move them, edit `DAY_STEPS` and `DAY_NAMES` in `index.html`.

## Look at it without fetching new runs

```
python3 -m http.server --bind 127.0.0.1
```

Then open http://localhost:8000. Opening `index.html` directly won't load the data.

Fonts: Barlow and Barlow Condensed, under the SIL Open Font License (`fonts/OFL.txt`).

.
