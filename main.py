"""Switchyard: inbound demo requests, scored and routed.

Run locally:  pip install -r requirements.txt && python main.py
On Railway:   connect the repo, it starts with `python main.py` and reads $PORT.
"""

from __future__ import annotations

import json
import os
import time
from threading import Lock

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

import agent
import lookalikes
import prep
from sample_data import SAMPLES
from triage import Request, score, to_dict

app = FastAPI(title="Switchyard")

_lock = Lock()
_queue: list[dict] = []
FIELDS = ["name", "email", "company", "role", "team_size", "current_host", "monthly_spend", "timeline", "message"]

# Spread the sample arrivals over the last day so the queue looks lived in.
_AGO_MIN = [14, 38, 72, 125, 190, 260, 410, 780]


def _add(data: dict, arrived: float | None = None) -> dict:
    with _lock:
        r = Request(**data, id=len(_queue) + 1)
        t = score(r)
        look = lookalikes.match(r.team_size, r.monthly_spend, r.current_host, t.workload, t.asks)
        item = to_dict(r, t)
        item["lookalike"] = look
        item["prep"] = prep.build(r, t, look)
        item["arrived"] = arrived or time.time()
        _queue.append(item)
        return item


now = time.time()
for i, s in enumerate(SAMPLES):
    _add(s, now - _AGO_MIN[i % len(_AGO_MIN)] * 60)


def _clean(payload: dict) -> dict:
    defaults = dict(role="", team_size=1, current_host="", monthly_spend=0, timeline="")
    data = {k: payload.get(k, defaults.get(k, "")) for k in FIELDS}
    for k in ("team_size", "monthly_spend"):
        try:
            data[k] = int(data[k] or 0)
        except (TypeError, ValueError):
            data[k] = 0
    return data


@app.get("/api/arrivals")
def arrivals():
    with _lock:
        return JSONResponse(list(_queue))


@app.post("/api/arrivals")
def new_arrival(payload: dict):
    return JSONResponse(_add(_clean(payload)))


@app.post("/api/arrivals/{item_id}/agent")
def run_agent(item_id: int):
    """Have Claude write the reply and prep for one arrival. Cached after the first run."""
    with _lock:
        item = next((i for i in _queue if i["request"]["id"] == item_id), None)
    if item is None:
        return JSONResponse({"error": "not found"}, status_code=404)
    if item["prep"].get("drafted_by") == "claude" or not agent.enabled():
        return JSONResponse(item)
    try:
        r = Request(**item["request"])
        t = score(r)
        out = agent.run(r, t, item["lookalike"])
    except Exception as e:  # keep the template version if Claude fails
        item["agent_error"] = str(e)[:200]
        return JSONResponse(item)
    with _lock:
        item["prep"] = {k: out[k] for k in ("person", "persona", "company")} | {"drafted_by": "claude"}
        item["triage"]["draft_subject"] = out.get("reply_subject", item["triage"]["draft_subject"])
        item["triage"]["draft_body"] = out.get("reply_body", item["triage"]["draft_body"])
        item["triage"]["drafted_by"] = "claude"
    return JSONResponse(item)


@app.post("/api/triage")
def api_triage(payload: dict):
    r = Request(**_clean(payload))
    return JSONResponse(to_dict(r, score(r)))


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    with _lock:
        data = json.dumps(_queue)
    return PAGE.replace("__DATA__", data.replace("</", "<\\/")).replace("__AGENT__", "true" if agent.enabled() else "false")


PAGE = r"""<!doctype html>
<html lang="en" style="color-scheme:dark"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Switchyard</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.19.0/dist/tabler-icons.min.css">
<style>
:root{--canvas:#131d2b;--side:#1a2132;--white:#131d2b;--line:rgba(255,255,255,.10);--line-soft:rgba(255,255,255,.06);--band:#1a2132;
--ink:#eef0f5;--ink-2:#a9b0bf;--ink-3:#727b8e;--accent:#641fe6;--accent-hover:#7434f0;--violet:#564083;
--ent-bg:#564083;--ent-fg:#e7ddff;--demo-bg:#173b2a;--demo-fg:#8be3ac;--self-bg:#262f42;--self-fg:#c3c9d6;--hot-bg:#4a1f25;--hot-fg:#ffb4b4;
--sans:Inter,-apple-system,"Segoe UI",sans-serif;--mono:"IBM Plex Mono",ui-monospace,monospace}
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{background:var(--canvas);color:var(--ink);font:14px/1.5 var(--sans);-webkit-font-smoothing:antialiased}
button,input,select,textarea{font:inherit;color:inherit}button{cursor:pointer}
.app{display:grid;grid-template-columns:232px minmax(0,1fr);min-height:100vh}
.side{background:var(--side);border-right:1px solid var(--line);padding:16px 12px;display:flex;flex-direction:column;gap:4px}
.brand{display:flex;align-items:center;gap:10px;padding:4px 6px 14px;font-weight:600;font-size:15px}
.logo{width:28px;height:28px;border-radius:8px;background:var(--accent);color:#fff;display:flex;align-items:center;justify-content:center;font-size:16px}
.search{display:flex;align-items:center;gap:8px;background:#131d2b;border:1px solid var(--line);border-radius:8px;padding:7px 10px;margin-bottom:10px;color:var(--ink-3)}
.search input{border:0;outline:0;background:transparent;width:100%;color:var(--ink)}
.nav{display:flex;align-items:center;gap:10px;padding:7px 8px;border-radius:8px;color:var(--ink-2);border:1px solid transparent;background:none;text-align:left;width:100%}
.nav:hover{background:rgba(255,255,255,.05)}.nav.on{background:rgba(255,255,255,.07);border-color:var(--line);color:var(--ink)}
.tile{width:24px;height:24px;border-radius:7px;display:flex;align-items:center;justify-content:center;font-size:14px;flex:none}
.t-all{background:#641fe6;color:#fff}.t-ent{background:var(--ent-bg);color:var(--ent-fg)}.t-demo{background:var(--demo-bg);color:var(--demo-fg)}.t-self{background:var(--self-bg);color:var(--self-fg)}
.nav .n{margin-left:auto;color:var(--ink-3);font-size:12px}
.group{font-size:12px;color:var(--ink-3);padding:14px 8px 4px}
.foot{margin-top:auto;font-size:12px;color:var(--ink-3);padding:12px 8px 4px;line-height:1.45}
.main{background:var(--white);min-width:0}
.head{display:flex;align-items:center;justify-content:space-between;padding:18px 28px 0}
.head h1{margin:0;font-size:22px;font-weight:600;letter-spacing:-.01em}
.btn{border:1px solid transparent;border-radius:8px;padding:8px 14px;font-weight:500;display:inline-flex;align-items:center;gap:6px}
.btn-primary{background:var(--accent);color:#fff}.btn-primary:hover{background:var(--accent-hover)}
.btn-ghost{background:transparent;border-color:var(--line)}.btn-ghost:hover{background:rgba(255,255,255,.05)}
.tabs{display:flex;gap:22px;padding:14px 28px 0;border-bottom:1px solid var(--line)}
.tab{background:none;border:0;border-bottom:2px solid transparent;padding:0 0 10px;color:var(--ink-2);font-weight:500;display:flex;gap:6px;align-items:center}
.tab.on{color:var(--ink);border-bottom-color:#8b5cf6}.tab .n{color:var(--ink-3);font-weight:400}
.filters{display:flex;gap:8px;padding:12px 28px;flex-wrap:wrap}
.chip{display:flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:8px;padding:5px 10px;color:var(--ink-3);font-size:13px;background:var(--white)}
.chip select option{background:#1a2132;color:var(--ink)}.chip select{border:0;outline:0;background:transparent;color:var(--ink);font-size:13px;cursor:pointer;padding-right:2px;width:auto;max-width:180px}
.body{display:grid;grid-template-columns:minmax(0,1fr) 420px;gap:0;border-top:1px solid var(--line);min-height:calc(100vh - 150px)}
.thead,.row{display:grid;grid-template-columns:minmax(0,2fr) 128px 104px 88px 96px 40px;gap:12px;align-items:center;padding:0 28px}
.thead{height:38px;border-bottom:1px solid var(--line);font:500 11px var(--mono);letter-spacing:.07em;text-transform:uppercase;color:var(--ink-3)}
.row{height:60px;border-bottom:1px solid var(--line-soft);cursor:pointer}
.row:hover{background:rgba(255,255,255,.03)}.row.sel{background:rgba(100,31,230,.16);box-shadow:inset 3px 0 0 var(--accent)}
.co{min-width:0}.co b,.co small{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.co b{font-weight:500}.co small{color:var(--ink-2);font-size:12.5px}
.wl{color:var(--ink-2);font-size:13px}.money{font-variant-numeric:tabular-nums}
.score{display:flex;align-items:center;gap:8px;font-weight:500;font-variant-numeric:tabular-nums}
.bar{width:36px;height:4px;border-radius:2px;background:var(--line);overflow:hidden}.bar b{display:block;height:100%;background:var(--accent)}
.tag{display:inline-block;font-size:12.5px;font-weight:500;border-radius:999px;padding:3px 10px;white-space:nowrap}
.enterprise{background:var(--ent-bg);color:var(--ent-fg)}.demo{background:var(--demo-bg);color:var(--demo-fg)}.selfserve{background:var(--self-bg);color:var(--self-fg)}
.ago{color:var(--ink-3);font-size:13px}
.empty{padding:28px;color:var(--ink-3)}
.panel{border-left:1px solid var(--line);background:var(--white)}
.pin{position:sticky;top:0;padding:20px 22px 28px;max-height:100vh;overflow:auto}
.p-name{font-size:18px;font-weight:600}.p-sub{color:var(--ink-2);font-size:13px;margin-top:2px}
.next{display:flex;align-items:center;gap:10px;background:var(--band);border-radius:10px;padding:10px 12px;margin:14px 0 4px;font-size:13px}
.ptabs{display:flex;gap:18px;border-bottom:1px solid var(--line);margin:14px 0 14px}
.ptab{background:none;border:0;border-bottom:2px solid transparent;padding:0 0 9px;color:var(--ink-2);font-weight:500}
.ptab.on{color:var(--ink);border-bottom-color:#8b5cf6}
.card{border:1px solid var(--line);border-radius:10px;margin-bottom:12px;overflow:hidden}
.card h3{margin:0;background:var(--band);padding:8px 12px;font-size:13px;font-weight:500;display:flex;align-items:center;gap:8px}
.card h3 .r{margin-left:auto;color:var(--ink-3);font-weight:400;font-size:12px}
.card .in{padding:10px 12px;font-size:13px}.card p{margin:0 0 6px}
.sig{display:flex;justify-content:space-between;gap:12px;padding:6px 0;border-bottom:1px solid var(--line-soft)}.sig:last-child{border:0}
.sig .pts{color:#a98bff;font-weight:500;font-variant-numeric:tabular-nums}
.ul{margin:4px 0 8px;padding-left:18px}.ul li{margin:3px 0}
.lab{font:500 11px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3);margin:8px 0 2px}
.draft{white-space:pre-wrap}.subj{font-weight:600;margin-bottom:8px}
.by{font-size:11px;color:var(--ink-3);font-weight:400}
.loading{font-size:13px;color:#a98bff;margin:8px 0}
.scrim{position:fixed;inset:0;background:rgba(5,9,16,.65);display:none;align-items:center;justify-content:center;padding:20px}.scrim.open{display:flex}
.modal{background:var(--side);border-radius:14px;width:560px;max-width:100%;max-height:90vh;overflow:auto;padding:22px;border:1px solid var(--line)}
.modal h2{margin:0 0 2px;font-size:18px;font-weight:600}.modal .hint{color:var(--ink-2);font-size:13px}
.f2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
label{display:block;font-size:12.5px;color:var(--ink-2);margin-top:12px;font-weight:500}
.modal input,.modal textarea,.modal select{display:block;width:100%;margin-top:5px;border:1px solid var(--line);border-radius:8px;padding:8px 10px;background:#131d2b;font-weight:400}
.modal input:focus,.modal textarea:focus,.modal select:focus{outline:none;border-color:var(--accent)}
.actions{display:flex;justify-content:flex-end;gap:8px;margin-top:18px}
@media(max-width:1180px){.body{grid-template-columns:1fr}.panel{border-left:0;border-top:1px solid var(--line)}.pin{position:static;max-height:none}}
@media(max-width:760px){.app{grid-template-columns:1fr}.side{display:none}.head,.tabs,.filters{padding-left:16px;padding-right:16px}
.thead{display:none}.row{grid-template-columns:minmax(0,1fr) auto;padding:10px 16px;gap:6px}.row .c-wl,.row .c-sp,.row .c-sc{display:none}.f2{grid-template-columns:1fr}.tabs{overflow-x:auto}}
</style></head><body>
<div class="app">
<aside class="side">
  <div class="brand"><span class="logo"><i class="ti ti-arrows-split-2"></i></span>Switchyard</div>
  <label class="search" style="margin-top:0"><i class="ti ti-search"></i><input id="q" placeholder="Search companies"></label>
  <button class="nav on" data-k="all"><span class="tile t-all"><i class="ti ti-inbox"></i></span>Arrivals<span class="n" id="n-all"></span></button>
  <div class="group">Routes</div>
  <button class="nav" data-k="enterprise"><span class="tile t-ent"><i class="ti ti-building"></i></span>Enterprise<span class="n" id="n-enterprise"></span></button>
  <button class="nav" data-k="demo"><span class="tile t-demo"><i class="ti ti-presentation"></i></span>Demo<span class="n" id="n-demo"></span></button>
  <button class="nav" data-k="selfserve"><span class="tile t-self"><i class="ti ti-book-2"></i></span>Self-serve<span class="n" id="n-selfserve"></span></button>
  <div class="foot">A concept by Kyle O'Donnell for the Railway Startups AE role. Not a Railway product. The sample companies are made up.</div>
</aside>
<main class="main">
  <div class="head"><h1>Arrivals</h1><button class="btn btn-primary" id="newBtn"><i class="ti ti-plus"></i>New arrival</button></div>
  <div class="tabs" id="tabs"></div>
  <div class="filters">
    <span class="chip">Workload <select id="f-wl"><option value="">All</option></select></span>
    <span class="chip">Spend <select id="f-sp"><option value="">Any</option><option value="1000">Over $1k/mo</option><option value="5000">Over $5k/mo</option></select></span>
    <span class="chip">Timeline <select id="f-tl"><option value="">Any</option><option>this week</option><option>this month</option><option>this quarter</option><option>exploring</option></select></span>
  </div>
  <div class="body">
    <section><div class="thead"><span>Company</span><span>Workload</span><span>Spend</span><span>Score</span><span>Route</span><span>In</span></div><div id="rows"></div></section>
    <aside class="panel"><div class="pin" id="detail"></div></aside>
  </div>
</main>
</div>

<div class="scrim" id="scrim"><form class="modal" id="form">
  <h2>New arrival</h2><div class="hint">What a demo form would capture. It gets scored and routed when you save it.</div>
  <div class="f2"><label>Name<input name="name" required placeholder="Dana Cho"></label><label>Email<input name="email" type="email" required placeholder="dana@company.com"></label></div>
  <div class="f2"><label>Company<input name="company" required placeholder="Kitebase"></label><label>Role<input name="role" placeholder="CTO"></label></div>
  <div class="f2"><label>Team size<input name="team_size" type="number" min="1" value="10"></label><label>Hosting spend ($/mo)<input name="monthly_spend" type="number" min="0" value="1500"></label></div>
  <div class="f2"><label>Hosting today<input name="current_host" placeholder="AWS"></label>
  <label>Timeline<select name="timeline"><option>this month</option><option>this quarter</option><option>this week</option><option>exploring</option></select></label></div>
  <label>What are they trying to do?<textarea name="message" rows="4" required placeholder="We run our API and Postgres on AWS and need SSO before our first enterprise customer signs."></textarea></label>
  <div class="actions"><button type="button" class="btn btn-ghost" id="cancel">Cancel</button><button class="btn btn-primary">Score and route</button></div>
</form></div>

<script>
let items = __DATA__;
const AGENT = __AGENT__;
let route = "all", selected = null, tab = "overview";
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const ago = t => { const m = Math.max(1, Math.round((Date.now()/1000 - t)/60)); return m < 60 ? m+"m" : m < 1440 ? Math.round(m/60)+"h" : Math.round(m/1440)+"d"; };
const money = n => "$" + Number(n).toLocaleString();
const ROUTES = [["all","All"],["enterprise","Enterprise"],["demo","Demo"],["selfserve","Self-serve"]];
const count = k => k==="all" ? items.length : items.filter(i => i.triage.route_key===k).length;

function visible(){
  const q = $("#q").value.trim().toLowerCase(), wl = $("#f-wl").value, sp = +$("#f-sp").value || 0, tl = $("#f-tl").value;
  return items.filter(i => (route==="all" || i.triage.route_key===route)
    && (!q || (i.request.company+" "+i.request.name).toLowerCase().includes(q))
    && (!wl || i.triage.workload===wl) && i.request.monthly_spend >= sp
    && (!tl || (i.request.timeline||"").toLowerCase()===tl))
    .sort((a,b) => b.triage.score - a.triage.score);
}

function renderNav(){
  ROUTES.forEach(([k]) => { const el = $("#n-"+k); if (el) el.textContent = count(k); });
  document.querySelectorAll(".nav").forEach(b => b.classList.toggle("on", b.dataset.k===route));
  $("#tabs").innerHTML = ROUTES.map(([k,l]) => `<button class="tab ${route===k?"on":""}" data-k="${k}">${l}<span class="n">${count(k)}</span></button>`).join("");
  document.querySelectorAll(".tab,.nav").forEach(b => b.onclick = () => { route = b.dataset.k; render(); });
  const wls = [...new Set(items.map(i => i.triage.workload))].sort(), cur = $("#f-wl").value;
  $("#f-wl").innerHTML = `<option value="">All</option>` + wls.map(w => `<option ${w===cur?"selected":""}>${esc(w)}</option>`).join("");
}

function renderRows(){
  const list = visible();
  if (!list.find(i => i.request.id===selected)) selected = list[0]?.request.id ?? null;
  $("#rows").innerHTML = list.map(i => { const r=i.request,t=i.triage; return `
    <div class="row ${r.id===selected?"sel":""}" data-id="${r.id}">
      <div class="co"><b>${esc(r.company)}</b><small>${esc(r.name)}${r.role?", "+esc(r.role):""}</small></div>
      <div class="wl c-wl">${esc(t.workload)}</div>
      <div class="money c-sp">${money(r.monthly_spend)}/mo</div>
      <div class="score c-sc">${t.score}<span class="bar"><b style="width:${t.score}%"></b></span></div>
      <div><span class="tag ${t.route_key}">${esc(t.route)}</span></div>
      <div class="ago">${ago(i.arrived)}</div>
    </div>`; }).join("") || `<div class="empty">No arrivals match these filters.</div>`;
  document.querySelectorAll(".row[data-id]").forEach(el => el.onclick = () => { selected = +el.dataset.id; render(); });
}

const list = xs => `<ul class="ul">${(xs||[]).map(x=>`<li>${esc(x)}</li>`).join("")}</ul>`;

function renderDetail(){
  const i = items.find(x => x.request.id===selected);
  if (!i) { $("#detail").innerHTML = `<div class="empty" style="padding:0">Pick an arrival to see why it landed where it did.</div>`; return; }
  const r=i.request,t=i.triage,l=i.lookalike,p=i.prep;
  const by = x => x==="claude" ? `<span class="r">Written by Claude</span>` : `<span class="r">Template</span>`;
  let body = "";
  if (tab==="overview") body = `
    <div class="card"><h3><i class="ti ti-message"></i>Their message</h3><div class="in">${esc(r.message)}</div></div>
    <div class="card"><h3><i class="ti ti-chart-bar"></i>Why it scored ${t.score}</h3><div class="in">${t.reasons.map(x=>`<div class="sig"><span>${esc(x.text)}</span><span class="pts">+${x.pts}</span></div>`).join("") || `<p>Nothing stood out yet.</p>`}</div></div>
    ${l ? `<div class="card"><h3><i class="ti ti-users-group"></i>Looks like ${esc(l.customer)} a year ago<span class="r">${l.similarity}% match</span></h3><div class="in">
      <p>${money(l.then_spend)}/mo then, ${money(l.now_spend)}/mo now.</p>${l.shared.length?list(l.shared):""}<p style="color:var(--ink-2)">${esc(l.story)}</p></div></div>` : ""}`;
  if (tab==="prep") body = `
    <div class="card"><h3><i class="ti ti-user"></i>The person${by(p.drafted_by)}</h3><div class="in"><p>${esc(p.person.summary)}</p>${list(p.person.priorities)}<p style="color:var(--ink-2)">${esc(p.person.open_with)}</p></div></div>
    <div class="card"><h3><i class="ti ti-id-badge"></i>What a ${esc(p.persona.label.toLowerCase())} cares about</h3><div class="in">${list(p.persona.cares)}<div class="lab">Ask</div>${list(p.persona.ask)}</div></div>
    <div class="card"><h3><i class="ti ti-building"></i>The company</h3><div class="in"><p>${esc(p.company.snapshot)}</p>${p.company.angle?`<p>${esc(p.company.angle)}</p>`:""}
      ${(p.company.behind||[]).length?`<div class="lab">The question behind the question</div>${list(p.company.behind)}`:""}
      <div class="lab">Likely objection</div><p>${esc(p.company.objection)}</p><div class="lab">How to handle it</div><p>${esc(p.company.handle)}</p></div></div>`;
  if (tab==="reply") body = `
    <div class="card"><h3><i class="ti ti-mail"></i>Draft reply${by(t.drafted_by)}</h3><div class="in"><div class="subj">${esc(t.draft_subject)}</div><div class="draft">${esc(t.draft_body)}</div>
    <div style="margin-top:12px"><button class="btn btn-ghost" id="copy"><i class="ti ti-copy"></i>Copy</button></div></div></div>`;
  $("#detail").innerHTML = `
    <div class="p-name">${esc(r.company)}</div>
    <div class="p-sub">${esc(r.name)}${r.role?", "+esc(r.role):""}</div>
    <div class="p-sub">${r.team_size} people on ${esc(r.current_host||"unknown hosting")}, ${money(r.monthly_spend)}/mo</div>
    <div class="next"><span class="tag ${t.route_key}">${esc(t.route)}</span><span>${esc(t.next_step)}</span></div>
    ${i._loading?`<div class="loading">Claude is writing the prep and reply.</div>`:""}
    <div class="ptabs">${[["overview","Overview"],["prep","Call prep"],["reply","Reply"]].map(([k,n])=>`<button class="ptab ${tab===k?"on":""}" data-t="${k}">${n}</button>`).join("")}</div>${body}`;
  document.querySelectorAll(".ptab").forEach(b => b.onclick = () => { tab = b.dataset.t; renderDetail(); });
  const c = $("#copy"); if (c) c.onclick = () => { navigator.clipboard?.writeText(t.draft_subject+"\n\n"+t.draft_body); c.innerHTML = `<i class="ti ti-check"></i>Copied`; };
  if (AGENT && p.drafted_by!=="claude" && !i._loading && !i._tried) runAgent(i);
}

async function runAgent(i){
  i._loading = true; i._tried = true; renderDetail();
  try { const res = await fetch(`/api/arrivals/${i.request.id}/agent`, {method:"POST"}); Object.assign(i, await res.json()); } catch(e) {}
  i._loading = false; if (selected===i.request.id) renderDetail();
}

function render(){ renderNav(); renderRows(); renderDetail(); }
["#q","#f-wl","#f-sp","#f-tl"].forEach(s => $(s).addEventListener("input", () => { renderRows(); renderDetail(); }));
const open = v => $("#scrim").classList.toggle("open", v);
$("#newBtn").onclick = () => open(true);
$("#cancel").onclick = () => open(false);
$("#scrim").onclick = e => { if (e.target.id==="scrim") open(false); };
$("#form").onsubmit = async e => {
  e.preventDefault();
  const res = await fetch("/api/arrivals", {method:"POST", headers:{"content-type":"application/json"}, body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});
  const item = await res.json();
  items.push(item); route = "all"; selected = item.request.id; tab = "overview"; e.target.reset(); open(false); render();
};
render();
</script></body></html>"""


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
