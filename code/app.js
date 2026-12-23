(() => {
  const $ = (q, e = document) => e.querySelector(q), $$ = (q, e = document) => [...e.querySelectorAll(q)];
  const el = (tag, props = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) if (v != null && v !== false) k in e ? (e[k] = v) : e.setAttribute(k, v); e.append(...kids.filter((k) => k != null && k !== "")); return e; };
  const { items, made } = window.DATA, PAGE = 8, today = new Date().toISOString().slice(0, 10);
  const REPORT = (x) => `mailto:abode_na200151@outlook.com?subject=${encodeURIComponent("Specs Appeal: " + x.name)}&body=${encodeURIComponent(`This price or part is wrong:\n${x.name}, ${x.price} (${x.shop}, ${x.day})\n${x.url}\n\nWhat is right: `)}`;
  const LANDS = { IT: ["Italy", "EUR", "en-IE"], EG: ["Egypt", "EGP", "en-EG"] }, KIND = { laptop: ["Laptop", "laptops"], phone: ["Phone", "phones"], car: ["Car", "cars"] };
  const MARK = { speed: "Speed", game: "Games", carry: "Easy to carry", battery: "Battery", screen: "Screen", space: "Space", memory: "Memory", camera: "Camera", life: "Updates", small: "Small", room: "Room", cheap: "Cheap to run", comfort: "Comfort", fun: "Fun", status: "Special", easy: "Easy in the city" };
  const EXTRA = { laptop: ["System", "os", [["", "Any"], ["Windows", "Windows"], ["macOS", "Mac"]]], phone: ["System", "os", [["", "Any"], ["Android", "Android"], ["iOS", "iPhone"]]], car: ["Engine", "fuel", [["", "Any"], ["petrol", "Petrol, diesel, LPG"], ["hybrid", "Hybrid"], ["electric", "Electric"]]] };
  const read = () => { try { return JSON.parse(localStorage.getItem("specs-want")) || {}; } catch { return {}; } };
  const old = read(), want = { kind: KIND[old.kind] ? old.kind : "laptop", land: LANDS[old.land] ? old.land : "IT", state: ["", "new", "used"].includes(old.state) ? old.state : "", needs: Array.isArray(old.needs) ? old.needs : ["study"], slide: old.slide ?? 45, os: "", fuel: "" };
  let shown = PAGE, look = "", picked = new Set();
  const price = (n, land = want.land) => new Intl.NumberFormat(Language.arabic ? "ar-EG-u-nu-latn" : LANDS[land][2], { style: "currency", currency: LANDS[land][1], maximumFractionDigits: 0 }).format(n), nice = (d) => new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric" }).format(new Date(d + "T12:00"));

  // The slider moves faster for big prices, and stops on round numbers.
  const span = () => { const all = items.filter((x) => x.kind === want.kind && x.land === want.land).map((x) => x.price); return [Math.min(...all), Math.max(...all)]; };
  const round = (n) => { const step = 10 ** Math.max(0, Math.floor(Math.log10(n)) - 1) / 2; return Math.ceil(n / step) * step; };
  const most = () => { const [a, b] = span(); return want.slide >= 100 ? 0 : round(a * (b / a) ** (want.slide / 100)); };

  const THING = {
    laptop: '<svg viewBox="0 0 400 270"><rect x="66" y="22" width="268" height="180" rx="14" fill="#17171c"/><rect x="80" y="36" width="240" height="152" rx="5" fill="var(--c)"/><path d="M104 158l46-52 34 34 40-58 72 76z" fill="#fff" opacity=".85"/><circle cx="136" cy="74" r="15" fill="#fff" opacity=".85"/><path d="M22 206h356l-20 32a12 12 0 0 1-10 6H52a12 12 0 0 1-10-6z" fill="#d6d6de"/><path d="M160 206h80l-6 10h-68z" fill="#a7a7b3"/></svg>',
    phone: '<svg viewBox="0 0 400 270"><g transform="rotate(8 200 135)"><rect x="132" y="8" width="136" height="254" rx="26" fill="#17171c"/><rect x="141" y="17" width="118" height="236" rx="18" fill="var(--c)"/><rect x="180" y="26" width="40" height="11" rx="6" fill="#17171c"/><g fill="#fff" opacity=".9"><rect x="156" y="56" width="38" height="38" rx="10"/><rect x="206" y="56" width="38" height="38" rx="10"/><rect x="156" y="106" width="38" height="38" rx="10"/><rect x="206" y="106" width="38" height="38" rx="10"/><rect x="156" y="204" width="88" height="34" rx="14"/></g></g></svg>',
    car: '<svg viewBox="0 0 400 270"><ellipse cx="200" cy="226" rx="170" ry="12" fill="#00000018"/><path d="M30 190c0-30 12-44 44-50l36-6 40-46c8-9 18-14 32-14h66c14 0 24 5 32 14l36 46 36 8c20 5 26 18 26 40v12c0 8-6 14-14 14H46c-10 0-16-8-16-18z" fill="var(--c)"/><path d="M132 134l30-34c5-6 11-8 19-8h16v42zM212 92h32c9 0 14 3 19 9l26 33h-77z" fill="#17171c"/><path d="M36 168h28M346 166h28" stroke="#fff" stroke-width="10" stroke-linecap="round"/><g><circle cx="110" cy="204" r="32" fill="#17171c"/><circle cx="110" cy="204" r="14" fill="#d6d6de"/><circle cx="298" cy="204" r="32" fill="#17171c"/><circle cx="298" cy="204" r="14" fill="#d6d6de"/></g></svg>',
  };
  function choices(place, list, isOn, press) { place.replaceChildren(...list.map(([v, label, inside]) => { const b = el("button", { type: "button", ariaPressed: isOn(v), innerHTML: inside || "" }); b.append(label); b.dataset.v = v; b.onclick = () => { press(v); shown = PAGE; draw(); }; return b; })); }

  function bars(x, keys) { return el("div", { className: "bars" }, ...keys.map((k) => el("div", {}, el("span", {}, MARK[k]), el("i", { style: `--v:${x.marks[k] * 10}%` }), el("b", {}, x.marks[k].toFixed(0))))); }
  function card(r, i) {
    const x = r.x, w = Engine.weights(want.kind, want.needs), keys = Object.keys(x.marks).sort((a, b) => (w[b] || 0) - (w[a] || 0)).slice(0, 4);
    const tick = el("input", { type: "checkbox", checked: picked.has(x.id) }); tick.onchange = () => { tick.checked && picked.size < 3 ? picked.add(x.id) : picked.delete(x.id); tick.checked = picked.has(x.id); tray(); };
    return el("li", { className: i < 3 ? "top" : "" },
      el("div", { className: "place" }, el("b", {}, i + 1), el("span", {}, r.score.toFixed(1))),
      el("div", { className: "body" }, el("h3", { "data-raw": "1" }, x.name), el("p", { className: "price" }, x.kind === "car" && !x.used ? "from " : x.used && x.kind === "car" ? "about " : "", el("b", {}, price(x.price)), x.used ? el("span", { className: "used" }, "Used") : "", r.over ? el("span", { className: "used" }, "A little over your budget") : "", r.price !== "fresh" ? el("span", { className: "used old" }, r.price === "old" ? "Old price, check it" : "Very old price") : ""),
        r.good.length ? el("p", { className: "good" }, "Good: " + r.good.join(", ") + ".") : "", r.bad.length ? el("p", { className: "bad" }, "But: " + r.bad.join(", ") + ".") : "",
        el("details", {}, el("summary", {}, "Explain it simply"), el("dl", {}, ...Engine.explain(x).flatMap(([a, b]) => [el("dt", {}, a), el("dd", {}, b)]))),
        el("p", { className: "links" }, el("a", { href: x.url, target: "_blank", rel: "noopener" }, /\.(?:com|net|it)$/.test(x.shop) ? "Open in the shop" : "Where the price comes from"), ...Engine.elsewhere(x).map(([n, u]) => el("a", { href: u, target: "_blank", rel: "noopener" }, n)), el("label", { className: "pick" }, tick, " Compare")),
        el("p", { className: "from" }, `${x.shop}, ${nice(x.day)}`), el("p", { className: "from" }, x.kind === "car" ? "The marks are my own estimate, not a test." : "The marks come from the parts, not from a test.", " ", el("a", { href: REPORT(x) }, "Something is wrong"))),
      bars(x, keys));
  }
  function tray() { $("#tray").hidden = !picked.size; $("#traytext").textContent = picked.size === 1 ? "Choose one or two more" : `${picked.size} chosen`; $("#compare").disabled = picked.size < 2; }

  function draw() {
    want.most = most(); want.today = today; want.needs = want.needs.filter((n) => Engine.NEEDS[want.kind][n]);
    try { localStorage.setItem("specs-want", JSON.stringify({ ...want, today: undefined })); } catch { /* private window */ }
    document.body.dataset.kind = want.kind;
    choices($("#kinds"), Object.entries(KIND).map(([k, [n]]) => [k, n, THING[k]]), (v) => want.kind === v, (v) => { want.kind = v; want.needs = []; want.os = want.fuel = ""; want.slide = v === "car" ? 50 : 45; picked.clear(); tray(); });
    choices($("#lands"), Object.entries(LANDS).map(([k, [n]]) => [k, n]), (v) => want.land === v, (v) => { want.land = v; picked.clear(); tray(); });
    choices($("#needs"), Object.entries(Engine.NEEDS[want.kind]).map(([k, [n]]) => [k, n]), (v) => want.needs.includes(v), (v) => { want.needs = want.needs.includes(v) ? want.needs.filter((n) => n !== v) : [...want.needs, v].slice(-3); });
    choices($("#states"), [["", "Both"], ["new", "New"], ["used", "Used"]], (v) => want.state === v, (v) => { want.state = v; });
    const [label, key, list] = EXTRA[want.kind]; $("#extra legend").textContent = label; choices($("#extras"), list, (v) => want[key] === v, (v) => { want[key] = v; });
    $("#most").value = want.slide; $("#money").textContent = want.most ? price(want.most) : "any price"; $("#most").setAttribute("aria-valuetext", $("#money").textContent);
    const words = look.toLowerCase().split(/\s+/).filter(Boolean), list2 = Engine.rank(items, want).filter((r) => words.every((w) => `${r.x.name} ${r.x.parts.chip || ""} ${r.x.parts.graphics || ""}`.toLowerCase().includes(w))), best = list2[0], all = items.filter((x) => x.kind === want.kind && x.land === want.land);
    $("#thing").innerHTML = THING[want.kind]; $(".window").classList.toggle("none", !best); $("#tagname").textContent = best ? best.x.name : "Nothing yet"; $("#tagprice").textContent = best ? price(best.x.price) : "Try a higher budget";
    $("#found").textContent = list2.length ? `${list2.length} of ${all.length} ${KIND[want.kind][1]} fit` : `No ${KIND[want.kind][1]} fit`;
    $("#note").textContent = !list2.length ? "Move the budget up, or take away a wish." : want.needs.length ? "" : "Choose what you need it for, and the order changes.";
    $("#list").replaceChildren(...list2.slice(0, shown).map(card)); $("#more").hidden = list2.length <= shown;
  }
  $("#most").oninput = (e) => { want.slide = +e.target.value; shown = PAGE; draw(); };
  let wait; $("#name").oninput = (e) => { clearTimeout(wait); wait = setTimeout(() => { look = e.target.value; shown = PAGE; draw(); }, 200); };
  $("#form").onsubmit = (e) => e.preventDefault();
  $("#more").onclick = () => { shown += PAGE; draw(); };
  $("#clear").onclick = () => { picked.clear(); tray(); draw(); };
  $("#compare").onclick = () => {
    const xs = [...picked].map((id) => items.find((x) => x.id === id)), rows = Object.keys(xs[0].marks), names = xs.map((x) => Engine.explain(x));
    const line = (label, cells, best) => el("tr", {}, el("th", {}, label), ...cells.map((c, i) => el("td", { className: best?.[i] ? "win" : "" }, c)));
    $("#table").replaceChildren(el("table", {}, el("thead", {}, line("", xs.map((x) => el("b", {}, x.name)))), el("tbody", {}, line("Price", xs.map((x) => price(x.price, x.land)), xs.map((x) => x.price === Math.min(...xs.map((y) => y.price)))), ...rows.map((k) => line(MARK[k], xs.map((x) => x.marks[k].toFixed(1)), xs.map((x) => x.marks[k] === Math.max(...xs.map((y) => y.marks[k]))))), ...names[0].map((_, i) => line(i ? "" : "Parts", names.map((n) => n[i]?.[0] || ""))))));
    $("#versus").showModal();
  };
  $("#versus").onclick = (e) => { if (e.target === $("#versus")) $("#versus").close(); };
  $("#made").textContent = nice(made);
  $("#sources").append("Laptops and phones come from the open product lists of these shops: ", el("a", { href: "https://www.yeppon.it" }, "Yeppon"), ", ", el("a", { href: "https://compumarts.com" }, "CompuMarts"), ", ", el("a", { href: "https://kimostore.net" }, "Kimo Store"), ", ", el("a", { href: "https://dream2000.com" }, "Dream 2000"), ". ", "The other prices are written by hand from guides and price lists, and every card names its source and the day.");
  draw();
})();
