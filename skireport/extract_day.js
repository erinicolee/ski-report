// Day screen (opened by tapping a grid square): every mountain's numbers and call, best to worst.
() => {
  const txt = (el) => (el ? el.textContent.replace(/\s+/g, " ").trim() : "");
  const num = (el) => { const n = parseFloat(txt(el)); return Number.isFinite(n) ? n : null; };
  const rows = [...document.querySelectorAll("section.daytable .trow.dayrow")].map((r) => {
    const b = r.querySelector(".tname b");
    const name = b ? [...b.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim() : "";
    const tc = r.querySelectorAll(".tc");
    return { id: r.dataset.id, name, snow_in: num(tc[0]), gust_mph: num(tc[1]), feels_f: num(tc[2]), call: txt(r.querySelector(".tcall")) };
  });
  return { title: txt(document.querySelector(".daytitle")), mountains: rows };
}
