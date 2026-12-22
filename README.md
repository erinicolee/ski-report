# Daily ski report for Instagram

Every morning this reads the **Should I Ski Today** app (the same GO / MAYBE / SKIP
call a skier sees), keeps Keystone, Vail, Breckenridge, Copper and Loveland, and makes:

- `card-1.jpg` … `card-6.jpg` — feed carousel: cover card with the day's call, then one bold card per mountain, 1080×1350
- `post.jpg` — the cover card on its own
- `story.jpg` — Story, 1080×1920 (keeps clear of Instagram's top and bottom UI)
- `reel.mp4` — ~15-second Reel with falling snow, 1080×1920, silent track (add trending audio in the app if you like)
- `caption.txt` — caption with each mountain's numbers and hashtags

Colors and fonts match the app: dark green for GO, gold for MAYBE, tan for SKIP;
Bebas Neue, Archivo and Space Mono.

## Try it

    pip install -r requirements.txt
    python -m playwright install chromium
    python make_report.py                          # live app
    python make_report.py --sample sample_app.json # saved data, no browser

## Automate it (GitHub Actions, free)

1. Make a **public** GitHub repo and upload this folder (Instagram has to be able to fetch the
   images by URL, so the generated files are public; they're just the daily report).
2. Settings → Pages → Deploy from branch → `main` / root. Your files will be at
   `https://<you>.github.io/<repo>/`.
3. Instagram side, once:
   - Switch the account to **Professional** (Business or Creator).
   - Done 2026-12-19: Meta developer app "Should I Ski Today Posting" and business portfolio
     "Should I Ski Today" with @shouldiskitoday in it (IG account id 17841460451308358).
   - Business settings → System users → add a system user → assign the Instagram account and the
     app → Generate token (never expires) with `instagram_basic`, `instagram_content_publish`.
4. Repo → Settings → Secrets and variables → Actions:
   - Secrets: `IG_USER_ID`, `IG_ACCESS_TOKEN`
   - Variable `DRY_RUN` = `1` to start (makes everything, posts nothing). Set it to `0` to go live.
5. Actions → "Daily ski report" → **Run workflow** to test. After that it runs daily at
   6:00 AM Mountain Time.

A system-user token doesn't expire; if you remove the system user, make a new token.

## Tuning

- Mountains: `POST_MOUNTAINS` in `skireport/report.py`.
- Limits used for the call (4" snow, 25 mph gusts, 0°F feels-like, the app's defaults): `PREFS` in `skireport/app.py`.
- Post time: the `cron` line in `.github/workflows/daily-ski-report.yml` (UTC).
- Look: `skireport/render.py`. Caption text and hashtags: `skireport/caption.py`.
- Robot one-liners ("A robot told me to skip work today."): `QUIPS` in `skireport/report.py`.
