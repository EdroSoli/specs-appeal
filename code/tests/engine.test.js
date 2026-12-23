const test = require("node:test"), assert = require("node:assert"), fs = require("node:fs"), path = require("node:path"), Engine = require("../engine.js");
const { items } = JSON.parse(fs.readFileSync(path.join(__dirname, "../data.js"), "utf8").replace("window.DATA = ", "").replace(/;\s*$/, ""));
const rank = (want) => Engine.rank(items, { land: "IT", needs: [], ...want });

test("nothing far over the budget, and only a little over with less points", () => {
  for (const kind of ["laptop", "phone", "car"]) for (const land of ["IT", "EG"]) for (const n of Object.keys(Engine.NEEDS[kind])) {
    const most = land === "IT" ? { laptop: 1000, phone: 400, car: 25000 }[kind] : { laptop: 60000, phone: 20000, car: 1200000 }[kind], list = rank({ kind, land, needs: [n], most });
    assert.ok(list.length > 2, kind + land + n); assert.ok(list.every((r) => r.x.price <= most * 1.08 && r.score >= 0 && r.score <= 10 && !Number.isNaN(r.score)));
    assert.deepEqual(list.map((r) => r.score), list.map((r) => r.score).sort((a, b) => b - a));
  }
});
test("gaming needs a graphics card", () => { for (const land of ["IT", "EG"]) assert.ok(rank({ kind: "laptop", land, needs: ["game"], most: land === "IT" ? 1500 : 80000 })[0].x.marks.game >= 6.5); });
test("a laptop without a graphics card is far behind for games", () => { const list = rank({ kind: "laptop", needs: ["game"], most: 1500 }); for (const r of list) if (r.x.marks.game < 2) assert.ok(list[0].score - r.score > 2, r.x.name); });
test("a small phone is small, and a family car is large", () => { assert.ok(rank({ kind: "phone", needs: ["hand"] })[0].x.parts.inch <= 6.35); assert.ok(rank({ kind: "car", needs: ["family"], most: 60000 })[0].x.marks.room >= 9); });
test("wishes are respected", () => {
  assert.ok(rank({ kind: "car", fuel: "electric" }).every((r) => r.x.parts.fuel === "electric")); assert.ok(rank({ kind: "phone", os: "iOS" }).every((r) => /iPhone/.test(r.x.name)));
  assert.ok(rank({ kind: "laptop", land: "EG", state: "used" }).every((r) => r.x.used)); assert.equal(rank({ kind: "car", most: 100 }).length, 0);
});
test("every product can be explained in simple words", () => { for (const x of items) { const e = Engine.explain(x); assert.ok(e.length >= 3, x.id); assert.ok(!/undefined|NaN/.test(JSON.stringify(e)), x.id); } });
test("links to other shops are safe", () => { for (const x of items) for (const [, u] of Engine.elsewhere(x)) assert.match(u, /^https:\/\/[^<>\s"]+$/); });
test("an old price is marked and falls back", () => {
  const x = { kind: "phone", day: "2026-12-01" }, state = (today, kind = "phone") => Engine.age({ ...x, kind }, today).state;
  assert.deepEqual([state("2026-12-31"), state("2027-01-01"), state("2027-01-01", "car"), state("2027-04-01")], ["fresh", "old", "fresh", "gone"]);
  const now = rank({ kind: "phone", needs: ["photo"], today: "2026-12-23" }), later = rank({ kind: "phone", needs: ["photo"], today: "2027-06-01" });
  assert.ok(now.every((r) => r.price === "fresh")); assert.ok(later.every((r) => r.price === "gone" && r.score <= 6));
});
