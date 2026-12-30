// NourishVerse chart kit: small, dependency-free SVG/HTML charts with hover tooltips.
// Palettes validated with the dataviz validator (light surface): categorical order is fixed.
import {esc} from "./ui.js";

export const PALETTE = {
  materna: ["#c2477a", "#2a78d6", "#1baf7a", "#e08a00", "#6250d6"],
  tinybites: ["#e06a28", "#2a78d6", "#1baf7a", "#c2477a", "#6250d6"],
};
const r1 = v => Math.round(v * 10) / 10;
export const pct = (v, t) => t ? Math.max(0, Math.round(100 * v / t)) : 0;
export const fmt1 = v => new Intl.NumberFormat("en-IN", {maximumFractionDigits: v < 10 ? 1 : 0}).format(v || 0);

// ---------- tooltip + count-up + reveal (wired once) ----------
let wired = false;
export function wireCharts(root = document) {
  if (!wired) {
    wired = true;
    const tip = document.createElement("div");
    tip.className = "chart-tip"; tip.setAttribute("role", "tooltip"); tip.hidden = true;
    document.body.append(tip);
    const move = e => {
      const el = e.target.closest?.("[data-tip]");
      if (!el) { tip.hidden = true; return; }
      tip.innerHTML = el.dataset.tip; tip.hidden = false;
      const x = Math.min(innerWidth - tip.offsetWidth - 12, e.clientX + 14), y = Math.max(8, e.clientY - tip.offsetHeight - 12);
      tip.style.transform = `translate(${x}px,${y}px)`;
    };
    document.addEventListener("pointermove", move, {passive: true});
    document.addEventListener("pointerleave", () => tip.hidden = true);
    document.addEventListener("scroll", () => tip.hidden = true, {passive: true});
  }
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  root.querySelectorAll("[data-count]").forEach(el => {
    const end = Number(el.dataset.count), dec = Number(el.dataset.dec || 0), suffix = el.dataset.suffix || "";
    if (reduce) { el.textContent = end.toFixed(dec) + suffix; return; }
    const t0 = performance.now(), dur = 1100;
    const step = t => { const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3); el.textContent = (end * e).toFixed(dec) + suffix; if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  });
  // crosshair for area charts
  root.querySelectorAll(".area-chart").forEach(svg => {
    const line = svg.querySelector(".crosshair");
    svg.querySelectorAll(".hit").forEach(h => h.addEventListener("pointerenter", () => { line.setAttribute("x1", h.dataset.x); line.setAttribute("x2", h.dataset.x); line.style.opacity = 1; }));
    svg.addEventListener("pointerleave", () => line.style.opacity = 0);
  });
  if ("IntersectionObserver" in window && !reduce) {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), {threshold: .12});
    root.querySelectorAll(".reveal").forEach(el => io.observe(el));
  } else root.querySelectorAll(".reveal").forEach(el => el.classList.add("in"));
}

// ---------- ring / concentric rings ----------
export function ring(value, target, {size = 120, stroke = 12, color = "#c2477a", label = "", unit = "", center = true} = {}) {
  const p = Math.min(1.25, target ? value / target : 0), r = (size - stroke) / 2, c = 2 * Math.PI * r;
  const tip = `<b>${esc(label)}</b><br>${fmt1(value)} / ${fmt1(target)} ${esc(unit)} · ${pct(value, target)}%`;
  return `<svg class="ring" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" data-tip="${esc(tip)}" role="img" aria-label="${esc(label)} ${pct(value, target)} percent of target">
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${color}" stroke-opacity=".14" stroke-width="${stroke}"/>
    <circle class="ring-arc" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${color}" stroke-width="${stroke}" stroke-linecap="round"
      stroke-dasharray="${c}" style="--c:${c};--o:${c * (1 - Math.min(1, p))}" transform="rotate(-90 ${size / 2} ${size / 2})"/>
    ${center ? `<text x="50%" y="50%" text-anchor="middle" dominant-baseline="central" class="ring-text">${pct(value, target)}%</text>` : ""}
  </svg>`;
}
export function rings(items, {size = 230, stroke = 15, gap = 5} = {}) {
  let out = "";
  items.forEach((it, i) => {
    const r = size / 2 - stroke / 2 - i * (stroke + gap), c = 2 * Math.PI * r, p = Math.min(1, it.target ? it.value / it.target : 0);
    const tip = `<b>${esc(it.label)}</b><br>${fmt1(it.value)} / ${fmt1(it.target)} ${esc(it.unit)} · ${pct(it.value, it.target)}%`;
    out += `<g data-tip="${esc(tip)}"><circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${it.color}" stroke-opacity=".16" stroke-width="${stroke}"/>
      <circle class="ring-arc" style="--c:${c};--o:${c * (1 - p)};animation-delay:${i * 120}ms" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${it.color}" stroke-width="${stroke}" stroke-linecap="round" stroke-dasharray="${c}" transform="rotate(-90 ${size / 2} ${size / 2})"/></g>`;
  });
  return `<svg class="rings" viewBox="0 0 ${size} ${size}" role="img" aria-label="Today's fulfilment rings">${out}</svg>`;
}

// ---------- target bars (HTML) ----------
export function targetBars(rows, color) {
  return `<div class="tbars">${rows.map((r, i) => {
    const p = pct(r.value, r.target), w = Math.min(100, p * 100 / 130), status = p >= 90 ? ["met", "Met"] : p >= 50 ? ["ok", "On track"] : ["gap", "Gap"];
    const tip = `<b>${esc(r.label)}</b><br>${fmt1(r.value)} of ${fmt1(r.target)} ${esc(r.unit)} (${p}%)${r.note ? "<br>" + esc(r.note) : ""}`;
    return `<div class="tbar" data-tip="${esc(tip)}"><span class="tbar-label">${esc(r.label)}</span>
      <span class="tbar-track"><span class="tbar-fill" style="--w:${w}%;--d:${i * 70}ms;background:${r.color || color}"></span><i class="tbar-target" title="Target"></i></span>
      <span class="tbar-val"><strong>${p}%</strong><small>${fmt1(r.value)}/${fmt1(r.target)} ${esc(r.unit)}</small></span>
      <span class="status ${status[0]}">${status[1]}</span></div>`;
  }).join("")}<p class="axis-note">Marker = 100% of daily reference · bar scale to 130%</p></div>`;
}

// ---------- smooth path helper ----------
function smooth(pts) {
  if (pts.length < 2) return pts.length ? `M${pts[0][0]},${pts[0][1]}` : "";
  let d = `M${pts[0][0]},${pts[0][1]}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2, t = .18;
    d += ` C${p1[0] + (p2[0] - p0[0]) * t},${p1[1] + (p2[1] - p0[1]) * t} ${p2[0] - (p3[0] - p1[0]) * t},${p2[1] - (p3[1] - p1[1]) * t} ${p2[0]},${p2[1]}`;
  }
  return d;
}

// ---------- area / line chart (single measure, optional target + 2nd series same unit) ----------
let gid = 0;
export function areaChart(series, labels, {height = 240, target = null, unit = "", min = 0, fmtLabel = l => l} = {}) {
  const W = 720, H = height, L = 46, R = 14, T = 16, B = 30, id = "g" + (++gid);
  const all = series.flatMap(s => s.values).concat(target ? [target] : []).filter(v => v != null);
  const max = Math.max(1, ...all) * 1.12, lo = min;
  const x = i => L + (labels.length <= 1 ? 0 : i * (W - L - R) / (labels.length - 1)), y = v => T + (H - T - B) * (1 - (v - lo) / (max - lo));
  const ticks = [0, .25, .5, .75, 1].map(k => lo + (max - lo) * k);
  let svg = `<svg class="area-chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${esc(series.map(s => s.name).join(", "))} over time">
  <defs>${series.map((s, i) => `<linearGradient id="${id}-${i}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${s.color}" stop-opacity=".32"/><stop offset="1" stop-color="${s.color}" stop-opacity="0"/></linearGradient>`).join("")}</defs>
  ${ticks.map(t => `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}"/><text class="tick" x="${L - 8}" y="${y(t)}" text-anchor="end" dominant-baseline="middle">${fmt1(t)}</text>`).join("")}
  ${labels.map((l, i) => (labels.length < 9 || i % 2 === 0 || i === labels.length - 1) ? `<text class="tick" x="${x(i)}" y="${H - 8}" text-anchor="middle">${esc(fmtLabel(l))}</text>` : "").join("")}
  ${target ? `<line class="target-line" x1="${L}" x2="${W - R}" y1="${y(target)}" y2="${y(target)}"/><text class="tick target-text" x="${W - R}" y="${y(target) - 6}" text-anchor="end">Target ${fmt1(target)} ${esc(unit)}</text>` : ""}`;
  series.forEach((s, i) => {
    const pts = s.values.map((v, j) => v == null ? null : [x(j), y(v)]).filter(Boolean);
    if (!pts.length) return;
    const line = smooth(pts);
    if (s.fill !== false) svg += `<path class="area-fill" d="${line} L${pts.at(-1)[0]},${y(lo)} L${pts[0][0]},${y(lo)} Z" fill="url(#${id}-${i})"/>`;
    svg += `<path class="area-line" d="${line}" stroke="${s.color}" ${s.dash ? 'stroke-dasharray="6 5"' : ""}/>`;
    svg += pts.map(p => `<circle class="area-dot" cx="${p[0]}" cy="${p[1]}" r="4" fill="${s.color}"/>`).join("");
  });
  svg += `<line class="crosshair" x1="0" x2="0" y1="${T}" y2="${H - B}"/>`;
  const step = labels.length > 1 ? (W - L - R) / (labels.length - 1) : W;
  labels.forEach((l, j) => {
    const tip = `<b>${esc(fmtLabel(l))}</b>` + series.map(s => `<br><i class="sw" style="background:${s.color}"></i>${esc(s.name)}: ${s.values[j] == null ? "—" : fmt1(s.values[j]) + " " + esc(unit)}`).join("") + (target ? `<br>Target: ${fmt1(target)} ${esc(unit)}` : "");
    svg += `<rect class="hit" data-x="${x(j)}" x="${x(j) - step / 2}" y="${T}" width="${step}" height="${H - T - B}" data-tip="${esc(tip)}"/>`;
  });
  return svg + "</svg>" + (series.length > 1 ? legend(series) : "");
}
export const legend = items => `<div class="legend">${items.map(s => `<span><i class="sw" style="background:${s.color}"></i>${esc(s.name)}</span>`).join("")}</div>`;

// ---------- donut ----------
export function donut(segs, {size = 170, stroke = 24, center = "", sub = ""} = {}) {
  const r = (size - stroke) / 2, c = 2 * Math.PI * r, total = segs.reduce((a, s) => a + s.value, 0) || 1;
  let off = 0;
  const arcs = segs.map((s, i) => {
    const len = c * s.value / total, gap = segs.length > 1 ? 2 : 0;
    const el = `<circle class="donut-seg" style="--d:${i * 120}ms" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${s.color}" stroke-width="${stroke}"
      stroke-dasharray="${Math.max(0, len - gap)} ${c}" stroke-dashoffset="${-off}" transform="rotate(-90 ${size / 2} ${size / 2})" data-tip="${esc(`<b>${s.label}</b><br>${Math.round(100 * s.value / total)}% · ${fmt1(s.raw ?? s.value)} ${s.unit || ""}`)}"/>`;
    off += len; return el;
  }).join("");
  return `<div class="donut-wrap"><svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" role="img" aria-label="Share breakdown">${arcs}
    <text x="50%" y="46%" text-anchor="middle" class="donut-center">${esc(center)}</text><text x="50%" y="60%" text-anchor="middle" class="donut-sub">${esc(sub)}</text></svg>
    <ul class="donut-legend">${segs.map(s => `<li><i class="sw" style="background:${s.color}"></i>${esc(s.label)} <strong>${Math.round(100 * s.value / total)}%</strong></li>`).join("")}</ul></div>`;
}

// ---------- radar ----------
export function radar(axes, {size = 340, color = "#c2477a"} = {}) {
  const c = size / 2, R = size / 2 - 62, n = axes.length;
  const pt = (i, k) => [c + R * k * Math.sin(2 * Math.PI * i / n), c - R * k * Math.cos(2 * Math.PI * i / n)];
  const rings = [.25, .5, .75, 1].map(k => `<polygon class="radar-grid" points="${axes.map((_, i) => pt(i, k).join(",")).join(" ")}"/>`).join("");
  const spokes = axes.map((a, i) => { const [x, y] = pt(i, 1); const [lx, ly] = pt(i, 1.2); return `<line class="radar-grid" x1="${c}" y1="${c}" x2="${x}" y2="${y}"/><text class="radar-label" x="${lx}" y="${ly}" text-anchor="middle" dominant-baseline="middle">${esc(a.label)}</text>`; }).join("");
  const poly = axes.map((a, i) => pt(i, Math.min(1, a.value)).join(",")).join(" ");
  const dots = axes.map((a, i) => { const [x, y] = pt(i, Math.min(1, a.value)); return `<circle cx="${x}" cy="${y}" r="5" fill="${color}" stroke="#fff" stroke-width="2" data-tip="${esc(`<b>${a.label}</b><br>${Math.round(a.value * 100)}% of goal`)}"/>`; }).join("");
  return `<svg class="radar" viewBox="0 0 ${size} ${size}" role="img" aria-label="Diet quality radar">${rings}${spokes}<polygon class="radar-area" points="${poly}" fill="${color}" stroke="${color}"/>${dots}</svg>`;
}

// ---------- calendar heat ----------
export function heat(days, color) {
  return `<div class="heat">${days.map((d, i) => `<span class="heat-cell" style="--a:${0.12 + 0.88 * Math.min(1, d.value)};--c:${color};--d:${i * 30}ms" data-tip="${esc(d.tip)}"><small>${esc(d.label)}</small></span>`).join("")}</div>
   <div class="heat-scale"><span>Less</span>${[.15, .4, .65, .9].map(a => `<i style="background:${color};opacity:${a}"></i>`).join("")}<span>More</span></div>`;
}

// ---------- sparkline ----------
export function spark(values, color, {w = 120, h = 34} = {}) {
  const v = values.filter(x => x != null);
  if (v.length < 2) return `<svg class="spark" viewBox="0 0 ${w} ${h}"></svg>`;
  const max = Math.max(...v), min = Math.min(...v), span = max - min || 1;
  const pts = values.map((x, i) => x == null ? null : [i * w / (values.length - 1), h - 4 - (h - 8) * (x - min) / span]).filter(Boolean);
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><path d="${smooth(pts)}" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round"/><circle cx="${pts.at(-1)[0]}" cy="${pts.at(-1)[1]}" r="3" fill="${color}"/></svg>`;
}

// ---------- vertical bars (single series or stacked 2 series) ----------
export function bars(rows, {height = 180, colors = ["#2a78d6", "#c2477a"], names = [], unit = ""} = {}) {
  const max = Math.max(1, ...rows.map(r => r.values.reduce((a, b) => a + b, 0)));
  return `<div class="vbars" style="--h:${height}px">${rows.map((r, i) => {
    const tip = `<b>${esc(r.label)}</b>` + r.values.map((v, j) => `<br>${names[j] ? esc(names[j]) + ": " : ""}${fmt1(v)} ${esc(unit)}`).join("");
    return `<div class="vbar" data-tip="${esc(tip)}"><div class="vbar-stack" style="--d:${i * 40}ms">${r.values.map((v, j) => `<span style="height:${100 * v / max}%;background:${colors[j]}"></span>`).join("")}</div><small>${esc(r.label)}</small></div>`;
  }).join("")}</div>${names.length > 1 ? legend(names.map((n, j) => ({name: n, color: colors[j]}))) : ""}`;
}

// ---------- growth (WHO band) ----------
export function growth(points, median, {cv = .11, unit = "kg", color = "#e06a28", months = 13} = {}) {
  const W = 720, H = 260, L = 44, R = 14, T = 14, B = 30;
  const m = Math.min(months, median.length);
  const hi = median.slice(0, m).map(v => v * (1 + 1.88 * cv)), lo = median.slice(0, m).map(v => v * (1 - 1.88 * cv));
  const ymax = Math.max(...hi, ...points.map(p => p.value)) * 1.04, ymin = Math.min(...lo, ...points.map(p => p.value)) * .94;
  const x = mo => L + mo * (W - L - R) / (m - 1), y = v => T + (H - T - B) * (1 - (v - ymin) / (ymax - ymin));
  const band = `M${hi.map((v, i) => `${x(i)},${y(v)}`).join(" L")} L${lo.map((v, i) => `${x(i)},${y(v)}`).reverse().join(" L")} Z`;
  const mid = smooth(median.slice(0, m).map((v, i) => [x(i), y(v)]));
  const pts = points.map(p => [x(p.month), y(p.value), p]);
  const ticks = Array.from({length: 5}, (_, k) => ymin + (ymax - ymin) * k / 4);
  return `<svg class="area-chart growth" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Growth against WHO reference band">
    ${ticks.map(t => `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}"/><text class="tick" x="${L - 8}" y="${y(t)}" text-anchor="end" dominant-baseline="middle">${fmt1(t)}</text>`).join("")}
    ${Array.from({length: m}, (_, i) => i % 2 === 0 ? `<text class="tick" x="${x(i)}" y="${H - 8}" text-anchor="middle">${i}m</text>` : "").join("")}
    <path d="${band}" class="who-band"/><path d="${mid}" class="who-median"/>
    ${pts.length > 1 ? `<path class="area-line" d="${smooth(pts.map(p => [p[0], p[1]]))}" stroke="${color}"/>` : ""}
    ${pts.map(([px, py, p]) => `<circle class="area-dot" cx="${px}" cy="${py}" r="5" fill="${color}" stroke="#fff" stroke-width="2" data-tip="${esc(`<b>${p.label}</b><br>${fmt1(p.value)} ${unit}${p.centile != null ? ` · ~${p.centile}th centile` : ""}`)}"/>`).join("")}
    <line class="crosshair" x1="0" x2="0" y1="0" y2="0"/></svg>
    <div class="legend"><span><i class="sw" style="background:${color}"></i>Your baby</span><span><i class="sw who"></i>WHO median</span><span><i class="sw band"></i>3rd–97th centile (approx.)</span></div>`;
}

// ---------- semicircle gauge ----------
export function gauge(value, {min = 0, max = 100, lo = 0, hi = 0, color = "#c2477a", label = "", unit = ""} = {}) {
  const W = 220, H = 128, r = 92, cx = 110, cy = 112;
  const ang = v => Math.PI * (1 - (Math.max(min, Math.min(max, v)) - min) / (max - min));
  const P = a => [cx + r * Math.cos(a), cy - r * Math.sin(a)];
  const arc = (a0, a1) => { const [x0, y0] = P(a0), [x1, y1] = P(a1); return `M${x0},${y0} A${r},${r} 0 0 1 ${x1},${y1}`; };
  const [nx, ny] = P(ang(value));
  return `<svg class="gauge" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">
    <path d="${arc(Math.PI, 0)}" class="gauge-track"/>${hi > lo ? `<path d="${arc(ang(lo), ang(hi))}" class="gauge-band" stroke="${color}"/>` : ""}
    <line x1="${cx}" y1="${cy}" x2="${nx}" y2="${ny}" class="gauge-needle"/><circle cx="${cx}" cy="${cy}" r="6" fill="var(--forest)"/>
    <text x="${cx}" y="${cy - 30}" text-anchor="middle" class="gauge-val">${fmt1(value)}${esc(unit)}</text></svg>`;
}
