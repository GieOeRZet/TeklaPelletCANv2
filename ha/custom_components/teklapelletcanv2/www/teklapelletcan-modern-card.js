/* TeklaPelletCAN-modern-card - karta Lovelace "Modern Glass": ten sam uklad ekranow, menu (drzewo menu), PID-y i funkcje co panel Estyma igneoTouch,
   ale w wyglądzie aplikacji Android (szklo, motyw jasny/ciemny) i w formacie POZIOMYM o proporcjach panelu (480:272, rysowane w 960x544).
   Typ karty: custom:teklapelletcan-modern-card   Opcje: entry_id (gdy kilka modulow), mode: auto|dark|light, level (nadpisuje poziom PIN).
   Dane: integracja TeklaPelletCANv2 (websocket teklapelletcanv2/subscribe|read|write|alarms). Zapis tylko gdy wpis integracji ma token z zapisem i uzytkownik HA jest administratorem.
   Dane modelu: /teklapelletcanv2/app.json + model.min.json (te same pliki co w aplikacji Android; zrodlo: ui/gen), poziomy PIN: access_levels.json. */
(() => {
const BASE = "/teklapelletcanv2/";
const W = 960, H = 544;
const KEYED = new Set([105, 59, 8, 9, 10, 34, 35, 36, 37, 38, 40, 41, 42, 65, 66, 67]);   // ikony z ciemnym tlem: wersje przezroczyste (ic_t)
const OPS = { ">=": (a, b) => a >= b, "!=": (a, b) => a != b, "==": (a, b) => a == b };
const ROUTES = { KOCIOL: "kociol", PALNIK: "palnik", CWU: "cwu", SOLARY: "solary", BUFOR: "bufor", KASKADA: "kaskada", MAGAZYN: "magazyn", ALARMY: "alarms", INFO: "info", KONFIGURACJA: "config", STATYSTYKI: "stats", SIEC: "network", TEST_WYJSC: "outtest", INTERNET: "internet" };
const CSS = `
:host{display:block}
.card{position:relative;width:100%;overflow:hidden;border-radius:18px;background:#09141d;color:var(--tx);font-family:Roboto,system-ui,sans-serif;--ink:255,255,255}
.card.light{--ink:19,32,43}
.card{--tx:#f0f1f2;--mut:#9aa3aa;--acc:#8ab4f8;--acc2:#b4cefa;--ok:#8bc34a;--warn:#ffc233;--bad:#e85c5c;--line:rgba(255,255,255,.12)}
.card.light{--tx:#13202b;--mut:#55636e;--acc:#1f7aa0;--acc2:#3b93b8;--ok:#3f7f16;--warn:#b5760a;--bad:#c23a3a;--line:rgba(19,32,43,.15)}
.stage{position:relative;width:${W}px;height:${H}px;transform-origin:0 0;background-size:cover;background-position:center}
.hd{position:absolute;left:0;right:0;top:0;height:64px;display:flex;align-items:center;gap:14px;padding:0 18px}
.hd .t{flex:1;font-size:26px;font-weight:600;text-align:center}
.body{position:absolute;left:18px;right:18px;top:72px;bottom:96px}
.g.nav{position:absolute;left:18px;right:18px;bottom:14px;height:70px;display:flex;align-items:stretch;justify-content:space-around;padding:4px 8px}
.nav .tab{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;cursor:pointer;color:var(--mut);font-size:15px}
.nav .tab.sel{color:var(--acc)}.nav .tab svg{width:30px;height:30px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.g{border-radius:18px;border:.5px solid rgba(234,235,238,.22);background:transparent;backdrop-filter:blur(10px) saturate(1.25);-webkit-backdrop-filter:blur(10px) saturate(1.25);
 box-shadow:3px 3px .5px -3.5px rgba(255,255,255,.30) inset,-2px -2px .5px -2px rgba(255,255,255,.20) inset,0 0 8px 1px rgba(255,255,255,.06) inset,0 0 2px 0 rgba(0,0,0,.18),0 14px 38px rgba(0,0,0,.34),0 2px 10px rgba(0,0,0,.24);position:relative}
.card.light .g{border-color:rgba(255,255,255,.3);box-shadow:3px 3px .5px -3.5px rgba(255,255,255,.30) inset,-2px -2px .5px -2px rgba(255,255,255,.30) inset,0 0 8px 1px rgba(255,255,255,.10) inset,0 0 2px 0 rgba(0,0,0,.10),0 10px 32px rgba(21,25,45,.12),0 2px 8px rgba(21,25,45,.08)}
.g.on{background-image:linear-gradient(180deg,rgba(255,255,255,.16),rgba(255,255,255,.05));backdrop-filter:blur(18px) saturate(1.5);-webkit-backdrop-filter:blur(18px) saturate(1.5);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.35),inset 0 0 0 1px rgba(255,255,255,.16),3px 3px .5px -3.5px rgba(255,255,255,.30) inset,0 6px 20px rgba(0,0,0,.25)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:8px 18px;min-height:40px;border-radius:16px;cursor:pointer;user-select:none;font-size:18px;color:var(--tx)}
.btn img,.ico{height:30px;width:auto;image-rendering:auto}
.card.light .ico.mono{filter:invert(1) brightness(.35)}
.acc{color:var(--acc)}.mut{color:var(--mut)}
.row{display:flex;gap:14px}.col{display:flex;flex-direction:column}
.grid{position:absolute;inset:0;display:grid;gap:14px}
.tile{padding:14px 16px;cursor:pointer;overflow:hidden}
.tile .n{font-size:20px;font-weight:600}.tile .v{font-size:40px;font-weight:300;line-height:1.1}.tile .s{font-size:18px;color:var(--acc)}
.big{font-size:70px;font-weight:300;line-height:1}.big small{font-size:28px;color:var(--mut);margin-left:4px}
.list{position:absolute;inset:0;overflow:auto;padding:6px 8px}
.item{display:flex;justify-content:space-between;align-items:center;padding:14px 12px;border-bottom:1px solid var(--line);font-size:22px;cursor:pointer}
.item:last-child{border-bottom:0}.item .v{font-weight:600}
.sep{font-size:15px;letter-spacing:.9px;color:var(--mut);padding:14px 12px 4px;text-transform:uppercase}
.ov{position:absolute;inset:0;background:rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;z-index:5;backdrop-filter:blur(3px)}
.dlg{width:640px;padding:26px 30px;background:rgba(20,28,38,.86);backdrop-filter:blur(18px)}.card.light .dlg{background:rgba(255,255,255,.88)}
.dlg h3{margin:0 0 14px;font-size:24px;font-weight:600}
.dlg .val{font-size:48px;font-weight:300;text-align:center;margin:2px 0 8px}
.dlg input[type=range]{width:100%;accent-color:var(--acc)}
.opt{padding:12px 16px;margin:6px 0;border-radius:14px;font-size:22px;cursor:pointer;border:1px solid var(--line)}.opt.sel{background:var(--acc);color:#000;border-color:var(--acc)}
.card.light .opt.sel{color:#fff}
.key{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:6px}.key .btn{font-size:24px;min-height:46px;padding:4px}.dlg{max-height:500px;overflow:auto}
.mgrid{position:absolute;inset:0;display:grid;grid-template-columns:repeat(3,1fr);gap:14px;align-content:start;overflow:auto}
.mgrid .tile{display:flex;align-items:center;gap:14px;height:78px;font-size:24px}
.sch{display:grid;grid-template-columns:repeat(24,1fr);gap:3px;margin-top:10px}.sch div{height:64px;border-radius:6px;background:rgba(var(--ink),.14);cursor:pointer}.sch div.on{background:var(--acc)}
.tabs{display:flex;gap:8px;flex-wrap:wrap}.tabs .btn{padding:6px 14px;min-height:36px;font-size:18px}.tabs .btn.sel{background:var(--acc);color:#000}
.toast{position:absolute;left:50%;bottom:78px;transform:translateX(-50%);padding:10px 22px;border-radius:14px;background:rgba(0,0,0,.75);color:#fff;font-size:20px;z-index:9}
.st{position:absolute;right:18px;top:68px;font-size:15px;color:var(--warn);z-index:2}
.dot{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:8px;vertical-align:middle}
.art{max-width:100%;max-height:230px;object-fit:contain}
`;
let LOAD = null;
function loadAll() {
  if (!LOAD) LOAD = Promise.all(["app.json", "model.min.json", "access_levels.json"].map(f => fetch(BASE + f).then(r => r.json()))).then(([A, M, L]) => ({ A, M, L }));
  return LOAD;
}
const f1 = (x, d = 1) => (x === undefined || x === null || Number.isNaN(x)) ? "--" : (+x).toFixed(d);
const ic = (n, cls = "") => `<img class="ico ${cls}" src="${BASE}ic/${n}.png" alt="">`;

class TeklaPelletCANModernCard extends HTMLElement {
  setConfig(c) { this._cfg = Object.assign({ mode: "auto" }, c || {}); this._stack = [{ k: "home" }]; this._live = {}; this._read = {}; this._conn = null; this._lvl = 0; this._lvlAt = 0; this._dlg = null; this._frame = 0; if (this._root) this._render(); }
  connectedCallback() {
    if (!this._root) {
      this._root = this.attachShadow({ mode: "open" });
      this._root.innerHTML = `<style>${CSS}</style><div class="card"><div class="stage"></div></div>`;
      this._card = this._root.querySelector(".card"); this._stage = this._root.querySelector(".stage");
      this._ro = new ResizeObserver(() => this._fit()); this._ro.observe(this._card);
      this._stage.addEventListener("click", e => this._click(e));
      this._stage.addEventListener("input", e => this._input(e));
    }
    loadAll().then(d => { this._d = d; this._render(); this._timer = setInterval(() => { this._frame++; this._tickLive(); }, 130); }).catch(e => { this._stage.textContent = "Błąd ładowania karty: " + e; });
    this._subscribe();
  }
  disconnectedCallback() { clearInterval(this._timer); clearInterval(this._poll); if (this._unsub) { this._unsub.then(f => f()).catch(() => {}); this._unsub = null; } if (this._ro) this._ro.disconnect(); }
  set hass(h) { this._hass = h; if (this.isConnected && !this._unsub) this._subscribe(); const dm = !!(h && h.themes && h.themes.darkMode); if (this._dm !== dm) { this._dm = dm; this._theme(); } }
  getCardSize() { return 6; }
  static getStubConfig() { return {}; }
  _theme() { if (!this._card) return; const m = this._cfg.mode, light = m === "light" || (m !== "dark" && this._dm === false); this._card.classList.toggle("light", light); this._stage.style.backgroundImage = `url(${BASE}img/${light ? "bg_light" : "bg_dark"}.webp)`; }
  _fit() { if (!this._card) return; const k = this._card.clientWidth / W; this._stage.style.transform = `scale(${k})`; this._card.style.height = Math.round(H * k) + "px"; }
  _ws(msg) { return this._hass.callWS(Object.assign(msg, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})); }
  _subscribe() {
    if (!this._hass || this._unsub || !this._hass.connection) return;
    const msg = { type: "teklapelletcanv2/subscribe" }; if (this._cfg && this._cfg.entry_id) msg.entry_id = this._cfg.entry_id;
    this._unsub = this._hass.connection.subscribeMessage(ev => { this._live = ev.values || {}; this._conn = !!ev.connected; this._lvlOpt = ev.level || 0; this._tickLive(true); }, msg);
    this._unsub.catch(() => { this._unsub = null; this._conn = null; });
  }
  get level() { if (this._cfg.level !== undefined) return +this._cfg.level; if (this._lvl > 0 && Date.now() - this._lvlAt > 300000) this._lvl = 0; return this._lvl || 0; }
  _v(pid) { const v = this._live[pid]; return v === undefined ? (this._d.A.demo.values[pid] !== undefined && this._conn === null && false ? this._d.A.demo.values[pid] : undefined) : v; }
  _cfgv(pid) { const v = this._live[pid]; return v === undefined ? (this._d.A.demo.config[pid] ?? 0) : v; }
  _scale(pid) { const p = this._d.M.pids[pid] || this._d.M.pids[pid.toUpperCase()]; return p ? (p[5] || 1) : 1; }
  _menuVisible(m) { return (m.level_min || 0) <= this.level && (m.cond || []).every(c => (OPS[c.op] || (() => true))(this._cfgv(c.pid), c.val)); }
  _route(m) { if (m.target === "OGRZEWANIE") return "co" + m.title.slice(-1); return ROUTES[m.target] || null; }
  _coCount() { return Math.max(0, Math.min(4, Math.round(this._cfgv("0x2105")))); }
  _coTitle(t) { const m = /^Ogrzewanie (\d)$/.exec(t); if (!m) return t; return this._coCount() <= 1 ? "Ogrzewanie" : `Ogrzewanie - obwód ${m[1]}`; }
  _go(s) { this._stack.push(s); this._dlg = null; this._render(); }
  _back() { if (this._stack.length > 1) this._stack.pop(); this._dlg = null; this._render(); }
  _toast(t) { this._toastT = t; const e = this._stage.querySelector(".toast"); if (e) e.remove(); const d = document.createElement("div"); d.className = "toast"; d.textContent = t; this._stage.append(d); setTimeout(() => d.remove(), 2600); }
  _tickLive(full) { if (!this._d) return; if (full || this._cur === "home" || this._cur === "detail") { const keep = this._dlg; if (!keep) this._renderBody(); } else { this._animate(); } }
  _animate() { this._stage.querySelectorAll("[data-fr]").forEach(e => { const a = e.dataset.fr.split(","); { const n = +a[this._frame % a.length]; e.src = BASE + (KEYED.has(n) ? "ic_t/" : "ic/") + n + ".png"; } }); }

  /* ---------- widoki ---------- */
  _render() { if (!this._d) return; this._theme(); this._fit(); this._renderBody(); }
  _renderBody() {
    const cur = this._stack[this._stack.length - 1]; this._cur = cur.k === "detail" ? "detail" : cur.k;
    const hd = this._header(cur); let body = "";
    if (cur.k === "home") body = this._home();
    else if (cur.k === "menu") body = this._menu();
    else if (cur.k === "detail") body = this._detail(cur.id).body;
    else if (cur.k === "list") body = this._listView(cur);
    else if (cur.k === "sched") body = this._sched(cur);
    else if (cur.k === "alarms") body = this._alarms();
    else if (cur.k === "info") body = this._info();
    else body = `<div class="list mut" style="font-size:22px;padding:20px">Ten ekran panelu nie jest jeszcze dostępny w tej karcie.</div>`;
    const st = this._conn === false ? "offline - ostatnie wartości" : this._conn === null ? "brak danych z modułu" : "";
    this._stage.innerHTML = `${hd}<div class="body">${body}</div>${this._nav(cur)}${st ? `<div class="st">${st}</div>` : ""}${this._dlg ? this._dialog() : ""}`;
    this._animate(); this._after(cur);
  }
  _after(cur) {
    if (cur.k === "list" && !cur._loaded) { cur._loaded = true; const rows = this._rowsFor(cur.key); const pids = rows.map(r => r.pid).filter(Boolean);
      if (this._hass && pids.length) this._ws({ type: "teklapelletcanv2/read", pids: pids.slice(0, 40) }).then(v => { Object.assign(this._read, v); if (this._stack[this._stack.length - 1] === cur && !this._dlg) this._renderBody(); }).catch(() => {}); }
    if (cur.k === "sched" && !cur._loaded && this._hass) { cur._loaded = true; const c = this._d.A.schedules.circuits.find(x => x.id === cur.id); this._ws({ type: "teklapelletcanv2/read", pids: Object.values(c.pids) }).then(v => { Object.assign(this._read, v); this._renderBody(); }).catch(() => {}); }
    if (cur.k === "alarms" && !cur._loaded && this._hass) { cur._loaded = true; this._ws({ type: "teklapelletcanv2/alarms" }).then(v => { cur._data = v.alarms || []; this._renderBody(); }).catch(() => { cur._data = []; this._renderBody(); }); }
  }
  _header(cur) {
    const back = cur.k === "home" ? `<img src="${BASE}img/ergie_logo.png" style="height:34px">` : `<span class="btn g" data-a="back">‹ Wstecz</span>`;
    const lvl = this.level > 0 ? `<span class="btn g" data-a="pin">${ic(90 + Math.min(3, this.level), "mono")}</span>` : `<span class="btn" data-a="pin" style="width:48px"></span>`;
    const home = `<span class="btn g" data-a="alarms">${ic(97, "mono")}</span>`;
    let title = cur.title || ({ home: "", menu: "MENU", alarms: "Alarmy", info: "Informacje" })[cur.k] || "";
    if (cur.k === "home") title = `<span class="dot" style="background:${this._conn ? "var(--ok)" : "var(--bad)"}"></span><span class="mut" style="font-size:20px">${this._conn ? "Połączono" : this._conn === false ? "Brak połączenia" : "Czekam na moduł"}</span>`;
    else if (cur.k === "detail") title = this._coTitle(cur.title);
    return `<div class="hd">${back}<div class="t">${title}</div>${lvl}${home}</div>`;
  }
  _home() {
    const A = this._d.A, v = k => this._live[k]; const run = [1, 2, 3, 4, 5, 6, 7, 8].includes(Math.round(v("0x2007") ?? 0));
    const mods = [];
    for (let i = 1; i <= this._coCount(); i++) mods.push({ id: "co" + i, n: this._coCount() <= 1 ? "CO" : "CO " + i, ico: 86, val: v(["0x4001", "0x4002", "0x4003", "0x4004"][i - 1]), set: v(["0x22F5", "0x22F6", "0x22F7", "0x22F8"][i - 1]), on: (v(["0x2064", "0x2065", "0x2066", "0x2067"][i - 1]) ?? 0) > 0 });
    if (this._cfgv("0x2106")) mods.push({ id: "cwu", n: "CWU", ico: 88, val: v("0x2110"), set: v("0x201A"), on: (v("0x2014") ?? 0) > 0 });
    mods.push({ id: "magazyn", n: "Paliwo", ico: 0, txt: f1(v("0x3601"), 1) + " kg", sub: "≈ " + f1(v("0x3600"), 0) + " kg", on: false, route: "magazyn" });
    if (this._cfgv("0x2107")) mods.push({ id: "bufor", n: "Bufor", ico: 0, val: v("0x2112"), sub: f1(v("0x2113"), 1) + " °C" });
    if (this._cfgv("0x2108")) mods.push({ id: "solary", n: "Solary", ico: 0, val: v("0x2109"), sub: f1(v("0x2101"), 1) + " kW" });
    const tiles = mods.slice(0, 6).map(m => `<div class="g tile ${m.on ? "on" : ""}" data-go="${m.route || m.id}"><div class="n">${m.n}</div><div class="v">${m.txt || f1(m.val) + "<small class='mut' style='font-size:20px'> °C</small>"}</div><div class="s">${m.set !== undefined ? "→ " + f1(m.set) + " °C" : `<span class="mut">${m.sub || ""}</span>`}</div></div>`).join("");
    const bs = A.status.burner[Math.round(v("0x2007") ?? 0)] || "";
    const boiler = `<div class="g tile ${run ? "on" : ""}" data-go="kociol" style="grid-row:1/4;display:flex;gap:18px;align-items:center">
      <div style="flex:0 0 40%;display:flex;justify-content:center">${ic(A.boiler_images[String(Math.round(this._cfgv("0x370A")))] || 12, "").replace('class="ico', 'class="art ico').replace("<img", '<img style="height:230px"')}</div>
      <div class="col" style="gap:6px"><div style="font-size:28px;font-weight:600">Kocioł ›</div><div><span class="dot" style="background:${run ? "var(--ok)" : "var(--mut)"}"></span><span style="font-size:22px">${run ? "Praca" : "Postój"}</span> <span class="mut" style="font-size:18px">${bs}</span></div>
      <div class="big">${f1(v("0x2001"))}<small>°C</small></div><div class="s acc" style="font-size:26px">→ ${f1(v("0x2004"))} °C</div>
      <div class="mut" style="font-size:20px"><img class="ico" style="height:22px;vertical-align:middle" src="${BASE}img/flame_panel.png"> ${f1(v("0x4005"), 0)} % · ${f1(v("0x3710"))} kg/h</div></div></div>`;
    return `<div class="grid" style="grid-template-columns:2.1fr 1.5fr 1.5fr;grid-template-rows:repeat(3,1fr)">${boiler}${tiles.replace(/<div class="g tile/g, '<div class="g tile')}</div>`.replace(/(<div class="grid"[^>]*>)/, "$1");
  }
  _menu() {
    const items = this._d.A.menu.filter(m => this._menuVisible(m)).map(m => ({ m, r: this._route(m) })).filter(x => x.r);
    return `<div class="mgrid">${items.map(({ m, r }) => `<div class="g tile" data-go="${r}">${ic(m.icon, "mono")}<span>${this._coTitle(m.title)}</span></div>`).join("")}</div>`;
  }
  _detail(id) {
    const A = this._d.A, s = A.screens[id]; if (!s) return { body: "", bar: "" }; const v = k => this._live[k];
    const art = this._art(id, s), big = s.big ? (s.state ? `<div style="font-size:48px;font-weight:300">${(A.status[s.state] || [])[Math.round(v(s.stateP || s.big[0]) ?? 0)] || "?"}</div>` : `<div class="big">${f1(v(s.big[0]))}<small>${s.big[1] || ""}</small></div>`) : "";
    const status = s.status ? (A.status.ch[Math.round(v(s.status) ?? 0)] || "") : (id === "kociol" ? (([1, 2, 3, 4, 5, 6, 7, 8].includes(Math.round(v("0x2007") ?? 0))) ? "Praca" : "Postój") : "");
    const set = s.pill ? `<div class="acc" style="font-size:34px;margin-top:6px">→ ${f1(v(s.pill))} °C</div>` : "";
    const kv = (!s.big || s.state) ? s.kv.filter(k => !k[4] || (v(k[4]) ?? this._cfgv(k[4])) != 0).map(k => `<div style="font-size:22px">${k[0]}: ${f1(v(k[1]), k[3])} ${k[2]}</div>`).join("") : "";
    const modePid = s.mode || (id === "kociol" ? "0x2002" : null); const mode = modePid ? this._modeOf(modePid) : null;
    const cells = s.bar.filter(c => this._indVisible(c)).map(c => this._indicator(c)).join("");
    const btns = `<div class="col" style="gap:12px;width:210px;justify-content:center">${mode ? `<div class="btn g" data-a="mode" data-pid="${modePid}">${ic(mode.icon, "mono")}<span>Tryb: ${mode.label}</span></div>` : ""}<div class="btn g" data-a="gear" data-key="${s.list}" data-title="${s.t}">${ic(159, "mono")}<span>Nastawy</span></div>${s.sched && mode && mode.v === 2 ? `<div class="btn g" data-go="sched:${s.sched}:${s.t}">${ic(137, "mono")}<span>Edycja harmonogramu</span></div>` : ""}</div>`;
    const body = `<div class="g" style="position:absolute;inset:0;display:flex;align-items:center;gap:26px;padding:20px 28px"><div style="flex:0 0 28%;display:flex;justify-content:center">${art}</div><div class="col" style="flex:1;gap:6px">${status ? `<div style="font-size:26px;color:var(--ok)">● ${status}</div>` : ""}${big}${set}${kv}${cells ? `<div class="row" style="gap:14px;align-items:flex-end;margin-top:10px">${cells}</div>` : ""}</div>${btns}</div>`;
    return { body };
  }
  _nav(cur) {
    const svg = { home: '<path d="M4 11l8-7 8 7v9H4z"/>', boiler: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6"/>', co: '<path d="M6 4v16M10 4v16M14 4v16M18 4v16M4 8h16M4 16h16"/>', cwu: '<path d="M12 3C8 9 6 12 6 15a6 6 0 0012 0c0-3-2-6-6-12z"/>', power: '<path d="M12 3v8"/><path d="M6.5 7a8 8 0 1011 0"/>', menu: '<path d="M4 7h16M4 12h16M4 17h16"/>' };
    const on = this._live["0x2005"] > 0, here = cur.k === "detail" ? cur.id : cur.k;
    const tabs = [["home", "Pulpit", "home"], ["kociol", "Kocioł", "boiler"]];
    if (this._coCount() >= 1) tabs.push(["co1", "CO", "co"]);
    if (this._cfgv("0x2106")) tabs.push(["cwu", "CWU", "cwu"]);
    tabs.push(["power", "Power", "power"], ["menu", "Menu", "menu"]);
    return `<div class="g nav">${tabs.map(([id, t, g]) => `<div class="tab ${here === id || (id === "co1" && /^co\d$/.test(here)) ? "sel" : ""}" data-a="nav" data-id="${id}" ${id === "power" ? `style="color:${on ? "var(--ok)" : "var(--bad)"}"` : ""}><svg viewBox="0 0 24 24">${svg[g]}</svg><span>${t}</span></div>`).join("")}</div>`;
  }
  _art(id, s) {
    const A = this._d.A; if (s.image) return ic(A.boiler_images[String(Math.round(this._cfgv("0x370A")))] || 12).replace("<img", '<img style="height:210px"');
    const f = id === "palnik" ? "panel_burner" : id.startsWith("co") ? "panel_radiator" : id === "cwu" ? "panel_tank_cwu" : id === "bufor" ? "panel_tank_buffer" : id === "solary" ? "panel_solar" : id === "magazyn" ? "panel_warehouse" : null;
    return f ? `<img class="art" style="max-height:230px;width:100%" src="${BASE}img/${f}.png">` : "";
  }
  _indVisible(c) { const on = (this._live[c.p] ?? 0) !== 0; if (on) this._seen(c.p, true); return on || this._conn === null || this._seen(c.p); }
  _seen(pid, mark) { const k = "tpc_seen_" + (this._cfg.entry_id || "x"); let s = {}; try { s = JSON.parse(localStorage.getItem(k) || "{}"); } catch (e) {} if (mark && !s[pid]) { s[pid] = 1; try { localStorage.setItem(k, JSON.stringify(s)); } catch (e) {} } return !!s[pid]; }
  _indicator(c) {
    const A = this._d.A, s = Math.round(this._live[c.p] ?? 0), on = s !== 0; let icon, ov = "", frames = "";
    if (c.k === "pump") { frames = A.pump_frames.join(","); icon = A.pump_frames[0]; }
    else if (c.k === "mixer") { icon = 105; ov = on ? (s === 2 ? 107 : 106) : ""; }
    else if (c.k === "grate") icon = 59; else { icon = c.fr[0]; frames = c.fr.join(","); }
    const label = c.n && on ? f1(this._live[c.n], c.nd ? 1 : 0) : "";
    return `<div style="position:relative;opacity:${on ? 1 : .22};text-align:center;min-width:52px"><div class="mut" style="font-size:14px;height:16px">${label}</div><img class="ico mono" style="height:34px" ${on && frames ? `data-fr="${frames}" data-t="1"` : ""} src="${BASE}${KEYED.has(icon) ? "ic_t" : "ic"}/${icon}.png">${ov ? `<img class="ico" style="position:absolute;left:50%;top:14px;transform:translateX(-50%);height:12px" src="${BASE}ic/${ov}.png">` : ""}</div>`;
  }
  _modeOf(pid) { const v = this._live[pid]; return this._d.A.program_modes.find(m => m.v === Math.round(v ?? -1)) || null; }
  _rowsFor(key) { return (this._d.M.lists[key] || []).filter(r => r.pid && (r.label_pl || r.label || "").trim()); }
  _listView(cur) {
    const rows = this._rowsFor(cur.key); let html = "", hidden = false;
    const modePid = cur.modePid; if (modePid) { const m = this._modeOf(modePid); html += `<div class="item" data-a="mode" data-pid="${modePid}"><span>Tryb pracy</span><span class="v">${m ? m.label : "…"}</span></div>`; if (cur.sched && m && m.v === 2) html += `<div class="item" data-go="sched:${cur.sched}:${cur.title}"><span>Harmonogram</span><span class="v">›</span></div>`; }
    for (let lv = 0; lv <= 3; lv++) {
      if (lv > this.level) break; const g = rows.filter(r => (r.level_min || 0) === lv); if (!g.length) continue;
      if (lv > 0 || html) html += `<div class="sep">Nastawy${lv ? " - poziom " + lv : ""}</div>`; else html += `<div class="sep">Nastawy</div>`;
      html += g.map(r => { const sc = this._scale(r.pid), x = this._read[r.pid] ?? this._live[r.pid]; const opt = this._opts(r); const shown = x === undefined ? "…" : opt ? ((opt.find(o => o.v === Math.round(x)) || {}).label ?? x) : f1(x, sc < 1 ? 1 : 0);
        return `<div class="item" data-a="edit" data-pid="${r.pid}" data-key="${cur.key}"><span>${r.label_pl || r.label}</span><span class="v">${shown}</span></div>`; }).join("");
    }
    return `<div class="g list">${html}</div>`;
  }
  _opts(r) { if (r.options && typeof r.options === "object" && !Array.isArray(r.options)) return Object.keys(r.options).map(k => ({ v: +k, label: r.options[k] === null ? (+k === 0 ? "Wyłączone" : "Włączone") : r.options[k] })).sort((a, b) => a.v - b.v);
    if (Array.isArray(r.options_dialog)) return r.options_dialog.slice(1).map((l, i) => ({ v: i, label: l })); return null; }
  _sched(cur) {
    const c = this._d.A.schedules.circuits.find(x => x.id === cur.id); if (!c) return "";
    const days = this._d.A.schedules.days, names = this._d.A.schedules.day_names; cur.day = cur.day ?? ((new Date().getDay() + 6) % 7); const pid = c.pids[days[cur.day]];
    const mask = cur.mask !== undefined && cur.maskPid === pid ? cur.mask : Math.round(this._read[pid] ?? 0);
    const cells = Array.from({ length: 24 }, (_, h) => `<div class="${(mask >> h) & 1 ? "on" : ""}" data-a="hour" data-h="${h}"></div>`).join("");
    return `<div class="g" style="position:absolute;inset:0;padding:22px 26px"><div class="tabs">${days.map((d, i) => `<span class="btn g ${i === cur.day ? "sel" : ""}" data-a="day" data-d="${i}">${d}</span>`).join("")}</div>
      <div style="font-size:24px;margin:14px 0 4px">${names[cur.day]} <span class="mut" style="font-size:18px">- zaznaczone godziny = komfort, pozostałe = eko</span></div><div class="sch">${cells}</div>
      <div class="row mut" style="justify-content:space-between;font-size:16px;margin-top:6px"><span>0</span><span>6</span><span>12</span><span>18</span><span>24</span></div>
      <div class="row" style="margin-top:22px;gap:12px"><span class="btn g" data-a="schedsave">Zapisz</span><span class="btn g" data-a="schedall">Zapisz na wszystkie dni</span></div></div>`;
  }
  _alarms() {
    const cur = this._stack[this._stack.length - 1]; if (!cur._data) return `<div class="g list mut" style="padding:20px;font-size:22px">Wczytuję alarmy…</div>`;
    if (!cur._data.length) return `<div class="g list mut" style="padding:20px;font-size:22px">Brak alarmów.</div>`;
    return `<div class="g list">${cur._data.map(a => `<div class="item"><span>${a.text || a.name || ("Alarm " + a.code)}</span><span class="v">${a.active ? "aktywny" : a.acked ? "potwierdzony" : ""}</span></div>`).join("")}</div>`;
  }
  _info() { const d = this._d; return `<div class="g list"><div class="item"><span>Moduł</span><span class="v">TeklaPellet</span></div><div class="item"><span>Wersja karty</span><span class="v">modern 0.1</span></div><div class="item"><span>Model panelu (SHA-256)</span><span class="v" style="font-size:14px">${(d.M.firmware_sha256 || "").slice(0, 16)}…</span></div></div>`; }

  /* ---------- dialogi i akcje ---------- */
  _dialog() {
    const d = this._dlg;
    if (d.k === "pin") return `<div class="ov"><div class="g dlg"><h3>Wpisz PIN</h3><div class="val">${"●".repeat(d.pin.length) || "&nbsp;"}</div><div class="key">${[1, 2, 3, 4, 5, 6, 7, 8, 9, "⌫", 0, "OK"].map(k => `<span class="btn g" data-a="key" data-k="${k}">${k}</span>`).join("")}</div><div class="row" style="margin-top:12px"><span class="btn g" data-a="close">Anuluj</span></div></div></div>`;
    if (d.k === "power") return `<div class="ov"><div class="g dlg"><h3>Zasilanie kotła</h3><div class="val">${d.on ? "Włączone" : "Wyłączone"}</div><div class="row" style="gap:12px"><span class="btn g" data-a="power" data-v="${d.on ? 0 : 1}">${d.on ? "Wyłącz kocioł" : "Włącz kocioł"}</span><span class="btn g" data-a="close">Anuluj</span></div></div></div>`;
    if (d.k === "mode") return `<div class="ov"><div class="g dlg"><h3>Tryb pracy</h3>${this._d.A.program_modes.map(m => `<div class="opt ${m.v === d.cur ? "sel" : ""}" data-a="setmode" data-v="${m.v}">${ic(m.icon, "mono")} ${m.label}</div>`).join("")}<div class="row" style="margin-top:12px"><span class="btn g" data-a="close">Anuluj</span></div></div></div>`;
    if (d.k === "edit") { const r = d.row; const o = this._opts(r), sc = this._scale(r.pid);
      if (o) return `<div class="ov"><div class="g dlg"><h3>${r.label_pl}</h3>${o.map(x => `<div class="opt ${x.v === Math.round(d.cur) ? "sel" : ""}" data-a="setopt" data-v="${x.v}">${x.label}</div>`).join("")}<div class="row" style="margin-top:12px"><span class="btn g" data-a="close">Anuluj</span></div></div></div>`;
      const mn = r.min * sc, mx = r.max * sc, st = Math.max(r.step * sc, sc < 1 ? 0.1 : 1);
      return `<div class="ov"><div class="g dlg"><h3>${r.label_pl}</h3><div class="val"><span id="v">${f1(d.val, sc < 1 ? 1 : 0)}</span></div><div class="row" style="align-items:center"><span class="btn g" data-a="dec">−</span><input type="range" min="${mn}" max="${mx}" step="${st}" value="${d.val}" style="flex:1"><span class="btn g" data-a="inc">+</span></div>
        <div class="row mut" style="justify-content:space-between;font-size:16px"><span>${f1(mn, sc < 1 ? 1 : 0)}</span><span>${f1(mx, sc < 1 ? 1 : 0)}</span></div><div class="row" style="margin-top:16px;gap:12px"><span class="btn g" data-a="save">Zapisz</span><span class="btn g" data-a="close">Anuluj</span></div></div></div>`; }
    return "";
  }
  _input(e) { if (e.target.type === "range" && this._dlg && this._dlg.k === "edit") { this._dlg.val = +e.target.value; const v = this._stage.querySelector("#v"); if (v) v.textContent = f1(this._dlg.val, this._scale(this._dlg.row.pid) < 1 ? 1 : 0); } }
  async _write(pid, value) {
    if (!this._hass) return false;
    try { const r = await this._ws({ type: "teklapelletcanv2/write", pid, value }); this._read[pid] = r.value; this._live[pid] = r.value; this._toast("Zapisano: " + f1(r.value, this._scale(pid) < 1 ? 1 : 0)); return true; }
    catch (e) { this._toast(e && e.code === "read_only" ? "Integracja ma token tylko do odczytu" : e && e.code === "unauthorized" ? "Zapis wymaga administratora HA" : "Błąd zapisu: " + ((e && (e.message || e.code)) || "")); return false; }
  }
  _unlock(pin) { const t = (pin || "").replace(/^0+/, ""); const l = this._d.L.levels.find(x => x.pin === t); if (l) { this._lvl = l.level; this._lvlAt = Date.now(); return l.level; } return 0; }
  _click(e) {
    const t = e.target.closest("[data-a],[data-go]"); if (!t) return; const a = t.dataset.a, go = t.dataset.go, cur = this._stack[this._stack.length - 1]; const A = this._d.A;
    if (go) { if (go.startsWith("sched:")) { const [, id, title] = go.split(":"); this._go({ k: "sched", id, title: "Harmonogram - " + this._coTitle(title) }); return; } const s = A.screens[go]; if (s) this._go({ k: "detail", id: go, title: s.t }); else this._go({ k: go, title: go }); return; }
    if (a === "nav") { const id = t.dataset.id; if (id === "home") { this._stack = [{ k: "home" }]; this._render(); } else if (id === "menu") { this._stack = [{ k: "home" }, { k: "menu" }]; this._render(); } else if (id === "power") { this._dlg = { k: "power", on: (this._live["0x2005"] ?? 0) > 0 }; this._renderBody(); } else { const s0 = A.screens[id]; this._stack = [{ k: "home" }, { k: "detail", id, title: s0.t }]; this._render(); } return; }
    if (a === "back") this._back(); else if (a === "home") { this._stack = [{ k: "home" }]; this._render(); } else if (a === "menu") this._go({ k: "menu" }); else if (a === "alarms") this._go({ k: "alarms", title: "Alarmy" });
    else if (a === "pin") { this._dlg = { k: "pin", pin: "" }; this._renderBody(); }
    else if (a === "power") { const v = +t.dataset.v; this._dlg = null; this._write("0x2005", v).then(() => this._renderBody()); }
    else if (a === "close") { this._dlg = null; this._renderBody(); }
    else if (a === "key") { const k = t.dataset.k, d = this._dlg; if (k === "⌫") d.pin = d.pin.slice(0, -1); else if (k === "OK") { const l = this._unlock(d.pin); this._dlg = null; this._toast(l ? "Poziom " + l : "Błędny PIN"); } else if (d.pin.length < 6) d.pin += k; this._renderBody(); }
    else if (a === "gear") { const s = A.screens[cur.id]; this._go({ k: "list", key: t.dataset.key, title: "Nastawy - " + this._coTitle(t.dataset.title), modePid: s.mode || (cur.id === "kociol" ? "0x2002" : null), sched: s.sched }); }
    else if (a === "mode") { this._dlg = { k: "mode", pid: t.dataset.pid, cur: Math.round(this._live[t.dataset.pid] ?? -1) }; this._renderBody(); }
    else if (a === "setmode") { const pid = this._dlg.pid, v = +t.dataset.v; this._dlg = null; this._write(pid, v).then(() => this._renderBody()); }
    else if (a === "edit") { const r = (this._d.M.lists[t.dataset.key] || []).find(x => x.pid === t.dataset.pid); if (r) { const cur0 = this._read[r.pid] ?? this._live[r.pid] ?? (r.default * this._scale(r.pid)); this._dlg = { k: "edit", row: r, cur: cur0, val: cur0 }; this._renderBody(); } }
    else if (a === "setopt") { const pid = this._dlg.row.pid, v = +t.dataset.v; this._dlg = null; this._write(pid, v).then(() => this._renderBody()); }
    else if (a === "dec" || a === "inc") { const r = this._dlg.row, sc = this._scale(r.pid), st = Math.max(r.step * sc, sc < 1 ? 0.1 : 1); this._dlg.val = Math.min(r.max * sc, Math.max(r.min * sc, +(this._dlg.val + (a === "inc" ? st : -st)).toFixed(3))); this._renderBody(); }
    else if (a === "save") { const pid = this._dlg.row.pid, v = this._dlg.val; this._dlg = null; this._write(pid, v).then(() => this._renderBody()); }
    else if (a === "day") { cur.day = +t.dataset.d; cur.mask = undefined; this._renderBody(); }
    else if (a === "hour") { const c = A.schedules.circuits.find(x => x.id === cur.id), pid = c.pids[A.schedules.days[cur.day ?? 0]]; const m = cur.mask !== undefined && cur.maskPid === pid ? cur.mask : Math.round(this._read[pid] ?? 0); cur.mask = m ^ (1 << +t.dataset.h); cur.maskPid = pid; this._renderBody(); }
    else if (a === "schedsave" || a === "schedall") { const c = A.schedules.circuits.find(x => x.id === cur.id), pids = a === "schedall" ? Object.values(c.pids) : [c.pids[A.schedules.days[cur.day ?? 0]]]; const own = c.pids[A.schedules.days[cur.day ?? 0]]; const m = cur.mask !== undefined && cur.maskPid === own ? cur.mask : Math.round(this._read[own] ?? 0);
      Promise.all(pids.map(p => this._write(p, m & 0xFFFFFF))).then(r => { if (r.every(Boolean)) this._toast("Harmonogram zapisany"); }); }
  }
}
if (!customElements.get("teklapelletcan-modern-card")) customElements.define("teklapelletcan-modern-card", TeklaPelletCANModernCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "teklapelletcan-modern-card", name: "TeklaPelletCAN (Modern Glass, poziomo)", description: "Panel Estyma w wyglądzie aplikacji Android: ten sam układ ekranów, menu i PID-y, proporcje panelu 480:272", preview: false });
})();
