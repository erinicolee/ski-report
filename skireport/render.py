"""Draw the daily report as an Instagram feed post, Story and Reel frames."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .report import short

FONTS = Path(__file__).resolve().parent.parent / "fonts"

INK = (239, 236, 228)
DIM = (189, 184, 170)
BG = {"GO": (30, 38, 25), "MAYBE": (92, 65, 15), "SKIP": (75, 63, 46)}
RAISE = {"GO": (40, 50, 34), "MAYBE": (108, 79, 24), "SKIP": (90, 77, 58)}
CALL = {"GO": (127, 217, 168), "MAYBE": (232, 184, 78), "SKIP": (217, 196, 158)}
ON_CALL = (30, 38, 25)
ACCENT = (127, 217, 168)
APP_URL = "shouldiskitoday.web.app"


@lru_cache(None)
def archivo(size, weight=600, width=100):
    f = ImageFont.truetype(str(FONTS / "Archivo.ttf"), size)
    f.set_variation_by_axes([weight, width])
    return f


@lru_cache(None)
def bebas(size):
    return ImageFont.truetype(str(FONTS / "BebasNeue-Regular.ttf"), size)


@lru_cache(None)
def mono(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("SpaceMono-Bold.ttf" if bold else "SpaceMono-Regular.ttf")), size)


def spaced(d, xy, text, font, fill, tracking=0.12, anchor="l"):
    """Draw letter-spaced text (the app's mono labels are tracked out). Returns width."""
    sp = font.size * tracking
    widths = [d.textlength(c, font=font) for c in text]
    total = sum(widths) + sp * (len(text) - 1)
    x, y = xy
    if anchor == "r":
        x -= total
    elif anchor == "m":
        x -= total / 2
    for c, w in zip(text, widths):
        d.text((x, y), c, font=font, fill=fill)
        x += w + sp
    return total


def fit(d, text, font_fn, max_w, start):
    size = start
    while size > 20 and d.textlength(text, font=font_fn(size)) > max_w:
        size -= 2
    return font_fn(size)


@lru_cache(None)
def stipple(w, h, color, seed=7):
    """Dotted mountain ridges like the app's hero, as an RGBA layer."""
    rng = np.random.default_rng(seed)
    layer = np.zeros((h, w, 4), np.uint8)
    xs = np.arange(w)

    def ridge(peaks, base):
        y = np.full(w, float(base))
        for px, py, spread in peaks:
            y = np.minimum(y, py + np.abs(xs - px) * spread)
        return y

    ridges = [
        ridge([(w * .18, h * .30, .55), (w * .55, h * .18, .62), (w * .9, h * .34, .5)], h * .62),
        ridge([(w * .05, h * .52, .45), (w * .38, h * .42, .5), (w * .72, h * .48, .42)], h * .80),
    ]
    for i, top in enumerate(ridges):
        n = int(w * h * (0.10 if i == 0 else 0.13))
        x = rng.integers(0, w, n)
        y = rng.integers(0, h, n)
        depth = (y - top[x]) / (h * 0.35)
        keep = (depth > 0) & (rng.random(n) < np.clip(1.0 - depth * 0.9, 0, 1) * 0.9)
        x, y = x[keep], y[keep]
        a = (rng.random(len(x)) * 70 + 40 + i * 25).astype(np.uint8)
        layer[y, x, :3] = color
        layer[y, x, 3] = np.maximum(layer[y, x, 3], a)
    img = Image.fromarray(layer, "RGBA")
    return img


def background(w, h, verdict, hero_top, hero_h):
    img = Image.new("RGB", (w, h), BG[verdict])
    # soft glow behind the verdict
    glow = Image.new("L", (w, h), 0)
    gd = ImageDraw.Draw(glow)
    for r in range(0, 700, 10):
        gd.ellipse((w * .3 - r, hero_top + hero_h * .4 - r * .7, w * .3 + r, hero_top + hero_h * .4 + r * .7), fill=max(0, 40 - r // 18))
    img.paste(CALL[verdict], (0, 0), glow)
    img.paste(stipple(w, hero_h, CALL[verdict]), (0, hero_top), stipple(w, hero_h, CALL[verdict]))
    return img


def wordmark(d, x, y, size=34):
    f = archivo(size, 700)
    d.text((x, y), "Should I Ski Today", font=f, fill=INK)
    qx = x + d.textlength("Should I Ski Today", font=f) + 4
    d.text((qx, y - size * .18), "?", font=archivo(int(size * .8), 800), fill=ACCENT)


def kicker(d, x, y, r, size=24):
    d.ellipse((x, y + size * .5, x + size * .42, y + size * .92), fill=CALL[r["verdict"]])
    w = spaced(d, (x + size * .8, y), r["when"], mono(size, True), INK)
    spaced(d, (x + size * .8 + w + size * 1.2, y), r["date_label"], mono(size), DIM)


def pill(d, cx, cy, text, w=150, h=52, font_size=24):
    color = CALL.get(text, DIM)
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=h / 2, fill=color)
    spaced(d, (cx, cy - font_size * .72), text, mono(font_size, True), ON_CALL, tracking=.1, anchor="m")


def table(d, r, x0, x1, y, row_h=96, upto=None, name_size=40):
    """The 5-mountain table. `upto` draws only the first n rows (for the Reel)."""
    cols = {"snow": x0 + (x1 - x0) * .50, "gust": x0 + (x1 - x0) * .64, "feels": x0 + (x1 - x0) * .78}
    call_x = x1 - 80
    hf = mono(20, True)
    spaced(d, (x0, y), "MOUNTAIN", hf, DIM)
    for key, label, unit in (("snow", "SNOW", "IN"), ("gust", "GUSTS", "MPH"), ("feels", "FEELS", "°F")):
        spaced(d, (cols[key], y - 2), label, hf, DIM, anchor="m")
        spaced(d, (cols[key], y + 24), unit, mono(16), DIM, anchor="m")
    spaced(d, (call_x, y), "CALL", hf, DIM, anchor="m")
    y += 62
    rows = r["rows"] if upto is None else r["rows"][:upto]
    for i, m in enumerate(rows):
        top = y + i * row_h
        d.line((x0, top, x1, top), fill=tuple(int(c * .45 + b * .55) for c, b in zip(INK, BG[r["verdict"]])), width=2)
        best = m is r["best"]
        name = short(m["name"])
        f = archivo(name_size, 800 if best else 600)
        d.text((x0, top + row_h / 2), name, font=f, fill=INK, anchor="lm")
        if best:
            nx = x0 + d.textlength(name, font=f) + 18
            tf = mono(15, True)
            tw = spaced(d, (nx + 12, top + row_h / 2 - 11), "BEST", tf, CALL[r["verdict"]], tracking=.12)
            d.rounded_rectangle((nx, top + row_h / 2 - 16, nx + tw + 24, top + row_h / 2 + 16), radius=16, outline=CALL[r["verdict"]], width=2)
        for key, val in (("snow", m["snow_in"]), ("gust", m["gust_mph"]), ("feels", m["feels_f"])):
            txt = "–" if val is None else f"{val:g}"
            d.text((cols[key], top + row_h / 2 + 4), txt, font=bebas(int(row_h * .62)), fill=INK, anchor="mm")
        pill(d, call_x, top + row_h / 2, m["call"])
    end = y + len(rows) * row_h
    if rows:
        d.line((x0, end, x1, end), fill=tuple(int(c * .45 + b * .55) for c, b in zip(INK, BG[r["verdict"]])), width=2)
    return end


def hero(d, r, x, y, w, verdict_size):
    v = r["verdict"] + "."
    base = y + verdict_size * .72  # Bebas cap height is ~0.7 em
    d.text((x - verdict_size * .02, base), v, font=bebas(verdict_size), fill=CALL[r["verdict"]], anchor="ls")
    hf = fit(d, r["headline"], lambda s: archivo(s, 800, 112), w, int(verdict_size * .24))
    base += hf.size * 1.25
    d.text((x, base), r["headline"], font=hf, fill=INK, anchor="ls")
    sf = archivo(int(hf.size * .5), 500)
    base += sf.size * 1.6
    d.text((x, base), r["sub"], font=sf, fill=DIM, anchor="ls")
    return base + sf.size * .5


def outlook_line(d, r, x, y, size=22):
    o = r.get("outlook")
    if not o:
        return
    w = spaced(d, (x, y), "NEXT CHANCE", mono(size, True), DIM)
    snow = f' · {o["snow"]}" possible' if o["snow"] not in ("0", "", None) else ""
    d.text((x + w + 20, y - 4), f'{o["day"]} · {short(o["mountain"])}{snow}', font=archivo(int(size * 1.3), 700), fill=INK)


def footer(d, W, y, x0):
    f = archivo(30, 600)
    d.text((x0, y), "Your limits. Your call. Every morning.", font=f, fill=INK)
    d.text((x0, y + 44), APP_URL + "  →", font=archivo(30, 800), fill=ACCENT)
    spaced(d, (x0, y + 104), "INDEPENDENT · NOT AFFILIATED WITH ANY RESORT, EPIC OR IKON", mono(15), DIM, tracking=.06)


def feed(r):
    W, H, X = 1080, 1350, 72
    img = background(W, H, r["verdict"], 180, 520)
    d = ImageDraw.Draw(img)
    wordmark(d, X, 60)
    spaced(d, (W - X, 66), "DAILY SKI REPORT", mono(20, True), DIM, anchor="r")
    kicker(d, X, 150, r)
    y = hero(d, r, X, 220, W - 2 * X, 270)
    end = table(d, r, X, W - X, max(y + 40, 640), row_h=78, name_size=38)
    outlook_line(d, r, X, end + 24)
    footer(d, W, H - 170, X)
    return img


STORY = {"word": 240, "kicker": 320, "hero": 395, "verdict": 290, "table": 800, "row": 92, "cta": 1440}


def cta(d, W, X, y, label="GET YOUR OWN CALL"):
    d.rounded_rectangle((X, y, W - X, y + 96), radius=48, fill=INK)
    spaced(d, (W / 2, y + 26), label, mono(28, True), ON_CALL, anchor="m", tracking=.08)
    d.text((W / 2, y + 140), "Link in bio · " + APP_URL, font=archivo(30, 600), fill=DIM, anchor="mm")


def story(r):
    # Instagram covers ~250px at the top and ~340px at the bottom with its UI.
    W, H, X, L = 1080, 1920, 80, STORY
    img = background(W, H, r["verdict"], L["hero"], 600)
    d = ImageDraw.Draw(img)
    wordmark(d, X, L["word"], 40)
    kicker(d, X, L["kicker"], r, 28)
    hero(d, r, X, L["hero"], W - 2 * X, L["verdict"])
    end = table(d, r, X, W - X, L["table"], row_h=L["row"], name_size=42)
    outlook_line(d, r, X, end + 28, 24)
    cta(d, W, X, L["cta"])
    return img


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def reel_frames(r, fps=30, seconds=12):
    """Yield the Reel's frames (1080x1920): intro, verdict, rows one by one, call to action."""
    W, H, X, L = 1080, 1920, 80, STORY
    base = background(W, H, r["verdict"], L["hero"], 600)
    n = len(r["rows"])
    for i in range(int(fps * seconds)):
        t = i / fps
        img = base.copy()
        d = ImageDraw.Draw(img)
        wordmark(d, X, L["word"], 40)
        if t < 1.6:  # intro
            a = ease(t / .6)
            d.text((X, 640 - 40 * (1 - a)), "DAILY", font=bebas(220), fill=INK)
            d.text((X, 840 - 40 * (1 - a)), "SKI REPORT", font=bebas(220), fill=CALL[r["verdict"]])
            kicker(d, X, 1100, r, 32)
        else:
            kicker(d, X, L["kicker"], r, 28)
            tv = t - 1.6
            hero(d, r, X, L["hero"], W - 2 * X, int(L["verdict"] * (1.2 - .2 * ease(tv / .35))))
            rows_t = t - 3.0
            if rows_t > 0:
                shown = min(n, int(rows_t / .7) + 1)
                end = table(d, r, X, W - X, L["table"], row_h=L["row"], upto=shown, name_size=42)
                if shown == n:
                    outlook_line(d, r, X, end + 28, 24)
            if t > 8.5:
                a = ease((t - 8.5) / .5)
                cta(d, W, X, L["cta"] + 60 * (1 - a))
        yield img
