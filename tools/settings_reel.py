"""One-off Reel: walk through the app's setup screens, then reveal the call.

    python tools/settings_reel.py <screens_dir> <out.mp4> [app.json]

screens_dir holds s0, s1, s1b, s2, s3, s4full .png (430pt wide at 3x) and taps.json.
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skireport import render, report  # noqa: E402
from skireport.render import (BG, CALL, INK, DIM, APP_URL, bebas, mono, archivo, spaced, scenery,  # noqa: E402
                              snow_layer, ease, logo_mark, cover_card, cta_overlay)

W, H, FPS = 1080, 1920, 30
PW = 660                       # phone screen width on the Reel
SC = PW / 1290                 # screenshot px -> reel px
PH = int(2796 * SC)
PX, PY = (W - PW) // 2, 400
DSF = 3

src = Path(sys.argv[1])
out = Path(sys.argv[2])
app = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else json.loads((Path(__file__).resolve().parent.parent / "sample_app.json").read_text())
r = report.build(app)
v = r["verdict"]
taps = json.loads((src / "taps.json").read_text())


def load(name):
    return Image.open(src / f"{name}.png").convert("RGB")


SHOTS = {n: load(n).resize((PW, PH), Image.LANCZOS) for n in ["s0", "s1", "s1b", "s2", "s3"]}
FULL = load("s4full")
FULL = FULL.resize((PW, int(FULL.height * SC)), Image.LANCZOS)
SCROLL_TO = int((taps["table_y"] - 40) * DSF * SC)

mask = Image.new("L", (PW, PH), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, PW, PH), radius=58, fill=255)
shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(shadow).rounded_rectangle((PX - 6, PY + 20, PX + PW + 6, PY + PH + 30), radius=70, fill=(0, 0, 0, 150))
shadow = shadow.filter(ImageFilter.GaussianBlur(30))

# Scenes: (name, duration, screen, label, tap_name, tap_at)
SCENES = [
    ("open", 1.6, "s0", "SET IT UP ONCE", "s0", 1.15),
    ("pass", 1.2, "s1", "1 · PICK YOUR PASS", "s1", .7),
    ("pass2", .8, "s1b", "1 · PICK YOUR PASS", "s1b", .45),
    ("limits", 2.0, "s2", "2 · SET YOUR LIMITS", "s2", 1.6),
    ("where", 1.3, "s3", "3 · WHERE YOU START", "s3", .9),
    ("call", 3.9, "scroll", "THE ROBOTS MAKE THE CALL", None, None),
    ("cover", 2.6, None, None, None, None),
    ("cta", 2.4, None, None, None, None),
]

bgs = {}


def backdrop(t, verdict):
    img = scenery(W, H, verdict, 4242, int(H * .55)).copy().convert("RGBA")
    img.alpha_composite(snow_layer(W, H, 160, 7, t, 1.0))
    return img


def phone(img, screen, scene_t, rise=0.0):
    y = PY + int(80 * (1 - rise))
    img.alpha_composite(shadow, (0, int(80 * (1 - rise))))
    img.paste(screen, (PX, y), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((PX - 3, y - 3, PX + PW + 3, y + PH + 3), radius=60, outline=(239, 236, 228, 90), width=3)
    return y


def ripple(img, x, y, k):
    if k <= 0 or k >= 1:
        return
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rad = 18 + 70 * ease(k)
    a = int(200 * (1 - k))
    d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=(255, 255, 255, a // 2), outline=(255, 255, 255, a), width=5)
    d.ellipse((x - 22, y - 22, x + 22, y + 22), fill=(255, 255, 255, int(230 * (1 - k))))
    img.alpha_composite(ov)


def label(img, text, k):
    d = ImageDraw.Draw(img)
    f = bebas(110)
    while d.textlength(text, font=f) > W - 120:
        f = bebas(f.size - 4)
    col = tuple(int(c * k + b * (1 - k)) for c, b in zip(INK, BG[v]))
    d.text((W // 2, 330 - 20 * (1 - k)), text, font=f, fill=col, anchor="ms")


def frames():
    T = 0.0
    prev_label = None
    prev_screen = None
    for name, dur, screen, text, tap, tap_at in SCENES:
        n = int(dur * FPS)
        for i in range(n):
            lt = i / FPS
            t = T + lt
            if name == "cover":
                yield cover_card(r, W, H, snow_t=t, reveal=ease(lt / .4))
                continue
            if name == "cta":
                yield cta_overlay(cover_card(r, W, H, snow_t=t), W, H, ease(lt / .5))
                continue
            img = backdrop(t, "GO" if name != "call" else v)
            d = ImageDraw.Draw(img)
            spaced(d, (W // 2, 150), "SHOULD I SKI TODAY?", mono(30, True), DIM, anchor="m")
            if name == "call":
                k = ease((lt - 1.4) / 1.6)
                yoff = int(SCROLL_TO * k)
                scr = FULL.crop((0, yoff, PW, yoff + PH))
            else:
                scr = SHOTS[screen]
                # crossfade in from the previous screen
                if prev_screen is not None and lt < .18:
                    scr = Image.blend(prev_screen, scr, lt / .18)
            y = phone(img, scr, lt, rise=ease(t / .5) if name == "open" else 1.0)
            if tap and tap_at is not None:
                tx, ty = taps[tap]
                ripple(img, PX + tx * DSF * SC, y + ty * DSF * SC, (lt - tap_at) / .35)
            label(img, text, 1.0 if text == prev_label else ease(lt / .3))
            if name == "open" and lt < 1.0:
                pass
            yield img.convert("RGB")
        prev_label = text
        prev_screen = SHOTS.get(screen) if screen in SHOTS else None
        T += dur


prev_screen = None
ff = subprocess.Popen(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
     "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-crf", "19", "-movflags", "+faststart",
     "-c:a", "aac", "-b:a", "128k", str(out)], stdin=subprocess.PIPE)
for fr in frames():
    ff.stdin.write(fr.tobytes())
ff.stdin.close()
ff.wait()
print(out)
