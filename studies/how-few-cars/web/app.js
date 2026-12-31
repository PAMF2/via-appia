"use strict";
const J = window.JAMS, FITS = J.fit, FIT = FITS["2020 to 2026"], DT = 0.25;
const $ = (id) => document.getElementById(id);
const pct = (x) => Math.round(100 * x) + "%";
const named = (n) => (n === "London" ? "London, west" : n);
const big = (x) => Math.round(x).toLocaleString("en-US");
const round2 = (x) => { const s = 10 ** Math.max(0, Math.floor(Math.log10(Math.max(x, 1))) - 1); return big(Math.round(x / s) * s); };

/** Queue left at each quarter-hour when arrivals fall by `cut`. Same steps as cut_curve in jam.py. */
function left(served, queue, cut) {
  let q = 0, before = 0;
  return served.map((d, i) => {
    const arrive = d + (queue[i] - before) / DT;
    before = queue[i];
    q = Math.max(0, q + ((1 - cut) * arrive - d) * DT);
    return q;
  });
}

function profile(city, day, cut) {
  const out = new Array(96).fill(0), days = day === "all" ? city.days.length : 1;
  for (const [d, start, served, queue] of city.queues) {
    if (day !== "all" && d !== +day) continue;
    left(served, queue, cut).forEach((q, i) => { out[start + i] += q / days; });
  }
  return out;
}
/** The day drawn at a given share of its measured delay. More cars than measured are allowed, because some real days got worse. */
function scaled(city, day, share) {
  const goal = share * total(profile(city, day, 0));
  let a = -0.2, b = 0.6;
  for (let i = 0; i < 30; i++) {
    const m = (a + b) / 2;
    if (total(profile(city, day, m)) > goal) a = m; else b = m;
  }
  return profile(city, day, (a + b) / 2);
}
const total = (p) => p.reduce((a, b) => a + b, 0) * DT;

/* small drawing helpers */
const el = (name, attrs, text) => {
  const e = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text !== undefined) e.textContent = text;
  return e;
};
function clear(svg, w, h) {
  [...svg.children].forEach((c) => { if (c.tagName !== "title") c.remove(); });
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
}
function step(top) {
  const p = 10 ** Math.floor(Math.log10(top / 3));
  return [1, 2, 5, 10].map((m) => m * p).find((s) => top / s <= 4);
}

function drawQueue(now, was, lo, hi) {
  const svg = $("queue"), w = Math.max(300, Math.min(840, svg.parentNode.clientWidth - 36)), h = w < 500 ? 230 : 290;
  const m = { l: 48, r: 6, t: 24, b: 26 }, top = Math.max(...was, ...hi, 1), s = step(top);
  const x = (q) => m.l + (q - 24) / 64 * (w - m.l - m.r), y = (v) => h - m.b - v / top * (h - m.t - m.b);
  clear(svg, w, h);
  for (let v = 0; v <= top; v += s) {
    svg.append(el("line", { x1: m.l, x2: w - m.r, y1: y(v), y2: y(v), stroke: "var(--line)" }));
    svg.append(el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", "font-size": 12 }, big(v)));
  }
  svg.append(el("text", { x: 0, y: 12, "font-size": 12.5 }, "Cars stuck in queues"));
  for (const hr of w < 500 ? [6, 10, 14, 18, 22] : [6, 8, 10, 12, 14, 16, 18, 20, 22])
    svg.append(el("text", { x: x(hr * 4), y: h - 6, "text-anchor": hr === 22 ? "end" : hr === 6 ? "start" : "middle", "font-size": 12 }, `${hr}:00`));
  const line = (p) => p.slice(24, 88).map((v, i) => `${x(24.5 + i).toFixed(1)},${y(v).toFixed(1)}`);
  const area = (p) => `M${x(24.5)},${y(0)}L${line(p).join("L")}L${x(87.5)},${y(0)}Z`;
  svg.append(el("path", { d: area(was), fill: "var(--was-fill)" }), el("path", { d: "M" + line(was).join("L"), fill: "none", stroke: "var(--was)", "stroke-width": 2 }));
  svg.append(el("path", { d: `M${line(hi).join("L")}L${line(lo).reverse().join("L")}Z`, fill: "var(--band)", stroke: "var(--teal)", "stroke-width": 1, "stroke-dasharray": "3 3" }));
  svg.append(el("path", { d: area(now), fill: "var(--now-fill)" }), el("path", { d: "M" + line(now).join("L"), fill: "none", stroke: "var(--teal)", "stroke-width": 2.5 }));
}

/* city streets: [label, change in traffic, delay left, label side]. Stockholm from Eliasson and others (2009), Montevideo from montevideo.csv */
const STREETS = [["Stockholm, morning", -0.18, 0.667, "end"], ["Stockholm, evening", -0.23, 0.5, "end"], ["Montevideo", -0.247, 0.252, "end"]];
const LATE = ["2023-03", "2024-03", "2025-03", "2026-03"], EARLY = ["2020-07", "2020-09", "2020-10", "2021-03", "2021-05", "2021-10", "2022-03"];
const MONTHS = { "03": "March", "05": "May", "07": "July", "09": "September", "10": "October" };
const when = (p) => `${MONTHS[p.slice(5, 7)]} ${p.slice(0, 4)}`;

function drawLife(city) {
  const svg = $("life"), w = Math.max(300, Math.min(840, svg.parentNode.clientWidth - 36)), h = w < 500 ? 280 : 320;
  const m = { l: 48, r: 10, t: 26, b: 44 }, top = 2, lo = -0.4, hi = 0.1;
  const x = (v) => m.l + (v - lo) / (hi - lo) * (w - m.l - m.r), y = (v) => h - m.b - Math.min(v, top) / top * (h - m.t - m.b);
  clear(svg, w, h);
  for (const v of [0, 0.5, 1, 1.5, 2]) {
    svg.append(el("line", { x1: m.l, x2: w - m.r, y1: y(v), y2: y(v), stroke: v === 1 ? "var(--muted)" : "var(--line)", "stroke-dasharray": v === 1 ? "4 4" : "none" }));
    svg.append(el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", "font-size": 12 }, pct(v)));
  }
  svg.append(el("text", { x: 0, y: 12, "font-size": 12.5 }, "Jam delay left, as a share of before"));
  for (const v of [-0.4, -0.3, -0.2, -0.1, 0, 0.1])
    svg.append(el("text", { x: x(v), y: h - 24, "text-anchor": v === hi ? "end" : "middle", "font-size": 12 }, (v > 0 ? "+" : v < 0 ? "−" : "") + Math.round(Math.abs(v) * 100) + "%"));
  svg.append(el("text", { x: w - m.r, y: h - 6, "text-anchor": "end", "font-size": 12.5 }, "Change in rush-hour traffic"));
  const curve = [];
  for (let v = lo; v <= 0.0001; v += 0.01) curve.push(`${x(v).toFixed(1)},${y((1 + v) ** FIT.power).toFixed(1)}`);
  svg.append(el("path", { d: "M" + curve.join("L"), fill: "none", stroke: "var(--teal)", "stroke-width": 2, opacity: 0.7 }));
  for (const [c, p, change, delay, hours] of J.points) {
    const late = LATE.includes(p);
    if (!late && !EARLY.includes(p)) continue;
    const dot = el("circle", { cx: x(change), cy: y(delay), r: 3 + Math.sqrt(hours) / 28, fill: late ? "var(--warn)" : "var(--teal)", "fill-opacity": 0.55,
      stroke: c === city ? "var(--ink)" : "none", "stroke-width": 2.2 });
    dot.append(el("title", {}, `${c}, ${when(p)}: traffic ${change > 0 ? "+" : "−"}${Math.abs(100 * change).toFixed(0)}%, delay ${pct(delay)} of 2019`));
    svg.append(dot);
  }
  for (const [label, change, delay, anchor] of STREETS) {
    const cx = x(change), cy = y(delay), r = 6.5;
    svg.append(el("path", { d: `M${cx},${cy - r}L${cx + r},${cy}L${cx},${cy + r}L${cx - r},${cy}Z`, fill: "var(--street)", stroke: "var(--paper)", "stroke-width": 1.5 }));
    svg.append(el("text", { x: cx - 11, y: cy + 4, "text-anchor": anchor, "font-size": 12, "font-weight": 600, style: "fill:var(--ink)" }, w < 500 ? label.replace("morning", "a.m.").replace("Stockholm, evening", "p.m.") : label));
  }
}

function show() {
  const name = $("city").value, city = J.cities[name], day = $("day").value, cut = +$("cut").value / 100;
  const was = profile(city, day, 0), now = profile(city, day, cut * FIT.damping);
  const base = total(was), [low, high] = cut ? J.fit.spread[Math.round(100 * cut) - 1] : [1, 1];
  $("cutout").textContent = pct(cut);
  drawQueue(now, was, scaled(city, day, low), scaled(city, day, high));
  $("k1").textContent = pct(total(now) / base);
  $("k1s").textContent = cut ? `of the jam delay is left by our rule. Real cases in England: ${Math.round(100 * low)} to ${pct(high)}` : "of the jam delay is left";
  $("k2").textContent = cut ? `1 in ${Math.round(1 / cut)}` : "none";
  $("k2s").textContent = "rush-hour drivers goes at another time, or not by car";
  $("k3").textContent = `${round2(base - total(now))} h`;
  $("k3s").textContent = `saved in a day by our rule, of ${round2(base)} hours lost in these queues`;
  drawLife(name);
}

function words() {
  const early = FITS["2020 to 2022"].half, all = FIT.half, at = (p) => J.pooled.find((x) => x[0] === p);
  const low = (x) => Math.abs(100 * x).toFixed(0) + "%";
  $("answer").textContent = `In 2020 to 2022, about one in ${Math.round(100 / early[0])} to lose half of it. In nine English regions, half of the time lost in motorway jams was gone when rush-hour traffic was ${early[0].toFixed(0)}% lower (range ${early[1].toFixed(0)} to ${early[2].toFixed(0)}%). ` +
    `By 2023 the jams were back, although traffic was still about ${low(at("2023-03")[1])} lower. We do not know why.`;
  $("answer2").textContent = `All years together give one in ${Math.round(100 / all[0])} (${all[0].toFixed(0)}%, range ${all[1].toFixed(0)} to ${all[2].toFixed(0)}%). From 2023 on there is no clear link, so no city can count on that number today.`;
  $("lasted").textContent = `The gain did not last. In March 2021 rush traffic was ${low(at("2021-03")[1])} lower and ${pct(at("2021-03")[2])} of the delay was left. In October 2021 traffic was ${low(at("2021-10")[1])} lower and ${pct(at("2021-10")[2])} was left. ` +
    `In March 2023 and 2024 traffic was still ${low(at("2023-03")[1])} lower, and ${pct(at("2023-03")[2])} and ${pct(at("2024-03")[2])} of the delay was there. We do not know why.`;
}

function shifts() {
  const name = $("city").value, s = J.cities[name].shifts, rows = [["30 minutes", s[1]], ["60 minutes", s[2]], ["90 minutes", s[3]], ["not by car", s[5]]];
  $("shifttext").textContent = `Suppose one driver in ten in ${named(name)} moves away from the middle of the rush. Our arithmetic suggests that half an hour helps a little and an hour helps more, because the jams are long. This is the delay left by our rule:`;
  $("shift").innerHTML = rows.map(([k, v]) => `<div class="bar"><span>${k}</span><div><i style="width:${Math.min(100, 100 * v)}%"></i></div><b>${pct(v)}</b></div>`).join("");
}

function cityTable() {
  const now = $("city").value, one = (x) => x.toFixed(1);
  $("cities").innerHTML = `<thead><tr><th>City</th><th class="n">Hours lost a day</th><th class="n wide">Minutes lost per driver</th><th class="n">The queue itself</th><th class="n">95% range</th></tr></thead><tbody>` +
    Object.entries(J.cities).map(([n, c]) => `<tr class="${n === now ? "on" : ""}"><td>${named(n)}</td><td class="n">${round2(c.facts.delay_hours_per_day)}</td><td class="n wide">${one(c.facts.minutes_lost)}</td>` +
      `<td class="n">${one(c.facts.right)}%</td><td class="n">${one(c.facts.right_low)} to ${one(c.facts.right_high)}%</td></tr>`).join("") + "</tbody>";
}

const a = (url, text) => `<a href="${url}">${text}</a>`;
const MEASURES = [
  ["Charge to enter the center", "Stockholm 2006: 22% fewer cars crossed the cordon. Delay on the main roads fell by a third in the morning and by half in the evening. New York 2025: average speed in the zone up 15%.",
    "Gained: drivers who still go, bus passengers. Paid: drivers who cross.", `Strongest here. ${a("https://f.hubspotusercontent30.net/hubfs/4056033/The%20Stockholm%20congestion%20charging%20trial%202006%20Overview%20of%20effects.pdf", "Stockholm")} compared the same months a year apart, traffic came back when the trial stopped, and the later permanent charge ${a("https://ideas.repec.org/p/hhs/ctswps/2012_003.html", "kept its effect for five years")}. ${a("https://www.nber.org/digest/202506/impact-new-york-citys-congestion-pricing-program", "New York")} was compared with five other cities.`],
  ["Give a street to buses", "New York, 14th Street, 2019: bus trips 22 to 47% shorter, 24% more weekday passengers. Car trips on side streets took 0 to 3.4 minutes longer.",
    "Gained: bus passengers. Paid: some drivers nearby.", `Fair: before and after, paid for by the city, read ${a("https://nyc.streetsblog.org/2019/12/18/mayor-finally-takes-his-busway-victory-lap-highlighting-need-for-more-car-free-transit-routes", "in a news report")}.`],
  ["Pay drivers to avoid the rush", "A12 motorway to The Hague: 340 regular drivers, 50 working days. Their rush-hour driving fell by half.",
    "Gained: the drivers paid. Paid: the public.", `Fair for behavior, none for jams: 340 drivers cannot shorten a queue. We read only a search summary. ${a("https://swov.nl/en/publicatie/spitsmijden-effects-rewards-summary", "Report page")}.`],
  ["Start work later", "Honolulu 1988: about 3,500 downtown public workers started 45 minutes later for four weeks. Trips got less than 10% shorter.",
    "Gained: mostly people who did not change. Some who did had longer trips.", `Good: about 2,000 workers asked four times, and trips timed on the road. We read the abstract and a search summary. ${a("https://its.uci.edu/research_products/working-paper-using-longitudinal-methods-for-analysis-of-a-short-term-transportation-demonstration-project", "Study")}.`],
  ["Coordinate traffic lights", "Boston: 13.5% less delay at retimed junctions. São Paulo 2013: bus times 2% shorter over the day, 23% shorter outbound in the evening, 8% longer outbound in the morning.",
    "Gained: the main road. Side streets and people on foot can pay.", `Mixed. ${a("https://www.boston.gov/node/16381291", "Boston")} names no comparison group. ${a("https://www.cetsp.com.br/media/255312/nt%20230.pdf", "São Paulo")} alternated old and new plans. This project's ${a("https://github.com/Tokens4Humanity/via-appia/tree/main/simulations/santo-andre-pereira-barreto", "Santo André study")} finds 7 to 39% in simulation.`],
  ["Lower the speed limit", "Paris ring road, 70 to 50 km/h, 2024: jams down 16% and crashes down 17%, with slightly fewer cars.",
    "Gained: neighbors, less noise. Paid: drivers at night.", `Weak for jams: ${a("https://www.paris.fr/pages/boulevard-peripherique-une-etude-met-en-evidence-les-effets-positifs-de-ses-transformations-29772", "the city's own summary")}, one winter against the one before, no other roads compared.`],
  ["Close a road", "Do not expect it to help. In five model networks 0 to 6% of single closures helped at all, and the best saved 0.2% of travel time.",
    "Usually some trips get longer.", `A model, not a measurement: no queues, no lights, same number of trips. ${a("https://github.com/Tokens4Humanity/via-appia/tree/main/studies/closing-roads", "Study in this project")}.`],
];

function measures() {
  const heads = ["", "Change", "Who", "Evidence"];
  $("measures").tBodies[0].innerHTML = MEASURES.map((r) => "<tr>" + r.map((c, i) => `<td${i ? ` data-h="${heads[i]}"` : ""}>${c}</td>`).join("") + "</tr>").join("");
}

function days() {
  const c = J.cities[$("city").value];
  $("day").innerHTML = `<option value="all">Average of ${c.days.length} days</option>` + c.days.map((d, i) => `<option value="${i}">${d}</option>`).join("");
}

if ($("city")) {
  $("city").innerHTML = Object.keys(J.cities).map((n) => `<option value="${n}">${named(n)}</option>`).join("");
  days(); words(); measures(); shifts(); cityTable(); show();
  $("city").addEventListener("change", () => { days(); shifts(); cityTable(); show(); });
  $("day").addEventListener("change", show);
  $("cut").addEventListener("input", show);
  let wait;
  addEventListener("resize", () => { clearTimeout(wait); wait = setTimeout(show, 100); });
}
