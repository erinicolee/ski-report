"""Draw the daily report: carousel cards (cover + one per mountain), Story and Reel frames.

Look: the app's colors and fonts, big type, layered mountain skylines, falling snow.
"""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .report import short

FONTS = Path(__file__).resolve().parent.parent / "fonts"

INK = (239, 236, 228)
DIM = (189, 184, 170)
BG = {"GO": (30, 38, 25), "MAYBE": (92, 65, 15), "SKIP": (75, 63, 46)}
CALL = {"GO": (127, 217, 168), "MAYBE": (232, 184, 78), "SKIP": (217, 196, 158)}
ON_CALL = (30, 38, 25)
ACCENT = (127, 217, 168)
APP_URL = "shouldiskitoday.web.app"
TAGLINE = "We do the checking. You do the skiing."
PASS = {"keystone": "EPIC", "vail": "EPIC", "breck": "EPIC", "copper": "IKON", "loveland": "DAY TICKET",
        "abasin": "IKON", "wp": "IKON", "eldora": "IKON"}
WORD = {"GO": "Worth the drive", "MAYBE": "Could be worth it", "SKIP": "Not worth the drive"}


# ---------- fonts & text helpers ----------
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


def fit_bebas(d, text, max_w, start):
    size = start
    while size > 40 and d.textlength(text, font=bebas(size)) > max_w:
        size -= 4
    return bebas(size)


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


# ---------- brand ----------
def logo_mark(d, x, y, s, bg):
    """The app icon: a green question mark whose dot is a snowy peak."""
    w = s * 0.10
    r = s * 0.13
    cx, cy = x + s * .5, y + s * .32
    d.arc((cx - r - r * .0 - r, cy - r, cx + r - r, cy + r), 0, 0, fill=ACCENT)  # no-op, keeps API simple
    bbox = (cx - r * 2 + r, cy - r, cx + r * 2 - r, cy + r)
    bbox = (x + s * .5 - r, cy - r, x + s * .5 + r, cy + r)
    d.arc((bbox[0], bbox[1], bbox[2], bbox[3]), 180, 90, fill=ACCENT, width=int(w))
    d.line((x + s * .5, cy + r - w / 2, x + s * .5, y + s * .55), fill=ACCENT, width=int(w))
    d.polygon([(x + s * .5, y + s * .62), (x + s * .66, y + s * .84), (x + s * .34, y + s * .84)], fill=INK)


def brand_bar(d, W, X, y, r, right=None):
    logo_mark(d, X - 6, y - 10, 64, BG[r["verdict"]])
    d.text((X + 62, y + 4), "Should I Ski Today", font=archivo(30, 700), fill=INK)
    qx = X + 62 + d.textlength("Should I Ski Today", font=archivo(30, 700)) + 3
    d.text((qx, y - 2), "?", font=archivo(24, 800), fill=ACCENT)
    spaced(d, (W - X, y + 10), right or r["date_label"], mono(20, True), DIM, anchor="r")


# ---------- scenery ----------
def _ridge(w, base, amp, seed, rough=1.0):
    rng = np.random.default_rng(seed)
    xs = np.linspace(0, 1, w)
    y = np.zeros(w)
    for k, a in ((1.1, 1.0), (2.3, .40), (4.7, .16 * rough), (9.3, .05 * rough), (21.0, .015 * rough)):
        y += a * np.sin(2 * np.pi * (xs * k + rng.random()))
    # one dominant peak so it reads as a mountain
    px = .25 + rng.random() * .5
    y += 1.8 * np.maximum(0, 1 - np.abs(xs - px) / .22) ** 1.3
    y = (y - y.min()) / (y.max() - y.min())
    return base - y * amp


@lru_cache(None)
def scenery(w, h, verdict, seed, horizon):
    """Sky gradient + three mountain layers with snowcaps + soft glow. Returns RGB image."""
    bg = np.array(BG[verdict], float)
    call = np.array(CALL[verdict], float)
    yy = np.linspace(0, 1, h)[:, None, None]
    sky = bg * (0.70 + 0.30 * yy) + call * 0.05 * (1 - yy)
    img = np.repeat(sky, w, axis=1)
    # glow behind the main peak
    gx, gy = w * .62, horizon - h * .18
    Y, X = np.mgrid[0:h, 0:w]
    glow = np.exp(-(((X - gx) / (w * .55)) ** 2 + ((Y - gy) / (h * .30)) ** 2))
    img += call * 0.22 * glow[..., None]
    layers = [
        (horizon - h * .02, h * .30, mix(BG[verdict], CALL[verdict], .38), .55, 1.0),
        (horizon + h * .08, h * .26, mix(BG[verdict], (0, 0, 0), .15), .0, 1.2),
        (horizon + h * .20, h * .20, mix(BG[verdict], (0, 0, 0), .45), .0, 1.4),
    ]
    for i, (base, amp, color, cap, rough) in enumerate(layers):
        top = _ridge(w, base, amp, seed * 10 + i, rough)
        mask = Y >= top[None, :]
        col = np.array(color, float)
        # slight vertical shading on each layer
        shade = np.clip((Y - top[None, :]) / (h * .5), 0, 1)
        layer = col * (1 - .25 * shade[..., None])
        img = np.where(mask[..., None], layer, img)
        if i == 0:  # snowcaps on the far range
            depth = (Y - top[None, :]) / (amp * .22)
            high = np.clip((base - amp * .55 - top[None, :]) / (amp * .2), 0, 1)
            a = (mask * np.clip(1 - depth, 0, 1) ** 1.5 * high * .55)[..., None]
            img = img * (1 - a) + np.array(INK, float) * a
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
    return out


def snow_layer(w, h, n, seed, t=0.0, speed=1.0):
    """RGBA layer of snowflakes; t (seconds) animates them falling."""
    rng = np.random.default_rng(seed)
    x0 = rng.random(n) * w
    y0 = rng.random(n) * h
    size = rng.choice([2, 3, 3, 4, 5, 6], n, p=[.3, .25, .2, .12, .08, .05])
    vy = (40 + size * 22) * speed
    drift = rng.random(n) * 2 * np.pi
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ys = (y0 + vy * t) % (h + 20) - 10
    xs = (x0 + 18 * np.sin(t * 1.3 + drift)) % w
    for x, y, s in zip(xs, ys, size):
        a = int(90 + s * 25)
        d.ellipse((x - s / 2, y - s / 2, x + s / 2, y + s / 2), fill=(*INK, min(a, 230)))
    return layer


# ---------- icons ----------
def icon_snow(d, cx, cy, r, c, w=4):
    for k in range(3):
        a = math.pi / 3 * k + math.pi / 2
        dx, dy = math.cos(a) * r, math.sin(a) * r
        d.line((cx - dx, cy - dy, cx + dx, cy + dy), fill=c, width=w)
        for sgn in (1, -1):
            bx, by = cx + dx * .55 * sgn, cy + dy * .55 * sgn
            for b in (a + 2.4, a - 2.4):
                d.line((bx, by, bx + math.cos(b) * r * .32 * sgn, by + math.sin(b) * r * .32 * sgn), fill=c, width=w - 1)


def icon_wind(d, cx, cy, r, c, w=4):
    for i, (dy, ln) in enumerate(((-r * .5, 1.0), (0, .75), (r * .5, .9))):
        x0, x1 = cx - r, cx - r + 2 * r * ln
        d.line((x0, cy + dy, x1 - r * .25, cy + dy), fill=c, width=w)
        d.arc((x1 - r * .5, cy + dy - r * .5, x1, cy + dy), 90, 360 if i != 1 else 300, fill=c, width=w)


def icon_temp(d, cx, cy, r, c, w=4):
    d.rounded_rectangle((cx - r * .22, cy - r, cx + r * .22, cy + r * .45), radius=r * .22, outline=c, width=w)
    d.ellipse((cx - r * .42, cy + r * .25, cx + r * .42, cy + r * 1.05), fill=c)
    d.line((cx, cy - r * .4, cx, cy + r * .5), fill=c, width=w + 2)


ICONS = {"snow": icon_snow, "wind": icon_wind, "temp": icon_temp}


def stat_tile(img, box, icon, value, unit, label, verdict):
    x0, y0, x1, y1 = box
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle(box, radius=28, fill=(*mix(BG[verdict], (0, 0, 0), .35), 205), outline=(*INK, 40), width=2)
    img.paste(ov, (0, 0), ov)
    d = ImageDraw.Draw(img)
    ICONS[icon](d, x0 + 46, y0 + 48, 20, CALL[verdict])
    spaced(d, (x0 + 84, y0 + 34), label, mono(19, True), DIM)
    vf = bebas(int((y1 - y0) * .62))
    d.text((x0 + 30, y1 - 22), value, font=vf, fill=INK, anchor="ls")
    vw = d.textlength(value, font=vf)
    d.text((x0 + 36 + vw, y1 - 30), unit, font=archivo(30, 700), fill=DIM, anchor="ls")


def pill(d, x, y, text, color, h=48, size=22, filled=True, anchor="l"):
    f = mono(size, True)
    tw = sum(d.textlength(c, font=f) for c in text) + size * .12 * (len(text) - 1)
    w = tw + h * .9
    if anchor == "r":
        x -= w
    if filled:
        d.rounded_rectangle((x, y, x + w, y + h), radius=h / 2, fill=color)
        spaced(d, (x + w / 2, y + h / 2 - size * .72), text, f, ON_CALL, anchor="m")
    else:
        d.rounded_rectangle((x, y, x + w, y + h), radius=h / 2, outline=color, width=2)
        spaced(d, (x + w / 2, y + h / 2 - size * .72), text, f, color, anchor="m")
    return w


# ---------- cards ----------
def _seed(name):
    return sum(ord(c) * (i + 1) for i, c in enumerate(name)) % 9973


def mountain_card(r, m, idx, total, W=1080, H=1350, snow_t=None):
    """One mountain: huge name, huge call, three stat tiles over its own skyline."""
    v = m["call"] if m["call"] in BG else r["verdict"]
    portrait = H > 1500
    top = 250 if portrait else 70
    horizon = int(H * (.56 if portrait else .58))
    img = scenery(W, H, v, _seed(m["id"] or m["name"]), horizon).copy().convert("RGBA")
    if snow_t is not None:
        img.alpha_composite(snow_layer(W, H, 170, _seed(m["name"]) + 1, snow_t))
    else:
        img.alpha_composite(snow_layer(W, H, 140, _seed(m["name"]) + 1, 3.3))
    d = ImageDraw.Draw(img)
    X = 72
    brand_bar(d, W, X, top, r)
    when = "TODAY" if r["when"].upper() == "TODAY" else "TOMORROW"
    y = top + 120
    spaced(d, (X, y), f"{when} AT", mono(24, True), DIM)
    pw = pill(d, W - X, y - 8, PASS.get(m["id"], ""), INK, h=44, size=20, filled=False, anchor="r") if PASS.get(m["id"]) else 0
    name = short(m["name"]).upper()
    nf = fit_bebas(d, name, W - 2 * X, 260)
    y += 36
    d.text((X - 4, y + nf.size * .80), name, font=nf, fill=INK, anchor="ls")
    y += nf.size * .86
    # the call, huge, in the verdict color
    vf = bebas(380 if portrait else 330)
    vy = y + vf.size * .78
    d.text((X - 10, vy), v + ".", font=vf, fill=CALL[v], anchor="ls")
    d.text((X, vy + 54), WORD[v], font=archivo(38, 700, 110), fill=INK, anchor="ls")
    if m is r["best"]:
        pill(d, X + d.textlength(WORD[v], font=archivo(38, 700, 110)) + 22, vy + 18, "BEST BET", CALL[v], h=42, size=18)
    gc = m.get("groomer_call")
    if gc not in CALL and r.get("kind"):
        pill(d, X, vy + 86, {"powder": "POWDER CALL", "groomer": "GROOMER CALL", "anywind": "ANY-WIND CALL"}[r["kind"]], CALL[v], h=50, size=22)
    if gc in CALL:
        px = X + pill(d, X, vy + 86, f"POWDER: {v}", CALL[v], h=50, size=22) + 16
        pill(d, px, vy + 86, f"GROOMERS: {gc}", CALL[gc], h=50, size=22)
    # stats
    th = 190
    ty = 1080 if portrait else (H - 300)
    gap = 20
    tw = (W - 2 * X - 2 * gap) / 3
    fmt = lambda x: "–" if x is None else f"{x:g}"
    for i, (icon, val, unit, label) in enumerate((("snow", fmt(m["snow_in"]), 'in', "NEW SNOW"),
                                                   ("wind", fmt(m["gust_mph"]), "mph", "GUSTS"),
                                                   ("temp", fmt(m["feels_f"]), "°F", "FEELS LIKE"))):
        x0 = X + i * (tw + gap)
        stat_tile(img, (x0, ty, x0 + tw, ty + th), icon, val, unit, label, v)
    d = ImageDraw.Draw(img)
    fy = ty + th + 34
    if not portrait:
        d.text((X, fy), APP_URL, font=archivo(26, 700), fill=ACCENT)
        spaced(d, (W - X, fy + 4), f"{idx}/{total}", mono(20, True), DIM, anchor="r")
    return img.convert("RGB")


def cover_card(r, W=1080, H=1350, snow_t=None, reveal=1.0):
    """Carousel cover / Story: the day's call, the best bet, and the five calls at a glance."""
    v = r["verdict"]
    portrait = H > 1500
    top = 250 if portrait else 70
    horizon = int(H * (.50 if portrait else .52))
    img = scenery(W, H, v, 4242, horizon).copy().convert("RGBA")
    storm = r.get("storm")
    img.alpha_composite(snow_layer(W, H, (420 if storm else 170) if portrait else (360 if storm else 150), 99,
                                   3.3 if snow_t is None else snow_t, 1.6 if storm else 1.0))
    d = ImageDraw.Draw(img)
    X = 72
    kind_label = {"powder": "FOR POWDER", "groomer": "FOR GROOMERS", "anywind": "ANY WIND"}.get(r.get("kind"))
    brand_bar(d, W, X, top, r, right="DAILY SKI REPORT" if not kind_label else r["date_label"])
    when = "TODAY" if r["when"].upper() == "TODAY" else "TOMORROW"
    y = top + 120
    d.ellipse((X, y + 10, X + 16, y + 26), fill=CALL[v])
    w = spaced(d, (X + 28, y), when, mono(26, True), INK)
    w2 = spaced(d, (X + 28 + w + 26, y), kind_label or r["date_label"], mono(26, bool(kind_label)), CALL[v] if kind_label else DIM)
    if storm:
        pill(d, W - X, y - 8, "POWDER ALERT", CALL["MAYBE"], h=48, size=22, anchor="r")
    vf = bebas(int(400 * (0.85 + 0.15 * reveal)))
    vy = y + 40 + vf.size * .78
    d.text((X - 12, vy), v + ".", font=vf, fill=CALL[v], anchor="ls")
    hf = archivo(60, 800, 112)
    while d.textlength(r["headline"], font=hf) > W - 2 * X and hf.size > 30:
        hf = archivo(hf.size - 2, 800, 112)
    d.text((X, vy + 78), r["headline"], font=hf, fill=INK, anchor="ls")
    sub = r["sub"] + (f'  ·  {r["groomer_summary"]}' if r.get("groomer_summary") else "")
    d.text((X, vy + 130), sub, font=archivo(32, 500), fill=DIM, anchor="ls")
    # the robot's quip, in a speech bubble
    qf = archivo(34, 700)
    qw = d.textlength(r["quip"], font=qf)
    qy = vy + 175
    d.rounded_rectangle((X, qy, X + qw + 56, qy + 70), radius=22, fill=CALL[v])
    d.polygon([(X + 34, qy + 70), (X + 62, qy + 70), (X + 30, qy + 96)], fill=CALL[v])
    d.text((X + 28, qy + 35), r["quip"], font=qf, fill=ON_CALL, anchor="lm")
    # five calls at a glance
    rows = r["rows"]
    ly = 1070 if portrait else (H - 150 - len(rows) * 74)
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle((X - 24, ly - 26, W - X + 24, ly + len(rows) * 74 + 10), radius=30,
                                         fill=(*mix(BG[v], (0, 0, 0), .4), 200))
    img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    for i, m in enumerate(rows):
        yy = ly + i * 74
        c = CALL.get(m["call"], DIM)
        d.ellipse((X, yy + 20, X + 18, yy + 38), fill=c)
        d.text((X + 38, yy + 29), short(m["name"]), font=archivo(38, 800 if m is r["best"] else 600), fill=INK, anchor="lm")
        stats = f'{m["snow_in"]:g}"  ·  {m["gust_mph"]:g} mph  ·  {m["feels_f"]:g}°F'
        d.text((X + 380, yy + 31), stats, font=mono(22), fill=DIM, anchor="lm")
        pill(d, W - X, yy + 7, m["call"], c, h=44, size=20, anchor="r")
    if not portrait:
        spaced(d, (X, H - 92), "SWIPE FOR EACH MOUNTAIN  →", mono(22, True), INK)
        d.text((W - X, H - 88), APP_URL, font=archivo(26, 700), fill=ACCENT, anchor="ra")
    return img.convert("RGB")


def cta_overlay(img, W, H, alpha=1.0):
    """Story/Reel call to action, kept above Instagram's bottom UI."""
    img = img.convert("RGBA")
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    X = 80
    y = 1470
    d.rounded_rectangle((X, y, W - X, y + 100), radius=50, fill=(*INK, int(255 * alpha)))
    spaced(d, (W / 2, y + 18), "GET YOUR OWN CALL", mono(28, True), (*ON_CALL, int(255 * alpha)), anchor="m", tracking=.08)
    d.text((W / 2, y + 70), "Link in bio · " + APP_URL, font=archivo(24, 600), fill=(*ON_CALL, int(220 * alpha)), anchor="mm")
    img.alpha_composite(ov)
    return img.convert("RGB")


# ---------- outputs ----------
def carousel(r):
    covers = [cover_card(r)] + ([cover_card(r["groomer"])] if r.get("groomer") else [])
    n = len(r["rows"]) + len(covers)
    return covers + [mountain_card(r, m, i + 1 + len(covers), n) for i, m in enumerate(r["rows"])]


def feed(r):
    return cover_card(r)


def story(r):
    return cta_overlay(cover_card(r, 1080, 1920), 1080, 1920)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def reel_frames(r, fps=30):
    """Intro, the day's call, one beat per mountain, call to action, with snow falling throughout."""
    W, H = 1080, 1920
    v = r["verdict"]
    scenes = [("hook", 1.4), ("cover", 2.4)] + ([("gcover", 2.2)] if r.get("groomer") else []) + [("m", 1.7, m) for m in r["rows"]] + [("cta", 2.4)]
    t_total = 0.0
    for sc in scenes:
        kind, dur = sc[0], sc[1]
        n = int(dur * fps)
        for i in range(n):
            lt = i / fps
            t = t_total + lt
            if kind == "hook":
                frame = hook_frame(r, W, H, lt, t)
            elif kind == "intro":
                img = scenery(W, H, v, 4242, int(H * .5)).copy().convert("RGBA")
                img.alpha_composite(snow_layer(W, H, 200, 7, t, 1.2))
                d = ImageDraw.Draw(img)
                a = ease(lt / .6)
                logo_mark(d, 80, 560 - 30 * (1 - a), 150, BG[v])
                d.text((80, 900 - 40 * (1 - a)), "DAILY", font=bebas(260), fill=INK, anchor="ls")
                d.text((80, 1130 - 40 * (1 - a)), "SKI REPORT", font=bebas(260), fill=CALL[v], anchor="ls")
                spaced(d, (84, 1190), r["date_label"], mono(34, True), INK)
                d.text((84, 1290), TAGLINE, font=archivo(34, 600), fill=DIM)
                frame = img.convert("RGB")
            elif kind == "cover":
                frame = cover_card(r, W, H, snow_t=t, reveal=ease(lt / .4))
            elif kind == "gcover":
                frame = cover_card(r["groomer"], W, H, snow_t=t, reveal=ease(lt / .4))
            elif kind == "m":
                frame = mountain_card(r, sc[2], 0, 0, W, H, snow_t=t)
                if lt < .25:  # quick flash-in
                    frame = Image.blend(Image.new("RGB", (W, H), BG[sc[2]["call"]] if sc[2]["call"] in BG else BG[v]), frame, ease(lt / .25))
            else:
                frame = cta_overlay(cover_card(r, W, H, snow_t=t), W, H, ease(lt / .5))
            yield frame
        t_total += dur


def hook_frame(r, W, H, lt, t):
    """First second of the Reel: the verdict slams in with the robot's line, so scrollers stop."""
    v = r["verdict"]
    storm = r.get("storm")
    img = scenery(W, H, v, 4242, int(H * .62)).copy().convert("RGBA")
    img.alpha_composite(snow_layer(W, H, 520 if storm else 220, 7, t, 1.8 if storm else 1.2))
    d = ImageDraw.Draw(img)
    X = 72
    when = "TODAY" if r["when"].upper() == "TODAY" else "TOMORROW"
    if storm:
        pill(d, X, 300, "POWDER ALERT", CALL["MAYBE"], h=60, size=28)
    spaced(d, (X, 420), f"SHOULD I SKI {when}?", mono(34, True), INK)
    a = ease(lt / .22)  # slam: starts big, settles
    vf = bebas(int(560 * (1.35 - .35 * a)))
    word = v + ("!" if v == "GO" else ".")
    d.text((W // 2, 1000), word, font=vf, fill=CALL[v], anchor="mm")
    if lt > .35:
        b = ease((lt - .35) / .3)
        qf = archivo(50, 800)
        lines, cur = [], ""
        for wd in r["quip"].split():
            test = (cur + " " + wd).strip()
            if d.textlength(test, font=qf) > W - 2 * X and cur:
                lines.append(cur); cur = wd
            else:
                cur = test
        lines.append(cur)
        y0 = 1330 + 30 * (1 - b)
        col = tuple(int(c * b + bg * (1 - b)) for c, bg in zip(INK, BG[v]))
        for i, ln in enumerate(lines):
            d.text((W // 2, y0 + i * 64), ln, font=qf, fill=col, anchor="mm")
    logo_mark(d, X, H - 420, 70, BG[v])
    d.text((X + 90, H - 385), APP_URL, font=archivo(30, 700), fill=INK, anchor="lm")
    return img.convert("RGB")
