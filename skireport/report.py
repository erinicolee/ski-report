"""Turn the app's answer into the post's story: only the mountains we post about."""
POST_MOUNTAINS = ["keystone", "vail", "breck", "copper", "loveland"]
SHORT = {"Breckenridge": "Breck", "Arapahoe Basin": "A-Basin", "Copper Mountain": "Copper"}
RANK = {"GO": 0, "MAYBE": 1, "SKIP": 2}


def date_label(app):
    """The app's date line, or our own (e.g. "SUN · DEC 20") when the app leaves it out, as it does some mornings."""
    if app.get("date_label"):
        return app["date_label"]
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    d = datetime.now(ZoneInfo("America/Denver"))
    if str(app.get("when", "")).upper() == "TOMORROW":
        d += timedelta(days=1)
    return f"{d:%a} · {d:%b} {d.day}".upper()


def build(app, kind="powder"):
    app = {**app, "date_label": date_label(app)}
    rows = [m for m in app["mountains"] if m["id"] in POST_MOUNTAINS]
    if not rows:
        raise RuntimeError("None of the posted mountains were in the app's table")
    # The app lists mountains best first; keep that order.
    best = min(rows, key=lambda m: (RANK.get(m["call"], 3), rows.index(m)))
    verdict = best["call"] or app["app_verdict"]
    name = best["name"]
    if verdict == "GO":
        headline = f"{name} is the call"
    elif verdict == "MAYBE":
        headline = f"{name} is your best bet"
    else:
        headline = f"{name} came closest"
    fresh = max((m["snow_in"] or 0) for m in rows)
    if fresh >= 1:
        sub = f'Up to {fresh:g}" fresh' + (f" at {max(rows, key=lambda m: m['snow_in'] or 0)['name']}" if fresh else "")
    else:
        sub = app.get("app_sub") or "No fresh snow"
    # Next good day among the app's outlook (it may name a mountain we don't post, so keep it generic).
    outlook = None
    for d in app.get("days", []):
        c = d["cells"]
        if d["call"] in ("GO", "MAYBE") and any(c[0][3:] == m["name"] for m in rows):
            outlook = {"day": c[0][:3].title(), "mountain": c[0][3:], "snow": c[1], "call": d["call"]}
            break
    return {
        "when": app["when"], "date_label": app["date_label"], "verdict": verdict,
        "best": best, "headline": headline, "sub": sub, "rows": rows,
        "outlook": outlook, "updated": app.get("updated", ""),
        "quip": quip(verdict, app["date_label"] + ("" if kind == "powder" else " g"), storm := is_storm(verdict, fresh) and kind == "powder"),
        "kind": kind,
        "storm": storm, "fresh": fresh,
    }


STORM_INCHES = 6  # this much new snow at any of the five, on a GO/MAYBE day, = powder alert


def is_storm(verdict, fresh):
    return verdict in ("GO", "MAYBE") and fresh >= STORM_INCHES


def short(name):
    return SHORT.get(name, name)


# Playful lines in the robots-made-the-call voice. One is picked per day so it varies.
QUIPS = {
    "GO": [
        "A robot told me to skip work today.",
        "The robots checked. Call in sick.",
        "Our robot says: ski first, email later.",
        "Robots ran the numbers. Go get it.",
        "The algorithm wants you on the chairlift.",
    ],
    "MAYBE": [
        "The robots are on the fence.",
        "Our robot shrugged. Your call.",
        "The robots say: maybe pack a thermos.",
        "Robots can't decide. Flip a ski.",
        "Half the robots said go. Half said nap.",
    ],
    "SKIP": [
        "The robots told me to stay inside.",
        "Our robot says: wax your skis, not your car.",
        "The robots checked. Couch day.",
        "A robot told me to go to work today. Rude.",
        "Robots say skip. Hot cocoa says yes.",
    ],
}


STORM_QUIPS = [
    "The robots are calling in sick. So should you.",
    "Robot status: powder-drunk.",
    "The robots saw the snow totals and short-circuited.",
    "Our robot cleared your calendar. You're welcome.",
    "The robots say: no friends on a powder day.",
]


def quip(verdict, date_label, storm=False):
    options = STORM_QUIPS if storm else QUIPS.get(verdict, QUIPS["MAYBE"])
    return options[sum(map(ord, date_label)) % len(options)]


def attach_groomer(r, g):
    """Add the groomer call (same limits, no new snow needed) to the powder report."""
    calls = {m["id"]: m["call"] for m in g["rows"]}
    for m in r["rows"]:
        m["groomer_call"] = calls.get(m["id"], "")
    r["groomer"] = g
    if g["verdict"] != r["verdict"] and not r.get("storm"):
        opts = MIXED_QUIPS
        r["quip"] = opts[sum(map(ord, r["date_label"])) % len(opts)]
        r["mixed"] = True
    good = [m for m in g["rows"] if m["call"] == g["verdict"]]
    r["groomer_summary"] = f'Groomers: {g["verdict"]}' + (f' at {len(good)} of {len(g["rows"])}' if 0 < len(good) < len(g["rows"]) else "")
    return r


# When powder and groomer calls differ (usually powder SKIP, groomers GO/MAYBE).
MIXED_QUIPS = [
    "The robots say: no powder, but the groomers are calling.",
    "Powder hounds, stay home. Corduroy crew, go.",
    "Robot verdict: zero fresh, perfect cord.",
    "No new snow. The robots still want you carving.",
]


# Daily rotation (Erin, Dec 25): day 1 powder, day 2 groomers, day 3 any wind. Dec 24 2026 = day 1, so Dec 25 = groomers (Erin).
ROTATION = ["powder", "groomer", "anywind"]
KIND_LABEL = {"powder": "FOR POWDER", "groomer": "FOR GROOMERS", "anywind": "ANY WIND"}
KIND_EXPLAIN = {
    "powder": "Powder day: the call needs at least 4\" of new snow, gusts under 25 mph and feels-like 0°F or warmer.",
    "groomer": "Groomer day: no new snow needed. Gusts under 25 mph and feels-like 0°F or warmer.",
    "anywind": "Any-wind day: wind doesn't count. The call needs at least 4\" of new snow and feels-like 0°F or warmer.",
}


def kind_for(day):
    from datetime import date
    return ROTATION[(day - date(2026, 12, 24)).days % len(ROTATION)]
