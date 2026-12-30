export const stages = {
  materna: {name:"MaternaAI", image:"materna", icon:"heart-pulse", label:"Pregnancy & maternal nutrition", title:"Nutrition for the journey of motherhood.", desc:"Plan around changing tastes, aversions and pregnancy food-safety needs.", overview:"Your maternal nutrition workspace", nav:{overview:"Overview", optimizer:"Recipe Optimizer Agent", report:"Analysis report", helper:"Ask Materna", care:"Care circle", settings:"Profile & settings"}},
  tinybites: {name:"TinyBites", image:"tiny", icon:"sprout", label:"Infant & complementary feeding", title:"Building healthy feeding foundations.", desc:"Track first foods, readiness, textures and observed reactions in one place.", overview:"Your feeding journey", nav:{overview:"Overview", journey:"Feeding journey", optimizer:"Tiny Recipe Agent", report:"Analysis report", helper:"Ask TinyBites", settings:"Profile & settings"}}
};
export const icons = {optimizer:"sparkles", helper:"message-circle", report:"chart-no-axes-column", overview:"layout-dashboard", nutrition:"chart-no-axes-column", flavor:"flask-conical", recipes:"cooking-pot", plan:"calendar-days", safety:"shield-check", grocery:"shopping-basket", explain:"book-open", journal:"notebook-pen", care:"users", settings:"settings", journey:"route", introduce:"apple", texture:"layers", cocktails:"wine"};
export const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export const icon = name => `<img class="icon" src="/assets/icons/${name}.svg" alt="" aria-hidden="true">`;
export const brand = () => `<a class="brand" href="/"><span>${icon("sprout")}</span>NourishVerse<span class="brand-dot">.</span></a>`;
export const arrow = icon("arrow-up-right");
export const comma = value => String(value ?? "").split(",").map(v=>v.trim()).filter(Boolean);
export const today = () => asDate(new Date());
export function asDate(date) {
  return new Date(date.getTime() - date.getTimezoneOffset()*60000).toISOString().slice(0,10);
}
export function weekOf(value = today()) {
  const date = new Date(value + "T12:00:00");
  date.setDate(date.getDate() - (date.getDay()+6)%7);
  return asDate(date);
}
export function dayAt(week,i) {
  const date = new Date(week+"T12:00:00");
  date.setDate(date.getDate()+i);
  return asDate(date);
}
export const dateLabel = value => new Intl.DateTimeFormat("en-IN",{month:"short",day:"numeric",year:"numeric"}).format(new Date(value+"T12:00:00"));
export const selected = (a,b) => a === b ? " selected" : "";
export const checked = value => value ? " checked" : "";
export const options = (entries,current) => entries.map(e=>{
  const [value,label]=Array.isArray(e)?e:[e,e];
  return `<option value="${esc(value)}"${selected(String(current),String(value))}>${esc(label)}</option>`;
}).join("");
export function input(name,label,value="",type="text",attributes="") {
  return `<label class="field"><span>${label}</span><input type="${type}" name="${name}" value="${esc(value)}" ${attributes}></label>`;
}
export function select(name,label,entries,current="") {
  return `<label class="field"><span>${label}</span><select name="${name}">${options(entries,current)}</select></label>`;
}
export function checkbox(name,label,value=false) {
  return `<label class="check"><input type="checkbox" name="${name}"${checked(value)}><span>${label}</span></label>`;
}
export const btn = (label, style="primary",type="submit") => `<button class="btn ${style}" type="${type}">${label}</button>`;
export const link = (href,label,style="primary") => `<a class="btn ${style}" href="${href}">${label}</a>`;
export const empty = (title,body) => `<div class="empty">${icon("sprout")}<h3>${title}</h3><p>${body}</p></div>`;
export const meter = (value,max,label) => `<progress value="${value}" max="${max||1}" aria-label="${esc(label)}">${value}</progress>`;
export const status = () => `<p class="notice" role="status" aria-live="polite" hidden></p>`;
export const fmt = v => new Intl.NumberFormat("en-IN",{maximumFractionDigits:3}).format(v);
export function notice(element,message,kind="info") {
  element.hidden = !message;
  element.dataset.kind = kind;
  element.textContent = message;
}
export async function api(path,method="GET",body={}) {
  const response = await fetch("/api"+path,{method,...(method==="GET"?{}:{headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})});
  let data;
  try { data=await response.json(); } catch { throw new Error("The server returned an unreadable response."); }
  if (!response.ok) {
    const failure=Object.assign(new Error(typeof data.detail==="string"?data.detail:"The request could not be completed."),{status:response.status, fields:data.fields});
    throw failure;
  }
  return data;
}
export function form(root,selector,action) {
  const target=root.querySelector(selector);
  if (!target) return;
  target.addEventListener("submit",async e=>{
    e.preventDefault();
    if (target.getAttribute("aria-busy")==="true") return;
    const feedback=target.querySelector(".notice");
    const button=e.submitter || target.querySelector("button[type=submit]");
    target.querySelectorAll("[aria-invalid]").forEach(node=>{node.removeAttribute("aria-invalid");node.removeAttribute("aria-describedby");});
    if(feedback) {feedback.id ||= (target.id || "form")+"-feedback";notice(feedback,"");}
    target.setAttribute("aria-busy","true");
    if(button) button.disabled=true;
    try { await action(Object.fromEntries(new FormData(target)), target); }
    catch(err) {
      const errorFields=(err.fields||[]).filter(f=>f.field);
      if(feedback) notice(feedback,errorFields.length?errorFields.map(f=>f.field.replaceAll("_"," ")+": "+f.message).join(" · "):err.message,"error");
      const invalid=errorFields.map(f=>target.elements.namedItem(f.field.split(".")[0])).filter(node=>node instanceof HTMLElement);
      invalid.forEach(node=>{node.setAttribute("aria-invalid","true");if(feedback)node.setAttribute("aria-describedby",feedback.id);});
      invalid[0]?.focus();
    } finally {target.setAttribute("aria-busy","false");if(button)button.disabled=false;}
  });
}
export function wireAction(root,selector,callback) {
  root.querySelectorAll(selector).forEach(button=>button.addEventListener("click",async()=>{
    if(button.disabled) return;
    button.disabled=true;
    try{await callback(button);}catch(err){notice(root.querySelector("[data-action-status]")||document.querySelector("#global-status"), err.message,"error");}
    finally{button.disabled=false;}
  }));
}
export const provenance = p => `<div class="provenance"><span>${esc(p.source)}</span><span>${p.cache==="hit"?"Cached":p.cache==="stale"?"Stale cache":"Fetched from API"}</span>${p.fetchedAt?`<time datetime="${esc(p.fetchedAt)}">${esc(new Date(p.fetchedAt).toLocaleString("en-IN"))}</time>`:""}</div>${p.warning?`<p class="hint">${esc(p.warning)}</p>`:""}`;
