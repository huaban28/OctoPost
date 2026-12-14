"""Pretty single-file HTML dashboard: video x platform publish matrix.

Orbital Command design — dark glass, brand glow, KPI strip, status cells
(published=green Live, filled=blue, planned=amber dashed, failed=red,
processing=cyan pulse), hover lift, click a cell for a detail drawer
with link/time/note. Fully self-contained: no external assets, data is
embedded as JSON at generation time.

    octopost --queue examples/batch-8.json --log examples/publish-log.jsonl dashboard
"""
from __future__ import annotations

import html
import json
from datetime import datetime

from .adapters import ADAPTERS
from .tracking import latest

# Display order: the five live lanes first, then the three to open.
PLATFORM_ORDER = ["bilibili", "instagram", "facebook", "x", "youtube",
                  "xiaohongshu", "douyin", "tiktok"]
BRAND = {
    "bilibili": ("Bilibili", "哔哩哔哩", "#fb7299"),
    "instagram": ("Instagram", "Reels", "#e1306c"),
    "facebook": ("Facebook", "Reels", "#1877f2"),
    "x": ("X", "ForesterXT01", "#e7e9ea"),
    "youtube": ("YouTube", "Shorts", "#ff0033"),
    "xiaohongshu": ("小红书", "Xiaohongshu", "#ff2442"),
    "douyin": ("抖音", "Douyin", "#25f4ee"),
    "tiktok": ("TikTok", "Global", "#69c9d0"),
}
STATUS_LABEL = {"published": "Live", "filled": "Filled", "planned": "Planned",
                "processing": "Processing", "failed": "Failed"}


def build_data(items: list[dict], records: list[dict],
               platforms: list[str] | None = None) -> dict:
    """Matrix payload: every video x platform cell, defaulting to planned."""
    platforms = platforms or [p for p in PLATFORM_ORDER if p in ADAPTERS]
    state = latest(records)
    videos, cells, counts = [], {}, {s: 0 for s in STATUS_LABEL}
    for item in items:
        vid = item.get("id")
        cost = item.get("cost") or {}
        videos.append({"id": vid, "title": item.get("title", vid),
                       "description": item.get("description", ""),
                       "points": cost.get("points"),
                       "seconds": cost.get("usable_seconds")})
        for platform in platforms:
            rec = state.get((vid, platform))
            status = rec["status"] if rec else "planned"
            counts[status] = counts.get(status, 0) + 1
            cells[f"{vid}|{platform}"] = {
                "status": status,
                "timestamp": rec.get("timestamp") if rec else None,
                "url": rec.get("url") if rec else None,
                "views": rec.get("views") if rec else None,
                "likes": rec.get("likes") if rec else None,
                "note": rec.get("note") if rec else None,
            }
    total = len(videos) * len(platforms)
    return {
        "generated": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z"),
        "platforms": [{"name": p, "label": BRAND[p][0], "sub": BRAND[p][1],
                       "color": BRAND[p][2],
                       "mode": ADAPTERS[p].mode,
                       "human_click": ADAPTERS[p].human_click}
                      for p in platforms],
        "videos": videos, "cells": cells, "counts": counts, "total": total,
        "live_pct": round(100 * counts["published"] / total) if total else 0,
        "points": sum(v["points"] or 0 for v in videos),
    }


def render_dashboard(items: list[dict], records: list[dict],
                     platforms: list[str] | None = None) -> str:
    data = build_data(items, records, platforms)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return _TEMPLATE.replace("__DATA__", payload).replace(
        "__GENERATED__", html.escape(data["generated"]))


_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>OctoPost · Orbital Command</title>
<style>
*{box-sizing:border-box;margin:0} :root{--bg:#0F1115;--panel:rgba(255,255,255,.045);
--line:rgba(255,255,255,.09);--text:#f2f4f8;--muted:#9aa3b2;--green:#34d399;
--blue:#60a5fa;--amber:#fbbf24;--red:#f87171;--cyan:#22d3ee;--violet:#a78bfa}
body{background:var(--bg);color:var(--text);min-height:100vh;padding:28px clamp(14px,4vw,44px) 60px;
font:15px/1.5 -apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;overflow-x:hidden}
body::before,body::after{content:"";position:fixed;border-radius:50%;filter:blur(110px);z-index:-1;opacity:.5}
body::before{width:560px;height:560px;background:#312e81;top:-220px;right:-120px}
body::after{width:480px;height:480px;background:#831843;bottom:-240px;left:-140px;opacity:.35}
.grid-bg{position:fixed;inset:0;z-index:-1;background:
linear-gradient(rgba(255,255,255,.025) 1px,transparent 1px),
linear-gradient(90deg,rgba(255,255,255,.025) 1px,transparent 1px);background-size:44px 44px;
mask-image:radial-gradient(ellipse 90% 70% at 50% 0%,#000 30%,transparent 100%)}
header{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-end;justify-content:space-between;margin-bottom:22px}
.brand{display:flex;gap:16px;align-items:center}
.octo{font-size:44px;filter:drop-shadow(0 0 18px rgba(167,139,250,.75))}
h1{font-size:clamp(26px,4vw,38px);letter-spacing:.5px;background:linear-gradient(92deg,#fff,#c4b5fd 55%,#f9a8d4);
-webkit-background-clip:text;background-clip:text;color:transparent}
.sub{color:var(--muted);font-size:13.5px}.sub b{color:#d6dae3}
.live-dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--green);
box-shadow:0 0 10px var(--green);animation:pulse 1.8s infinite;vertical-align:1px}
@keyframes pulse{50%{opacity:.35}}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin-bottom:18px}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:16px 18px;
backdrop-filter:blur(14px);box-shadow:0 12px 32px rgba(0,0,0,.35);transition:transform .25s,border-color .25s}
.kpi:hover{transform:translateY(-3px);border-color:rgba(255,255,255,.22)}
.kpi .n{font-size:30px;font-weight:750;line-height:1.1}.kpi .l{color:var(--muted);font-size:12.5px;margin-top:3px}
.kpi .bar{height:6px;border-radius:99px;background:rgba(255,255,255,.08);margin-top:10px;overflow:hidden}
.kpi .bar i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,var(--green),var(--cyan));
box-shadow:0 0 12px rgba(52,211,153,.7);transition:width 1s cubic-bezier(.2,.8,.2,1)}
.toolbar{display:flex;flex-wrap:wrap;gap:9px;align-items:center;margin:4px 0 14px}
.chip{cursor:pointer;border:1px solid var(--line);background:var(--panel);color:var(--muted);
padding:6px 14px;border-radius:99px;font-size:13px;backdrop-filter:blur(10px);transition:.2s}
.chip:hover{color:#fff;transform:translateY(-1px)} .chip.on{color:#0F1115;background:#e8eaf2;font-weight:650}
.legend{margin-left:auto;display:flex;gap:14px;flex-wrap:wrap;color:var(--muted);font-size:12.5px}
.legend i{width:10px;height:10px;border-radius:3px;display:inline-block;margin-right:5px;vertical-align:-1px}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:20px;background:var(--panel);
backdrop-filter:blur(16px);box-shadow:0 24px 60px rgba(0,0,0,.45)}
table{border-collapse:separate;border-spacing:0;width:100%;min-width:1080px}
th,td{padding:12px 10px;border-bottom:1px solid rgba(255,255,255,.055);text-align:center;vertical-align:middle}
thead th{position:sticky;top:0;background:rgba(18,20,27,.92);backdrop-filter:blur(12px);z-index:2;padding:16px 8px}
th .dot{width:11px;height:11px;border-radius:50%;display:inline-block;margin-right:7px;box-shadow:0 0 12px currentColor}
th .pname{font-weight:700;font-size:14.5px} th .psub{display:block;color:var(--muted);font-weight:400;font-size:11.5px;margin-top:2px}
th .pmode{display:inline-block;margin-top:6px;font-size:10.5px;color:var(--muted);border:1px solid var(--line);
padding:1px 8px;border-radius:99px}
td.video,th.video{text-align:left;position:sticky;left:0;z-index:1;min-width:270px;max-width:320px;
background:rgba(18,20,27,.94);backdrop-filter:blur(12px)}
tbody tr{transition:background .2s} tbody tr:hover{background:rgba(255,255,255,.028)}
.vtitle{font-weight:650;font-size:14.5px;line-height:1.35}
.vmeta{color:var(--muted);font-size:12px;margin-top:3px}
.vprog{height:5px;border-radius:99px;background:rgba(255,255,255,.08);margin-top:9px;overflow:hidden}
.vprog i{display:block;height:100%;background:linear-gradient(90deg,var(--violet),#f472b6);border-radius:99px}
.cell{cursor:pointer;width:100%;min-width:104px;border-radius:14px;padding:11px 6px 9px;font:inherit;
border:1px solid;background:transparent;color:var(--text);transition:transform .18s,box-shadow .18s,filter .18s}
.cell:hover,.cell:focus-visible{transform:translateY(-3px) scale(1.03);filter:brightness(1.18);outline:none}
.cell .st{font-weight:700;font-size:13px;display:block}.cell .tm{color:var(--muted);font-size:11px;display:block;margin-top:2px}
.cell.published{border-color:rgba(52,211,153,.55);background:linear-gradient(160deg,rgba(52,211,153,.20),rgba(52,211,153,.05));
box-shadow:0 6px 22px rgba(52,211,153,.16)} .cell.published .st{color:var(--green)}
.cell.filled{border-color:rgba(96,165,250,.55);background:linear-gradient(160deg,rgba(96,165,250,.20),rgba(96,165,250,.05))}
.cell.filled .st{color:var(--blue)}
.cell.processing{border-color:rgba(34,211,238,.55);background:linear-gradient(160deg,rgba(34,211,238,.18),rgba(34,211,238,.04))}
.cell.processing .st{color:var(--cyan);animation:pulse 1.6s infinite}
.cell.planned{border:1px dashed rgba(251,191,36,.45);background:rgba(251,191,36,.045)}
.cell.planned .st{color:var(--amber);font-weight:600}
.cell.failed{border-color:rgba(248,113,113,.6);background:linear-gradient(160deg,rgba(248,113,113,.20),rgba(248,113,113,.05))}
.cell.failed .st{color:var(--red)}
.cell.dim{opacity:.16;filter:grayscale(.6)} .cell.dim:hover{opacity:.55}
footer{color:var(--muted);font-size:12.5px;margin-top:16px;text-align:center}
.scrim{position:fixed;inset:0;background:rgba(4,5,9,.55);backdrop-filter:blur(3px);opacity:0;pointer-events:none;transition:.25s;z-index:9}
.scrim.open{opacity:1;pointer-events:auto}
.drawer{position:fixed;top:0;right:0;height:100dvh;width:min(400px,92vw);z-index:10;padding:26px 24px;overflow-y:auto;
background:rgba(20,22,31,.88);backdrop-filter:blur(22px);border-left:1px solid var(--line);
box-shadow:-30px 0 70px rgba(0,0,0,.55);transform:translateX(105%);transition:transform .34s cubic-bezier(.2,.85,.25,1)}
.drawer.open{transform:none}
.drawer .x{position:absolute;top:16px;right:16px;width:34px;height:34px;border-radius:50%;cursor:pointer;
border:1px solid var(--line);background:var(--panel);color:var(--text);font-size:16px}
.drawer .x:hover{background:rgba(255,255,255,.14)}
.badge{display:inline-block;padding:3px 12px;border-radius:99px;font-size:12px;font-weight:700;border:1px solid}
.badge.published{color:var(--green);border-color:rgba(52,211,153,.5);background:rgba(52,211,153,.12)}
.badge.filled{color:var(--blue);border-color:rgba(96,165,250,.5);background:rgba(96,165,250,.12)}
.badge.processing{color:var(--cyan);border-color:rgba(34,211,238,.5);background:rgba(34,211,238,.1)}
.badge.planned{color:var(--amber);border-color:rgba(251,191,36,.5);background:rgba(251,191,36,.08)}
.badge.failed{color:var(--red);border-color:rgba(248,113,113,.5);background:rgba(248,113,113,.12)}
.drawer h2{font-size:21px;line-height:1.4;margin:14px 36px 6px 0}
.drawer .plat{color:var(--muted);font-size:13.5px;margin-bottom:20px}
.kv{display:grid;grid-template-columns:92px 1fr;gap:10px 14px;font-size:14px;margin-bottom:22px}
.kv dt{color:var(--muted)} .kv dd{word-break:break-all}
.open-btn{display:block;text-align:center;text-decoration:none;font-weight:700;color:#08130d;
background:linear-gradient(92deg,var(--green),var(--cyan));padding:13px;border-radius:14px;
box-shadow:0 10px 28px rgba(52,211,153,.35);transition:transform .2s}
.open-btn:hover{transform:translateY(-2px)}
.no-link{color:var(--muted);font-size:13.5px;border:1px dashed var(--line);border-radius:14px;padding:13px;text-align:center}
@media(max-width:640px){body{padding:18px 10px 44px}.legend{margin-left:0}}
</style></head><body>
<div class="grid-bg"></div>
<header>
  <div class="brand"><div class="octo">🐙</div><div>
    <h1>OctoPost Orbital Command</h1>
    <div class="sub">一条视频，八个平台 · 中文 + 海外双栖 &nbsp;·&nbsp; <span class="live-dot"></span> <b id="gen"></b></div>
  </div></div>
  <div class="sub" id="headline"></div>
</header>
<section class="kpis" id="kpis"></section>
<div class="toolbar" id="filters"></div>
<div class="wrap"><table id="matrix"></table></div>
<footer>花钱生成的视频，不要浪费 · 国内平台只填表、人点发布 · AI 声明每平台必勾 · OctoPost</footer>
<div class="scrim" id="scrim"></div>
<aside class="drawer" id="drawer" aria-hidden="true"></aside>
<script>
const D=__DATA__, LABEL={published:"● Live",filled:"✎ Filled",planned:"○ Planned",
processing:"◐ Processing",failed:"✗ Failed"};
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=t=>t?new Date(t).toLocaleString("zh-CN",{month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit",hour12:false}):"—";
document.getElementById("gen").textContent="更新于 "+D.generated;
document.getElementById("headline").innerHTML=
 `<b>${D.counts.published}</b> 已上线 · <b>${D.total-D.counts.published}</b> 待分发 · 共 ${D.total} 个投放位`;
const kpis=[
 ["🎬",D.videos.length,"条视频 Films",""],
 ["🐙",D.platforms.length,"个平台 Platforms",""],
 ["🟢",D.counts.published+" / "+D.total,"已上线 Live",`<div class="bar"><i style="width:${D.live_pct}%"></i></div>`],
 ["📈",D.live_pct+"%","分发完成度 Coverage",""],
 ["✎",D.counts.filled+D.counts.processing,"已填表 / 处理中",""],
 ["🪙",D.points.toLocaleString(),"生成积分 Points",""]];
document.getElementById("kpis").innerHTML=kpis.map(([e,n,l,x])=>
 `<div class="kpi"><div class="n">${e} ${n}</div><div class="l">${l}</div>${x}</div>`).join("");
let filter="all";
const filters=[["all","全部 All"],["published","🟢 Live"],["filled","✎ Filled"],
 ["processing","◐ Processing"],["planned","○ Planned"],["failed","✗ Failed"]];
const fbar=document.getElementById("filters");
fbar.innerHTML=filters.map(([k,l])=>`<button class="chip${k==="all"?" on":""}" data-f="${k}">${l}</button>`).join("")
 +`<span class="legend">${Object.entries(LABEL).map(([k,l])=>
   `<span><i style="background:var(--${{published:"green",filled:"blue",planned:"amber",processing:"cyan",failed:"red"}[k]})"></i>${l}</span>`).join("")}</span>`;
fbar.addEventListener("click",e=>{const b=e.target.closest("[data-f]");if(!b)return;
 filter=b.dataset.f;document.querySelectorAll(".chip").forEach(c=>c.classList.toggle("on",c===b));applyFilter();});
function applyFilter(){document.querySelectorAll(".cell").forEach(c=>
 c.classList.toggle("dim",filter!=="all"&&c.dataset.status!==filter));}
const head=`<thead><tr><th class="video">视频 Video</th>${D.platforms.map(p=>
 `<th><span class="dot" style="background:${p.color};color:${p.color}"></span><span class="pname">${esc(p.label)}</span>
  <span class="psub">${esc(p.sub)}</span><span class="pmode">${p.human_click?"只填表 · 人点发布":esc(p.mode)}</span></th>`).join("")}</tr></thead>`;
const rows=D.videos.map(v=>{
 const live=D.platforms.filter(p=>D.cells[v.id+"|"+p.name].status==="published").length;
 const cells=D.platforms.map(p=>{const c=D.cells[v.id+"|"+p.name];
  return `<td><button class="cell ${c.status}" data-v="${esc(v.id)}" data-p="${p.name}" data-status="${c.status}"
   title="${esc(v.title)} · ${esc(p.label)}"><span class="st">${LABEL[c.status]}</span>
   <span class="tm">${c.timestamp?fmt(c.timestamp):"待排期"}</span></button></td>`;}).join("");
 return `<tr><td class="video"><div class="vtitle">${esc(v.title)}</div>
  <div class="vmeta">${esc(v.id)}${v.seconds?" · "+v.seconds+"s":""}${v.points?" · "+v.points+" pts":""} · ${live}/${D.platforms.length} live</div>
  <div class="vprog"><i style="width:${100*live/D.platforms.length}%"></i></div></td>${cells}</tr>`;}).join("");
document.getElementById("matrix").innerHTML=head+"<tbody>"+rows+"</tbody>";
const drawer=document.getElementById("drawer"),scrim=document.getElementById("scrim");
function closeDrawer(){drawer.classList.remove("open");scrim.classList.remove("open");drawer.setAttribute("aria-hidden","true");}
scrim.onclick=closeDrawer;addEventListener("keydown",e=>e.key==="Escape"&&closeDrawer());
document.getElementById("matrix").addEventListener("click",e=>{
 const b=e.target.closest(".cell");if(!b)return;
 const v=D.videos.find(x=>x.id===b.dataset.v),p=D.platforms.find(x=>x.name===b.dataset.p),
 c=D.cells[v.id+"|"+p.name];
 drawer.innerHTML=`<button class="x" onclick="document.getElementById('scrim').click()">✕</button>
  <span class="badge ${c.status}">${LABEL[c.status]}</span>
  <h2>${esc(v.title)}</h2>
  <div class="plat"><span style="color:${p.color}">●</span> ${esc(p.label)} · ${esc(p.sub)} · ${p.human_click?"只填表，人点发布":esc(p.mode)}</div>
  <dl class="kv">
   <dt>视频 ID</dt><dd>${esc(v.id)}</dd>
   <dt>状态</dt><dd>${LABEL[c.status]}</dd>
   <dt>时间</dt><dd>${c.timestamp?esc(new Date(c.timestamp).toLocaleString("zh-CN",{hour12:false})):"待排期（间隔发布，防限速）"}</dd>
   ${c.views!=null?`<dt>播放</dt><dd>${c.views.toLocaleString()}</dd>`:""}
   ${c.likes!=null?`<dt>点赞</dt><dd>${c.likes.toLocaleString()}</dd>`:""}
   ${v.points?`<dt>生成成本</dt><dd>${v.points} pts${v.seconds?" · "+v.seconds+"s 可用":""}</dd>`:""}
   ${c.note?`<dt>备注</dt><dd>${esc(c.note)}</dd>`:""}
   ${v.description?`<dt>简介</dt><dd>${esc(v.description)}</dd>`:""}
  </dl>
  ${c.url?`<a class="open-btn" href="${esc(c.url)}" target="_blank" rel="noopener">打开原帖 ↗</a>`
        :`<div class="no-link">${c.status==="planned"?"尚未发布 — 已在分发队列中":"暂无链接（处理中或未记录）"}</div>`}`;
 drawer.classList.add("open");scrim.classList.add("open");drawer.setAttribute("aria-hidden","false");});
</script></body></html>
"""
