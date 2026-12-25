"""Make today's Instagram post, Story and Reel from the Should I Ski Today app.

    python make_report.py                 # read the live app (needs Playwright + Chromium)
    python make_report.py --sample sample_app.json   # use saved app data
Writes out/<date>/card-1..6.jpg (carousel), post.jpg, story.jpg, reel.mp4, caption.txt, report.json
"""
import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from skireport import caption, render, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", help="app JSON saved earlier, instead of reading the live app")
    ap.add_argument("--sample-groomer", help="app JSON read with the groomer settings (optional; adds a second call)")
    ap.add_argument("--profile", choices=["powder", "groomer", "anywind"], help="override today's rotation")
    ap.add_argument("--out", default="out")
    ap.add_argument("--no-reel", action="store_true")
    a = ap.parse_args()

    kind = a.profile or report.kind_for(datetime.now(ZoneInfo("America/Denver")).date())
    gapp = None
    if a.sample:
        app = json.loads(Path(a.sample).read_text())
        if a.sample_groomer:
            gapp = json.loads(Path(a.sample_groomer).read_text())
    else:
        from skireport.app import read_report, PROFILES
        app = read_report(prefs=PROFILES[kind])
    r = report.build(app, kind=kind)
    if gapp:
        report.attach_groomer(r, report.build(gapp, kind="groomer"))

    day = datetime.now(ZoneInfo("America/Denver")).strftime("%Y-%m-%d")
    out = Path(a.out) / day
    out.mkdir(parents=True, exist_ok=True)
    (out / "app.json").write_text(json.dumps(app, indent=1))
    if gapp:
        (out / "app_groomer.json").write_text(json.dumps(gapp, indent=1))
    for old in out.glob("card-*.jpg"):
        old.unlink()
    for i, card in enumerate(render.carousel(r), 1):
        card.save(out / f"card-{i}.jpg", quality=92)
    render.feed(r).save(out / "post.jpg", quality=92)
    render.story(r).save(out / "story.jpg", quality=92)
    (out / "caption.txt").write_text(caption.caption(r))
    if not a.no_reel:
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "30",
             "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-crf", "20", "-movflags", "+faststart",
             "-c:a", "aac", "-b:a", "128k", str(out / "reel.mp4")],
            stdin=subprocess.PIPE)
        for frame in render.reel_frames(r):
            ff.stdin.write(frame.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise SystemExit("ffmpeg failed")
    # A fresh token per run: the workflow waits until GitHub Pages serves this exact token,
    # so Instagram never fetches an older file that sat at the same address.
    import secrets
    (out / "stamp.txt").write_text(secrets.token_hex(8))
    print(out)


if __name__ == "__main__":
    main()
