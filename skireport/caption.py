"""Instagram caption for the day's report."""
from .report import short

EMOJI = {"GO": "🟢", "MAYBE": "🟡", "SKIP": "🟤"}


def caption(r):
    when = "Today" if r["when"].upper() == "TODAY" else "Tomorrow"
    from .report import KIND_EXPLAIN
    lines = (["🚨 POWDER ALERT 🚨", ""] if r.get("storm") else []) + [r["quip"], "", f'{when}: {r["verdict"]}. {r["headline"]}.', ""]
    if r.get("kind") in KIND_EXPLAIN and not r.get("groomer"):
        lines[-1:] = [KIND_EXPLAIN[r["kind"]], ""]
    g = r.get("groomer")
    if g:
        lines[-2] = f'{when} for powder: {r["verdict"]}. {r["headline"]}.'
        lines[-1:] = [f'{when} for groomers: {g["verdict"]}. {g["headline"]}.', ""]
    for m in r["rows"]:
        if g:
            gc = m.get("groomer_call", "")
            lines.append(f'{EMOJI.get(gc, "•")} {short(m["name"])}: powder {m["call"]} · groomers {gc} · {m["snow_in"]:g}" new · gusts {m["gust_mph"]:g} mph · feels {m["feels_f"]:g}°F')
        else:
            lines.append(f'{EMOJI.get(m["call"], "•")} {short(m["name"])}: {m["call"]} · {m["snow_in"]:g}" new · gusts {m["gust_mph"]:g} mph · feels {m["feels_f"]:g}°F')
    o = r.get("outlook")
    if o:
        lines += ["", f'Next chance: {o["day"]} at {short(o["mountain"])}' + (f' ({o["snow"]}" possible)' if o["snow"] not in ("0", "") else "")]
    lines += [
        "",
        crew_line(r),
        "",
        *(["Powder = at least 4\" new. Groomers = no new snow needed. Same wind and cold limits.", ""] if g else []),
        "Want the call for your own pass, wind and cold limits? Link in bio → shouldiskitoday.web.app",
        "",
        "Forecasts can be wrong: check the resort report and cotrip.org before you drive. Independent, not affiliated with any resort, Epic or Ikon.",
        "",
        "#colorado #coloradoskiing #skicolorado #i70 #keystone #vail #breckenridge #coppermountain #lovelandskiarea #powderday #skireport",
    ]
    return "\n".join(lines)


# Ask people to tag friends: shares and tags are what spread a post.
CREW = {
    "MIXED": ["Tag the friend who skis groomers like it's a powder day.", "Tag your corduroy crew. 🎿"],
    "STORM": ["Tag the friend who's calling in sick tomorrow. 🤒❄️", "Tag your powder crew. No friends on a powder day (except these)."],
    "GO": ["Tag the friend who's calling in sick. 🤒", "Tag who's driving. 🚗", "Send this to your boss. Or don't."],
    "MAYBE": ["Tag the friend who'd go anyway.", "Tag your ski buddy and let them decide."],
    "SKIP": ["Tag the friend who's going anyway. 🙄", "Tag your couch-day crew. 🛋️", "Send this to the friend who keeps saying 'it'll be fine'."],
}


def crew_line(r):
    key = "STORM" if r.get("storm") else ("MIXED" if r.get("mixed") else r["verdict"])
    opts = CREW.get(key, CREW["MAYBE"])
    return opts[sum(map(ord, r["date_label"])) % len(opts)]
