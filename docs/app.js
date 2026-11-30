"use strict";
/* 국내 박람회 일정 — 휴대폰 웹앱
 * 데이터: events.json (GitHub Actions 가 매일 갱신)
 * ☆·관심 분야: 이 폰(localStorage) + GitHub 저장소 prefs.json (알림 서버가 읽음)
 * 화면 코드는 expo/export_html.py 의 TEMPLATE 을 바탕으로 함 */

const WEEK = "일월화수목금토";
const MAX_LANES = 5;
const PALETTE = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ec4899", "#06b6d4", "#ef4444", "#64748b"];
const $ = s => document.querySelector(s);
const pad = n => String(n).padStart(2, "0");
const iso = x => `${x.getFullYear()}-${pad(x.getMonth() + 1)}-${pad(x.getDate())}`;
const TODAY = iso(new Date());   // 폰의 오늘 날짜 (데이터 갱신일이 아니라)

let DATA = { events: [], cats: [], status: {}, updated: "" };
let ALL = new Map();             // key → 이벤트 (지난 것 포함)
let VENUES = [];
let MIN_MONTH = TODAY.slice(0, 7), MAX_MONTH = MIN_MONTH;
const colorOf = v => { const i = VENUES.indexOf(v); return PALETTE[(i < 0 ? 7 : i) % PALETTE.length]; };

const narrow = matchMedia("(max-width: 700px)").matches;
const state = { view: narrow ? "list" : "cal", q: "", venues: new Set(), cats: new Set(), on: false, nw: false,
                month: TODAY.slice(0, 7), sel: TODAY };

const d = s => { const [y, m, dd] = s.split("-").map(Number); return new Date(y, m - 1, dd); };
const addDays = (x, n) => { const y = new Date(x); y.setDate(y.getDate() + n); return y; };
const days = (a, b) => Math.round((d(b) - d(a)) / 86400000);
const md = s => { const x = d(s); return `${x.getMonth() + 1}.${x.getDate()}(${WEEK[x.getDay()]})`; };
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const ongoing = e => e.start <= TODAY && TODAY <= e.end;
const shiftMonth = (ym, n) => { const [y, m] = ym.split("-").map(Number); return iso(new Date(y, m - 1 + n, 1)).slice(0, 7); };
const timeStr = () => { const x = new Date(); return `${pad(x.getHours())}:${pad(x.getMinutes())}`; };

/* ================= ☆·관심 분야 저장 ================= */
const LS = { prefs: "expo.prefs", dirty: "expo.dirty", token: "expo.token", repo: "expo.repo" };
let prefs = loadLocal();
let sync = { msg: "", cls: "" };

function loadLocal() {
  try {
    const p = JSON.parse(localStorage.getItem(LS.prefs));
    if (p && typeof p === "object") return { starred: p.starred || {}, cats: p.cats || [] };
  } catch { /* 손상된 값은 무시 */ }
  return { starred: {}, cats: [] };
}
const saveLocal = () => localStorage.setItem(LS.prefs, JSON.stringify(prefs));
const token = () => localStorage.getItem(LS.token) || "";
function guessRepo() {   // https://<owner>.github.io/<repo>/
  const h = location.hostname;
  if (!h.endsWith(".github.io")) return "";
  const seg = location.pathname.split("/").filter(Boolean)[0];
  return `${h.split(".")[0]}/${seg || h}`;
}
const repo = () => localStorage.getItem(LS.repo) || guessRepo();
const connected = () => !!(token() && repo());

const b64enc = s => { let t = ""; for (const x of new TextEncoder().encode(s)) t += String.fromCharCode(x); return btoa(t); };
const b64dec = s => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s/g, "")), c => c.charCodeAt(0)));
const httpMsg = st => ({ 401: "토큰이 틀렸거나 만료됨", 403: "토큰 권한 부족 (Contents 읽기·쓰기 필요)",
                         404: "저장소를 찾을 수 없음 (이름·토큰 권한 확인)" }[st] || `GitHub 오류 ${st}`);

function gh(method, body) {
  return fetch(`https://api.github.com/repos/${repo()}/contents/prefs.json`, {
    method, cache: "no-store", body: body && JSON.stringify(body),
    headers: { Authorization: `Bearer ${token()}`, Accept: "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", ...(body ? { "Content-Type": "application/json" } : {}) },
  });
}

function setSync(msg, cls = "") { sync = { msg, cls }; renderBanner(); }

/* 원격 → 이 폰. 아직 올리지 못한 변경이 있으면 이 폰 쪽을 유지하고 올린다. */
async function pull() {
  if (!connected()) return;
  try {
    const r = await gh("GET");
    if (r.ok && !localStorage.getItem(LS.dirty)) {
      const p = JSON.parse(b64dec((await r.json()).content));
      prefs = { starred: p.starred || {}, cats: p.cats || [] };
      saveLocal();
    } else if (!r.ok && r.status !== 404) throw new Error(httpMsg(r.status));
    if (localStorage.getItem(LS.dirty) || r.status === 404) await push();
    else setSync("연결됨", "ok");
  } catch (e) { setSync(`불러오기 실패: ${e.message}`, "err"); }
  renderAll();
}

let pushTimer = null, pushing = false;
function markDirty() {
  saveLocal();
  localStorage.setItem(LS.dirty, "1");
  if (!connected()) { renderBanner(); return; }
  clearTimeout(pushTimer);
  pushTimer = setTimeout(push, 1000);
}

async function push() {
  if (!connected()) return;
  if (pushing) { clearTimeout(pushTimer); pushTimer = setTimeout(push, 800); return; }
  pushing = true;
  setSync("저장 중…");
  try {
    for (let attempt = 0; attempt < 3; attempt++) {
      const g = await gh("GET");
      if (!g.ok && g.status !== 404) throw new Error(httpMsg(g.status));
      const sha = g.ok ? (await g.json()).sha : undefined;
      localStorage.removeItem(LS.dirty);   // 보내는 사이 바뀌면 markDirty 가 다시 표시
      const content = b64enc(JSON.stringify(prefs, null, 1) + "\n");
      const r = await gh("PUT", { message: "앱: ☆·관심 분야 변경", content, ...(sha ? { sha } : {}) });
      if (r.ok) { setSync(`저장됨 ${timeStr()}`, "ok"); return; }
      localStorage.setItem(LS.dirty, "1");
      if (r.status !== 409 && r.status !== 422) throw new Error(httpMsg(r.status));
    }
    throw new Error("저장 충돌, 잠시 후 다시 시도하세요");
  } catch (e) {
    localStorage.setItem(LS.dirty, "1");
    setSync(`저장 실패: ${e.message}`, "err");
  } finally { pushing = false; }
}

const snap = e => ({ name: e.name, start: e.start, end: e.end, venue: e.venue, hall: e.hall || "", url: e.url || "" });
function toggleStar(key) {
  if (prefs.starred[key]) delete prefs.starred[key];
  else { const e = ALL.get(key); if (!e) return; prefs.starred[key] = snap(e); }
  markDirty();
  renderStats(); render();
}

/* ================= 화면 ================= */
function filtered() {
  const q = state.q.trim().toLowerCase();
  return DATA.events.filter(e =>
    (!state.venues.size || state.venues.has(e.venue)) &&
    (!state.cats.size || e.tags.some(t => state.cats.has(t))) &&
    (!state.on || ongoing(e)) && (!state.nw || e.isNew) &&
    (!q || `${e.name} ${e.venue} ${e.region} ${e.hall} ${e.category} ${e.tags.join(" ")}`.toLowerCase().includes(q)));
}

function calUrl(e) {   // 구글 캘린더 '일정 만들기' 화면 (종일 일정)
  const p = new URLSearchParams({
    action: "TEMPLATE", text: e.name,
    dates: `${e.start.replace(/-/g, "")}/${iso(addDays(d(e.end), 1)).replace(/-/g, "")}`,
    location: [e.venue, e.hall].filter(Boolean).join(" "), details: e.url || "",
  });
  return `https://calendar.google.com/calendar/render?${p}`;
}

function card(e) {
  const key = e.key, starred = !!prefs.starred[key], past = e.end < TODAY;
  const gone = !ALL.has(key) && !past;
  const span = days(e.start, e.end) + 1;
  const badge = ongoing(e) ? `<span class="badge on">진행중</span>`
              : past ? `<span class="badge">종료</span>` : `<span class="badge">D-${days(TODAY, e.start)}</span>`;
  const name = e.url ? `<a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.name)}</a>` : esc(e.name);
  const where = [e.venue + (e.region ? ` (${e.region})` : ""), e.hall, e.category].filter(Boolean).map(esc).join(" · ");
  const tags = (e.tags || []).filter(t => t !== "기타").map(t => `<span class="tag">${esc(t)}</span>`).join("");
  const cal = starred && !past ? `<a class="callink" href="${esc(calUrl(e))}" target="_blank" rel="noopener">📅 캘린더에 추가</a>` : "";
  return `<div class="ev${gone ? " gone" : ""}${past ? " past" : ""}" style="--c:${colorOf(e.venue)}">
    <div class="when"><b>${md(e.start)}</b>${span > 1 ? "~ " + md(e.end) : "하루"}</div>
    <div><div class="name">${name}${tags}</div><div class="where">${where}${cal}</div></div>
    <div class="badges">${gone ? '<span class="badge warn">일정 확인 필요</span>' : ""}${e.isNew ? '<span class="badge new">신규</span>' : ""}${badge}</div>
    <button class="star" data-k="${esc(key)}" aria-pressed="${starred}" aria-label="${starred ? "관심 해제" : "관심 등록"}">${starred ? "★" : "☆"}</button>
  </div>`;
}

function renderStats() {
  const thisMonth = TODAY.slice(0, 7);
  const items = [
    [DATA.events.length, "전체"],
    [DATA.events.filter(ongoing).length, "진행중"],
    [DATA.events.filter(e => e.start.slice(0, 7) === thisMonth).length, "이번 달"],
    [Object.keys(prefs.starred).length, "★ 관심"],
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

function renderStar() {
  const items = Object.entries(prefs.starred)
    .map(([key, s]) => ({ ...s, ...(ALL.get(key) || {}), key }))
    .sort((a, b) => (a.end < TODAY) - (b.end < TODAY) || a.start.localeCompare(b.start));
  if (!items.length) return `<div class="empty">아직 ☆ 표시한 박람회가 없습니다.<br>목록에서 ☆을 누르면 여기에 모이고, 개막 7일 전에 알림이 옵니다.</div>`;
  return items.map(card).join("");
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
      const star = prefs.starred[e.key] ? "★ " : "";
      html += `<a class="${cls}" href="#" data-d="${iso(addDays(ws, p.c0))}" title="${esc(tip)}" style="grid-column:${p.c0 + 1}/${p.c1 + 2};grid-row:${p.lane + 2};--c:${colorOf(e.venue)}">${star}${esc(e.name)}</a>`;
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
  if (state.view === "star") { $("#main").innerHTML = renderStar(); return; }
  const rows = filtered();
  $("#main").innerHTML = state.view === "cal" ? renderCal(rows)
                       : state.view === "cat" ? renderByCat(rows) : renderList(rows);
}

function renderBanner() {
  const n = Object.keys(prefs.starred).length + prefs.cats.length;
  let html = "";
  if (!connected()) {
    html = `<div class="banner"><span>${n ? "☆·관심 분야가 이 폰에만 저장돼 있어 <b>알림이 오지 않습니다.</b>"
                                          : "☆을 누르면 개막 7일 전에 알림을 받을 수 있습니다."}</span><button data-act="settings">알림 설정</button></div>`;
  } else if (sync.cls === "err") {
    html = `<div class="banner"><span>${esc(sync.msg)}</span><button data-act="retry">다시 시도</button></div>`;
  }
  $("#banner").innerHTML = html;
  $("#settingsWarn").hidden = connected() && sync.cls !== "err";
  const m = $("#syncMsg");
  if (m) { m.textContent = connected() ? sync.msg : "연결 안 됨"; m.className = `sync ${sync.cls}`; }
}

function renderAll() { renderStats(); renderBanner(); render(); }

/* ================= 이벤트 ================= */
$("#main").addEventListener("click", ev => {
  const st = ev.target.closest(".star");
  if (st) { toggleStar(st.dataset.k); return; }
  const nav = ev.target.closest("[data-nav]");
  if (nav) {
    const n = +nav.dataset.nav;
    state.month = n === 0 ? MIN_MONTH : shiftMonth(state.month, n);
    state.sel = state.month === TODAY.slice(0, 7) ? TODAY : state.month + "-01";
    render(); return;
  }
  const t = ev.target.closest(".day, .more, .bar");
  if (t) {
    if (t.matches(".bar")) ev.preventDefault();
    state.sel = t.dataset.d; render();
    if (!t.matches(".day")) $(".daypanel").scrollIntoView({ behavior: "smooth", block: "start" });
  }
});
$("#banner").addEventListener("click", ev => {
  const b = ev.target.closest("[data-act]");
  if (!b) return;
  if (b.dataset.act === "settings") openSettings(); else push();
});

const VIEWS = [["#vCal", "cal"], ["#vList", "list"], ["#vCat", "cat"], ["#vStar", "star"]];
function setView(view) {
  state.view = view;
  for (const [i, v] of VIEWS) $(i).setAttribute("aria-pressed", v === view);
  history.replaceState(null, "", "#" + view);
}
for (const [id, view] of VIEWS) $(id).onclick = () => { setView(view); render(); };
$("#q").oninput = e => { state.q = e.target.value; if (state.view === "star") setView("list"); render(); };
for (const [id, key] of [["#onlyOn", "on"], ["#onlyNew", "nw"]]) {
  $(id).onclick = ev => { state[key] = !state[key]; ev.currentTarget.setAttribute("aria-pressed", state[key]); render(); };
}
$("#toggleFilt").onclick = ev => {
  const open = $("#controls").classList.toggle("expanded");
  ev.currentTarget.setAttribute("aria-pressed", open);
};

/* ---------- 설정 창 ---------- */
const dlg = $("#settings");
function openSettings() {
  const cnt = {};
  DATA.events.forEach(e => e.tags.forEach(t => cnt[t] = (cnt[t] || 0) + 1));
  $("#catChecks").innerHTML = DATA.cats.filter(c => c !== "기타").map(c =>
    `<label><input type="checkbox" value="${esc(c)}" ${prefs.cats.includes(c) ? "checked" : ""}>${esc(c)}<span class="n" style="color:var(--muted);font-size:12px">${cnt[c] || 0}</span></label>`
  ).join("");
  $("#repo").value = repo();
  $("#token").value = token();
  renderBanner();
  dlg.showModal();
}
$("#openSettings").onclick = openSettings;
$("#settingsForm").addEventListener("submit", ev => {   // 닫히기 직전에 동기로 실행됨
  if (ev.submitter?.value !== "save") return;
  const cats = [...$("#catChecks").querySelectorAll("input:checked")].map(i => i.value);
  const catsChanged = cats.join("|") !== prefs.cats.join("|");
  const r = $("#repo").value.trim().replace(/^https?:\/\/github\.com\//, "").replace(/\/+$/, "");
  const t = $("#token").value.trim();
  const connChanged = r !== repo() || t !== token();
  r && r !== guessRepo() ? localStorage.setItem(LS.repo, r) : localStorage.removeItem(LS.repo);
  t ? localStorage.setItem(LS.token, t) : localStorage.removeItem(LS.token);
  if (catsChanged) { prefs.cats = cats; markDirty(); }
  if (connChanged) pull();
  renderAll();
});

/* ================= 시작 ================= */
async function start() {
  try {
    const r = await fetch("events.json", { cache: "no-cache" });
    if (!r.ok) throw new Error(r.status);
    const data = await r.json();
    data.events.forEach(e => ALL.set(e.key, e));
    DATA = { ...data, events: data.events.filter(e => e.end >= TODAY) };
  } catch (e) {
    $("#meta").textContent = "일정 데이터를 불러오지 못했습니다. 인터넷 연결을 확인하세요.";
    return;
  }
  VENUES = [...new Set(DATA.events.map(e => e.venue))].sort();
  MAX_MONTH = DATA.events.reduce((mx, e) => e.start.slice(0, 7) > mx ? e.start.slice(0, 7) : mx, MIN_MONTH);
  $("#meta").textContent = `마지막 갱신 ${DATA.updated} · 오늘부터 12개월 · 전시장 공식 홈페이지 기준`;
  $("#status").innerHTML = Object.entries(DATA.status).map(([k, v]) => `<li>${esc(k)}: ${esc(v)}</li>`).join("");
  const initView = location.hash.slice(1);
  setView(VIEWS.some(([, v]) => v === initView) ? initView : state.view);
  renderCats(); renderVenues(); renderAll();
  pull();
}
start();

if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
