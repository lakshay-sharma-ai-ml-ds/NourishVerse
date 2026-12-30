// NourishVerse dashboards: MaternaAI + TinyBites views.
import {esc, icon, arrow, comma, today, dateLabel, fmt, input, select, checkbox, link, btn, empty, status, notice, api, form, wireAction, provenance, stages} from "./ui.js";
import {PALETTE, wireCharts, ring, rings, targetBars, areaChart, donut, radar, heat, spark, bars, growth, gauge, pct, fmt1, legend} from "./charts.js";

let C; // context: {stage,page,profile,me,url,workspace,current,foodStatus}
export const init = ctx => { C = ctx; };
const P = () => PALETTE[C.stage];
const isM = () => C.stage === "materna";

// ---------------------------------------------------------------- data
const LABELS = {kcal: ["Energy", "kcal"], protein: ["Protein", "g"], iron: ["Iron", "mg"], calcium: ["Calcium", "mg"], folate: ["Folate", "µg"],
  fiber: ["Fibre", "g"], vitc: ["Vitamin C", "mg"], omega3: ["Omega-3", "g"], zinc: ["Zinc", "mg"]};
const RDB = {Calories: "kcal", Protein: "protein", Iron: "iron", Calcium: "calcium", Folate: "folate", Fiber: "fiber", "Vitamin C": "vitc", Zinc: "zinc"};
const KEYS = () => isM() ? ["kcal", "protein", "iron", "calcium", "folate", "fiber", "vitc", "omega3"] : ["kcal", "protein", "iron", "zinc", "calcium", "vitc"];
const dayStr = d => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
export function lastDays(n) { const out = [], t = new Date(today() + "T12:00:00"); for (let i = n - 1; i >= 0; i--) { const d = new Date(t); d.setDate(t.getDate() - i); out.push(dayStr(d)); } return out; }
const short = d => new Date(d + "T12:00:00").toLocaleDateString("en-IN", {day: "numeric", month: "short"});
const avg = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0;

export async function loadAll() {
  const pid = C.profile.id;
  const [journal, targets, reports] = await Promise.all([api("/journal/" + pid), api("/targets/" + pid), api("/reports/" + pid)]);
  return {journal, targets: targets.targets, basis: targets.basis, age: targets.age, reports, agg: aggregate(journal, 14)};
}
export function aggregate(journal, n) {
  const days = lastDays(n), map = Object.fromEntries(days.map(d => [d, {day: d, tot: {}, meals: [], water: 0, vitals: {}}]));
  for (const e of journal) {
    const row = map[e.day]; if (!row) continue;
    const d = e.details;
    if (e.kind === "meal") { row.meals.push(d); for (const [k, v] of Object.entries(d.metrics || {})) row.tot[k] = (row.tot[k] || 0) + v; }
    if (e.kind === "intake") { row.meals.push({item: d.recipeName, group: "Logged", value: d.value}); for (const [name, rec] of Object.entries(d.nutrition || {})) if (RDB[name] && rec.basis === "per serving") row.tot[RDB[name]] = (row.tot[RDB[name]] || 0) + rec.value * (d.value || 1); }
    if (e.kind === "water") row.water += d.value || 0;
    if (e.kind === "vitals") Object.assign(row.vitals, d.metrics);
  }
  return days.map(d => map[d]);
}
const dayScore = (row, T) => Math.round(100 * avg(KEYS().map(k => Math.min(1, (row.tot[k] || 0) / (T[k] || 1)))));
function reportFlags(reports) {
  const latest = {};
  [...reports].reverse().forEach(r => Object.entries(r.details || {}).forEach(([k, v]) => latest[k] = {v, date: r.report_date, title: r.title}));
  const f = [];
  const add = (level, title, text, date) => f.push({level, title, text, date});
  if (isM()) {
    if (latest.hb) add(latest.hb.v < 9 ? "high" : latest.hb.v < 11 ? "medium" : "ok", "Haemoglobin", `${latest.hb.v} g/dL. ${latest.hb.v < 11 ? "Below the 11 g/dL pregnancy cut-off: iron is prioritised in every recommendation." : "Within range."}`, latest.hb.date);
    if (latest.ferritin) add(latest.ferritin.v < 30 ? "medium" : "ok", "Ferritin", `${latest.ferritin.v} ng/mL. ${latest.ferritin.v < 30 ? "Low iron stores." : "Adequate stores."}`, latest.ferritin.date);
    if (latest.fasting_glucose) add(latest.fasting_glucose.v >= 92 ? "medium" : "ok", "Fasting glucose", `${latest.fasting_glucose.v} mg/dL. ${latest.fasting_glucose.v >= 92 ? "Meets the GDM threshold: low-GI options preferred." : "Below the GDM threshold (92)."}`, latest.fasting_glucose.date);
    if (latest.ogtt_2h) add(latest.ogtt_2h.v >= 140 ? "medium" : "ok", "OGTT 2 h", `${latest.ogtt_2h.v} mg/dL. ${latest.ogtt_2h.v >= 140 ? "At or above the DIPSI 140 cut-off." : "Within the DIPSI limit."}`, latest.ogtt_2h.date);
    if (latest.tsh) add(latest.tsh.v > 2.5 ? "low" : "ok", "TSH", `${latest.tsh.v} mIU/L. ${latest.tsh.v > 2.5 ? "Above the first-trimester reference." : "Within the pregnancy reference."}`, latest.tsh.date);
    if (latest.vitamin_d) add(latest.vitamin_d.v < 20 ? "medium" : "ok", "Vitamin D", `${latest.vitamin_d.v} ng/mL. ${latest.vitamin_d.v < 20 ? "Deficient." : "Sufficient."}`, latest.vitamin_d.date);
    if (latest.systolic) add(latest.systolic.v >= 140 ? "high" : "ok", "Blood pressure", `${latest.systolic.v}/${latest.diastolic?.v ?? "?"} mmHg`, latest.systolic.date);
  } else if (latest.hb) add(latest.hb.v < 11 ? "medium" : "ok", "Haemoglobin", `${latest.hb.v} g/dL. ${latest.hb.v < 11 ? "Below the 11 g/dL infant cut-off." : "Within range."}`, latest.hb.date);
  return f;
}
function pregWeek(p) {
  if (p.mother_stage && p.mother_stage !== "pregnant") return null;
  if (p.due_date) return Math.max(1, Math.min(42, 40 - Math.ceil((new Date(p.due_date) - new Date()) / 6048e5)));
  return {1: 10, 2: 22, 3: 32}[p.trimester] || 20;
}
const FRUIT = [[8, "raspberry"], [12, "lime"], [16, "avocado"], [20, "banana"], [24, "ear of corn"], [28, "aubergine"], [32, "squash"], [36, "papaya"], [43, "small watermelon"]];
const fruit = w => FRUIT.find(([k]) => w <= k)?.[1];
export function ageText(birth) {
  const b = new Date(birth + "T12:00:00"), n = new Date();
  let m = (n.getFullYear() - b.getFullYear()) * 12 + n.getMonth() - b.getMonth(); if (n.getDate() < b.getDate()) m--;
  const anchor = new Date(b); anchor.setMonth(b.getMonth() + m);
  return {months: m, days: Math.max(0, Math.round((n - anchor) / 864e5))};
}
const needsDemo = data => !data.journal.some(e => e.kind === "meal" || e.kind === "growth");
function demoBanner() {
  return `<section class="demo-banner reveal"><div><p class="eyebrow">Your dashboard is ready</p><h2>Nothing logged yet</h2><p>Log a meal below, or load a realistic 14-day demo journal with sample lab reports to see every tracker in action. Demo rows are tagged and can be cleared in Profile & settings.</p></div>
  <div class="actions"><button class="btn primary" id="seed-demo" type="button">${icon("sparkles")} Load 14-day demo journal</button>${link(C.url("settings"), "Set up profile", "outline")}</div></section>`;
}
function wireDemo(root) { wireAction(root, "#seed-demo", async () => { await api("/demo/" + C.profile.id, "POST"); location.reload(); }); }
const H = (title, desc, extra = "") => `<div class="work-heading dash-heading"><div><p class="eyebrow">${C.page.name} · ${C.page.label}</p><h1>${title}</h1><p>${desc}</p></div>${extra}</div>`;
const panel = (title, body, cls = "", sub = "") => `<section class="panel reveal ${cls}"><div class="panel-head"><h2>${title}</h2>${sub ? `<p>${sub}</p>` : ""}</div>${body}</section>`;

// ---------------------------------------------------------------- MATERNA OVERVIEW
export async function maternaOverview() {
  const data = await loadAll(), {agg, targets: T} = data, p = C.profile, pal = P();
  const todayRow = agg.at(-1), week7 = agg.slice(-7), keys = KEYS();
  const avg7 = Object.fromEntries(keys.map(k => [k, avg(week7.map(r => r.tot[k] || 0))]));
  const score = dayScore(todayRow, T), score7 = Math.round(avg(week7.map(r => dayScore(r, T))));
  const w = pregWeek(p), phase = p.mother_stage || "pregnant";
  const flags = reportFlags(data.reports);
  const vit = agg.map(r => r.vitals);
  const weights = data.journal.filter(e => e.kind === "vitals" && e.details.metrics?.weight).map(e => e.details.metrics.weight).reverse();
  const curW = weights.at(-1) || p.current_weight_kg, gain = p.pre_weight_kg && curW ? curW - p.pre_weight_kg : null;
  const bmi = p.height_cm && p.pre_weight_kg ? p.pre_weight_kg / (p.height_cm / 100) ** 2 : null;
  const band = bmi == null ? [11.5, 16] : bmi < 18.5 ? [12.5, 18] : bmi < 25 ? [11.5, 16] : bmi < 30 ? [7, 11.5] : [5, 9];
  const macros = {p: (todayRow.tot.protein || avg7.protein) * 4, c: (todayRow.tot.carbs || avg(week7.map(r => r.tot.carbs || 0))) * 4, f: (todayRow.tot.fat || avg(week7.map(r => r.tot.fat || 0))) * 9};
  const waterGoal = Math.round((T.water || 3) * 4);
  const ringItems = [["kcal", pal[0]], ["protein", pal[1]], ["iron", pal[2]], ["calcium", pal[4]]].map(([k, c]) => ({label: LABELS[k][0], unit: LABELS[k][1], value: todayRow.tot[k] || 0, target: T[k], color: c}));
  C.workspace.innerHTML = (needsDemo(data) ? demoBanner() : "") + `
  <section class="hero-dash materna-hero reveal">
    <div class="hero-copy"><p class="eyebrow">${phase === "pregnant" ? `Week ${w} · Trimester ${p.trimester}` : phase === "lactating" ? "Breastfeeding · Postpartum" : "Postpartum recovery"}</p>
      <h1>Good ${new Date().getHours() < 12 ? "morning" : new Date().getHours() < 17 ? "afternoon" : "evening"}, ${esc(p.name.split(" ")[0])}.</h1>
      <p>${phase === "pregnant" && fruit(w) ? `Your baby is about the size of a <strong>${fruit(w)}</strong> this week. ` : ""}You've reached <strong>${score}%</strong> of today's nourishment goals. Your 7-day average is ${score7}%.</p>
      <div class="hero-actions"><a class="btn light" href="${C.url("optimizer")}">${icon("sparkles")} Optimise my next meal</a><a class="btn glass" href="${C.url("helper")}">${icon("message-circle")} Ask Materna</a><a class="btn glass" href="#log">${icon("notebook-pen")} Log a meal</a></div>
      <div class="hero-legend">${ringItems.map(r => `<span><i class="sw" style="background:${r.color}"></i>${r.label} <strong>${pct(r.value, r.target)}%</strong></span>`).join("")}</div></div>
    <div class="hero-rings">${rings(ringItems)}<div class="rings-center"><strong data-count="${score}" data-suffix="%">0%</strong><span>Nourishment<br>score today</span></div></div>
  </section>
  <div class="kpis">
    ${kpi("Energy today", fmt1(todayRow.tot.kcal || 0), "kcal of " + fmt(T.kcal), spark(agg.map(r => r.tot.kcal || 0), pal[0]), pct(todayRow.tot.kcal, T.kcal))}
    ${kpi("Protein today", fmt1(todayRow.tot.protein || 0) + " g", "of " + T.protein + " g target", spark(agg.map(r => r.tot.protein || 0), pal[1]), pct(todayRow.tot.protein, T.protein))}
    <article class="kpi water reveal"><span>Hydration</span><strong><b id="water-count">${todayRow.water}</b> / ${waterGoal}</strong><small>glasses (250 ml) · goal ${T.water} L</small>
      <div class="glasses">${Array.from({length: waterGoal}, (_, i) => `<i class="${i < todayRow.water ? "full" : ""}"></i>`).join("")}</div><button class="btn outline small" id="add-water" type="button">+ 1 glass</button></article>
    ${kpi("Mood & energy (7 d)", vit.slice(-7).some(v => v.mood) ? fmt1(avg(vit.slice(-7).filter(v => v.mood).map(v => v.mood))) + " / 5" : "—", "energy " + (vit.slice(-7).some(v => v.energy) ? fmt1(avg(vit.slice(-7).filter(v => v.energy).map(v => v.energy))) : "—") + " / 5", spark(vit.map(v => v.mood ?? null), pal[3]))}
  </div>
  <div class="grid-2-1">
    ${panel("Nutrient fulfilment", `<div class="seg" role="tablist"><button type="button" class="on" data-range="today">Today</button><button type="button" data-range="avg">7-day average</button></div><div id="fulfil">${targetBars(keys.map(k => ({label: LABELS[k][0], unit: LABELS[k][1], value: todayRow.tot[k] || 0, target: T[k]})), pal[0])}</div>`, "", esc(data.basis))}
    ${panel("Energy mix", donut([{label: "Carbohydrate", value: macros.c, raw: macros.c / 4, unit: "g", color: pal[3]}, {label: "Protein", value: macros.p, raw: macros.p / 4, unit: "g", color: pal[1]}, {label: "Fat", value: macros.f, raw: macros.f / 9, unit: "g", color: pal[0]}], {center: fmt1(macros.c + macros.p + macros.f), sub: "kcal"}) + `<p class="explain">ICMR-NIN suggests 50–55% of energy from carbohydrate, 10–15% from protein and under 30% from fat.</p>`)}
  </div>
  ${panel("14-day trend", `<div class="seg" id="trend-pick">${["kcal", "protein", "iron", "calcium", "folate"].map((k, i) => `<button type="button" data-k="${k}" class="${i ? "" : "on"}">${LABELS[k][0]}</button>`).join("")}</div><div id="trend">${trend("kcal", agg, T)}</div>`, "", "Hover any day to see the exact value against your target")}
  <div class="grid-3">
    ${panel("Diet quality", radar([["Protein", "protein"], ["Iron", "iron"], ["Folate", "folate"], ["Calcium", "calcium"], ["Fibre", "fiber"], ["Omega-3", "omega3"], ["Vitamin C", "vitc"]].map(([l, k]) => ({label: l, value: (avg7[k] || 0) / T[k]})).concat([{label: "Hydration", value: avg(week7.map(r => r.water)) / waterGoal}]), {color: pal[0]}), "", "7-day average against target")}
    ${panel("Consistency", heat(agg.map(r => ({label: new Date(r.day + "T12:00").getDate(), value: dayScore(r, T) / 100, tip: `<b>${short(r.day)}</b><br>Score ${dayScore(r, T)}% · ${r.meals.length} meals · ${r.water} glasses`})), pal[0]), "", "Daily nourishment score, last 14 days")}
    ${panel(phase === "pregnant" ? "Weight gain" : "Weight", gain != null ? gauge(gain, {min: 0, max: band[1] + 4, lo: band[0] * (w || 40) / 40, hi: band[1] * (w || 40) / 40, color: pal[2], unit: " kg"}) + `<p class="explain">${phase === "pregnant" ? `For week ${w}, the healthy band (shaded) is ${fmt1(band[0] * w / 40)}–${fmt1(band[1] * w / 40)} kg, on track to ${band[0]}–${band[1]} kg in total${bmi ? ` (pre-pregnancy BMI ${fmt1(bmi)})` : ""}.` : "Postpartum weight returns gradually over 6–12 months; breastfeeding uses about 500 kcal a day."}</p>` : empty("Add your weights", link(C.url("settings"), "Add height & weight", "outline")))}
  </div>
  <div class="grid-2">
    ${panel("Wellbeing check-in", `<div class="multiples">${[["mood", "Mood", "/5"], ["energy", "Energy", "/5"], ["nausea", "Nausea", "/3"], ["sleep", "Sleep", " h"]].map(([k, l, u], i) => `<div><span>${l}</span><strong>${(() => { const v = vit.filter(x => x[k] != null).at(-1)?.[k]; return v == null ? "—" : v + u; })()}</strong>${spark(vit.map(v => v[k] ?? null), pal[i % 5], {w: 160, h: 40})}</div>`).join("")}</div>
      <form id="vitals" class="vitals-form" novalidate>${["mood", "energy"].map(k => `<label class="field"><span>${k === "mood" ? "How's your mood?" : "Energy level"}</span><input type="range" name="${k}" min="1" max="5" value="3"></label>`).join("")}<label class="field"><span>Nausea (0–3)</span><input type="range" name="nausea" min="0" max="3" value="1"></label>${input("sleep", "Sleep (h)", "7", "number", 'min="0" max="16" step=".5"')}${status()}${btn("Save check-in", "outline")}</form>`, "", "Trends from your daily check-ins")}
    ${panel("Medical insights", flags.length ? `<ul class="flags">${flags.map(f => `<li class="flag ${f.level}"><span class="dot"></span><div><strong>${esc(f.title)}</strong><p>${esc(f.text)}</p><small>${dateLabel(f.date)}</small></div></li>`).join("")}</ul>` : empty("No reports yet", link(C.url("settings") + "#reports", "Add a medical report", "outline")), "", "Read from the reports in Profile & settings. The agents use these too.")}
  </div>
  ${panel("Today's meals", mealLog(todayRow) , "", "Logged meals update every chart on this page", ) }`;
  const root = C.workspace;
  wireCharts(root); wireDemo(root);
  root.querySelectorAll("[data-range]").forEach(b => b.addEventListener("click", () => {
    root.querySelectorAll("[data-range]").forEach(x => x.classList.toggle("on", x === b));
    const src = b.dataset.range === "today" ? todayRow.tot : avg7;
    root.querySelector("#fulfil").innerHTML = targetBars(keys.map(k => ({label: LABELS[k][0], unit: LABELS[k][1], value: src[k] || 0, target: T[k]})), pal[0]);
  }));
  root.querySelectorAll("#trend-pick button").forEach(b => b.addEventListener("click", () => {
    root.querySelectorAll("#trend-pick button").forEach(x => x.classList.toggle("on", x === b));
    root.querySelector("#trend").innerHTML = trend(b.dataset.k, agg, T); wireCharts(root.querySelector("#trend"));
  }));
  wireAction(root, "#add-water", async () => { await api("/journal/" + p.id, "POST", {kind: "water", day: today(), item: "Water", value: 1, unit: "glasses", metrics: {glasses: 1}}); await maternaOverview(); });
  form(root, "#vitals", async d => { await api("/journal/" + p.id, "POST", {kind: "vitals", day: today(), item: "Daily check-in", metrics: {mood: +d.mood, energy: +d.energy, nausea: +d.nausea, sleep: +d.sleep || 0}}); await maternaOverview(); });
  await wireMealLog(root, maternaOverview);
}
function kpi(label, value, sub, chart = "", p = null) {
  return `<article class="kpi reveal"><span>${label}</span><strong>${value}</strong><small>${sub}</small>${p != null ? `<div class="kpi-bar"><i style="--w:${Math.min(100, p)}%"></i></div>` : ""}${chart}</article>`;
}
function trend(k, agg, T) {
  return areaChart([{name: LABELS[k][0], color: P()[["kcal", "protein", "iron", "calcium", "folate"].indexOf(k) % 5] || P()[0], values: agg.map(r => r.tot[k] ? +r.tot[k].toFixed(1) : 0)}], agg.map(r => r.day), {target: T[k], unit: LABELS[k][1], fmtLabel: short});
}
function mealLog(row) {
  const slots = isM() ? ["Breakfast", "Lunch", "Snack", "Dinner"] : ["Breakfast", "Lunch", "Snack", "Dinner"];
  return `<div class="meal-timeline">${slots.map(s => {
    const meals = row.meals.filter(m => m.group === s);
    return `<div class="slot ${meals.length ? "done" : ""}"><span class="slot-dot"></span><strong>${s}</strong>${meals.map(m => `<p>${esc(m.item)}${m.outcome ? ` <span class="badge ${m.outcome === "Accepted" ? "pass" : "review"}">${m.outcome}</span>` : ""}<small>${fmt1(m.metrics?.kcal || 0)} kcal · ${fmt1(m.metrics?.protein || 0)} g protein · ${fmt1(m.metrics?.iron || 0)} mg iron</small></p>`).join("") || "<p class='muted'>Not logged yet</p>"}</div>`;
  }).join("")}</div>
  <form id="log" class="log-form" novalidate><div class="form-grid four">
    <label class="field"><span>${isM() ? "Dish" : "Food"}</span><select name="recipe_key" id="bank-select"><option>Loading…</option></select></label>
    ${select("group", "Meal", slots, slots[Math.min(3, Math.floor((new Date().getHours() - 6) / 4))] || "Snack")}
    ${input("value", "Portions", "1", "number", 'min=".25" max="5" step=".25"')}
    ${isM() ? "" : select("outcome", "Baby's response", ["Accepted", "Declined"])}
  </div>${status()}${btn(icon("notebook-pen") + " Log " + (isM() ? "meal" : "feed"))}</form>`;
}
async function wireMealLog(root, rerender) {
  const sel = root.querySelector("#bank-select"); if (!sel) return;
  const bank = await api("/bank/" + C.stage);
  sel.innerHTML = bank.map(b => `<option value="${esc(b.key)}">${esc(b.name)}${b.age ? ` (${b.age} m+)` : ""} · ${b.kcal} kcal</option>`).join("");
  form(root, "#log", async d => {
    const item = bank.find(b => b.key === d.recipe_key);
    await api("/journal/" + C.profile.id, "POST", {kind: "meal", day: today(), item: item.name, recipe_key: d.recipe_key, group: d.group, value: +d.value || 1, unit: "portion", outcome: d.outcome || "", metrics: {}});
    await rerender();
  });
}

// ---------------------------------------------------------------- TINYBITES OVERVIEW
const GROUPS = [["Breast milk / formula", null], ["Grains, roots & tubers", ["Grains"]], ["Pulses, nuts & seeds", ["Legumes", "Nuts or seeds"]], ["Dairy", ["Dairy"]],
  ["Meat, fish & poultry", ["Meat or fish"]], ["Eggs", ["Eggs"]], ["Vitamin-A rich fruit & veg", ["Vegetables"]], ["Other fruit & veg", ["Fruit", "Other"]]];
const ALLERGENS = [["Peanut", ["peanut"]], ["Egg", ["egg"]], ["Dairy", ["curd", "paneer", "milk", "yogurt", "dairy", "cheese"]], ["Wheat", ["wheat", "dalia", "roti"]],
  ["Soy", ["soy", "tofu"]], ["Fish", ["fish"]], ["Sesame", ["sesame", "tahini", "til"]], ["Tree nuts", ["almond", "cashew", "walnut"]]];
const WHO = {girl: {w: [3.2, 4.2, 5.1, 5.8, 6.4, 6.9, 7.3, 7.6, 7.9, 8.2, 8.5, 8.7, 8.9, 9.2, 9.4, 9.6, 9.8, 10.0, 10.2, 10.4, 10.6, 10.9, 11.1, 11.3, 11.5], l: [49.1, 53.7, 57.1, 59.8, 62.1, 64.0, 65.7, 67.3, 68.7, 70.1, 71.5, 72.8, 74.0, 75.2, 76.4, 77.5, 78.6, 79.7, 80.7, 81.7, 82.7, 83.7, 84.6, 85.5, 86.4]},
  boy: {w: [3.3, 4.5, 5.6, 6.4, 7.0, 7.5, 7.9, 8.3, 8.6, 8.9, 9.2, 9.4, 9.6, 9.9, 10.1, 10.3, 10.5, 10.7, 10.9, 11.1, 11.3, 11.5, 11.8, 12.0, 12.2], l: [49.9, 54.7, 58.4, 61.4, 63.9, 65.9, 67.6, 69.2, 70.6, 72.0, 73.3, 74.5, 75.7, 76.9, 78.0, 79.1, 80.2, 81.2, 82.3, 83.2, 84.2, 85.1, 86.0, 86.9, 87.8]}};
const cdf = z => { const t = 1 / (1 + .2316419 * Math.abs(z)), d = .3989423 * Math.exp(-z * z / 2); const p = d * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return z > 0 ? 1 - p : p; };
export function centile(value, month, kind) {
  const ref = WHO[C.profile.sex === "boy" ? "boy" : "girl"][kind], m = ref[Math.max(0, Math.min(24, Math.round(month)))], cv = kind === "w" ? .11 : .035;
  return Math.max(1, Math.min(99, Math.round(100 * cdf((value - m) / (m * cv)))));
}
export function infantFacts(data) {
  const p = C.profile, birth = new Date(p.birth_date + "T12:00:00");
  const intros = data.journal.filter(e => e.kind === "introduction").map(e => ({...e.details, day: e.day})).sort((a, b) => a.day.localeCompare(b.day));
  const tolerated = intros.filter(i => i.outcome === "Tolerated");
  const groupsSeen = new Set(tolerated.map(i => i.group));
  const groups = GROUPS.map(([name, keys]) => ({name, on: keys ? keys.some(k => groupsSeen.has(k)) : p.feeding !== "prefer not to say" || true}));
  const allergen = ALLERGENS.map(([name, words]) => {
    const hits = intros.filter(i => words.some(w => i.item.toLowerCase().includes(w)));
    const st = hits.some(h => h.outcome === "Reaction") ? "reaction" : hits.some(h => h.outcome === "Uncertain") ? "uncertain" : hits.some(h => h.outcome === "Tolerated") ? "ok" : "todo";
    return {name, st, first: hits[0]?.day};
  });
  const growthRows = data.journal.filter(e => e.kind === "growth").map(e => ({...e.details, day: e.day, month: (new Date(e.day + "T12:00:00") - birth) / 2.6298e9})).sort((a, b) => a.day.localeCompare(b.day));
  const weights = growthRows.filter(g => g.unit === "kg"), lengths = growthRows.filter(g => g.unit === "cm");
  const feeds = data.journal.filter(e => e.kind === "meal").map(e => ({...e.details, day: e.day}));
  const last7 = new Set(lastDays(7)), f7 = feeds.filter(f => last7.has(f.day));
  const acceptance = f7.length ? Math.round(100 * f7.filter(f => f.outcome === "Accepted").length / f7.length) : null;
  return {intros, tolerated, groups, allergen, weights, lengths, feeds, acceptance};
}
export async function tinyOverview() {
  const data = await loadAll(), p = C.profile, pal = P(), {agg, targets: T} = data, F = infantFacts(data);
  const a = ageText(p.birth_date), todayRow = agg.at(-1), week7 = agg.slice(-7), keys = KEYS();
  const avg7 = Object.fromEntries(keys.map(k => [k, avg(week7.map(r => r.tot[k] || 0))]));
  const score = T.kcal ? dayScore(todayRow, T) : 0;
  const mdd = F.groups.filter(g => g.on).length, lastW = F.weights.at(-1);
  const stageName = a.months < 6 ? "Milk feeding" : a.months < 9 ? "Early complementary feeding" : a.months < 12 ? "Progressive textures" : "Family foods";
  const ringItems = [["kcal", pal[0]], ["iron", pal[1]], ["protein", pal[2]], ["calcium", pal[4]]].map(([k, c]) => ({label: LABELS[k][0], unit: LABELS[k][1], value: todayRow.tot[k] || 0, target: T[k], color: c}));
  C.workspace.innerHTML = (needsDemo(data) ? demoBanner() : "") + `
  <section class="hero-dash tiny-hero reveal">
    <div class="hero-copy"><p class="eyebrow">${a.months} months ${a.days} days · ${stageName}</p><h1>${esc(p.name.split(" ")[0])}'s little table</h1>
      <p>${T.kcal ? `Today's complementary food covers <strong>${pct(todayRow.tot.kcal, T.kcal)}%</strong> of the ~${T.kcal} kcal WHO suggests at this age. Milk still supplies the rest.` : "Under 6 months, breast milk or formula meets every need. Solids start at around 6 months."}</p>
      <div class="hero-actions"><a class="btn primary" href="${C.url("optimizer")}">${icon("sparkles")} Plan baby's next meal</a><a class="btn outline" href="${C.url("journey")}">${icon("route")} Feeding journey</a><a class="btn outline" href="#log">${icon("notebook-pen")} Log a feed</a></div>
      <div class="hero-legend">${ringItems.map(r => `<span><i class="sw" style="background:${r.color}"></i>${r.label} <strong>${pct(r.value, r.target)}%</strong></span>`).join("")}</div></div>
    <div class="hero-rings">${rings(ringItems)}<div class="rings-center"><strong data-count="${score}" data-suffix="%">0%</strong><span>Feeding<br>score today</span></div></div>
  </section>
  <div class="kpis">
    ${kpi("Foods introduced", `<span data-count="${new Set(F.intros.map(i => i.item.toLowerCase())).size}">0</span>`, `${F.tolerated.length} tolerated · ${F.intros.filter(i => i.outcome !== "Tolerated").length} to watch`)}
    ${kpi("Allergens introduced", `${F.allergen.filter(x => x.st !== "todo").length} / 8`, "of the common early allergens", `<div class="mini-dots">${F.allergen.map(x => `<i class="${x.st}" title="${x.name}"></i>`).join("")}</div>`)}
    ${kpi("Acceptance (7 d)", F.acceptance == null ? "—" : F.acceptance + "%", "of offered meals eaten", spark(lastDays(10).map(d => { const fs = F.feeds.filter(f => f.day === d); return fs.length ? 100 * fs.filter(f => f.outcome === "Accepted").length / fs.length : null; }), pal[2]))}
    ${kpi("Latest weight", lastW ? lastW.value + " kg" : "—", lastW ? `~${centile(lastW.value, lastW.month, "w")}th centile (WHO) · ${short(lastW.day)}` : "Add a measurement", spark(F.weights.map(w => w.value), pal[0]))}
  </div>
  <div class="grid-2-1">
    ${panel("Nutrition from solids", `<div class="seg"><button type="button" class="on" data-range="today">Today</button><button type="button" data-range="avg">7-day average</button></div><div id="fulfil">${targetBars(keys.map(k => ({label: LABELS[k][0], unit: LABELS[k][1], value: todayRow.tot[k] || 0, target: T[k], note: k === "iron" ? "Iron is the hardest nutrient to meet after 6 months" : ""})), pal[0])}</div>`, "", esc(data.basis))}
    ${panel("Food-group diversity", `<div class="wheel">${wheel(F.groups, pal)}<div class="wheel-center"><strong>${mdd}/8</strong><span>${mdd >= 5 ? "Meets WHO minimum dietary diversity" : "WHO minimum is 5 of 8"}</span></div></div>`, "", "Groups with at least one tolerated food")}
  </div>
  <div class="grid-2">
    ${panel("Allergen introduction tracker", `<div class="allergens">${F.allergen.map(x => `<div class="allergen ${x.st}"><span>${{ok: "✓", uncertain: "!", reaction: "✕", todo: "○"}[x.st]}</span><strong>${x.name}</strong><small>${{ok: "Tolerated", uncertain: "Watch & retry", reaction: "Reaction: avoid", todo: "Not yet"}[x.st]}${x.first ? " · " + short(x.first) : ""}</small></div>`).join("")}</div><p class="explain">Introduce one allergen at a time, in the morning, then keep each in the diet 2–3 times a week. Early, regular exposure reduces allergy risk.</p>`)}
    ${panel("Growth", F.weights.length ? growth(F.weights.map(w => ({month: w.month, value: w.value, label: short(w.day), centile: centile(w.value, w.month, "w")})), WHO[p.sex === "boy" ? "boy" : "girl"].w, {color: pal[0], months: Math.max(7, Math.min(25, Math.ceil(a.months) + 2))}) : empty("No measurements yet", link(C.url("journey"), "Record growth", "outline")), "", "Weight-for-age against the WHO reference")}
  </div>
  ${panel("10-day energy from solids", areaChart([{name: "Energy", color: pal[0], values: agg.slice(-10).map(r => Math.round(r.tot.kcal || 0))}], agg.slice(-10).map(r => r.day), {target: T.kcal, unit: "kcal", fmtLabel: short}), "", "Hover to compare each day with the WHO age target")}
  ${panel("Today's feeds", mealLog(todayRow), "", "Log what baby ate and whether it was accepted")}`;
  const root = C.workspace;
  wireCharts(root); wireDemo(root);
  root.querySelectorAll("[data-range]").forEach(b => b.addEventListener("click", () => {
    root.querySelectorAll("[data-range]").forEach(x => x.classList.toggle("on", x === b));
    const src = b.dataset.range === "today" ? todayRow.tot : avg7;
    root.querySelector("#fulfil").innerHTML = targetBars(keys.map(k => ({label: LABELS[k][0], unit: LABELS[k][1], value: src[k] || 0, target: T[k]})), pal[0]);
  }));
  await wireMealLog(root, tinyOverview);
}
function wheel(groups, pal) {
  const S = 230, c = S / 2, R = 104, r0 = 58, n = groups.length;
  const P = (ang, rad) => [c + rad * Math.sin(ang), c - rad * Math.cos(ang)];
  return `<svg viewBox="0 0 ${S} ${S}" role="img" aria-label="Food group diversity">${groups.map((g, i) => {
    const a0 = 2 * Math.PI * i / n + .03, a1 = 2 * Math.PI * (i + 1) / n - .03;
    const [x0, y0] = P(a0, R), [x1, y1] = P(a1, R), [x2, y2] = P(a1, r0), [x3, y3] = P(a0, r0);
    return `<path class="wheel-seg ${g.on ? "on" : ""}" style="--d:${i * 70}ms;--c:${pal[i % 5]}" d="M${x0},${y0} A${R},${R} 0 0 1 ${x1},${y1} L${x2},${y2} A${r0},${r0} 0 0 0 ${x3},${y3} Z" data-tip="${esc(`<b>${g.name}</b><br>${g.on ? "Included ✓" : "Not yet included"}`)}"/>`;
  }).join("")}</svg>`;
}

// ---------------------------------------------------------------- FEEDING JOURNEY
const BANDS = [
  {from: 0, to: 6, name: "Milk feeding", texture: "Breast milk or formula only", meals: "On demand, 8–12 feeds a day", portion: "Baby-led", foods: ["Breast milk", "Formula", "Vitamin D drops (as advised)"], skills: "Rooting, sucking, head control developing", focus: "Responsive feeding; watch for readiness signs from about 5 months", color: 4},
  {from: 6, to: 9, name: "Early complementary feeding", texture: "Smooth purée → thick mash", meals: "2–3 meals + milk on demand", portion: "2–3 tbsp → ½ cup", foods: ["Ragi porridge", "Moong dal purée", "Mashed banana", "Egg yolk mash", "Peanut thinned in porridge"], skills: "Sits with support, swallows from a spoon, palmar grasp", focus: "Iron-rich foods twice a day; introduce allergens early", color: 0},
  {from: 9, to: 12, name: "Progressive textures", texture: "Mashed with soft lumps + finger foods", meals: "3–4 meals + 1–2 snacks", portion: "½ → ¾ cup", foods: ["Mini idli", "Soft khichdi", "Steamed veg sticks", "Paneer crumble", "Flaked fish"], skills: "Pincer grasp, chewing with gums, cup sips", focus: "Self-feeding, wide variety, an open cup with meals", color: 1},
  {from: 12, to: 24, name: "Family foods", texture: "Chopped family food, less salt", meals: "3–4 meals + 1–2 snacks", portion: "¾ → 1 cup", foods: ["Roti with dal", "Rice + sabzi", "Curd", "Fruit pieces", "Full-fat milk (≤ 500 ml)"], skills: "Spoon use, chewing harder textures, eats with the family", focus: "Family meals, limited sugar and salt, still no whole nuts", color: 2},
];
const TEXTURES = ["Smooth purée", "Thick mash", "Mashed with soft lumps", "Soft finger food", "Family food"];
export async function journey() {
  const data = await loadAll(), p = C.profile, pal = P(), F = infantFacts(data), a = ageText(p.birth_date);
  const texIdx = p.texture_stage ? Math.max(0, TEXTURES.indexOf(p.texture_stage)) : a.months < 7 ? 0 : a.months < 8 ? 1 : a.months < 9 ? 2 : a.months < 12 ? 3 : 4;
  const days = lastDays(10);
  C.workspace.innerHTML = H("Feeding journey", `Where ${esc(p.name.split(" ")[0])} is today, what comes next, and how each step is going.`) + `
  ${panel("Age explorer", `<div class="age-explorer"><div class="age-track"><input type="range" id="age-slider" min="0" max="24" step="1" value="${Math.min(24, a.months)}" aria-label="Explore feeding by age in months">
     <div class="age-ticks">${[0, 3, 6, 9, 12, 15, 18, 21, 24].map(m => `<span>${m}m</span>`).join("")}</div><div class="age-you" style="--x:${Math.min(24, a.months) / 24 * 100}%"><span>${esc(p.name.split(" ")[0])} · ${a.months} m</span></div></div>
     <div id="band" class="band-card"></div></div>`, "wide", "Drag the slider to see what feeding looks like at each age. The marker shows your baby.")}
  ${panel("Texture progression", `<div class="texture-steps" style="--p:${texIdx / (TEXTURES.length - 1) * 100}%">${TEXTURES.map((t, i) => `<div class="tstep ${i <= texIdx ? "done" : ""} ${i === texIdx ? "now" : ""}"><span>${i + 1}</span><strong>${t}</strong><small>${["~6 m", "~7 m", "~8 m", "~9–11 m", "12 m+"][i]}</small></div>`).join("")}</div>
     <p class="explain">${texIdx < 4 ? `Next step: <strong>${TEXTURES[texIdx + 1]}</strong>. Move on when baby handles the current texture easily for a week. Babies kept on purées past 9–10 months are more likely to be fussy eaters later.` : "Your baby eats family textures. Keep offering a variety of shapes and textures."}</p>`)}
  <div class="grid-2">
    ${panel("Introduction timeline", F.intros.length ? `<ol class="intro-timeline">${F.intros.slice().reverse().map(i => `<li class="${i.outcome.toLowerCase()}"><time>${short(i.day)}</time><div><strong>${esc(i.item)}</strong><small>${esc(i.group)} · ${esc(i.preparation)}</small>${i.note ? `<p>${esc(i.note)}</p>` : ""}</div><span class="badge ${i.outcome === "Tolerated" ? "pass" : i.outcome === "Reaction" ? "block" : "review"}">${i.outcome}</span></li>`).join("")}</ol>` : empty("No foods recorded", "Record the first food below."), "", `${F.intros.length} foods · ${F.tolerated.length} tolerated`)}
    ${panel("Record a new food", `<form id="intro" novalidate><div class="form-grid">${input("item", "Food")}${input("day", "Date", today(), "date", `max="${today()}"`)}${select("group", "Food group", ["Grains", "Legumes", "Vegetables", "Fruit", "Dairy", "Eggs", "Meat or fish", "Nuts or seeds", "Other"])}${input("preparation", "Preparation / texture", "Smooth purée")}${select("outcome", "Observed response", ["Tolerated", "Uncertain", "Reaction"])}</div>
      <label class="field"><span>Notes</span><textarea name="note" rows="2" maxlength="800"></textarea></label>${status()}${btn("Save introduction")}</form>
      <hr><form id="grow" novalidate><div class="form-grid">${input("value", "Measurement", "", "number", 'min=".5" step=".01"')}${select("unit", "Unit", [["kg", "Weight (kg)"], ["cm", "Length (cm)"]])}${input("day", "Date", today(), "date", `max="${today()}"`)}</div>${status()}${btn("Save measurement", "outline")}</form>`)}
  </div>
  <div class="grid-2">
    ${panel("Weight-for-age", F.weights.length ? growth(F.weights.map(w => ({month: w.month, value: w.value, label: short(w.day), centile: centile(w.value, w.month, "w")})), WHO[p.sex === "boy" ? "boy" : "girl"].w, {color: pal[0], months: Math.max(7, Math.min(25, a.months + 2))}) + `<p class="explain">${F.weights.length > 1 ? growthStory(F.weights, "w") : "Add more measurements to see a trend."}</p>` : empty("No weights", "Record one above."))}
    ${panel("Length-for-age", F.lengths.length ? growth(F.lengths.map(w => ({month: w.month, value: w.value, label: short(w.day), centile: centile(w.value, w.month, "l")})), WHO[p.sex === "boy" ? "boy" : "girl"].l, {color: pal[1], unit: "cm", cv: .035, months: Math.max(7, Math.min(25, a.months + 2))}) + `<p class="explain">${F.lengths.length > 1 ? growthStory(F.lengths, "l") : "Add more measurements to see a trend."}</p>` : empty("No lengths", "Record one above."))}
  </div>
  ${panel("Meal acceptance", bars(days.map(d => { const fs = F.feeds.filter(f => f.day === d); return {label: short(d), values: [fs.filter(f => f.outcome === "Accepted").length, fs.filter(f => f.outcome === "Declined").length]}; }), {colors: [pal[2], pal[3]], names: ["Accepted", "Declined"], unit: "meals"}) + `<p class="explain">${F.acceptance == null ? "Log feeds to see acceptance." : `${F.acceptance}% of meals were accepted this week. Babies may need 8–15 tastes of a new food before accepting it, so keep offering declined foods without pressure.`}</p>`, "", "Last 10 days")}`;
  const root = C.workspace, slider = root.querySelector("#age-slider"), bandEl = root.querySelector("#band");
  const show = m => {
    const b = BANDS.find(x => m >= x.from && m < x.to) || BANDS.at(-1);
    bandEl.classList.remove("swap"); void bandEl.offsetWidth; bandEl.classList.add("swap");
    bandEl.style.setProperty("--bc", pal[b.color]);
    bandEl.innerHTML = `<div class="band-head"><span class="band-age">${m} months</span><h3>${b.name}</h3><p>${b.focus}</p></div>
      <dl><div><dt>Texture</dt><dd>${b.texture}</dd></div><div><dt>Meals</dt><dd>${b.meals}</dd></div><div><dt>Portion</dt><dd>${b.portion}</dd></div><div><dt>Skills</dt><dd>${b.skills}</dd></div></dl>
      <div class="chips">${b.foods.map(f => `<span>${f}</span>`).join("")}</div>${m === a.months ? `<p class="you-note">${icon("sprout")} This is where ${esc(p.name.split(" ")[0])} is now.</p>` : m > a.months ? `<p class="you-note">Coming up in ${m - a.months} month${m - a.months > 1 ? "s" : ""}.</p>` : ""}`;
    slider.style.setProperty("--v", m / 24 * 100 + "%");
  };
  slider.addEventListener("input", () => show(+slider.value)); show(+slider.value);
  wireCharts(root);
  form(root, "#intro", async d => { await api("/journal/" + p.id, "POST", {...d, kind: "introduction"}); await journey(); });
  form(root, "#grow", async d => { await api("/journal/" + p.id, "POST", {kind: "growth", day: d.day, item: d.unit === "kg" ? "Weight" : "Length", value: +d.value, unit: d.unit}); await journey(); });
}
function growthStory(rows, kind) {
  const first = rows[0], last = rows.at(-1), c0 = centile(first.value, first.month, kind), c1 = centile(last.value, last.month, kind);
  const drift = c1 - c0;
  return `From ~${c0}th to ~${c1}th centile. ${Math.abs(drift) < 20 ? "Your baby is tracking a steady line, which is what healthy growth looks like." : drift < 0 ? "The line has drifted downward. Mention it at the next check-up, especially if it crosses two centile lines." : "Growth is accelerating across centiles. Your paediatrician can confirm whether it's catch-up growth."}`;
}

// ---------------------------------------------------------------- AGENTS
const AGENT_META = {
  optimizer: {materna: ["Recipe Optimizer Agent", "Tell me what you feel like, what you have and how much time you've got. I'll plan meals around your trimester, reports, allergies and cravings."],
    tinybites: ["Tiny Recipe Agent", "Describe your baby's needs in your own words. I'll plan age-appropriate, allergen-aware meals from your baby's profile."]},
  helper: {materna: ["Ask Materna", "Ask anything about pregnancy, breastfeeding, your body, your diet or your baby. Answers are personalised and cite guidelines."],
    tinybites: ["Ask TinyBites", "Questions about solids, allergies, growth, sleep or safety. Answers are matched to your baby's age and records."]},
};
const thread = {optimizer: [], helper: []};
export async function agent(kind) {
  const [name, desc] = AGENT_META[kind][C.stage];
  const [presets, reports] = await Promise.all([api(`/agents/${C.stage}/${kind}`), api("/reports/" + C.profile.id)]);
  C.workspace.innerHTML = `<div class="agent-layout">
   <aside class="agent-side">
     <div class="agent-card"><div class="orb ${kind}"><span></span><span></span><span></span>${icon(kind === "optimizer" ? "sparkles" : "message-circle")}</div>
       <div><p class="eyebrow">${C.page.name} agent</p><h1>${name}</h1><p>${desc}</p>
       <p class="agent-status"><i></i>Online · reads ${esc(C.profile.name.split(" ")[0])}'s profile${reports.length ? ` & ${reports.length} report${reports.length > 1 ? "s" : ""}` : ""}</p></div></div>
     <p class="eyebrow side-label">Try a scenario</p>
     <div class="presets">${presets.map((pr, i) => `<button type="button" class="preset" data-preset="${pr.id}" data-prompt="${esc(pr.prompt)}" style="--d:${i * 50}ms"><small>${esc(pr.category)}</small><strong>${esc(pr.label)}</strong><span>${esc(pr.prompt)}</span></button>`).join("")}</div>
   </aside>
   <section class="agent-main">
     <div class="thread" id="thread" aria-live="polite">${thread[kind].length ? "" : `<div class="thread-empty">${icon(kind === "optimizer" ? "cooking-pot" : "book-open")}<h2>${kind === "optimizer" ? "What should we cook?" : "What's on your mind?"}</h2><p>Pick a scenario on the left or type in plain language, for example <em>“${esc(presets[presets.length - 1].prompt)}”</em></p></div>`}</div>
     <form id="ask" class="composer" novalidate><textarea name="prompt" rows="2" maxlength="600" placeholder="${{materna: {optimizer: "e.g. I'm craving something tangy but my iron is low and I only have 15 minutes…", helper: "e.g. Is it normal to feel breathless in the third trimester?"}, tinybites: {optimizer: "e.g. My 8-month-old only eats sweet things. How do I get more iron in?", helper: "e.g. Can my baby have curd at night?"}}[C.stage][kind]}" aria-label="Message the agent"></textarea>
       <button class="btn primary send" type="submit" aria-label="Send">${icon("send")}</button></form>
     <p class="composer-note">Uses your saved profile and medical reports. Guidance only, not a diagnosis.</p>
   </section></div>`;
  const root = C.workspace, th = root.querySelector("#thread");
  for (const t of thread[kind]) th.insertAdjacentHTML("beforeend", t.html);
  wireAnswers(th, kind);
  const ask = async (prompt, preset = "") => {
    th.querySelector(".thread-empty")?.remove();
    th.insertAdjacentHTML("beforeend", `<div class="msg user"><p>${esc(prompt)}</p></div><div class="msg bot pending"><div class="trace"></div></div>`);
    const pending = th.lastElementChild; pending.scrollIntoView({behavior: "smooth", block: "end"});
    const request = api(`/agents/${C.profile.id}/${kind}`, "POST", {prompt, preset});
    const placeholder = ["Understanding your request", "Loading profile", "Reading medical reports", kind === "optimizer" ? "Scoring recipes" : "Retrieving guidance", kind === "optimizer" ? "Safety screening" : "Personalising"];
    const tr = pending.querySelector(".trace");
    let answer;
    try {
      for (let i = 0; i < placeholder.length; i++) {
        tr.insertAdjacentHTML("beforeend", `<div class="tstep-row run"><span class="spin"></span><strong>${placeholder[i]}</strong><small></small></div>`);
        await new Promise(r => setTimeout(r, 380));
        if (i === 1) answer = await request;
      }
      answer ||= await request;
      tr.innerHTML = answer.trace.map(t => `<div class="tstep-row ok"><span class="tick">✓</span><strong>${esc(t.step)}</strong><small>${esc(t.detail)}</small></div>`).join("") + `<p class="trace-time">Reasoned in ${answer.elapsed_ms} ms · ${esc(answer.category)}</p>`;
      tr.classList.add("collapsible");
      const html = kind === "optimizer" ? optimizerAnswer(answer) : helperAnswer(answer);
      pending.insertAdjacentHTML("beforeend", html); pending.classList.remove("pending");
      thread[kind].push({html: pending.outerHTML.replace(' pending', "")});
      wireAnswers(pending, kind); typewriter(pending.querySelector(".answer-summary"));
      if (kind === "optimizer") liveRecipes(pending.querySelector(".live"), answer.foodoscope);
    } catch (err) { pending.classList.remove("pending"); pending.innerHTML = `<p class="notice" data-kind="error">${esc(err.message)}</p>`; }
  };
  root.querySelectorAll(".preset").forEach(b => b.addEventListener("click", () => { root.querySelectorAll(".preset").forEach(x => x.classList.toggle("on", x === b)); ask(b.dataset.prompt, b.dataset.preset); }));
  const box = root.querySelector("textarea");
  box.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); root.querySelector("#ask").requestSubmit(); } });
  root.querySelector("#ask").addEventListener("submit", e => { e.preventDefault(); const v = box.value.trim(); if (v.length < 2) return; box.value = ""; ask(v); });
  th.addEventListener("click", e => { const f = e.target.closest("[data-follow]"); if (f) ask(f.dataset.follow); });
}
function typewriter(el) {
  if (!el || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const full = el.textContent; el.textContent = ""; let i = 0;
  const tick = () => { i += 3; el.textContent = full.slice(0, i); if (i < full.length) requestAnimationFrame(tick); };
  tick();
}
function optimizerAnswer(a) {
  const pal = P(), names = ["kcal", "protein", "iron", "calcium", "folate", "fiber", "zinc"].filter(k => a.targets[k] && a.recipes.some(r => r.coverage[k] != null));
  return `<div class="answer">
    <p class="answer-summary">${esc(a.summary)}</p>
    <div class="intent">${a.intent.map(([k, v]) => `<span><small>${esc(k)}</small>${esc(v)}</span>`).join("")}</div>
    ${a.flags.length ? `<div class="callout">${icon("heart-pulse")}<div><strong>From your medical reports</strong>${a.flags.map(f => `<p>${esc(f.text)}</p>`).join("")}</div></div>` : ""}
    <div class="recipe-options">${a.recipes.map((r, i) => `<article class="opt" style="--d:${i * 120}ms">
      <div class="opt-top"><span class="rank">#${i + 1}</span>${ringSmall(r.fit, pal[i])}<div><h3>${esc(r.name)}</h3><p>${esc(r.meal || r.texture || "")} · ${r.minutes} min${r.cost ? ` · ≈ ₹${r.cost}` : ""}${r.age ? ` · ${r.age} m+` : ""}</p></div></div>
      <p class="why">${esc(r.why)}</p>
      <div class="nutri-pills">${["kcal", "protein", "iron", "calcium", "folate", "zinc"].filter(k => r[k] != null).slice(0, 5).map(k => `<span><strong>${fmt1(r[k])}</strong>${LABELS[k][1]} ${LABELS[k][0].toLowerCase()}</span>`).join("")}</div>
      <div class="cov">${Object.entries(r.coverage).filter(([k]) => ["iron", "protein", "calcium", "folate", "kcal", "zinc"].includes(k)).slice(0, 4).map(([k, v]) => `<div data-tip="${esc(`${LABELS[k][0]}: ${v}% of today's target`)}"><span>${LABELS[k][0]}</span><i style="--w:${Math.min(100, v)}%;background:${pal[i]}"></i><b>${v}%</b></div>`).join("")}</div>
      ${r.applied_swap ? `<p class="swap applied">${icon("shield-check")} Applied: ${esc(r.applied_swap)}</p>` : ""}
      <details><summary>Ingredients & method</summary><ul>${r.ingredients.map(x => `<li>${esc(x)}</li>`).join("")}</ul><ol>${r.steps.map(x => `<li>${esc(x)}</li>`).join("")}</ol>${r.portion ? `<p><strong>Portion:</strong> ${esc(r.portion)}</p>` : ""}${r.swap && !r.applied_swap ? `<p class="swap">${esc(r.swap)}</p>` : ""}</details>
      <div class="tags">${r.tags.slice(0, 5).map(t => `<span>${esc(t)}</span>`).join("")}</div>
      <button type="button" class="btn outline small" data-logkey="${esc(r.id)}" data-logname="${esc(r.name)}">${icon("notebook-pen")} Log this ${isM() ? "meal" : "feed"}</button></article>`).join("")}</div>
    ${names.length ? `<div class="compare"><h4>How the options compare (% of daily target per serving)</h4>${names.map(k => `<div class="crow"><span>${LABELS[k][0]}</span><div>${a.recipes.map((r, i) => `<i style="--w:${Math.min(100, r.coverage[k] || 0)}%;background:${pal[i]}" data-tip="${esc(`<b>${r.name}</b><br>${LABELS[k][0]}: ${r.coverage[k] || 0}%`)}"></i>`).join("")}</div></div>`).join("")}${legend(a.recipes.map((r, i) => ({name: "#" + (i + 1) + " " + r.name, color: pal[i]})))}</div>` : ""}
    ${a.removed.length ? `<div class="removed"><strong>${icon("shield-check")} Screened out</strong>${a.removed.map(x => `<p>${esc(x)}</p>`).join("")}</div>` : ""}
    <div class="plan"><h4>Your action plan</h4><ul>${a.plan.map(x => `<li><label><input type="checkbox"><span>${esc(x)}</span></label></li>`).join("")}</ul></div>
    <div class="live"><h4>${icon("cooking-pot")} Live RecipeDB 2 matches</h4><div class="live-body"><div class="skeleton thin"></div></div></div>
    <div class="followups">${a.followups.map(f => `<button type="button" data-follow="${esc(f)}">${esc(f)}</button>`).join("")}</div>
    <p class="disclaimer">${esc(a.disclaimer)}</p></div>`;
}
const ringSmall = (v, c) => `<div class="fit">${ring(v, 100, {size: 58, stroke: 6, color: c, label: "Fit score", unit: "", center: false})}<b>${v}</b><small>fit</small></div>`;
function helperAnswer(a) {
  return `<div class="answer helper-answer">
    <p class="answer-summary">${esc(a.summary)}</p>
    ${a.flags.length && a.routed !== "general" ? `<div class="callout">${icon("heart-pulse")}<div><strong>Considered from your reports</strong>${a.flags.slice(0, 2).map(f => `<p>${esc(f.text)}</p>`).join("")}</div></div>` : ""}
    <div class="sections">${a.sections.map(([t, pts], i) => `<section class="${t === "For you" ? "for-you" : ""}" style="--d:${i * 90}ms"><h4>${esc(t)}</h4><ul>${pts.map(x => `<li>${esc(x)}</li>`).join("")}</ul></section>`).join("")}</div>
    ${a.today.length ? `<div class="plan"><h4>Do today</h4><ul>${a.today.map(x => `<li><label><input type="checkbox"><span>${esc(x)}</span></label></li>`).join("")}</ul></div>` : ""}
    ${a.redflags.length ? `<div class="redflag"><strong>When to call your doctor</strong>${a.redflags.map(x => `<p>${esc(x)}</p>`).join("")}</div>` : ""}
    <div class="answer-foot"><span class="confidence ${a.routed}"><i></i>${esc(a.confidence)}</span>${a.sources.length ? `<div class="sources"><strong>Sources</strong>${a.sources.map(s => `<a href="${esc(s.url)}" target="_blank" rel="noreferrer">${esc(s.label)}</a>`).join("")}</div>` : ""}</div>
    <div class="followups">${a.followups.map(f => `<button type="button" data-follow="${esc(f)}">${esc(f)}</button>`).join("")}</div>
    <p class="disclaimer">${esc(a.disclaimer)}</p></div>`;
}
function wireAnswers(root, kind) {
  wireCharts(root);
  root.querySelectorAll("[data-logkey]").forEach(b => b.addEventListener("click", async () => {
    b.disabled = true;
    try { await api("/journal/" + C.profile.id, "POST", {kind: "meal", day: today(), item: b.dataset.logname, recipe_key: b.dataset.logkey, group: isM() ? "Lunch" : "Lunch", value: 1, unit: "portion", outcome: isM() ? "" : "Accepted", metrics: {}}); b.innerHTML = "✓ Logged to today"; }
    catch (e) { b.textContent = e.message; b.disabled = false; }
  }));
}
async function liveRecipes(box, q) {
  const body = box.querySelector(".live-body");
  try {
    const res = await api(`/recipes/${C.profile.id}?` + new URLSearchParams({mode: q.mode, q: q.q, page: 1}));
    const rows = res.recipes.slice(0, 4);
    body.innerHTML = provenance(res.provenance) + (rows.length ? `<div class="live-grid">${rows.map(r => `<a class="live-card" href="${C.url("recipe")}${C.current ? "&" : "?"}${new URLSearchParams({id: r.id})}">${r.image ? `<img src="${esc(r.image)}" alt="" loading="lazy">` : `<span class="ph">${icon("cooking-pot")}</span>`}<strong>${esc(r.title)}</strong><small>${esc([r.region, r.nutrition.Calories && fmt1(r.nutrition.Calories.value) + " kcal/serving"].filter(Boolean).join(" · "))}</small></a>`).join("")}</div>` : `<p class="muted">No RecipeDB titles matched “${esc(q.q)}”.</p>`);
  } catch (e) {
    body.innerHTML = `<p class="muted">RecipeDB lookup for “${esc(q.q)}” isn't available right now: ${esc(e.message)} The recommendations above come from the curated bank and don't depend on it.</p>`;
  }
}

// ---------------------------------------------------------------- REPORT
export async function report() {
  const data = await loadAll(), p = C.profile, pal = P(), {agg, targets: T} = data, keys = KEYS();
  const logged = agg.filter(r => r.meals.length), n = logged.length || 1;
  const avgN = Object.fromEntries(keys.map(k => [k, logged.reduce((s, r) => s + (r.tot[k] || 0), 0) / n]));
  const first = logged.slice(0, Math.ceil(logged.length / 2)), second = logged.slice(Math.ceil(logged.length / 2));
  const change = k => { const a = avg(first.map(r => r.tot[k] || 0)), b = avg(second.map(r => r.tot[k] || 0)); return a ? Math.round(100 * (b - a) / a) : 0; };
  const cov = keys.map(k => ({k, p: pct(avgN[k], T[k])})).sort((a, b) => a.p - b.p);
  const gaps = cov.filter(c => c.p < 80), strengths = cov.filter(c => c.p >= 95);
  const flags = reportFlags(data.reports), meals = logged.flatMap(r => r.meals);
  const freq = Object.entries(meals.reduce((m, x) => (m[x.item] = (m[x.item] || 0) + 1, m), {})).sort((a, b) => b[1] - a[1]).slice(0, 6);
  const best = k => { const by = {}; meals.forEach(m => { if (m.metrics?.[k] != null) by[m.item] = Math.max(by[m.item] || 0, m.metrics[k] / (m.value || 1)); }); return Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, 2).map(x => x[0]); };
  const scoreAvg = Math.round(avg(logged.map(r => dayScore(r, T))));
  const WHY = isM() ? {kcal: "Fuels the baby's growth and your increased blood volume.", protein: "Builds the baby's tissues, the placenta and your expanding uterus.", iron: "Your blood volume rises ~50%; low iron causes fatigue and raises the risk of preterm birth.", calcium: "Builds the baby's skeleton without drawing on your bones.", folate: "Protects against neural-tube defects and supports red blood cell formation.", fiber: "Prevents pregnancy constipation and steadies blood glucose.", vitc: "Triples absorption of plant iron eaten at the same meal.", omega3: "DHA builds the baby's brain and retina; linked to better maternal mood."}
    : {kcal: "Complementary energy on top of milk for rapid growth.", protein: "Muscle and organ growth.", iron: "Stores from birth run out at around 6 months; iron is critical for brain development.", zinc: "Immunity and growth; often low in plant-based weaning diets.", calcium: "Bones and teeth.", vitc: "Boosts iron absorption and immunity."};
  let extra = "";
  if (isM()) {
    const vit = agg.map(r => r.vitals).filter(v => v.mood);
    const hi = agg.filter(r => r.vitals.mood && (r.tot.iron || 0) / T.iron >= .7), lo = agg.filter(r => r.vitals.mood && (r.tot.iron || 0) / T.iron < .7);
    extra = panel("6 · Wellbeing & nutrition", `<div class="grid-2 inner"><div>${areaChart([{name: "Mood", color: pal[0], values: agg.map(r => r.vitals.mood ?? null)}, {name: "Energy", color: pal[1], values: agg.map(r => r.vitals.energy ?? null), fill: false, dash: true}], agg.map(r => r.day), {unit: "/5", fmtLabel: short, height: 200})}</div>
      <div class="insight-list"><div class="insight"><strong>${hi.length && lo.length ? fmt1(avg(hi.map(r => r.vitals.mood))) + " vs " + fmt1(avg(lo.map(r => r.vitals.mood))) : "—"}</strong><p>Average mood on days with ≥ 70% iron intake vs other days${hi.length && lo.length ? ` (${hi.length} vs ${lo.length} days)` : ""}. This is an association in your own log, not proof of cause.</p></div>
      <div class="insight"><strong>${vit.length ? fmt1(avg(vit.map(v => v.sleep || 0))) + " h" : "—"}</strong><p>Average sleep. 7–9 h is recommended; poor sleep increases cravings for refined carbohydrate.</p></div>
      <div class="insight"><strong>${vit.length ? fmt1(avg(vit.slice(0, 5).map(v => v.nausea || 0))) + " → " + fmt1(avg(vit.slice(-5).map(v => v.nausea || 0))) : "—"}</strong><p>Nausea score, first 5 vs last 5 check-ins (0–3).</p></div></div></div>`);
  } else {
    const F = infantFacts(data);
    extra = panel("6 · Growth, diversity & allergens", `<div class="grid-3 inner">
      <div class="insight"><strong>${F.weights.length ? "~" + centile(F.weights.at(-1).value, F.weights.at(-1).month, "w") + "th" : "—"}</strong><p>Weight-for-age centile (WHO, approximate). ${F.weights.length > 1 ? growthStory(F.weights, "w") : ""}</p></div>
      <div class="insight"><strong>${F.groups.filter(g => g.on).length}/8</strong><p>Food groups with a tolerated food. WHO minimum dietary diversity is ≥ 5 groups a day; ${F.groups.filter(g => !g.on).map(g => g.name).join(", ") || "all groups covered"}${F.groups.some(g => !g.on) ? " still to add." : "."}</p></div>
      <div class="insight"><strong>${F.allergen.filter(x => x.st === "ok").length}/8</strong><p>Allergens tolerated. ${F.allergen.filter(x => x.st === "uncertain").map(x => x.name).join(", ") ? "Retry under guidance: " + F.allergen.filter(x => x.st === "uncertain").map(x => x.name).join(", ") + ". " : ""}Not yet: ${F.allergen.filter(x => x.st === "todo").map(x => x.name).join(", ") || "none"}.</p></div></div>`);
  }
  const recs = gaps.slice(0, 3).map(g => ({title: `Close the ${LABELS[g.k][0].toLowerCase()} gap`, because: `14-day average is ${g.p}% of target (${fmt1(avgN[g.k])} of ${T[g.k]} ${LABELS[g.k][1]}). ${WHY[g.k] || ""}`, act: best(g.k).length ? `Have ${best(g.k).join(" or ")} more often; they were your best ${LABELS[g.k][0].toLowerCase()} sources.` : "Ask the Recipe Optimizer for options focused on this nutrient."}));
  flags.filter(f => f.level !== "ok").slice(0, 2).forEach(f => recs.push({title: `Act on your ${f.title.toLowerCase()} result`, because: f.text, act: "The agents already prioritise this. Discuss a repeat test date with your doctor."}));
  C.workspace.innerHTML = `<article class="report-doc">
   <header class="report-head reveal"><div><p class="eyebrow">Explanatory analysis report</p><h1>${esc(p.name)} · ${isM() ? "Maternal nutrition" : "Infant feeding"}</h1>
     <p>${short(agg[0].day)} – ${short(agg.at(-1).day)} · ${logged.length} days with logged food · ${meals.length} ${isM() ? "meals" : "feeds"} · ${data.reports.length} medical reports · generated ${new Date().toLocaleString("en-IN")}</p></div>
     <button class="btn outline" id="print" type="button">${icon("printer")} Print / save PDF</button></header>
   ${panel("1 · Executive summary", `<div class="exec"><div class="exec-score">${ring(scoreAvg, 100, {size: 150, stroke: 14, color: pal[0], label: "Average score"})}<span>Average daily score</span></div>
     <ul class="exec-points"><li><strong>Overall:</strong> across ${logged.length} logged days, intake met on average <strong>${scoreAvg}%</strong> of the ${keys.length} tracked nutrient targets.</li>
     <li><strong>Lowest coverage:</strong> ${gaps.length ? gaps.slice(0, 3).map(g => `${LABELS[g.k][0]} (${g.p}%)`).join(", ") : "none below 80%"}.</li>
     <li><strong>Strengths:</strong> ${strengths.length ? strengths.map(g => LABELS[g.k][0]).join(", ") : "no nutrient consistently above 95% yet"}.</li>
     <li><strong>Direction:</strong> ${keys.slice(0, 4).map(k => `${LABELS[k][0]} ${change(k) >= 0 ? "▲" : "▼"} ${Math.abs(change(k))}%`).join(" · ")} (second half vs first half of the period).</li>
     ${flags.filter(f => f.level !== "ok").length ? `<li><strong>Clinical context:</strong> ${flags.filter(f => f.level !== "ok").map(f => f.title).join(", ")} outside reference; see section 7.</li>` : ""}</ul></div>`)}
   ${panel("2 · Nutrient adequacy", `<div class="table-wrap"><table class="adequacy"><thead><tr><th>Nutrient</th><th>Daily avg</th><th>Target</th><th>Met</th><th>Status</th><th>Why it matters</th><th>Your best sources</th></tr></thead><tbody>${keys.map(k => { const pc = pct(avgN[k], T[k]); return `<tr><th>${LABELS[k][0]}</th><td>${fmt1(avgN[k])} ${LABELS[k][1]}</td><td>${T[k]} ${LABELS[k][1]}</td><td><div class="mini-bar"><i style="--w:${Math.min(100, pc)}%;background:${pc >= 90 ? pal[2] : pc >= 50 ? pal[1] : pal[3]}"></i></div>${pc}%</td><td><span class="status ${pc >= 90 ? "met" : pc >= 50 ? "ok" : "gap"}">${pc >= 90 ? "Met" : pc >= 50 ? "On track" : "Gap"}</span></td><td>${WHY[k] || ""}</td><td>${best(k).map(esc).join(", ") || "—"}</td></tr>`; }).join("")}</tbody></table></div><p class="explain">Targets: ${esc(data.basis)}. Averages use only days with at least one logged meal.</p>`)}
   ${panel("3 · Trend analysis", `<div class="seg" id="r-trend">${keys.slice(0, 5).map((k, i) => `<button type="button" data-k="${k}" class="${i ? "" : "on"}">${LABELS[k][0]}</button>`).join("")}</div><div id="r-chart">${trend(keys[0], agg, T)}</div><p class="explain" id="r-text">${trendText(keys[0], agg, T, change)}</p>`)}
   <div class="grid-2">${panel("4 · Diet quality profile", radar(keys.filter(k => k !== "kcal").map(k => ({label: LABELS[k][0], value: avgN[k] / T[k]})), {color: pal[0]}) + `<p class="explain">Each spoke is the period average as a share of target (outer ring = 100%). A balanced shape matters more than any single peak.</p>`)}
   ${panel("5 · Meal patterns", `<h4 class="sub">Most frequent ${isM() ? "dishes" : "foods"}</h4>${bars(freq.map(([n, c]) => ({label: n.split(" ").slice(0, 2).join(" "), values: [c]})), {colors: [pal[1]], unit: "times", height: 150})}
     <h4 class="sub">By meal slot</h4>${donut(["Breakfast", "Lunch", "Snack", "Dinner"].map((s, i) => ({label: s, value: meals.filter(m => m.group === s).length || 0.0001, raw: meals.filter(m => m.group === s).length, unit: "logs", color: pal[i]})), {center: String(meals.length), sub: "logs"})}`)}</div>
   ${extra}
   ${panel("7 · Medical report insights", data.reports.length ? `<div class="table-wrap"><table><thead><tr><th>Date</th><th>Report</th><th>Values</th><th>Notes</th></tr></thead><tbody>${data.reports.map(r => `<tr><td>${dateLabel(r.report_date)}</td><td><strong>${esc(r.title)}</strong><br><small>${esc(r.kind)}</small></td><td>${Object.entries(r.details).map(([k, v]) => `<span class="val">${esc(VAL[k]?.[0] || k)} <b>${v}</b> ${esc(VAL[k]?.[1] || "")}</span>`).join(" ")}</td><td>${esc(r.notes)}</td></tr>`).join("")}</tbody></table></div>${flags.length ? `<ul class="flags">${flags.map(f => `<li class="flag ${f.level}"><span class="dot"></span><div><strong>${esc(f.title)}</strong><p>${esc(f.text)}</p></div></li>`).join("")}</ul>` : ""}` : empty("No medical reports", link(C.url("settings") + "#reports", "Add a report", "outline")))}
   ${panel("8 · Recommendations", recs.length ? `<ol class="recs">${recs.map((r, i) => `<li style="--d:${i * 80}ms"><span>${i + 1}</span><div><strong>${esc(r.title)}</strong><p><em>Because:</em> ${esc(r.because)}</p><p><em>Do:</em> ${esc(r.act)}</p></div></li>`).join("")}</ol>` : "<p>No gaps below 80%. Keep the current pattern going.</p>" + "", "", "Each recommendation is traceable to a number above")}
   ${panel("9 · Methodology & data provenance", `<ul class="method"><li><strong>Intake:</strong> logged ${isM() ? "meals" : "feeds"} × portions. Curated dishes use IFCT 2017-style per-serving estimates; RecipeDB 2 records use their explicit per-serving values (whole-recipe columns ÷ servings).</li><li><strong>Targets:</strong> ${esc(data.basis)}.</li><li><strong>Score:</strong> mean of min(intake ÷ target, 1) across ${keys.length} nutrients, so no single nutrient can mask another.</li>${isM() ? "" : "<li><strong>Growth:</strong> WHO Child Growth Standards median with an approximate coefficient of variation; for exact z-scores use the WHO Anthro tool.</li>"}<li><strong>Limitations:</strong> self-reported portions; no supplement intake counted; values are planning estimates, not lab measurements. Not a medical diagnosis.</li></ul>`)}
  </article>`;
  const root = C.workspace; wireCharts(root);
  wireAction(root, "#print", () => print());
  root.querySelectorAll("#r-trend button").forEach(b => b.addEventListener("click", () => {
    root.querySelectorAll("#r-trend button").forEach(x => x.classList.toggle("on", x === b));
    root.querySelector("#r-chart").innerHTML = trend(b.dataset.k, agg, T); root.querySelector("#r-text").innerHTML = trendText(b.dataset.k, agg, T, change); wireCharts(root.querySelector("#r-chart"));
  }));
}
function trendText(k, agg, T, change) {
  const vals = agg.filter(r => r.meals.length).map(r => r.tot[k] || 0), met = vals.filter(v => v >= .9 * T[k]).length, c = change(k);
  return `${LABELS[k][0]} reached 90% of target on <strong>${met} of ${vals.length}</strong> logged days. The second half of the period is ${c >= 0 ? "up" : "down"} <strong>${Math.abs(c)}%</strong> on the first half${Math.abs(c) < 5 ? ", essentially stable" : c > 0 ? ", which is improving" : ", worth watching"}. Best day: ${fmt1(Math.max(0, ...vals))} ${LABELS[k][1]}.`;
}
const VAL = {hb: ["Hb", "g/dL"], ferritin: ["Ferritin", "ng/mL"], tsh: ["TSH", "mIU/L"], fasting_glucose: ["Fasting glucose", "mg/dL"], ogtt_2h: ["OGTT 2 h", "mg/dL"], hba1c: ["HbA1c", "%"],
  systolic: ["Systolic", "mmHg"], diastolic: ["Diastolic", "mmHg"], vitamin_d: ["Vitamin D", "ng/mL"], b12: ["B12", "pg/mL"], platelets: ["Platelets", "×10³/µL"], weight: ["Weight", "kg"], length: ["Length", "cm"], head: ["Head circ.", "cm"], gestation_weeks: ["Gestation", "wk"], efw_g: ["Est. fetal weight", "g"]};

// ---------------------------------------------------------------- SETTINGS
const chipSet = (name, label, opts, chosen = []) => `<fieldset class="chip-set"><legend>${label}</legend><div class="chips">${opts.map(o => `<label class="chip"><input type="checkbox" name="${name}" value="${esc(o)}" ${chosen.map(x => x.toLowerCase()).includes(o.toLowerCase()) ? "checked" : ""}><span>${esc(o)}</span></label>`).join("")}</div></fieldset>`;
export async function settings() {
  const p = C.profile || {}, me = C.me, m = isM(), owns = !C.profile || C.profile.owned;
  const list = (name, label) => input(name, label, (p[name] || []).join(", "), "text", 'placeholder="Separate with commas" maxlength="600"');
  const reports = C.profile ? await api("/reports/" + p.id) : [];
  const care = C.profile && !m && C.profile.owned ? await api("/care/" + p.id) : [];
  const valueFields = m ? ["hb", "ferritin", "tsh", "fasting_glucose", "ogtt_2h", "hba1c", "systolic", "diastolic", "vitamin_d", "b12"] : ["weight", "length", "head", "hb"];
  C.workspace.innerHTML = H("Profile & settings", "Everything here personalises the dashboards, agents and reports.") + `<div class="settings-grid">
  <nav class="settings-nav">${[["profile", "Profile"], ["reports", "Medical reports"], ["demo", "Demo data"], ...(m ? [] : [["caregivers", "Caregivers"]]), ["connection", "Foodoscope"], ["privacy", "Privacy"]].map(([id, l]) => `<a href="#${id}">${l}</a>`).join("")}</nav><div>
  ${owns ? `<form id="profile" class="panel" novalidate><div class="panel-head"><h2>${m ? "Mother's profile" : "Baby's profile"}</h2><p>Saved privately in your local NourishVerse database.</p></div>
    <h3 class="form-section">Basics</h3><div class="form-grid">${input("name", m ? "Your name" : "Baby's name", p.name || (m ? me.name : ""), "text", 'required maxlength="100"')}
    ${m ? `${select("mother_stage", "Current stage", [["pregnant", "Pregnant"], ["lactating", "Breastfeeding / lactating"], ["postpartum", "Postpartum, not breastfeeding"]], p.mother_stage || "pregnant")}
      ${select("trimester", "Trimester", [["", "Select"], ["1", "First (wk 1–13)"], ["2", "Second (wk 14–27)"], ["3", "Third (wk 28–40)"]], p.trimester || "")}${input("due_date", "Due date", p.due_date || "", "date")}
      ${input("baby_birth_date", "Baby's birth date (if delivered)", p.baby_birth_date || "", "date")}${input("age", "Your age", p.age ?? "", "number", 'min="14" max="60"')}`
    : `${input("birth_date", "Date of birth", p.birth_date || "", "date")}${select("sex", "Sex (for WHO growth charts)", [["unspecified", "Prefer not to say"], ["girl", "Girl"], ["boy", "Boy"]], p.sex || "unspecified")}
      ${input("birth_weight_kg", "Birth weight (kg)", p.birth_weight_kg ?? "", "number", 'step=".01" min=".4" max="6"')}${input("gestation_weeks", "Born at (weeks of gestation)", p.gestation_weeks ?? "", "number", 'min="22" max="44"')}
      ${select("feeding", "Milk feeding", [["prefer not to say", "Prefer not to say"], ["milk", "Breast milk"], ["formula", "Formula"], ["mixed", "Mixed"]], p.feeding)}${select("texture_stage", "Current texture", [["", "Auto (by age)"], ...TEXTURES.map(t => [t, t])], p.texture_stage || "")}
      ${input("pediatrician", "Paediatrician (optional)", p.pediatrician || "", "text", 'maxlength="100"')}`}</div>
    ${m ? `<h3 class="form-section">Body & health</h3><div class="form-grid">${input("height_cm", "Height (cm)", p.height_cm ?? "", "number", 'min="120" max="210" step=".5"')}${input("pre_weight_kg", "Pre-pregnancy weight (kg)", p.pre_weight_kg ?? "", "number", 'min="30" max="200" step=".1"')}
      ${input("current_weight_kg", "Current weight (kg)", p.current_weight_kg ?? "", "number", 'min="30" max="220" step=".1"')}${select("activity", "Activity level", [["sedentary", "Mostly sitting"], ["moderate", "Moderately active"], ["active", "Very active"]], p.activity || "moderate")}</div>
      ${chipSet("conditions", "Health conditions", ["Gestational diabetes", "Anaemia", "Hypothyroidism", "Hypertension / PIH", "PCOS", "Twin pregnancy", "Lactose intolerance"], p.conditions || [])}
      ${chipSet("supplements", "Supplements you take", ["IFA (iron + folic acid)", "Calcium", "Vitamin D", "DHA / omega-3", "Multivitamin", "Thyroxine"], p.supplements || [])}`
    : `<h3 class="form-section">Readiness</h3>${checkbox("ready", "Readiness signs recorded (sits with support, good head control, interested in food)", p.ready)}${checkbox("complementary", "Complementary feeding has started", p.complementary)}
      ${chipSet("family_allergies", "Family history of allergy", ["Peanut", "Egg", "Milk", "Wheat", "Fish", "Eczema / asthma"], p.family_allergies || [])}`}
    <h3 class="form-section">Food & preferences</h3><div class="form-grid">${select("diet", "Diet", [["any", "No restriction"], ["vegetarian", "Vegetarian"], ["eggetarian", "Eggetarian"], ["vegan", "Vegan"]], p.diet || "any")}${m ? input("cuisine", "Home cuisine", p.cuisine || "", "text", 'placeholder="e.g. North Indian, Bengali, Tamil" maxlength="60"') : ""}
    ${list("allergies", "Known allergies")}${list("restrictions", "Clinician-confirmed exclusions")}${list("aversions", m ? "Food aversions" : "Foods baby dislikes")}${list("preferred", "Preferred ingredients")}</div>
    ${chipSet("sensory", m ? "Cravings & tastes" : "Tastes & textures baby enjoys", m ? ["Sweet", "Sour", "Savory", "Spicy", "Crunchy", "Creamy", "Comfort", "Cooling"] : ["Sweet", "Savory", "Smooth", "Lumpy", "Crunchy", "Cold"], p.sensory || [])}
    <div class="form-grid">${list("facilities", "Kitchen equipment")}${input("minutes", "Max cooking time (min)", p.minutes ?? "", "number", 'min="1"')}${m ? input("budget", "Weekly food budget (₹)", p.budget ?? "", "number", 'min="0"') : ""}</div>
    ${m ? "" : checkbox("legal_caregiver", "I am the parent or legal caregiver.", !!C.profile)}
    ${checkbox("sensitive_consent", "I consent to saving this stage, health and dietary information in this profile.")}${status()}${btn("Save profile")}</form>` : `<section class="panel"><h2>Shared profile</h2><p>The profile owner manages these settings.</p></section>`}
  ${C.profile ? `<section class="panel" id="reports"><div class="panel-head"><h2>Medical reports</h2><p>${m ? "Add blood tests, OGTT, thyroid or scan reports: upload a photo or PDF, and type key values so the agents can use them." : "Add growth checks and lab results from paediatric visits."}</p></div>
    <form id="report-form" novalidate><div class="form-grid">${input("title", "Report name", "", "text", 'required maxlength="100" placeholder="e.g. CBC at 24 weeks"')}${input("report_date", "Report date", today(), "date", `max="${today()}"`)}
      ${select("kind", "Type", m ? ["Blood test (CBC)", "Glucose / OGTT", "Thyroid profile", "Vitamin panel", "Blood pressure", "Ultrasound", "Prescription", "Other"] : ["Growth check", "Blood test (CBC)", "Vitamin panel", "Prescription", "Other"])}
      <label class="field upload"><span>Report image or PDF (≤ 5 MB)</span><input type="file" name="file" accept="image/png,image/jpeg,image/webp,application/pdf"><em id="file-preview"></em></label></div>
      <h3 class="form-section">Key values <small>(optional; fill in what's on the report)</small></h3><div class="form-grid values">${valueFields.map(k => input("v_" + k, `${VAL[k][0]} (${VAL[k][1]})`, "", "number", 'step="any" min="0"')).join("")}</div>
      <label class="field"><span>Doctor's notes / remarks</span><textarea name="notes" rows="2" maxlength="1500"></textarea></label>${status()}${btn(icon("upload") + " Save report")}</form>
    <div class="report-list">${reports.map(r => `<article class="report-card">${r.has_image ? `<a href="/api/reports/${p.id}/${r.id}/file" target="_blank" rel="noreferrer" class="thumb">${(r.image_mime || "").startsWith("image/") ? `<img src="/api/reports/${p.id}/${r.id}/file" alt="${esc(r.title)} scan">` : `<span>PDF</span>`}</a>` : `<span class="thumb none">${icon("book-open")}</span>`}
      <div><strong>${esc(r.title)}</strong><small>${esc(r.kind)} · ${dateLabel(r.report_date)}</small><p>${Object.entries(r.details).map(([k, v]) => `<span class="val">${esc(VAL[k]?.[0] || k)} <b>${v}</b></span>`).join(" ")}</p>${r.notes ? `<p class="muted">${esc(r.notes)}</p>` : ""}</div>
      <button type="button" class="btn ghost" data-del-report="${r.id}" aria-label="Delete ${esc(r.title)}">${icon("trash-2")}</button></article>`).join("") || empty("No reports yet", "Saved reports appear here and feed the agents and analysis report.")}</div></section>
  <section class="panel" id="demo"><div class="panel-head"><h2>Demo data</h2><p>For presentations: load a realistic 14-day ${m ? "meal, hydration and wellbeing journal with three sample lab reports" : "feeding, introduction and growth history"}. Demo rows are tagged and never mixed into your own entries.</p></div>
    <div class="actions"><button class="btn primary" id="seed" type="button">${icon("sparkles")} Load / refresh demo journal</button><button class="btn outline" id="clear-demo" type="button">Clear demo entries</button></div><p class="notice" data-action-status hidden></p></section>` : ""}
  ${!m && C.profile?.owned ? `<section class="panel" id="caregivers"><div class="panel-head"><h2>Caregivers</h2><p>Let a partner, grandparent or nanny log feeds.</p></div><form id="invite" novalidate><div class="form-grid">${input("email", "Their registered email", "", "email")}<div>${checkbox("can_log", "Can record feeds & observations", true)}${checkbox("can_plan", "Can plan meals")}</div></div>${status()}${btn("Send invitation", "outline")}</form>
    <ul class="clean">${care.map(c => `<li><div><strong>${esc(c.name)}</strong><small>${c.accepted ? "Active" : "Pending"} · ${c.can_log ? "Can log" : "View only"}</small></div><button type="button" class="btn outline" data-revoke="${c.caregiver_id}">Revoke</button></li>`).join("")}</ul></section>` : ""}
  <section class="panel" id="connection"><div class="panel-head"><h2>Foodoscope connection</h2></div><p>${C.foodStatus.configured ? "API key configured on the server (never sent to the browser)." : "Add the organiser-issued key to .env as FOODOSCOPE_API_KEY and restart."} Live RecipeDB 2 lookups are cached on disk, so repeat calls cost 0 tokens. Local budget: ${C.foodStatus.localBudget} successful calls.</p></section>
  <section class="panel"><div class="panel-head"><h2>Your profiles & invitations</h2></div><ul class="clean">${Object.entries(stages).map(([key, s]) => { const person = me.profiles.find(x => x.stage === key && x.owned); return `<li><strong>${s.name}</strong>${link(C.url(person ? "overview" : "settings", null, key), person ? "Open" : "Create profile", "outline")}</li>`; }).join("")}
    ${me.profiles.filter(x => !x.owned).map(x => `<li><strong>${esc(x.name)} · shared</strong>${link(C.url("overview", x.id, x.stage), "Open", "outline")}</li>`).join("")}${me.invitations.map(x => `<li><span>${esc(x.name)} · ${stages[x.stage].name} invitation</span><button class="btn outline" type="button" data-accept="${x.id}">Accept</button></li>`).join("")}</ul></section>
  <section class="panel" id="privacy"><div class="panel-head"><h2>Privacy controls</h2></div>${C.profile?.owned ? `<details><summary>Withdraw consent and delete this profile</summary><p>Deletes this profile, journal, reports and caregiver access.</p><button type="button" class="btn danger" id="withdraw">Delete this profile</button></details>` : ""}
    <details><summary>Delete my account</summary><form id="delete" novalidate>${input("password", "Current password", "", "password", 'autocomplete="current-password"')}${status()}${btn("Permanently delete account", "danger")}</form></details></section>
  </div></div>`;
  const root = C.workspace;
  let fileData = "";
  root.querySelector("[name=file]")?.addEventListener("change", e => {
    const f = e.target.files[0], prev = root.querySelector("#file-preview"); fileData = "";
    if (!f) { prev.innerHTML = ""; return; }
    if (f.size > 5e6) { prev.textContent = "File is larger than 5 MB."; e.target.value = ""; return; }
    const rd = new FileReader(); rd.onload = () => { fileData = rd.result; prev.innerHTML = f.type.startsWith("image/") ? `<img src="${rd.result}" alt="Preview">` : `${esc(f.name)} ready`; }; rd.readAsDataURL(f);
  });
  form(root, "#profile", async (d, target) => {
    const fd = new FormData(target);
    for (const k of ["allergies", "restrictions", "aversions", "preferred", "facilities"]) d[k] = comma(d[k]);
    for (const k of ["conditions", "supplements", "family_allergies", "sensory"]) d[k] = fd.getAll(k);
    for (const k of ["trimester", "minutes", "budget", "age", "height_cm", "pre_weight_kg", "current_weight_kg", "birth_weight_kg", "gestation_weeks"]) if (k in d) d[k] = d[k] === "" ? null : Number(d[k]);
    for (const k of ["legal_caregiver", "ready", "complementary", "sensitive_consent"]) d[k] = !!d[k];
    for (const k of ["birth_date", "due_date", "baby_birth_date"]) if (d[k] === "") d[k] = null;
    if (m) { delete d.legal_caregiver; }
    await api("/profiles/" + C.stage, "PUT", d);
    location.assign(C.url("overview", null));
  });
  form(root, "#report-form", async d => {
    const details = {};
    valueFields.forEach(k => { if (d["v_" + k] !== "" && d["v_" + k] != null) details[k] = Number(d["v_" + k]); });
    await api("/reports/" + p.id, "POST", {title: d.title, report_date: d.report_date, kind: d.kind, notes: d.notes || "", details, image: fileData});
    await settings(); location.hash = "reports";
  });
  wireAction(root, "[data-del-report]", async b => { await api(`/reports/${p.id}/${b.dataset.delReport}`, "DELETE"); await settings(); });
  wireAction(root, "#seed", async () => { await api("/demo/" + p.id, "POST"); location.assign(C.url("overview")); });
  wireAction(root, "#clear-demo", async () => { await api("/demo/" + p.id, "DELETE"); notice(root.querySelector("[data-action-status]"), "Demo entries cleared."); });
  form(root, "#invite", async d => { await api("/care/" + p.id, "POST", {email: d.email, can_log: !!d.can_log, can_plan: !!d.can_plan}); await settings(); });
  wireAction(root, "[data-revoke]", async b => { await api(`/care/${p.id}/${b.dataset.revoke}`, "DELETE"); await settings(); });
  wireAction(root, "[data-accept]", async b => { await api(`/care/${b.dataset.accept}/accept`, "POST"); location.reload(); });
  form(root, "#delete", async d => { await api("/account/delete", "POST", d); location.assign("/"); });
  wireAction(root, "#withdraw", async () => { await api("/profiles/" + C.stage, "DELETE"); location.assign(C.url("settings", null)); });
}
