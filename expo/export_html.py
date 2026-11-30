from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path

from .models import Event

TEMPLATE = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>국내 박람회 일정</title>
<style>
  :root {
    --bg: #f6f7f9; --card: #ffffff; --text: #1d2330; --muted: #667085; --line: #e4e7ec;
    --accent: #1f4e78; --accent-soft: #e8eff6; --on: #b54708; --on-soft: #fef0c7;
    --new: #067647; --new-soft: #dcfae6; --sun: #d92d20; --sat: #1570ef; --dim: #f0f2f5;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #12151b; --card: #1b1f27; --text: #e6e8ec; --muted: #98a2b3; --line: #2c323d;
      --accent: #8fb8e0; --accent-soft: #1f2a37; --on: #fdb022; --on-soft: #3a2a0c;
      --new: #47cd89; --new-soft: #0f2d1e; --sun: #f97066; --sat: #53b1fd; --dim: #161a21;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--text);
         font: 15px/1.5 "Pretendard", "Malgun Gothic", "Apple SD Gothic Neo", sans-serif; }
  button { font: inherit; color: inherit; }
  .wrap { max-width: 1180px; margin: 0 auto; padding: 28px 20px 60px; }
  header h1 { margin: 0 0 4px; font-size: 24px; letter-spacing: -0.02em; }
  header .meta { color: var(--muted); font-size: 13px; }
  .stats { display: flex; gap: 10px; flex-wrap: wrap; margin: 18px 0; }
  .stat { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 10px 14px; min-width: 110px; }
  .stat b { display: block; font-size: 20px; font-variant-numeric: tabular-nums; }
  .stat span { color: var(--muted); font-size: 12px; }
  .controls { position: sticky; top: 0; z-index: 5; background: var(--bg); padding: 10px 0 12px;
              border-bottom: 1px solid var(--line); margin-bottom: 14px; }
  .row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  .row + .row { margin-top: 8px; }
  input[type=search] { flex: 1 1 260px; padding: 9px 12px; border-radius: 8px; border: 1px solid var(--line);
                       background: var(--card); color: var(--text); font: inherit; }
  .seg { display: inline-flex; border: 1px solid var(--line); border-radius: 8px; overflow: hidden; }
  .seg button { border: 0; background: var(--card); padding: 8px 14px; cursor: pointer; }
  .seg button[aria-pressed=true] { background: var(--accent); color: var(--bg); font-weight: 600; }
  .chip { border: 1px solid var(--line); background: var(--card); border-radius: 999px;
          padding: 5px 12px; font-size: 13px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; }
  .chip[aria-pressed=true] { background: var(--accent); border-color: var(--accent); color: var(--bg); }
  .chip .n { color: var(--muted); font-size: 12px; }
  .chip[aria-pressed=true] .n { color: inherit; opacity: .8; }
  .dot { width: 9px; height: 9px; border-radius: 50%; background: var(--c); flex: none; }
  .row > .lbl { font-size: 12px; color: var(--muted); width: 40px; flex: none; align-self: center; }
  .row > .row { flex: 1; margin: 0; }
  .chip.cat { padding: 4px 10px; font-size: 12px; }
  .tag { font-size: 11px; padding: 1px 7px; border-radius: 999px; border: 1px solid var(--line); color: var(--muted);
         margin-left: 6px; white-space: nowrap; font-weight: 400; vertical-align: 1px; }
  .catsec { margin-bottom: 8px; }
  .catsec > summary { list-style: none; cursor: pointer; display: flex; align-items: baseline; gap: 8px;
                      padding: 14px 4px 8px; border-bottom: 1px solid var(--line); margin-bottom: 8px; }
  .catsec > summary::-webkit-details-marker { display: none; }
  .catsec > summary::before { content: "▸"; color: var(--muted); transition: transform .15s; }
  .catsec[open] > summary::before { transform: rotate(90deg); }
  .catsec > summary b { font-size: 17px; }
  .catsec > summary span { color: var(--muted); font-size: 13px; }

  /* ---------- 캘린더 ---------- */
  .calnav { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; }
  .calnav h2 { margin: 0 8px; font-size: 20px; min-width: 150px; text-align: center; font-variant-numeric: tabular-nums; }
  .calnav .cnt { color: var(--muted); font-size: 13px; margin-left: auto; }
  .navbtn { border: 1px solid var(--line); background: var(--card); border-radius: 8px; padding: 6px 12px; cursor: pointer; }
  .navbtn:disabled { opacity: .35; cursor: default; }
  .cal { background: var(--card); border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
  .dow { display: grid; grid-template-columns: repeat(7, 1fr); border-bottom: 1px solid var(--line);
         font-size: 12px; color: var(--muted); text-align: center; }
  .dow div { padding: 7px 0; }
  .dow div:first-child { color: var(--sun); } .dow div:last-child { color: var(--sat); }
  .week { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); row-gap: 3px; min-height: 108px;
          border-bottom: 1px solid var(--line); padding-bottom: 4px; }
  .week:last-child { border-bottom: 0; }
  .day { grid-row: 1 / -1; border-right: 1px solid var(--line); cursor: pointer; padding: 4px 6px; }
  .day:nth-child(7) { border-right: 0; }
  .day:hover { background: var(--accent-soft); }
  .day.out { background: var(--dim); }
  .day.out .num { opacity: .45; }
  .day.sel { box-shadow: inset 0 0 0 2px var(--accent); }
  .num { font-size: 13px; font-variant-numeric: tabular-nums; display: inline-block; min-width: 22px; height: 22px;
         line-height: 22px; text-align: center; border-radius: 11px; }
  .day.sun .num { color: var(--sun); } .day.sat .num { color: var(--sat); }
  .day.today .num { background: var(--accent); color: var(--bg); font-weight: 700; }
  .bar { position: relative; z-index: 1; margin: 0 3px; height: 21px; line-height: 21px; padding: 0 6px;
         font-size: 12px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; text-decoration: none;
         color: var(--text); border-radius: 4px; border-left: 3px solid var(--c);
         background: color-mix(in srgb, var(--c) 18%, var(--card)); }
  .bar:hover { background: color-mix(in srgb, var(--c) 32%, var(--card)); }
  .bar.cl { border-left-width: 0; border-top-left-radius: 0; border-bottom-left-radius: 0; margin-left: 0; padding-left: 9px; }
  .bar.cr { border-top-right-radius: 0; border-bottom-right-radius: 0; margin-right: 0; }
  .bar.isnew::after { content: "N"; font-size: 10px; font-weight: 700; color: var(--new); margin-left: 4px; }
  .more { position: relative; z-index: 1; border: 0; background: none; color: var(--muted); font-size: 12px;
          text-align: left; padding: 0 8px; cursor: pointer; }
  .more:hover { color: var(--accent); text-decoration: underline; }
  .daypanel { margin-top: 18px; }
  .daypanel h3 { font-size: 16px; margin: 0 0 8px; }
  .daypanel h3 span { color: var(--muted); font-weight: 400; font-size: 14px; margin-left: 6px; }

  /* ---------- 목록 ---------- */
  h2.month { font-size: 15px; margin: 26px 0 8px; color: var(--muted); font-weight: 600; }
  h2.month b { color: var(--text); font-size: 17px; margin-right: 6px; }
  .ev { display: grid; grid-template-columns: 118px 1fr auto; gap: 14px; align-items: center;
        background: var(--card); border: 1px solid var(--line); border-left: 3px solid var(--c);
        border-radius: 10px; padding: 12px 16px; margin-bottom: 6px; }
  .ev .when { font-variant-numeric: tabular-nums; font-size: 13px; color: var(--muted); }
  .ev .when b { display: block; color: var(--text); font-size: 15px; }
  .ev .name { font-weight: 600; }
  .ev .name a { color: inherit; text-decoration: none; }
  .ev .name a:hover { text-decoration: underline; }
  .ev .where { color: var(--muted); font-size: 13px; margin-top: 2px; }
  .badges { display: flex; gap: 6px; }
  .badge { font-size: 12px; padding: 2px 8px; border-radius: 6px; white-space: nowrap; background: var(--accent-soft); color: var(--accent); }
  .badge.on { background: var(--on-soft); color: var(--on); font-weight: 600; }
  .badge.new { background: var(--new-soft); color: var(--new); font-weight: 600; }
  .empty { text-align: center; color: var(--muted); padding: 30px 0; }
  footer { margin-top: 30px; color: var(--muted); font-size: 12px; }
  footer li { margin: 2px 0; }
  @media (max-width: 700px) {
    .ev { grid-template-columns: 1fr; gap: 4px; }
    .badges { order: -1; }
    .bar { font-size: 10px; padding: 0 3px; }
    .week { min-height: 84px; }
    .calnav h2 { font-size: 17px; min-width: 0; }
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>국내 박람회 일정</h1>
    <div class="meta">마지막 갱신 __UPDATED__ · 오늘부터 12개월 · 전시장 공식 홈페이지 기준</div>
  </header>
  <div class="stats" id="stats"></div>
  <div class="controls">
    <div class="row">
      <div class="seg" role="group" aria-label="보기 방식">
        <button id="vCal" aria-pressed="true">캘린더</button><button id="vList" aria-pressed="false">목록</button><button id="vCat" aria-pressed="false">분야별</button>
      </div>
      <input type="search" id="q" placeholder="박람회명·장소 검색 (예: 드론, 웨딩, 반도체)">
      <button class="chip" id="onlyOn" aria-pressed="false">진행중</button>
      <button class="chip" id="onlyNew" aria-pressed="false">신규</button>
    </div>
    <div class="row"><span class="lbl">분야</span><div class="row" id="cats"></div></div>
    <div class="row"><span class="lbl">전시장</span><div class="row" id="venues"></div></div>
  </div>
  <main id="main"></main>
  <footer>
    <div>수집 현황</div>
    <ul id="status"></ul>
    <div>킨텍스·벡스코 등 일부 전시장은 약 1개월 앞 일정만 공개하므로, 매주 자동 갱신할 때마다 새 일정이 추가됩니다.</div>
  </footer>
</div>
<script>
const DATA = __DATA__;
const TODAY = "__TODAY__";
const WEEK = "일월화수목금토";
const MAX_LANES = 5;
const PALETTE = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ec4899", "#06b6d4", "#ef4444", "#64748b"];
const VENUES = [...new Set(DATA.events.map(e => e.venue))].sort();
const colorOf = v => PALETTE[VENUES.indexOf(v) % PALETTE.length];
const $ = s => document.querySelector(s);
const state = { view: "cal", q: "", venues: new Set(), cats: new Set(), on: false, nw: false,
                month: TODAY.slice(0, 7), sel: TODAY };

const d = s => { const [y, m, dd] = s.split("-").map(Number); return new Date(y, m - 1, dd); };
const iso = x => `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, "0")}-${String(x.getDate()).padStart(2, "0")}`;
const addDays = (x, n) => { const y = new Date(x); y.setDate(y.getDate() + n); return y; };
const days = (a, b) => Math.round((d(b) - d(a)) / 86400000);
const md = s => { const x = d(s); return `${x.getMonth() + 1}.${x.getDate()}(${WEEK[x.getDay()]})`; };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const ongoing = e => e.start <= TODAY && TODAY <= e.end;
const shiftMonth = (ym, n) => { const [y, m] = ym.split("-").map(Number); return iso(new Date(y, m - 1 + n, 1)).slice(0, 7); };
const MIN_MONTH = TODAY.slice(0, 7);
const MAX_MONTH = DATA.events.reduce((mx, e) => e.start.slice(0, 7) > mx ? e.start.slice(0, 7) : mx, MIN_MONTH);

function filtered() {
  const q = state.q.trim().toLowerCase();
  return DATA.events.filter(e =>
    (!state.venues.size || state.venues.has(e.venue)) &&
    (!state.cats.size || e.tags.some(t => state.cats.has(t))) &&
    (!state.on || ongoing(e)) && (!state.nw || e.isNew) &&
    (!q || `${e.name} ${e.venue} ${e.region} ${e.hall} ${e.category} ${e.tags.join(" ")}`.toLowerCase().includes(q)));
}

function card(e) {
  const span = days(e.start, e.end) + 1;
  const badge = ongoing(e) ? `<span class="badge on">진행중</span>`
              : e.end < TODAY ? "" : `<span class="badge">D-${days(TODAY, e.start)}</span>`;
  const name = e.url ? `<a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.name)}</a>` : esc(e.name);
  const where = [e.venue + " (" + e.region + ")", e.hall, e.category].filter(Boolean).map(esc).join(" · ");
  return `<div class="ev" style="--c:${colorOf(e.venue)}">
    <div class="when"><b>${md(e.start)}</b>${span > 1 ? "~ " + md(e.end) : "하루"}</div>
    <div><div class="name">${name}${e.tags.filter(t => t !== "기타").map(t => `<span class="tag">${esc(t)}</span>`).join("")}</div><div class="where">${where}</div></div>
    <div class="badges">${e.isNew ? '<span class="badge new">신규</span>' : ""}${badge}</div>
  </div>`;
}

function renderStats() {
  const thisMonth = TODAY.slice(0, 7);
  const items = [
    [DATA.events.length, "전체 일정"],
    [DATA.events.filter(ongoing).length, "진행중"],
    [DATA.events.filter(e => e.start.slice(0, 7) === thisMonth).length, "이번 달 시작"],
    [DATA.events.filter(e => e.isNew).length, "신규 (지난 실행 이후)"],
  ];
  $("#stats").innerHTML = items.map(([n, l]) => `<div class="stat"><b>${n}</b><span>${l}</span></div>`).join("");
}

function renderVenues() {
  const cnt = {};
  DATA.events.forEach(e => cnt[e.venue] = (cnt[e.venue] || 0) + 1);
  $("#venues").innerHTML = Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a]).map(v =>
    `<button class="chip" data-v="${esc(v)}" aria-pressed="${state.venues.has(v)}"><i class="dot" style="--c:${colorOf(v)}"></i>${esc(v)}<span class="n">${cnt[v]}</span></button>`
  ).join("");
  $("#venues").querySelectorAll(".chip").forEach(b => b.onclick = () => {
    const v = b.dataset.v;
    state.venues.has(v) ? state.venues.delete(v) : state.venues.add(v);
    b.setAttribute("aria-pressed", state.venues.has(v));
    render();
  });
}

function renderCats() {
  const cnt = {};
  DATA.events.forEach(e => e.tags.forEach(t => cnt[t] = (cnt[t] || 0) + 1));
  $("#cats").innerHTML = DATA.cats.filter(c => cnt[c]).map(c =>
    `<button class="chip cat" data-c="${esc(c)}" aria-pressed="${state.cats.has(c)}">${esc(c)}<span class="n">${cnt[c]}</span></button>`
  ).join("");
  $("#cats").querySelectorAll(".chip").forEach(b => b.onclick = () => {
    const c = b.dataset.c;
    state.cats.has(c) ? state.cats.delete(c) : state.cats.add(c);
    b.setAttribute("aria-pressed", state.cats.has(c));
    render();
  });
}

function renderByCat(rows) {
  if (!rows.length) return `<div class="empty">조건에 맞는 일정이 없습니다.</div>`;
  const cats = state.cats.size ? DATA.cats.filter(c => state.cats.has(c)) : DATA.cats;
  return cats.map(c => {
    const evs = rows.filter(e => e.tags.includes(c));
    if (!evs.length) return "";
    const on = evs.filter(ongoing).length;
    return `<details class="catsec" open><summary><b>${esc(c)}</b><span>${evs.length}건${on ? ` · 진행중 ${on}` : ""}</span></summary>
      ${evs.map(card).join("")}</details>`;
  }).join("");
}

function renderList(rows) {
  if (!rows.length) return `<div class="empty">조건에 맞는 일정이 없습니다.</div>`;
  let html = "", cur = "";
  for (const e of rows) {
    const m = e.start.slice(0, 7);
    if (m !== cur) {
      cur = m;
      const n = rows.filter(r => r.start.slice(0, 7) === m).length;
      html += `<h2 class="month"><b>${m.slice(0, 4)}년 ${+m.slice(5)}월</b>${n}건</h2>`;
    }
    html += card(e);
  }
  return html;
}

function renderCal(rows) {
  const [y, m] = state.month.split("-").map(Number);
  const first = new Date(y, m - 1, 1), last = new Date(y, m, 0);
  const gridStart = addDays(first, -first.getDay()), gridEnd = addDays(last, 6 - last.getDay());
  const monthCnt = rows.filter(e => e.start.slice(0, 7) === state.month).length;

  let html = `<div class="calnav">
    <button class="navbtn" data-nav="-1" ${state.month <= MIN_MONTH ? "disabled" : ""} aria-label="이전 달">◀</button>
    <h2>${y}년 ${m}월</h2>
    <button class="navbtn" data-nav="1" ${state.month >= MAX_MONTH ? "disabled" : ""} aria-label="다음 달">▶</button>
    <button class="navbtn" data-nav="0">오늘</button>
    <span class="cnt">이번 달 시작 ${monthCnt}건</span>
  </div><div class="cal"><div class="dow">${[...WEEK].map(w => `<div>${w}</div>`).join("")}</div>`;

  for (let ws = gridStart; ws <= gridEnd; ws = addDays(ws, 7)) {
    const wsI = iso(ws), weI = iso(addDays(ws, 6));
    const evs = rows.filter(e => e.start <= weI && e.end >= wsI)
      .sort((a, b) => a.start.localeCompare(b.start) || days(b.start, b.end) - days(a.start, a.end));
    const laneEnd = [], placed = [];
    for (const e of evs) {
      const c0 = Math.max(0, days(wsI, e.start)), c1 = Math.min(6, days(wsI, e.end));
      let lane = laneEnd.findIndex(end => end < c0);
      if (lane < 0) { lane = laneEnd.length; laneEnd.push(c1); } else laneEnd[lane] = c1;
      placed.push({ e, c0, c1, lane });
    }
    const shown = Math.min(laneEnd.length, MAX_LANES);
    html += `<div class="week" style="grid-template-rows: 26px repeat(${shown}, 21px) minmax(18px, 1fr)">`;
    for (let i = 0; i < 7; i++) {
      const dt = addDays(ws, i), di = iso(dt);
      const cls = ["day", dt.getMonth() !== m - 1 && "out", i === 0 && "sun", i === 6 && "sat",
                   di === TODAY && "today", di === state.sel && "sel"].filter(Boolean).join(" ");
      html += `<div class="${cls}" data-d="${di}" style="grid-column:${i + 1}"><span class="num">${dt.getDate()}</span></div>`;
    }
    for (const p of placed) {
      if (p.lane >= MAX_LANES) continue;
      const e = p.e, cls = ["bar", e.start < wsI && "cl", e.end > weI && "cr", e.isNew && "isnew"].filter(Boolean).join(" ");
      const tip = `${e.name}\n${md(e.start)} ~ ${md(e.end)}\n${e.venue} ${e.hall || ""}`;
      const attrs = e.url ? `href="${esc(e.url)}" target="_blank" rel="noopener"` : `href="#" data-d="${e.start}"`;
      html += `<a class="${cls}" ${attrs} title="${esc(tip)}" style="grid-column:${p.c0 + 1}/${p.c1 + 2};grid-row:${p.lane + 2};--c:${colorOf(e.venue)}">${esc(e.name)}</a>`;
    }
    for (let i = 0; i < 7; i++) {
      const hidden = placed.filter(p => p.lane >= MAX_LANES && p.c0 <= i && i <= p.c1).length;
      if (hidden) html += `<button class="more" data-d="${iso(addDays(ws, i))}" style="grid-column:${i + 1};grid-row:${shown + 2}">+${hidden}개 더</button>`;
    }
    html += `</div>`;
  }
  html += `</div>`;

  const sel = state.sel, selRows = rows.filter(e => e.start <= sel && sel <= e.end);
  const sd = d(sel);
  html += `<section class="daypanel"><h3>${sd.getMonth() + 1}월 ${sd.getDate()}일 (${WEEK[sd.getDay()]})<span>${selRows.length}건</span></h3>
    ${selRows.length ? selRows.map(card).join("") : `<div class="empty">이 날 열리는 박람회가 없습니다.</div>`}</section>`;
  return html;
}

function render() {
  const rows = filtered();
  $("#main").innerHTML = state.view === "cal" ? renderCal(rows)
                       : state.view === "cat" ? renderByCat(rows) : renderList(rows);
}

$("#main").addEventListener("click", ev => {
  const nav = ev.target.closest("[data-nav]");
  if (nav) {
    const n = +nav.dataset.nav;
    state.month = n === 0 ? MIN_MONTH : shiftMonth(state.month, n);
    state.sel = state.month === TODAY.slice(0, 7) ? TODAY : state.month + "-01";
    render(); return;
  }
  const t = ev.target.closest(".day, .more, .bar[data-d]");
  if (t) {
    if (t.matches(".bar")) ev.preventDefault();
    state.sel = t.dataset.d; render();
    if (!t.matches(".day")) $(".daypanel").scrollIntoView({ behavior: "smooth", block: "start" });
  }
});
const VIEWS = [["#vCal", "cal"], ["#vList", "list"], ["#vCat", "cat"]];
function setView(view) {
  state.view = view;
  for (const [i, v] of VIEWS) $(i).setAttribute("aria-pressed", v === view);
  history.replaceState(null, "", "#" + view);
}
for (const [id, view] of VIEWS) $(id).onclick = () => { setView(view); render(); };
const initView = location.hash.slice(1);
if (VIEWS.some(([, v]) => v === initView)) setView(initView);
$("#q").oninput = e => { state.q = e.target.value; render(); };
for (const [id, key] of [["#onlyOn", "on"], ["#onlyNew", "nw"]]) {
  $(id).onclick = ev => { state[key] = !state[key]; ev.currentTarget.setAttribute("aria-pressed", state[key]); render(); };
}
$("#status").innerHTML = Object.entries(DATA.status).map(([k, v]) => `<li>${esc(k)}: ${esc(v)}</li>`).join("");
renderStats(); renderCats(); renderVenues(); render();
</script>
</body>
</html>
"""


FIELDS = ("name", "start", "end", "venue", "region", "hall", "category", "url", "isNew", "tags")


def rows_for(events: list[Event], new: list[Event]) -> list[dict]:
    """화면 표시용 행 목록 (HTML·앱 JSON 공용)."""
    new_keys = {e.key() for e in new}
    rows = []
    for e in events:
        d = e.to_dict()
        d["isNew"] = e.key() in new_keys
        rows.append({k: d[k] for k in FIELDS})
    return rows


def write(events: list[Event], new: list[Event], status: dict[str, str], now: datetime,
          path: Path, cats: list[str]) -> Path:
    rows = rows_for(events, new)
    data = json.dumps({"events": rows, "status": status, "cats": cats}, ensure_ascii=False)
    data = data.replace("</", "<\\/")  # </script> 방지
    out = (TEMPLATE.replace("__DATA__", data)
           .replace("__TODAY__", now.date().isoformat())
           .replace("__UPDATED__", html.escape(now.strftime("%Y-%m-%d %H:%M"))))
    path.write_text(out, encoding="utf-8")
    return path
