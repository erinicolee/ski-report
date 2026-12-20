"""Read today's report from the Should I Ski Today web app with a headless browser.

The app makes the GO / MAYBE / SKIP call in the page itself, so we load it the
same way a skier would and read the answer screen.
"""
import json
import os
from pathlib import Path

APP_URL = "https://shouldiskitoday.web.app/"
# Default limits from the app's own setup screen; pass "none" = all 8 mountains.
PREFS = {"version": 1, "pass": "none", "snowTargetIn": 4, "area": "central", "windLimitMph": 25, "coldLimitF": 0}
EXTRACT_JS = (Path(__file__).with_name("extract.js")).read_text()


def read_report(timeout_s=90):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        page = browser.new_page(viewport={"width": 430, "height": 900}, timezone_id="America/Denver")
        page.add_init_script(
            f"localStorage.setItem('sist.preferences.v1', {json.dumps(json.dumps(PREFS))});"
            "localStorage.setItem('whats-new-seen', '2099-01-01');"
        )
        page.goto(APP_URL, wait_until="networkidle")
        page.wait_for_selector("section.tblock .table .trow:not(.thead)", timeout=timeout_s * 1000)
        data = page.evaluate(EXTRACT_JS)
        browser.close()
    if not data or not data.get("mountains"):
        raise RuntimeError("Could not read the app's answer screen")
    return data
