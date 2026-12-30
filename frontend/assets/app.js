import * as D from "./dash.js";
import {stages,icons,esc,icon,brand,arrow,comma,today,dateLabel,weekOf,dayAt,fmt,options,input,select,checkbox,link,btn,empty,meter,status,notice,api,form,wireAction,provenance} from "./ui.js";

const app=document.querySelector("#app");
const [stage, view="overview"]=location.pathname.split("/").filter(Boolean);
const page=stages[stage];
const current=new URLSearchParams(location.search).get("profile");
const url=(section,pid=current,s=stage)=>`/${s}/${section}${pid?"?profile="+encodeURIComponent(pid):""}`;
let me,profile,foodStatus;
let workspace;

function marketing(){
  app.innerHTML=`
    <header class="top"><div class="wrap top-inner">${brand()}<button type="button" class="btn outline landing-menu" id="landing-menu" aria-controls="landing-nav" aria-expanded="false">${icon("menu")} Menu</button><nav id="landing-nav" aria-label="Main navigation"><a href="/">Home</a><a href="#how">How it works</a><a href="#science">Our science</a><a href="#trust">Safety & trust</a></nav><div class="top-actions">${link("/materna/login","Log in","ghost")}${link("#experiences","Get started "+arrow)}</div></div></header>
    <progress class="scroll-progress" id="scroll-progress" max="100" value="0" aria-hidden="true"></progress><main id="content" class="wrap">
      <section class="hero"><img class="hero-photo" src="/assets/table.jpg" alt="" fetchpriority="high"><div class="hero-shade"></div>
      <div class="molecular" aria-hidden="true"><span></span><span></span><span></span><span></span><span></span></div>
      <div class="hero-body"><p class="eyebrow">LIFE-STAGE NUTRITION · FOODOSCOPE</p><h1>Nutrition should<br>adapt to humans.<br><em>Not the other way around.</em></h1><p>An intelligent nutrition ecosystem that understands your biology, your preferences and the realities of everyday food.</p><div class="actions">${link("#experiences","Explore NourishVerse "+arrow,"light")}${link("#science","Discover Our Science","glass")}</div></div>
      <div class="photo-caption"><span>THE NOURISHVERSE TABLE</span><span>Ingredients · flavor · life</span></div></section>
      <section class="source-strip" aria-label="Culinary data sources"><span>POWERED BY FOODOSCOPE</span><span>${icon("cooking-pot")} RecipeDB 2</span><span>${icon("flask-conical")} FlavorDB</span><span>${icon("shield-check")} Life-stage safety screening</span></section>
      <section id="experiences" class="land-section"><div class="section-head"><div><p class="eyebrow">EXPLORE THE EXPERIENCES</p><h2>One table. Different needs.</h2></div><p>Choose a workspace for the person you’re planning for.</p></div>
      <div class="experience-grid">${Object.entries(stages).map(([key,s])=>`<article class="experience ${key}"><div class="experience-photo"><img src="/assets/${s.image}.jpg" alt="" loading="lazy"><span class="round">${icon(s.icon)}</span></div><div class="experience-body"><p class="eyebrow">${s.label}</p><h3>${s.name}</h3><p class="lead">${s.title}</p><p>${s.desc}</p><div class="actions">${link("/"+key+"/login","Enter experience "+arrow,"outline")}<a href="/${key}/register">Create account</a></div></div></article>`).join("")}</div></section>
      <section class="land-section how" id="how"><div class="section-head"><div><p class="eyebrow">HOW IT WORKS</p><h2>From profile to prep.</h2></div></div><div class="steps">${["Understand your needs","Analyse nutrition requirements","Explore food and flavor","Optimize personalized meals","Explain and validate results"].map((s,i)=>`<div><span>0${i+1}</span>${icon(["users","chart-no-axes-column","flask-conical","cooking-pot","shield-check"][i])}<h3>${s}</h3></div>`).join("")}</div></section>
      <section class="land-section science" id="science"><div class="section-head"><div><p class="eyebrow">OUR SCIENCE</p><h2>Food, with a paper trail.</h2></div><p>Follow what each database returned and how each check affected the result.</p></div>
      <div class="science-flow" aria-label="NourishVerse data flow">${[["apple","Food"],["chart-no-axes-column","Nutrients"],["flask-conical","Flavor compounds"],["heart-pulse","Life-stage needs"],["cooking-pot","Screened meals"]].map(([symbol,label])=>`<div><span class="round">${icon(symbol)}</span><strong>${label}</strong></div>`).join("")}</div><div class="science-grid">${[["cooking-pot","RecipeDB 2","Recipe records, ingredients, preparation and available nutritional estimates."],["flask-conical","FlavorDB","Food pairing results and the chemical characteristics of flavor molecules."],["list-filter","Meal optimization","Compare screened combinations by nutrition coverage, ingredient preferences and grocery reuse."],["shield-check","Safety screening","Apply deterministic life-stage rules and surface missing information before planning."]].map(([i,h,p])=>`<article>${icon(i)}<h3>${h}</h3><p>${p}</p></article>`).join("")}</div></section>
      <section class="land-section trust" id="trust"><div><p class="eyebrow">SAFETY & TRUST</p><h2>Know what’s behind<br>each decision.</h2></div><div><p>Every recipe is tracked to its Foodoscope source. Screening checks recorded exclusions and stage-specific rules. Missing preparation or texture information can put a recipe on hold for review.</p><p>Keep sensitive information to what you need, invite caregivers explicitly, and withdraw profile consent or delete your account in Settings. Seek professional guidance for clinical decisions.</p><a href="#privacy">Read about privacy and terms ${arrow}</a></div></section>
    <section class="land-section closing"><p class="eyebrow">NOURISHVERSE</p><h2>Better nourishment begins with understanding.</h2>${link("#experiences","Find Your NourishVerse "+arrow)}</section></main>
    <footer id="privacy"><div class="wrap foot-grid">${brand()}<div><strong>Explore</strong><a href="#experiences">About</a><a href="#science">Science</a><a href="https://www.foodoscope.com/">Data sources</a></div><div><strong>Privacy & terms</strong><p>Profiles are stored in the local application database. Foodoscope receives culinary search terms. Use private accounts and access only profiles you’re authorized to manage.</p><p>Fork-IT 2026 prototype for informational use.</p><a href="https://www.foodoscope.com/contact-us">Foodoscope contact</a></div></div></footer>`;
  const menu=app.querySelector("#landing-menu"), nav=app.querySelector("#landing-nav");
  function toggleMenu(open){menu.setAttribute("aria-expanded",String(open));nav.classList.toggle("open",open);}
  menu.addEventListener("click",()=>toggleMenu(menu.getAttribute("aria-expanded")==="false"));
  nav.addEventListener("click",e=>{if(e.target.closest("a"))toggleMenu(false);});
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&menu.getAttribute("aria-expanded")==="true"){toggleMenu(false);menu.focus();}});
  const progress=app.querySelector("#scroll-progress");
  const reduce=matchMedia("(prefers-reduced-motion: reduce)");
  function scrollState(){
    const range=document.documentElement.scrollHeight-innerHeight;
    progress.value=range>0?100*scrollY/range:0;
    app.querySelector(".top").classList.toggle("scrolled",scrollY>16);
    if(!reduce.matches)app.querySelector(".hero-photo").style.transform=`translateY(${Math.min(scrollY*.10,32)}px) scale(1.06)`;
  }
  let framePending=false;
  addEventListener("scroll",()=>{if(!framePending){framePending=true;requestAnimationFrame(()=>{scrollState();framePending=false;});}},{passive:true});
  scrollState();
  if(!reduce.matches && "IntersectionObserver" in window){
    const observer=new IntersectionObserver(entries=>entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add("arrived");observer.unobserve(e.target);}}),{threshold:.15});
    app.querySelectorAll(".steps>div,.science-flow>div,.experience").forEach(e=>observer.observe(e));
  }
}

function auth(){
  const register=view==="register", recover=view==="recover";
  app.innerHTML=`<main id="content" class="auth-layout ${stage}">
    <aside class="auth-image"><img src="/assets/${page.image}.jpg" alt=""><div>${brand()}<p class="eyebrow">${page.label}</p><h1>${page.title}</h1><p>${page.desc}</p></div></aside>
    <section class="auth-content"><div class="auth-panel"><a href="/#experiences" class="back">← All experiences</a><p class="eyebrow">${page.name}</p><h2>${register?"Create your account":recover?"Recover your account":"Welcome back"}</h2>
    ${stage==="tinybites"?'<p class="auth-caregiver">For parents and legal caregivers.</p>':""}
    <p>${register?"Start with a private account. Set up your life-stage profile next.":recover?"Use the recovery code from account creation.":"Sign in to open your workspace."}</p>
    <form id="auth" novalidate>
      ${register?input("name","Name","","text",'required autocomplete="name" maxlength="100"'):""}
      ${input("email","Email","","email",'required autocomplete="email" maxlength="254"')}
      ${recover?input("recovery","Recovery code","","password",'required autocomplete="off"'):""}
      ${input("password",recover?"New password":"Password","","password",`required minlength="12" maxlength="128" autocomplete="${register||recover?"new-password":"current-password"}"`)}
      <button id="toggle-password" type="button" class="text-btn" aria-pressed="false">Show password</button>
      ${register?`<p class="hint">Use at least 12 characters. TinyBites accounts belong to a parent or legal caregiver.</p>${checkbox("consent","I agree to store my account information in this application.")}`:""}
      ${status()}${btn(register?"Create account "+arrow:recover?"Reset password":"Sign in "+arrow)}
    </form>
    <div class="auth-links"><a href="${url(register||recover?"login":"register",null)}">${register||recover?"Back to sign in":"Create an account"}</a>${register||recover?"":`<a href="${url("recover",null)}">Forgot password?</a>`}</div></div></section></main>`;
  app.querySelector("#toggle-password").addEventListener("click",e=>{
    const field=app.querySelector("[name=password]"), show=field.type==="password";
    field.type=show?"text":"password";
    e.target.textContent=show?"Hide password":"Show password";
    e.target.setAttribute("aria-pressed",String(show));
  });
  form(app,"#auth",async data=>{
    if(register && !data.consent) throw new Error("Confirm account data consent.");
    if(register) data.consent=true;
    const result=await api(`/${stage}/${view}`,"POST",data);
    if(!result.recovery){location.assign(url("overview",null));return;}
    app.querySelector(".auth-panel").innerHTML=`<h2>Save your recovery code</h2><p>Keep it somewhere private. The app shows the code once and uses it to reset your password.</p><code class="recovery">${esc(result.recovery)}</code>${link(url(recover?"login":"settings",null),recover?"Continue to sign in":"I saved my code")}`;
  });
}

function shell(){
  const nav={...page.nav};
  const last=Object.values(foodStatus?.last||{});
  const lastState=last.sort((a,b)=>b.at.localeCompare(a.at))[0]?.state;
  const activeProfileLink = me.profiles.length>1 ? `<label class="profile-switch"><span class="sr-only">Switch profile</span><select id="switch-profile">${me.profiles.map(p=>`<option value="${url("overview",p.owned?null:p.id,p.stage)}" ${p.stage===stage && (current?p.id===current:p.owned)?"selected":""}>${esc(p.name)} · ${stages[p.stage].name}</option>`).join("")}</select></label>` : "";
  const connection=!foodStatus?.configured?"Key required":lastState==="live"?"Live API confirmed":lastState?"API check needs attention":"Ready to check";
  app.innerHTML=`<div class="workspace ${stage}">
    <aside class="sidebar" id="sidebar">${brand()}<div class="stage-mark"><span class="round">${icon(page.icon)}</span><div><strong>${page.name}</strong><small>${page.label}</small></div></div>
    <nav aria-label="${page.name} workspace">${Object.entries(nav).map(([key,value])=>`<a href="${url(key)}" ${view===key?'aria-current="page"':""}>${icon(icons[key])}<span>${value}</span></a>`).join("")}</nav>
    <a href="/#experiences" class="back">← All experiences</a></aside>
    <div class="work-main"><header class="work-bar"><button class="btn ghost mobile-menu" id="mobile-menu" type="button" aria-controls="sidebar" aria-expanded="false">${icon("menu")} Menu</button><span class="bar-label">${page.name} <span>/</span> ${nav[view]||(view==="recipe"?"Recipe details":"Overview")}</span>
    <div>${activeProfileLink}<a class="api-pill" href="${url("settings")}"><i class="${lastState==="live"?"live":""}"></i>${connection}</a><button id="logout" class="btn ghost" type="button">Sign out</button></div></header>
    <main id="content" class="work-body"><p id="global-status" class="notice" role="status" hidden></p><div id="workspace-content"></div></main></div></div>`;
  workspace=app.querySelector("#workspace-content");
  app.querySelector("#mobile-menu").addEventListener("click",e=>{
    const open=app.querySelector("#sidebar").classList.toggle("open");
    e.currentTarget.setAttribute("aria-expanded",String(open));
  });
  app.querySelector("#switch-profile")?.addEventListener("change",e=>location.assign(e.target.value));
  wireAction(app,"#logout",async()=>{await api("/logout","POST");location.assign("/");});
}
const heading=(title,desc)=>`<div class="work-heading"><p class="eyebrow">${page.name} · ${page.label}</p><h1>${title}</h1><p>${desc}</p></div>`;
const card=(title,body)=>`<section class="panel"><h2>${title}</h2>${body}</section>`;
const stageAge=birth=>{
  const b=new Date(birth+"T12:00:00"), n=new Date();
  const months=(n.getFullYear()-b.getFullYear())*12+n.getMonth()-b.getMonth();
  const lastDay=new Date(n.getFullYear(),n.getMonth()+1,0).getDate();
  return months-(n.getDate()<Math.min(b.getDate(),lastDay)?1:0);
};
const stagePhase=age=>age<6?"Milk feeding":age<9?"Early complementary feeding":age<12?"Progressive textures":"Suitable family foods";
const getJournal=()=>api("/journal/"+profile.id);
const getPlan=(week=weekOf())=>api(`/plan/${profile.id}?week=${week}`);
const missingProfile=()=>heading("Set up your profile","Record the information needed for stage-specific checks.")+empty("Create a profile to open this workspace",link(url("settings",null),"Set up profile "+arrow));

function badge(state){return `<span class="badge ${state.toLowerCase()}">${{PASS:"Pass",REVIEW:"Review",BLOCK:"Blocked"}[state]}</span>`;}
function checksHtml(safety){
  return safety.findings.length?`<ul class="findings">${safety.findings.map(f=>`<li><strong>${esc(f.id)} · ${esc(f.severity)}</strong><p>${esc(f.message)}</p>${f.source?`<a href="${esc(f.source)}" target="_blank" rel="noreferrer">Evidence source ${arrow}</a>`:""}</li>`).join("")}</ul>`:"<p>Passed the implemented checks for this profile. Verify labels, handling and preparation before eating.</p>";
}
function tableNutrition(nutrition){
  return Object.keys(nutrition).length?`<div class="table-wrap"><table><caption>Values supplied by RecipeDB 2</caption><thead><tr><th>Nutrient</th><th>Value</th><th>Basis</th></tr></thead><tbody>${Object.entries(nutrition).map(([k,v])=>`<tr><th>${esc(k)}</th><td>${fmt(v.value)} ${esc(v.unit||"unit unavailable")}</td><td>${esc(v.basis)}</td></tr>`).join("")}</tbody></table></div>`:"<p>Nutritional data unavailable.</p>";
}
async function openRecipe(rid){
  workspace.innerHTML=`<a class="back" href="${url("optimizer")}">← Recipe Optimizer Agent</a><article class="panel recipe-detail" id="recipe-detail"><div class="skeleton" role="status" aria-label="Loading recipe"></div></article>`;
  const holder=workspace.querySelector("#recipe-detail");
  try{
    const r=await api(`/recipe/${profile.id}/${encodeURIComponent(rid)}`);
    holder.innerHTML=`<div class="dialog-top">${badge(r.safety.state)}<span class="eyebrow">RecipeDB 2</span></div>
    <h1 id="recipe-detail-heading">${esc(r.title)}</h1>${r.image?`<img class="detail-photo" src="${esc(r.image)}" alt="">`:""}
    <p>${esc(r.description||[r.region,r.servings&&r.servings+" servings",r.time&&"Total time "+r.time+(r.minutes!==null?" min":""),r.method].filter(Boolean).join(" · "))}</p>
    ${provenance(r.provenance)}<p class="notice" data-action-status role="status" hidden></p>
    <div class="detail-grid"><section><h3>Ingredients</h3>${r.ingredients.length?`<ul class="ingredient-list">${r.ingredients.map(i=>`<li><strong>${esc(i.name)}</strong><span>${esc([i.rawQuantity||i.quantity,i.unit,i.state].filter(Boolean).join(" ")||"Quantity unavailable")}</span></li>`).join("")}</ul>`:"<p>Ingredients unavailable.</p>"}</section>
    <section><h3>Preparation</h3>${r.steps.length?`<ol>${r.steps.map(s=>`<li>${esc(s)}</li>`).join("")}</ol>`:"<p>Preparation steps unavailable.</p>"}</section></div>
    <details open><summary>What the safety checks found</summary>${checksHtml(r.safety)}</details>
    <details><summary>Nutrition and data coverage</summary>${tableNutrition(r.nutrition)}<p><small>Values with an unspecified basis are excluded from per-serving intake totals. Cost and personal serving guidance are unavailable.</small></p></details>
    <details><summary>Ingredient flavor and pairing</summary>
    ${r.ingredients.length?`<form id="pair-detail" novalidate>${select("alias","Foodoscope ingredient alias",r.ingredients.map(i=>i.alias||i.name))}${status()}${btn("Look up ingredient","outline")}</form><div id="pair-detail-output"></div>`:"<p>Ingredient flavor data unavailable.</p>"}</details>
    <details><summary>Recipe provenance graph</summary><ul class="clean">${r.knowledgeGraph.edges.map(edge=>{
      const node=r.knowledgeGraph.nodes.find(n=>n.id===edge.to);
      return `<li><span>${edge.relation==="contains"?"Contains":"Reports"} · ${esc(node.label)}</span><small>${esc(edge.source)} · ${esc(edge.completeness)}</small></li>`;
    }).join("")||"<li>No ingredient or nutrient links available.</li>"}</ul></details>
    <details><summary>Compare alternative recipes</summary>${r.alternatives.length?`<ul class="clean">${r.alternatives.map(a=>`<li><div><strong>${esc(a.title)}</strong><small>${fmt(a.similarity*100)}% ingredient overlap · ${esc(a.sharedIngredients.join(", "))}</small>${a.safety.state!=="PASS"?`<small>${esc(a.safety.findings[0].message)}</small>`:""}</div>${badge(a.safety.state)}${link(url("recipe")+(current?"&":"?")+new URLSearchParams({id:a.id}),"Compare","outline")}</li>`).join("")}</ul>`:"<p>No comparable recipe in the retrieved library. Search for more recipes to extend the comparison pool.</p>"}</details>
    ${profile.owned?`<button class="btn outline" type="button" id="favorite">${r.saved?"Remove from saved recipes":"Save recipe"}</button>`:""}
    ${r.safety.state==="PASS"?`<details><summary>Add to meal plan</summary><form id="add-meal" novalidate><div class="form-grid">${input("day","Date",today(),"date")}${select("meal","Meal",["Breakfast","Lunch","Dinner","Snack"],"Dinner")}${input("portions","Portions","1","number",'min=".1" max="20" step=".1"')}</div>${status()}${btn("Add meal")}</form></details>`:""}`;
    form(holder,"#pair-detail",async data=>{
      const value=await api(`/recipe/${profile.id}/${encodeURIComponent(r.id)}/flavor?alias=${encodeURIComponent(data.alias)}`);
      const item=value.ingredients.find(i=>i.state!=="not queried");
      const output=holder.querySelector("#pair-detail-output");
      if(item?.provenance){
        output.innerHTML=flavorResults({provenance:item.provenance,data:item.pairing,compounds:item.compounds})+
          `<p>${item.compounds.length?"Molecules explicitly associated with this ingredient.":"Ingredient-level molecule mapping unavailable for this result."}</p>`+
          (value.preferenceFit.cosine!==null?`<p>Descriptor match · ${fmt(100*value.preferenceFit.cosine)}% cosine similarity · ${fmt(100*value.preferenceFit.weightedJaccard)}% weighted overlap</p>`:"");
      }else output.innerHTML=`<p>${esc(item?.reason||"Flavor data unavailable.")}</p>`;
    });
    form(holder,"#add-meal",async data=>{
      await api("/plan/"+profile.id,"POST",{...data,recipe:r.id,portions:Number(data.portions)});
      notice(holder.querySelector("#add-meal .notice"),"Added to meal plan.");
    });
    wireAction(holder,"#favorite",async()=>{await api(`/recipe/${profile.id}/${encodeURIComponent(r.id)}/favorite`,r.saved?"DELETE":"PUT");await openRecipe(r.id);});
  } catch(err){
    holder.innerHTML=`<h1 id="recipe-detail-heading">Recipe unavailable</h1><p>${esc(err.message)}</p>`;
  }
}

function flavorResults(result){
  const titles=result.compounds.map(c=>`<li><div><strong>${esc(c.name||"Compound")}</strong><small>${esc([c.id&&"PubChem "+c.id,c.formula,Array.isArray(c.profile)?c.profile.join(", "):c.profile].filter(Boolean).join(" · "))}</small></div></li>`).join("");
  return provenance(result.provenance)+(titles?`<ul class="clean">${titles}</ul>`:"")+
    `<details ${titles?"":"open"}><summary>FlavorDB returned data</summary><pre>${esc(JSON.stringify(result.data,null,2).slice(0,26000))}</pre></details>`;
}
function flavorLab(){
  workspace.innerHTML=heading(page.nav.flavor,"Look up real Foodoscope pairings or search molecules by the flavor descriptors that interest you.")+
    card("Explore FlavorDB",`<form id="flavor" novalidate><div class="form-grid">${select("mode","Search type",[["pair","Food pairing"],["molecules","Molecules by flavor profile"]],"pair")}${input("q","Ingredient alias or flavor profile","mango","search",'maxlength="100"')}${input("page","Molecule page","0","number",'min="0" max="99"')}</div>
    <div class="chips">${["sweet-like","sour","savory","spicy","aromatic","woody"].map(v=>`<button type="button" class="btn outline" data-profile="${v}">${v}</button>`).join("")}</div>
    ${status()}${btn("Search FlavorDB "+icon("search"))}</form><div id="flavor-results"></div>`);
  const f=workspace.querySelector("#flavor");
  wireAction(workspace,"[data-profile]",b=>{f.elements.mode.value="molecules";f.elements.q.value=b.dataset.profile;f.elements.page.value=0;f.elements.q.focus();});
  form(workspace,"#flavor",async data=>{
    const box=workspace.querySelector("#flavor-results");
    box.innerHTML='<div class="skeleton" role="status" aria-label="Fetching flavor information"></div>';
    try{box.innerHTML=flavorResults(await api("/flavor?"+new URLSearchParams(data)));}finally{if(box.querySelector(".skeleton"))box.replaceChildren();}
  });
}
async function care(){
  const rows=profile.owned?await api("/care/"+profile.id):[];
  workspace.innerHTML=heading(page.nav.care,"Manage account-specific access to this profile.")+
    (profile.owned?card("Invite a caregiver",`<form id="invite" novalidate>${input("email","Registered email","","email")}${checkbox("can_log","Can record observations",true)}${checkbox("can_plan","Can help plan meals")}${status()}${btn("Create invitation")}</form>`)+
    card("Profile access",rows.length?`<ul class="clean">${rows.map(p=>`<li><div><strong>${esc(p.name)}</strong><small>${p.accepted?"Active":"Invitation pending"} · ${p.can_log?"Journal access":"View records"}${p.can_plan?" · Meal planning":""}</small></div><button type="button" class="btn outline" data-action="revoke" data-revoke="${p.caregiver_id}">Revoke</button></li>`).join("")}</ul>`:empty("No caregiver access granted","Access starts when the invited account accepts.")):
    card("Shared profile",`<p>You have access through a caregiver invitation.</p><button class="btn outline" type="button" data-action="revoke" data-revoke="${me.id}">Leave shared profile</button>`));
  form(workspace,"#invite",async data=>{await api("/care/"+profile.id,"POST",{email:data.email,can_log:!!data.can_log,can_plan:!!data.can_plan});await care();});
  wireAction(workspace,"[data-revoke]",async b=>{await api(`/care/${profile.id}/${b.dataset.revoke}`,"DELETE");if(profile.owned)await care();else location.assign(url("settings",null));});
}
try{
  if(!page)marketing();
  else if(["login","register","recover"].includes(view))auth();
  else{
    [me,foodStatus]=await Promise.all([api("/me"),api("/status")]);
    shell();
    try{profile=await api(`/profiles/${stage}${current?"?profile="+encodeURIComponent(current):""}`);}
    catch(err){if(err.status!==404)throw err;}
    D.init({stage,page,profile,me,url,workspace,current,foodStatus});
    const pages={
      overview:stage==="materna"?D.maternaOverview:D.tinyOverview,
      journey:D.journey, optimizer:()=>D.agent("optimizer"), helper:()=>D.agent("helper"), report:D.report,
      care, recipe:()=>openRecipe(new URLSearchParams(location.search).get("id")||""),
    };
    if(view==="settings")await D.settings();
    else if(!profile)workspace.innerHTML=missingProfile();
    else if(!Object.hasOwn(page.nav,view)&&view!=="recipe")workspace.innerHTML=heading("Page unavailable",link(url("overview"),"Open overview","outline"));
    else await pages[view]();
  }
}catch(err){
  console.error(err);
  if(err.status===401) location.replace(url("login",null));
  else if(workspace)workspace.innerHTML=heading("Unable to open this page",esc(err.message))+link(url("overview"),"Return to overview","outline");
  else app.innerHTML=`<main id="content" class="wrap land-section">${brand()}${empty("NourishVerse is unavailable",esc(err.message))}</main>`;
}
