"""Instagram caption for the day's report."""
from .report import short

EMOJI = {"GO": "🟢", "MAYBE": "🟡", "SKIP": "🟤"}


def caption(r):
    when = "Today" if r["when"].upper() == "TODAY" else "Tomorrow"
    lines = [r["quip"], "", f'{when} ({r["date_label"].title()}): {r["verdict"]}. {r["headline"]}.', ""]
    for m in r["rows"]:
        lines.append(f'{EMOJI.get(m["call"], "•")} {short(m["name"])}: {m["call"]} · {m["snow_in"]:g}" new · gusts {m["gust_mph"]:g} mph · feels {m["feels_f"]:g}°F')
    o = r.get("outlook")
    if o:
        lines += ["", f'Next chance: {o["day"]} at {short(o["mountain"])}' + (f' ({o["snow"]}" possible)' if o["snow"] not in ("0", "") else "")]
    lines += [
        "",
        "Want the call for your own pass, wind and cold limits? Link in bio → shouldiskitoday.web.app",
        "",
        "Forecasts can be wrong: check the resort report and cotrip.org before you drive. Independent, not affiliated with any resort, Epic or Ikon.",
        "",
        "#colorado #coloradoskiing #skicolorado #i70 #keystone #vail #breckenridge #coppermountain #lovelandskiarea #powderday #skireport",
    ]
    return "\n".join(lines)
