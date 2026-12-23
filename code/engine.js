// From what you need to a ranking. Works in the browser and in the tests.
(function (root) {
  // Every need says which marks are important for it. 3 is very important, 1 is nice to have.
  const NEEDS = {
    laptop: { study: ["Study and office", { battery: 3, carry: 2.5, speed: 1.5, memory: 1.5 }], code: ["Programming", { speed: 3, memory: 3, screen: 1.5, battery: 1.5, space: 1 }], game: ["Gaming", { game: 5, speed: 2, screen: 1, memory: 1 }], cad: ["CAD and engineering", { speed: 3, game: 2.5, memory: 2.5, screen: 1, space: 1 }], video: ["Photo and video", { screen: 3, speed: 2.5, game: 1.5, memory: 2, space: 1.5 }], travel: ["Carry it every day", { carry: 4, battery: 3 }], movies: ["Films and web", { screen: 2.5, battery: 1.5, carry: 0.8 }] },
    phone: { photo: ["Photos and videos", { camera: 5, space: 1 }], day: ["Battery all day", { battery: 5 }], game: ["Games", { speed: 4.5, battery: 1.5 }], keep: ["Keep it for years", { life: 4, speed: 1.5, space: 1 }], hand: ["Small, for one hand", { small: 5 }], simple: ["Calls, chat, maps", { battery: 2, life: 1.5, space: 0.8 }], store: ["Much space", { space: 4 }] },
    car: { city: ["Every day in the city", { easy: 4, cheap: 3 }], family: ["Family", { room: 5, comfort: 2 }], trip: ["Long trips", { comfort: 4, cheap: 2, room: 1.5 }], save: ["Spend little on the road", { cheap: 5 }], fun: ["Fun to drive", { fun: 5 }], lux: ["Luxury", { status: 4, comfort: 3 }], first: ["My first car", { easy: 3, cheap: 3 }] },
  };
  const WORDS = {
    speed: ["it is fast", "it is slow"], game: ["it runs games well", "games are not its thing"], carry: ["it is easy to carry", "it is big and heavy"], battery: ["the battery lasts long", "the battery is short"], screen: ["the screen is very good", "the screen is simple"], space: ["it has much space", "it has little space"], memory: ["many programs at the same time", "few programs at the same time"],
    camera: ["the camera is strong", "the camera is simple"], life: ["it gets updates for years", "the updates are short, or not known"], small: ["it fits in one hand", "it is large"], room: ["there is much room", "there is little room"], cheap: ["it is cheap to run", "it costs more to run"], comfort: ["it is comfortable", "it is basic inside"], fun: ["it is fun to drive", "it is not made for fun"], status: ["it feels special", "it is a simple car"], easy: ["it is easy to park", "it is big for the city"],
  };
  // Money: inside the budget is full points. A little over loses much, and far over goes away.
  const money = (price, most) => (!most || price <= most ? 1 : price <= most * 1.08 ? 0.75 : 0);

  // How long a price can be believed, in days. Shops change a phone every week, and a car list every month.
  const FRESH = { laptop: 30, phone: 30, car: 60 };
  function age(x, today) {
    const days = Math.round((Date.parse(today + "T00:00Z") - Date.parse(x.day + "T00:00Z")) / 864e5), limit = FRESH[x.kind];
    return { days, state: days <= limit ? "fresh" : days <= 3 * limit ? "old" : "gone" };
  }

  function weights(kind, needs) {
    const sum = {};
    for (const n of needs) for (const [k, w] of Object.entries(NEEDS[kind][n]?.[1] || {})) sum[k] = (sum[k] || 0) + w;
    return sum;
  }
  function allowed(x, want) {
    if (x.kind !== want.kind || x.land !== want.land) return false;
    if (want.state === "new" && x.used) return false;
    if (want.state === "used" && !x.used) return false;
    if (want.os && x.os !== want.os) return false;
    if (want.fuel === "electric" && x.parts.fuel !== "electric") return false;
    if (want.fuel === "hybrid" && !/hybrid/.test(x.parts.fuel)) return false;
    if (want.fuel === "petrol" && !/petrol|diesel|LPG/.test(x.parts.fuel)) return false;
    if (want.seats && x.parts.seats < want.seats) return false;
    return money(x.price, want.most) > 0;
  }
  function rank(items, want) {
    const w = weights(want.kind, want.needs || []), keys = Object.keys(w), total = keys.reduce((s, k) => s + w[k], 0), list = items.filter((x) => allowed(x, want));
    const cheap = Math.min(...list.map((x) => x.price)), dear = Math.max(...list.map((x) => x.price));
    return list.map((x) => {
      const all = Object.values(x.marks), fit = total ? keys.reduce((s, k) => s + w[k] * x.marks[k], 0) / total : all.reduce((a, b) => a + b, 0) / all.length;
      // A very low mark on the thing you need most cannot be hidden by other good marks.
      const main = keys.sort((a, b) => w[b] - w[a])[0], hole = main && x.marks[main] < 4.5 ? (4.5 - x.marks[main]) * 0.9 : 0;
      const value = dear > cheap ? 1 - (Math.log(x.price) - Math.log(cheap)) / (Math.log(dear) - Math.log(cheap)) : 1;
      const score = Math.max(0, (fit - hole) * 0.88 + value * 1.2) * money(x.price, want.most);
      const sorted = [...keys].sort((a, b) => w[b] * x.marks[b] - w[a] * x.marks[a]);
      const price = want.today ? age(x, want.today).state : "fresh";
      return { x, price, score: Math.min(10, score) * { fresh: 1, old: 0.93, gone: 0.6 }[price], over: !!want.most && x.price > want.most, good: sorted.filter((k) => x.marks[k] >= 7).slice(0, 3).map((k) => WORDS[k][0]), bad: [...keys].sort((a, b) => w[b] - w[a]).filter((k) => x.marks[k] < 4.5).slice(0, 2).map((k) => WORDS[k][1]) };
    }).sort((a, b) => b.score - a.score || a.x.price - b.x.price);
  }

  // Technical words in simple words.
  function explain(x) {
    const p = x.parts, out = [];
    if (x.kind === "laptop") {
      out.push([p.chip, x.marks.speed >= 8 ? "The brain. This one is strong, also for heavy programs." : x.marks.speed >= 5.5 ? "The brain. Good for office, school and normal programs." : "The brain. Enough for web, mail and films."]);
      out.push([`${p.ram} GB memory`, p.ram >= 32 ? "Very much. For video, 3D and many programs together." : p.ram >= 16 ? "The right amount today. Many programs at the same time." : p.ram >= 8 ? "Fine for simple work. It becomes slow with many tabs." : "Only for the web."]);
      out.push([p.disk >= 1000 ? `${Math.round(p.disk / 1024)} TB space` : `${p.disk} GB space`, p.disk >= 1000 ? "Room for many games and videos." : p.disk >= 500 ? "Room for normal use and some games." : "Small. You will use the cloud or a USB disk."]);
      out.push([p.graphics || "No graphics card", x.marks.game >= 8 ? "New games run well, on high quality." : x.marks.game >= 6 ? "Most games run well, on normal quality." : x.marks.game >= 4.4 ? "Older and light games, and simple 3D." : "Not for big games."]);
      out.push([`${String(p.inch).replace(".0", "")} inch${p.screen ? ", " + p.screen : ""}`, p.inch <= 14.2 ? "Easy to carry." : p.inch < 16 ? "A normal size." : "A big screen, but heavier."]);
      if (x.os === "Chrome OS") out.push(["Chrome OS", "Only web and Android apps. Windows programs do not run."]);
    } else if (x.kind === "phone") {
      out.push([p.chip.replace(/^(Qualcomm|Mediatek|MediaTek) /, "").replace(/^SM\S+ /, "").replace(/ \(\d.*$/, ""), x.marks.speed >= 8.5 ? "The brain. Very fast, also for big games." : x.marks.speed >= 5.5 ? "The brain. Fast enough for everything normal." : "The brain. Fine for chat, maps and videos."]);
      out.push([`${p.disk >= 1000 ? "1 TB" : p.disk + " GB"} space`, p.disk >= 256 ? "Room for years of photos." : p.disk >= 128 ? "Enough for most people." : "Small. It gets full with photos and apps."]);
      if (p.battery) out.push([`${p.battery} mAh battery`, x.marks.battery >= 8.5 ? "It can last two days." : x.marks.battery >= 6.5 ? "It lasts one day." : "You charge it every evening, or before."]);
      out.push([`${p.inch} inch`, p.inch <= 6.35 ? "Small, for one hand." : p.inch < 6.75 ? "A normal size today." : "Large."]);
      out.push([p.net, p.net === "5G" ? "Ready for the fast network." : "The normal network. It is fine for most things."]);
      out.push(p.years ? [`About ${p.years} years of updates`, p.years >= 6 ? "Safe for a long time." : "Enough for a normal life of a phone."] : ["Updates not known", "Ask the shop how long it gets updates."]);
    } else {
      out.push([p.body[0].toUpperCase() + p.body.slice(1), { "city car": "Very small. Best for short trips and parking.", "small car": "Good for one or two people, and sometimes four.", "small SUV": "You sit higher, and it is still easy to park.", SUV: "Room for a family and bags.", "big SUV": "Seven seats, or very much room.", sedan: "A separate boot, and quiet on the highway.", "station wagon": "The most room for bags.", sport: "Made for driving fun.", "family car": "A middle size that does everything.", "van for people": "Like a small bus. Very practical." }[p.body] || ""]);
      out.push([p.fuel[0].toUpperCase() + p.fuel.slice(1), /^electric/.test(p.fuel) ? "Cheap to drive, if you can charge at home or at work." : /plug-in/.test(p.fuel) ? "Short trips on electricity, long trips on petrol. You must charge it." : /full hybrid/.test(p.fuel) ? "It charges itself, and uses little petrol in the city." : /mild/.test(p.fuel) ? "A small electric help for the engine. Drive it like a petrol car." : /LPG/.test(p.fuel) ? "It runs on gas and petrol. Gas is cheap in Italy." : /diesel/.test(p.fuel) ? "Good for many kilometres, not for only short city trips." : "Simple, and you can fill it everywhere."]);
      out.push([`${p.seats} seats`, p.seats >= 7 ? "For a big family." : p.seats <= 2 ? "Only for two." : ""]);
    }
    return out.filter(([a]) => a);
  }
  const shops = { laptop: { IT: [["Idealo", "https://www.idealo.it/risultati.html?q="], ["Amazon.it", "https://www.amazon.it/s?k="], ["Trovaprezzi", "https://www.trovaprezzi.it/categoria.aspx?libera="]], EG: [["Amazon.eg", "https://www.amazon.eg/-/en/s?k="], ["Jumia", "https://www.jumia.com.eg/catalog/?q="]] }, car: { IT: [["AutoScout24", "https://www.google.com/search?q=site%3Aautoscout24.it+"], ["alVolante", "https://www.google.com/search?q=site%3Aalvolante.it+listino+"]], EG: [["Hatla2ee", "https://www.google.com/search?q=site%3Ahatla2ee.com+"], ["ContactCars", "https://www.google.com/search?q=site%3Acontactcars.com+"]] } };
  shops.phone = shops.laptop;
  const elsewhere = (x) => shops[x.kind][x.land].map(([n, u]) => [n, u + encodeURIComponent(x.name.replace(/,.*$/, "").replace(/ \(.*\)/, ""))]);
  root.Engine = { FRESH, age, NEEDS, WORDS, rank, weights, money, explain, elsewhere };
  if (typeof module !== "undefined") module.exports = root.Engine;
})(typeof window === "undefined" ? {} : window);
