// Home screen (Dec 2026 layout): the hero call plus the "Your mountains" day grid.
() => {
  const txt = (el) => (el ? el.textContent.replace(/\s+/g, " ").trim() : "");
  const verdictEl = document.querySelector(".verdict");
  if (!verdictEl) return null;
  const heads = [...document.querySelectorAll(".grid .ghrow .ghead")].map(txt);
  const cells = [...document.querySelectorAll(".grid button.gcell")].map((b) => {
    // aria-label: "Winter Park, Sat: SKIP, 1.3""
    const m = (b.getAttribute("aria-label") || "").match(/^(.*), ([^,:]+): (\w+), ([\d.]+)/);
    return {
      id: b.dataset.id, day: +b.dataset.day, pick: b.classList.contains("pick"),
      name: m ? m[1] : "", call: m ? m[3] : txt(b), snow: m ? m[4] : "",
    };
  });
  const updated = [...document.querySelectorAll("p,span,small,div")].find((e) => e.children.length === 0 && /^UPDATED /i.test(txt(e)));
  return {
    kicker: txt(document.querySelector(".kicker")),
    app_verdict: txt(verdictEl).replace(/\.$/, ""),
    app_headline: txt(document.querySelector(".mtn")),
    app_sub: txt(document.querySelector(".where-sub")),
    updated: txt(updated),
    heads, cells,
  };
}
