// Runs inside the Should I Ski Today answer page and returns what the app decided.
() => {
  const txt = (el) => (el ? el.textContent.replace(/\s+/g, " ").trim() : "");
  const num = (el) => { const n = parseFloat(txt(el)); return Number.isFinite(n) ? n : null; };
  const verdictEl = document.querySelector(".verdict");
  if (!verdictEl) return null;
  const kicker = document.querySelector(".kicker");
  const tag = txt(kicker && kicker.querySelector(".ktag"));
  const spans = kicker ? [...kicker.querySelectorAll(":scope > span")] : [];
  const section = [...document.querySelectorAll("section.tblock")].find((s) => s.querySelector(".table") && !s.classList.contains("days"));
  const rows = section ? [...section.querySelectorAll(".table .trow:not(.thead)")].map((r) => {
    const tc = r.querySelectorAll(".tc");
    const drive = r.querySelector(".tdrive");
    return {
      id: drive ? drive.id.replace("drive-", "") : null,
      name: txt(r.querySelector(".tname b")),
      snow_in: num(tc[0]), gust_mph: num(tc[1]), feels_f: num(tc[2]),
      call: txt(r.querySelector(".tcall")),
    };
  }) : [];
  const days = [...document.querySelectorAll("section.days .trow:not(.thead)")].map((r) => {
    const cells = [...r.children].map(txt);
    return { cells, call: txt(r.querySelector(".tcall")) };
  });
  const updated = [...document.querySelectorAll("p,span,small,div")].find((e) => e.children.length === 0 && /^UPDATED /i.test(txt(e)));
  return {
    when: tag || "TODAY",
    date_label: txt(spans[spans.length - 1]),
    app_verdict: txt(verdictEl).replace(/\.$/, ""),
    app_headline: txt(document.querySelector(".mtn")),
    app_sub: txt(document.querySelector(".where-sub")),
    note: txt(section && section.querySelector(".tnote")),
    updated: txt(updated),
    mountains: rows,
    days,
  };
}
