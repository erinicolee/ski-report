"""Read today's report from the Should I Ski Today web app with a headless browser.

The app makes the GO / MAYBE / SKIP call in the page itself, so we load it the
same way a skier would: read the call on the home screen, then tap that day in
the "Your mountains" grid to read every mountain's numbers.
"""
import json
import sys
import os
import time
from pathlib import Path

APP_URL = "https://shouldiskitoday.web.app/"
# Default limits from the app's own setup screen; pass "none" = all 8 mountains.
PREFS = {"version": 1, "pass": "none", "snowTargetIn": 4, "area": "central", "windLimitMph": 25, "coldLimitF": 0}
# Same limits, but no new snow needed: the call for skiers happy on groomers.
GROOMER_PREFS = {**PREFS, "snowTargetIn": 0}
# No new snow needed and wind set to "Any" (the app stores that as null); cold limit stays.
ANYWIND_PREFS = {**PREFS, "snowTargetIn": 0, "windLimitMph": None}
PROFILES = {"powder": PREFS, "groomer": GROOMER_PREFS, "anywind": ANYWIND_PREFS}
HERE = Path(__file__).parent
HOME_JS = (HERE / "extract_home.js").read_text()
DAY_JS = (HERE / "extract_day.js").read_text()
DAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


def _read_once(page, timeout_s):
    page.goto(APP_URL, wait_until="networkidle")
    page.wait_for_selector(".grid button.gcell", timeout=timeout_s * 1000)
    page.wait_for_timeout(1500)
    home = page.evaluate(HOME_JS)
    if not home or not home["cells"]:
        raise RuntimeError("Could not read the app's home screen")
    # Which grid column is the day the hero call is about? ("THU · DEC 24" -> the THU column, or "Today")
    hero_day = home["kicker"].split("·")[0].strip().upper()[:3]
    heads = [h.upper()[:3] for h in home["heads"]]
    col = heads.index(hero_day) if hero_day in heads else 0
    if hero_day not in heads and len(heads) > 1:
        # "Today" / "Tomorrow" columns: today's weekday is "Today", tomorrow's is column 1
        today = DAYS[time.localtime().tm_wday] if os.environ.get("TZ") else None
        col = 0 if hero_day == today or today is None else 1
    # The hero mountain's own square just scrolls up, so tap another mountain on that day.
    page.click(f".grid button.gcell[data-day='{col}']:not(.pick)")
    page.wait_for_selector("section.daytable .trow.dayrow", timeout=30000)
    day = page.evaluate(DAY_JS)
    return home, col, day


def read_report(timeout_s=90, tries=3, prefs=None):
    prefs = prefs or PREFS
    from playwright.sync_api import sync_playwright

    last = None
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        for attempt in range(tries):
            page = browser.new_page(viewport={"width": 430, "height": 900}, timezone_id="America/Denver")
            page.add_init_script(
                f"localStorage.setItem('sist.preferences.v1', {json.dumps(json.dumps(prefs))});"
                "localStorage.setItem('whats-new-seen', '2099-01-01');"
            )
            try:
                home, col, day = _read_once(page, timeout_s)
                break
            except Exception as e:  # slow app or network: try again with a fresh page
                last = e
                print(f"read attempt {attempt + 1} failed: {e!r}"[:300], file=sys.stderr)
                page.close()
                time.sleep(20)
        else:
            browser.close()
            raise RuntimeError(f"Could not read the app after {tries} tries") from last
        browser.close()
    return to_report(home, col, day)


def to_report(home, col, day):
    title = day["title"].upper()               # "TODAY · DEC 24" / "TOMORROW · DEC 25"
    when = "TOMORROW" if title.startswith("TOMORROW") else "TODAY"
    # Outlook: each later day's top pick, in the old days-table shape report.py expects.
    days = []
    for d in range(col + 1, len(home["heads"])):
        picks = [c for c in home["cells"] if c["day"] == d and c["pick"]]
        if picks:
            p = picks[0]
            days.append({"cells": [home["heads"][d].upper()[:3] + p["name"], p["snow"]], "call": p["call"]})
    return {
        "when": when,
        "date_label": home["kicker"],
        "app_verdict": home["app_verdict"],
        "app_headline": home["app_headline"],
        "app_sub": home["app_sub"],
        "note": "",
        "updated": home["updated"],
        "mountains": day["mountains"],
        "days": days,
    }
