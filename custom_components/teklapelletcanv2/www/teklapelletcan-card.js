/* TeklaPelletCAN-card v0.2 - karta Lovelace: panel Estyma igneoTouch, zawartosc 1:1 wg firmware FW2213TK, dane na zywo z modulu.
   Typ karty: custom:teklapelletcan-card   Opcje: entry_id (gdy kilka modulow), level (0-3, na sztywno; bez tego poziom ustawia PIN wpisany w menu: Menu > Poziom menu (PIN)), title.
   Home: skladany warstwowo z bitmap panelu (stan palnika z tabeli, zadana z AUTO/MAN, dolny pasek zalezny od konfiguracji 0x2105/0x2106, paski stanu). Menu i listy nastaw: zakres wg poziomu PIN (900/999/... z access_levels.json); edycja nastaw przez okna (przelacznik, wybor, liczba z suwakiem i przyciskami +/-) i zapis przez integracje (dostepny dla kazdego uzytkownika, o ile konfiguracja integracji ma wlaczony zapis; modul robi odczyt zwrotny).
   Ekrany podrzedne (Kociol, Palnik, CO, CWU...) sa na razie obrazami z firmware z kilkoma zywymi polami - przebudowa warstwowa w toku. Szczegoly: ha/README.md. */
const BASE = "/teklapelletcanv2/";
const FONT = "'RCond','Roboto Condensed','Arial Narrow',sans-serif";
if (document.fonts && !window.__tpcFont) { window.__tpcFont = 1;   // czcionka panelu (Roboto Condensed) dolaczona do karty; @font-face musi byc w dokumencie, nie w shadow DOM
  [["rc-latin.woff2", "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"], ["rc-latin-ext.woff2", "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF"]].forEach(([f, r]) => { try { const ff = new FontFace("RCond", "url(" + BASE + "fonts/" + f + ")", { unicodeRange: r }); ff.load().then(x => document.fonts.add(x)).catch(() => {}); } catch (e) {} }); }
const FONT_PX = [12, 20, 26, 36, 64, 92];
const SCREEN_BY_ROW = {0:"KOCIOL",1:"PALNIK",2:"OGRZEWANIE1",3:"OGRZEWANIE2",4:"OGRZEWANIE3",5:"OGRZEWANIE4",6:"CWU",7:"SOLARY",8:"BUFOR",9:"KASKADA",10:"MAGAZYN",11:"ALARMY",12:"INFO",17:"TEST_WYJSC",18:"STATYSTYKI",19:"SIEC",20:"INTERNET"};
const OPS = {">=":(a,b)=>a>=b,"!=":(a,b)=>a!=b,"==":(a,b)=>a==b,"<=":(a,b)=>a<=b,">":(a,b)=>a>b,"<":(a,b)=>a<b};
const CFG_DEFAULT = {"0x2105":2,"0x2106":1,"0x2107":0,"0x2108":0,"0x350C":0,"0x3525":0};
const CSS = `:host{display:block}ha-card{overflow:hidden;background:#0f1218}
.wrap{position:relative;width:100%;background:#0f1218}.stage{position:relative;width:100%}
.scr{position:relative;width:480px;height:272px;background-size:480px 272px;cursor:pointer;transform-origin:0 0}.dlg{position:absolute;left:0;top:0;width:480px;height:272px;background-size:480px 272px}.dyn{position:absolute;white-space:nowrap;overflow:visible;font-stretch:condensed}
.list{max-width:480px;margin:0 auto;color:#e8ecf4;font:15px system-ui,sans-serif;min-height:272px;background:#1a1f2a}
.hd{display:flex;align-items:center;gap:10px;padding:10px 14px;border-bottom:1px solid #2a3040;font-weight:600}.hd button{background:none;border:0;color:#e8703a;font-size:20px;cursor:pointer}
.row{display:flex;justify-content:space-between;gap:8px;padding:12px 14px;border-bottom:1px solid #232938;cursor:pointer}.row:hover{background:#222a38}.row .v{color:#e8703a;white-space:nowrap}.mut{color:#8b93a7;padding:14px}
.t{position:absolute;color:#fff;white-space:pre}.plist{scrollbar-width:none}.plist::-webkit-scrollbar{display:none}.scr{font-family:'RCond','Roboto Condensed','Arial Narrow',sans-serif}.dlgx{position:absolute;inset:0;z-index:8;background:rgba(0,0,0,.55)}.dlgx .box{position:absolute;left:20px;top:25px;width:440px;height:242px;box-sizing:border-box;background:url(${BASE}ic/112.png) 0 0 no-repeat,url(${BASE}ic/113.png) 100% 0 no-repeat,url(${BASE}ic/114.png) 0 0 repeat-x;color:#fff;padding:0}.dlgx .tt{position:absolute;left:0;right:0;top:6px;text-align:center;font:26px/32px 'RCond','Roboto Condensed','Arial Narrow',sans-serif}.dlgx .btns{position:absolute;right:18px;bottom:19px;display:flex;gap:8px}.pb2{background:linear-gradient(#6a6a6a,#444);border:1px solid #2a2a2a;border-radius:4px;color:#eee;font:22px/36px 'RCond','Roboto Condensed','Arial Narrow',sans-serif;padding:0 6px;min-width:52px;box-sizing:border-box;height:36px;text-align:center;cursor:pointer}.pb2.sel{background:linear-gradient(#d9803a,#b4601f)}.pbtn{position:absolute;width:52px;height:36px;background:linear-gradient(#7a7a7a,#4d4d4d);border:1px solid #2a2a2a;border-radius:4px;color:#e6e6e6;text-shadow:0 0 1px #fff;font:bold 40px/32px 'RCond','Roboto Condensed','Arial Narrow',sans-serif;text-align:center;cursor:pointer}.pin4,.fuel,.pwr{position:absolute;left:0;top:0;right:0;bottom:0}.dlgx .radios{margin:50px 16px 60px;display:flex;flex-direction:column;gap:6px}.dlgx .num{margin:48px 24px 56px}.dlgx .er{color:#ff9a8a;font:15px/18px 'RCond','Roboto Condensed','Arial Narrow',sans-serif}.dlgx .big{font:54px/60px 'RCond','Roboto Condensed','Arial Narrow',sans-serif;text-align:center;color:#fff}.dlgx .rowb{display:flex;gap:6px;margin-top:6px}.dlgx .rowb button{flex:1;background:linear-gradient(#6a6a6a,#444);border:1px solid #2a2a2a;border-radius:4px;color:#eee;font:20px/30px 'RCond','Roboto Condensed','Arial Narrow',sans-serif;cursor:pointer}.badge{position:absolute;background:linear-gradient(#4a4a4a,#262626);border:1px solid #5a5a5a;border-radius:5px;color:#fff;cursor:pointer}.cell{position:absolute;top:197px;height:75px;background-size:100% 100%;cursor:pointer}.cell img{pointer-events:none}.home img{pointer-events:none}.st{position:absolute;right:6px;top:4px;font:11px system-ui,sans-serif;color:#ffb066;background:#000a;border-radius:6px;padding:2px 6px;pointer-events:none;z-index:5}`;
let LOAD = null;
function loadAll() {   // rdzen (menu, poziomy PIN, model aplikacji); ekrany obrazkowe i pelny model list ladowane na zadanie
  if (LOAD) return LOAD;
  LOAD = Promise.all([fetch(BASE + "model.json").then(r => r.json()), fetch(BASE + "access_levels.json").then(r => r.json()), fetch(BASE + "app.json").then(r => r.json())]).then(([M, L, A]) => {
    const d = { S: {}, M, L, A, MM: null }; (window.requestIdleCallback || (f => setTimeout(f, 300)))(() => [11, 12, 13, 28, 31, 32, 52, 58, 60, 72, 73, 74, 77, 85, 88, 91, 92, 93, 105, 115, 122, 128, 138, 144, 146, 158, 159].forEach(i => { new Image().src = BASE + "ic/" + i + ".png"; })); return d; });
  return LOAD;
}
class TeklaPelletCANCard extends HTMLElement {
  setConfig(c) { this._cfg = Object.assign({}, c || {}); if (this._wrap) this._wrap.style.maxWidth = this._cfg.max_width ? this._cfg.max_width + "px" : ""; this._stack = ["SCR:HOME:Ekran glowny:HOME:-1"]; this._live = {}; this._read = {}; this._conn = null; this._lvl = 0; this._lvlAt = 0; if (this._root) this._render(); }
  connectedCallback() {
    if (!this._root) { this._root = this.attachShadow({ mode: "open" }); this._root.innerHTML = "<style>" + CSS + "</style><ha-card><div class='wrap'><div class='stage'></div></div></ha-card>"; this._stage = this._root.querySelector(".stage"); this._wrap = this._root.querySelector(".wrap");
      new ResizeObserver(() => this._fit()).observe(this._wrap); if (window.IntersectionObserver) new IntersectionObserver(es => { this._vis = es[0].isIntersecting; if (this._vis) this._tick(); }).observe(this); }
    loadAll().then(d => { this._d = d; this._render(); this._timer = setInterval(() => { if (!document.hidden && this._vis !== false) this._tick(); }, 1000); }).catch(e => { this._stage.textContent = "Błąd ładowania panelu: " + e; });
    this._subscribe();
  }
  disconnectedCallback() { clearInterval(this._timer); if (this._unsub) { this._unsub.then(f => f()).catch(() => {}); this._unsub = null; } }
  set hass(h) { this._hass = h; if (this.isConnected && !this._unsub) this._subscribe(); }
  _subscribe() {
    if (!this._hass || this._unsub || !this._hass.connection) return;
    const msg = { type: "teklapelletcanv2/subscribe" }; if (this._cfg && this._cfg.entry_id) msg.entry_id = this._cfg.entry_id;
    this._unsub = this._hass.connection.subscribeMessage(ev => { this._live = ev.values || {}; this._conn = !!ev.connected; this._tick(); }, msg);
    this._unsub.catch(() => { this._unsub = null; this._conn = null; });
  }
  getCardSize() { return 6; }
  static getStubConfig() { return {}; }
  get level() { if (this._cfg && this._cfg.level !== undefined) return +this._cfg.level; if (this._lvl > 0 && Date.now() - this._lvlAt > 300000) this._lvl = 0; return this._lvl || 0; }
  _unlock(pin) { const t = (pin || "").replace(/^0+/, ""); const l = this._d.L.levels.find(x => String(+x.pin) === t); if (l) { this._lvl = l.level; this._lvlAt = Date.now(); return true; } return false; }
  _keyBtn() { const b = this._root.querySelector(".key"); if (b) b.textContent = "\u{1F511} " + (this.level || ""); }
  _cfgVal(pid) { const v = this._live[pid]; return v === undefined ? CFG_DEFAULT[pid] : v; }
  _visible(r) { if ((r.level_min || 0) > this.level) return false; return (r.config_cond || []).every(x => (OPS[x.op] || (() => true))(this._cfgVal(x.pid) ?? 0, x.val)); }
  _fit() { const sc = this._stage.querySelector(".scr"); if (!sc) return; const k = this._wrap.clientWidth / 480; sc.style.transform = "scale(" + k + ")"; this._stage.style.height = Math.round(272 * k) + "px"; }
  _liveVal(b) { const v = this._live[b.pid]; return v === undefined ? undefined : v; }
  _text(f) {
    const d = new Date();
    if (f.widget === "0x20016a24") return d.getHours() + ":" + String(d.getMinutes()).padStart(2, "0");          // HOME: zegar (czas HA)
    if (f.widget === "0x2001b398" && this._live["0x3601"] !== undefined) return Math.round(this._live["0x3601"]) + "kg";   // HOME: paliwo (0x3601, kg)
    const b = (f.bind || []).find(x => this._liveVal(x) !== undefined); if (!b) return (f.template || "").replace("{}", "");
    const m = /(\d+\.(\d+))/.exec(f.sample || ""), dec = m ? m[2].length : 0; return (f.sample || "").replace(/-?\d+(\.\d+)?/, this._liveVal(b).toFixed(dec));
  }
  _tick() {
    if (!this._stage) return;
    if (this._d && this._stack[this._stack.length - 1].startsWith("SCR:HOME")) this._home(this._stage); else if (this._d) this._rerender();
    this._stage.querySelectorAll(".dyn").forEach(e => { e.textContent = this._text(e._f); });
    let st = this._wrap.querySelector(".st"); const txt = this._conn === false ? "offline - ostatnie wartości" : this._conn === null ? "brak danych z modułu" : "";
    if (txt) { if (!st) { st = document.createElement("div"); st.className = "st"; this._wrap.append(st); } st.textContent = txt; } else if (st) st.remove();
  }
  _go(stack) { this._stack = stack; this._render(); }
  _render() {
    if (!this._d || !this._stage) return; const { M } = this._d, cur = this._stack[this._stack.length - 1], s = this._stage; s.innerHTML = ""; s.style.height = "";
    if (cur === "MENU") { this._menuView(s); return; }
    if (cur.startsWith("SCR:HOME")) { this._home(s); return; }
    if (this._layered(cur) && this._d.A.screens[this._layered(cur)]) { this._scr2(s, this._layered(cur), cur); return; }
    if (cur.startsWith("CFG")) { this._cfgView(s); return; }
    if (cur.startsWith("SCR:")) { const [, node, title, target, row] = cur.split(":"); if (!this._d.S[node]) { s.innerHTML = "<div class='list'><div class='mut'>Ładowanie…</div></div>"; fetch(BASE + "screens/" + node + ".json").then(r => r.ok ? r.json() : null).then(j => { if (j) this._d.S[node] = j; if (this._stack[this._stack.length - 1] === cur) this._render(); }).catch(() => {}); return; } this._screen(s, node, title, target, row); return; }
    if (cur.startsWith("LISTA:")) { const [, key, title] = cur.split(":"); this._listView(s, cur, key, title); return; }
    const m = document.createElement("div"); m.className = "list"; m.append(this._head((M.nodes[cur] || {}).title || cur)); s.append(m);
  }
  // ===== Home warstwowy (zywy), edycja nastaw, PIN =====
  _pv(p) { const v = this._live[p]; return v === undefined ? undefined : v; }
  _ic(id) { return BASE + "ic/" + id + ".png"; }
  _el(tag, cls, css, txt) { const e = document.createElement(tag); if (cls) e.className = cls; if (css) Object.assign(e.style, css); if (txt !== undefined) e.textContent = txt; return e; }
  _upd(box, el, kind, fn) {   // rejestruje aktualizator elementu: zapis do DOM tylko gdy wartosc sie zmienila
    const f = () => { const v = fn(); if (el._v === v) return; el._v = v; if (kind === "t") el.textContent = v; else if (kind === "img") { if (v) { if (el.getAttribute("src") !== v) el.src = v; el.style.display = ""; } else el.style.display = "none"; } else if (kind === "op") el.style.opacity = v; else if (kind === "col") el.style.color = v; else if (kind === "disp") el.style.display = v ? "" : "none"; };
    f(); box._u.push(f);
  }
  _mk(s, cls, sig) {   // zwraca istniejacy ekran (po aktualizacji wartosci) albo null, gdy trzeba zbudowac od nowa
    const box = s.querySelector(".scr." + cls); if (box && box._sig === sig) { box._u.forEach(f => f()); return box; }
    s.innerHTML = ""; return null;
  }
  _rt(box, rect, font, align, text) {   // tekst w prostokacie jak w firmware panelu (rect z screens/*.json; fonty 0..5 = 12/20/26/36/64/92 px)
    const px = FONT_PX[font], e = this._el("div", "t", { left: rect[0] + "px", top: rect[1] + Math.round(px * 0.165) + "px", width: rect[2] + "px", height: rect[3] + "px", textAlign: ["left", "center", "right"][align], font: px + "px/" + px + "px " + FONT });
    if (text !== undefined) e.textContent = text; box.append(e); return e;
  }
  _pic(box, src, x, y, css) { const e = this._el("img", "", Object.assign({ position: "absolute", left: x + "px", top: y + "px" }, css)); if (src) e.src = src; box.append(e); return e; }
  _home(s) {
    const A = this._d.A, co = Math.max(0, Math.min(4, Math.round(this._cfgVal("0x2105") ?? 1))), cwu = (this._cfgVal("0x2106") ?? 0) !== 0, sig = JSON.stringify(["home", co, cwu, this.level]);
    if (this._mk(s, "home", sig)) return;
    const box = this._el("div", "scr home", { background: "#000", cursor: "default" }); box._sig = sig; box._u = [];
    const U = (el, k, fn) => this._upd(box, el, k, fn), pv = p => this._live[p];
    const setv = () => { const r4 = pv("0x2004"), r3 = pv("0x2003"); return r4 !== undefined && r4 >= 60 ? r4 : r3; }, prog = () => Math.round(pv("0x2002") ?? 2), st = () => Math.round(pv("0x2007") ?? 0);
    const clock = this._rt(box, [0, 5, 55, 25], 1, 2); U(clock, "t", () => { const d = new Date(); return d.getHours() + ":" + String(d.getMinutes()).padStart(2, "0"); });
    const day = this._rt(box, [130, 4, 220, 26], 1, 1); U(day, "t", () => ["Niedziela", "Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota"][new Date().getDay()]);
    const img = this._pic(box, "", 35, 38); U(img, "img", () => this._ic(A.boiler_images[String(Math.round(pv("0x370A") ?? 2))] || 12));
    const temp = this._rt(box, [180, 35, 157, 104], 5, 1); U(temp, "t", () => pv("0x2001") === undefined ? "--" : pv("0x2001").toFixed(1));
    const stx = this._el("div", "t", { left: "134px", top: "132px", width: "250px", textAlign: "center", font: "36px/42px " + FONT }); U(stx, "t", () => A.status.burner[st()] || ""); U(stx, "col", () => st() === 10 ? "#ff5a4a" : "#fff"); box.append(stx);
    const b = this._el("div", "badge", { left: "348px", top: "58px", width: "132px", height: "36px" }), bm = this._el("img", "", { position: "absolute", left: "50px", top: "-5px" });
    const bn = this._rt(b, [10, -5, 36, 44], 3, 1); bn.style.left = "10px"; bn.style.top = "-3px"; U(bn, "t", () => setv() === undefined ? "0" : String(Math.round(setv()))); U(bm, "img", () => this._ic(prog() === 1 || prog() === 3 ? 128 : 122)); b.append(bm); b.onclick = () => this._open({ row: 0, title_pl: "Kociol", target: "KOCIOL" }); box.append(b);
    // dolny pasek: 7 stalych slotow (jak w panelu): menu, paliwo, palnik, CO1, CO2, CWU, zasilanie; nieskonfigurowane = puste pole
    const W = 480 / 7, slots = [{ k: "menu" }, { k: "fuel" }, { k: "burner" }, { k: "co", n: 1, on: co >= 1 }, { k: "co", n: 2, on: co >= 2 }, { k: "cwu", on: cwu }, { k: "power" }];
    slots.forEach((c, i) => {
      const on = c.on !== false, hasBar = on && (c.k === "burner" || c.k === "co" || c.k === "cwu" || c.k === "power"), x0 = i * W, cell = this._el("div", "cell", { left: x0 + "px", width: W + "px", backgroundImage: "url(" + this._ic(hasBar ? 74 : (i === 0 ? 76 : 73)) + ")" });
      if (!on) { box.append(cell); return; }
      if (hasBar) { const l = this._el("img", "", { position: "absolute", left: "0px", top: "0px", width: W + "px", display: "none" });
        U(l, "img", () => c.k === "burner" ? (st() >= 1 && st() <= 8 ? this._ic(31) : "") : c.k === "power" ? ((pv("0x2005") ?? 0) === 1 ? this._ic(28) : "") : c.k === "cwu" ? ((pv("0x2014") ?? 0) > 0 ? this._ic(32) : "") : ((pv("0x" + (0x2064 + c.n - 1).toString(16).toUpperCase()) ?? 0) > 0 ? this._ic(32) : "")); cell.append(l); }
      const ic = (id, iw, top, css) => { const e = this._el("img", "", Object.assign({ position: "absolute", left: Math.round((W - iw) / 2) + "px", top: top + "px" }, css)); e.src = this._ic(id); cell.append(e); return e; };
      if (c.k === "menu") ic(77, 30, 29);
      else if (c.k === "fuel") { ic(52, 34, 32); const kg = this._rt(cell, [13, 5, 41, 15], 0, 1); kg.style.left = "13px"; kg.style.top = "5px"; U(kg, "t", () => pv("0x3601") === undefined ? "--" : Math.round(pv("0x3601")) + "kg"); }
      else if (c.k === "burner") { ic(85, 39, 17, { mixBlendMode: "lighten" }); if (this.level < 1) ic(72, 10, 23, { marginLeft: "34px" }); }
      else if (c.k === "co") ic(c.n === 1 ? 144 : c.n === 2 ? 146 : 86, 41, 24);
      else if (c.k === "cwu") ic(88, 39, 12, { mixBlendMode: "lighten" });
      else if (c.k === "power") ic(115, 41, 22);
      cell.onclick = () => this._homeTap(c); box.append(cell);
    });
    s.append(box); this._fit();
  }
  _homeTap(c) {
    if (c.k === "menu") this._go(this._stack.concat(["MENU"]));
    else if (c.k === "fuel") this._fuelDialog();
    else if (c.k === "power") this._powerDialog();
    else if (c.k === "burner") this._open({ row: 1, title_pl: "Palnik", target: "PALNIK" });
    else if (c.k === "co") this._open({ row: 1 + c.n, title_pl: "Ogrzewanie " + c.n, target: "OGRZEWANIE" });
    else if (c.k === "cwu") this._open({ row: 6, title_pl: "Ciepla woda", target: "CWU" });
  }
  async _write(pid, value) {
    try { const r = await this._hass.callWS(Object.assign({ type: "teklapelletcanv2/write", pid, value }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})); this._read[pid] = r && r.value !== undefined ? r.value : value; this._live[pid] = this._read[pid]; return null; }
    catch (e) { const m = (e && (e.message || e.code)) || String(e); return m.length > 140 ? "Zapis nie powiódł się." : m; }
  }
  _stepper(init, lo, hi, steps, onChange, fmt) {
    const w = this._el("div", "num"), val = this._el("div", "big"), rng = this._el("input"), row = this._el("div", "rowb"); rng.type = "range"; rng.min = lo; rng.max = hi; rng.step = Math.min(...steps.map(Math.abs).filter(x => x > 0)) || 1;
    let v = Math.min(hi, Math.max(lo, init)); const upd = (nv, fire) => { v = Math.min(hi, Math.max(lo, Math.round(nv * 1000) / 1000)); val.textContent = fmt(v); rng.value = v; if (fire) onChange(v); }; upd(v, false);
    steps.forEach(d => { const b = this._el("button", "", null, (d > 0 ? "+" : "−") + Math.abs(d)); b.onclick = () => upd(v + d, true); row.append(b); });
    rng.oninput = () => upd(+rng.value, false); rng.onchange = () => onChange(+rng.value); w.append(val, rng, row); w._get = () => v; return w;
  }
  _mm() { const d = this._d; return d.MM ? Promise.resolve(d.MM) : (d._mmp = d._mmp || fetch(BASE + "model.min.json").then(r => r.json()).then(j => (d.MM = j))); }
  _norm(r) {   // wiersz listy (model.min) lub konfiguracji (app.json) -> wspolny opis
    const sc = ((this._d.MM.pids || {})[r.pid] || [])[5] || 1, o = {}; let opts = null;
    if (Array.isArray(r.options)) { opts = {}; r.options.forEach(x => { opts[x.v] = x.label; }); }
    else if (r.options && typeof r.options === "object") { opts = {}; Object.keys(r.options).forEach(k => { opts[+k] = r.options[k]; }); }
    else if (Array.isArray(r.options_dialog)) { opts = {}; r.options_dialog.slice(1).forEach((x, i) => { opts[i] = x; }); }
    return { pid: r.pid, label: (r.label_pl || r.label || r.name || "").trim(), min: (r.min ?? 0) * sc, max: (r.max ?? 0) * sc, step: ((r.step > 0 ? r.step : 1) * sc), sc, kind: r.kind, dialog: r.dialog, opts, level: r.level_min || 0 };
  }
  _fmtRow(n, v) {
    if (v === undefined) return "…"; if (n.opts && n.opts[Math.round(v)] !== undefined) return n.opts[Math.round(v)];
    if (n.kind === "switch") return v ? "Włączone" : "Wyłączone"; return n.sc < 1 || n.step < 1 ? (+v).toFixed(1) : String(Math.round(v));
  }
  _editRow(n, after) {
    if (this.level < n.level) { this._pinDialog(); return; }
    const err = this._el("div", "er"), save = async v => { err.textContent = ""; const e = await this._write(n.pid, v); if (e) { err.textContent = e; return false; } after && after(); return true; };
    if (n.kind === "switch" && !(n.opts && n.dialog === "radio")) { const cur = this._read[n.pid] ?? this._live[n.pid] ?? 0; this._write(n.pid, cur ? 0 : 1).then(e => { if (e) this._dlg(n.label, this._el("div", "er", null, e), [["OK", () => true]]); else after && after(); }); return; }
    if (n.opts) { const wrap = this._el("div", "radios"), cur = Math.round(this._read[n.pid] ?? this._live[n.pid] ?? -1); Object.keys(n.opts).forEach(k => { const b = this._el("button", +k === cur ? "sel" : "", null, n.opts[k]); b.onclick = async () => { if (await save(+k)) wrap.closest(".dlgx").remove(); }; wrap.append(b); }); wrap.append(err); this._dlg(n.label, wrap, [["Anuluj", () => true]]); return; }
    const cur = this._read[n.pid] ?? this._live[n.pid] ?? n.min, decimals = n.step < 1, st = [-n.step * (n.step >= 1 && n.max - n.min > 40 ? 5 : 1) , -n.step, n.step, n.step * (n.step >= 1 && n.max - n.min > 40 ? 5 : 1)].filter((x, i, a) => a.indexOf(x) === i);
    const body = this._stepper(cur, n.min, n.max, st, () => {}, v => (decimals ? v.toFixed(1) : String(Math.round(v)))), wrap = this._el("div"); wrap.append(body, err);
    this._dlg(n.label, wrap, [["Zapisz", () => { save(body._get()).then(ok => { if (ok) wrap.closest(".dlgx").remove(); }); return false; }, "ok"], ["Anuluj", () => true]]);
  }
  _rowsView(s, cur, title, rows, readPids, left, leftCb) {
    const draw = () => this._plist(s, { left: left || "< MENU", leftCb: leftCb || (() => this._go(this._stack.slice(0, -1))), title, rows: rows.map(n => { const v = this._read[n.pid] ?? this._live[n.pid], sw = n.kind === "switch" && !(n.opts && n.dialog === "radio"); return { label: n.label, value: sw ? undefined : this._fmtRow(n, v), toggle: sw ? (v === undefined ? 0 : v ? 1 : 0) : undefined, cb: () => this._editRow(n, draw) }; }) });
    draw();
    if (this._hass) { const chunks = []; for (let i = 0; i < readPids.length; i += 12) chunks.push(readPids.slice(i, i + 12)); const poll = (n) => { chunks.forEach(c => this._hass.callWS(Object.assign({ type: "teklapelletcanv2/read", pids: c }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { Object.assign(this._read, v); if (this._stack[this._stack.length - 1] === cur && !this._stage.querySelector(".dlgx")) draw(); }).catch(() => {})); if (n < 6) setTimeout(() => { if (this._stack[this._stack.length - 1] === cur) poll(n + 1); }, 1500); }; poll(0); }
  }
  _listView(s, cur, key, title) {
    if (!this._d.MM) { s.innerHTML = "<div class='list'><div class='mut'>Ładowanie…</div></div>"; this._mm().then(() => { if (this._stack[this._stack.length - 1] === cur) this._render(); }); return; }
    const rows = (this._d.MM.lists[key] || []).filter(r => r.pid && (r.level_min || 0) <= this.level).filter(r => r.kind !== "chart_or_special").map(r => this._norm(r));
    this._rowsView(s, cur, "NASTAWY", rows, rows.map(r => r.pid), "< " + (({ "Kociol": "KOCIOŁ", "Ciepla woda": "WODA", "Cwu": "WODA" })[title] || title.toUpperCase()));
  }
  _cfgView(s) {
    if (!this._d.MM) { s.innerHTML = "<div class='list'><div class='mut'>Ładowanie…</div></div>"; this._mm().then(() => { if (this._stack[this._stack.length - 1] === "CFG") this._render(); }); return; }
    const rows = (this._d.A.config || []).filter(r => (r.level_min || 0) <= this.level).map(r => this._norm(r));
    this._rowsView(s, "CFG", "KONFIGURACJA", rows, rows.map(r => r.pid));
  }
  // ===== Ekrany podrzedne skladane warstwowo (Kociol, Palnik, Ogrzewanie, CWU, Bufor, Solary, Magazyn, Kaskada) =====
  _layered(cur) { const n = cur.startsWith("SCR:") ? cur.split(":")[1] : ""; return ({ KOCIOL: "kociol", PALNIK: "palnik", OGRZEWANIE1: "co1", OGRZEWANIE2: "co2", OGRZEWANIE3: "co3", OGRZEWANIE4: "co4", CWU: "cwu", BUFOR: "bufor", SOLARY: "solary", MAGAZYN: "magazyn", KASKADA: "kaskada" })[n] || null; }
  _scr2(s, id, cur) {
    const A = this._d.A, def = A.screens[id], lvl = this.level, pv = p => (p ? this._live[p] : undefined);
    const barOn = (def.bar || []).filter(b => !b.c || (pv(b.c) ?? 1) !== 0).map(b => b.p).join(","), sig = JSON.stringify(["l2", id, lvl, barOn]); if (this._mk(s, "l2", sig)) return;
    const box = this._el("div", "scr l2", { background: "#2a2a2a", cursor: "default" }); box._sig = sig; box._u = [];
    const U = (el, k, fn) => this._upd(box, el, k, fn), F = FONT, rt = (r, f, a, t) => this._rt(box, r, f, a, t), pic = (src, x, y, css) => this._pic(box, src, x, y, css);
    const modePid = id === "kociol" ? "0x2002" : def.mode, prog = () => modePid ? Math.round(pv(modePid) ?? 0) : null;
    this._chrome(box, "< MENU", () => this._go(this._stack.slice(0, -1)), (id === "cwu" ? "Woda" : def.t).toUpperCase());
    const num = (p, d) => pv(p) === undefined ? "--" : (+pv(p)).toFixed(d), stName = () => id === "palnik" ? (A.status.burner[Math.round(pv("0x2007") ?? 0)] || "") : def.status ? (A.status.ch[Math.round(pv(def.status) ?? 0)] || "") : def.state === "solar" ? (A.status.solar[Math.round(pv(def.stateP) ?? 0)] || "") : "";
    const stText = (x, y, w) => { const e = this._el("div", "t", { left: x + "px", top: y + "px", width: w + "px", textAlign: "center", font: "36px/42px " + F }); box.append(e); U(e, "t", stName); return e; };
    // obrazy w naturalnych rozmiarach i polozeniach jak w panelu (dopasowane do zrzutow oryginalu)
    if (id === "kociol") { const im = pic("", 40, 70); U(im, "img", () => this._ic(A.boiler_images[String(Math.round(pv("0x370A") ?? 2))] || 12)); rt([180, 65, 157, 104], 5, 1); const t = box.lastChild; U(t, "t", () => num("0x2001", 1)); }
    else if (id === "palnik") { pic(BASE + "img/panel_burner.png", 40, 90); rt([103, 127, 12, 15], 0, 2, "F1"); const e = stText(55, 48, 200); e.style.textAlign = "left"; U(e, "col", () => Math.round(pv("0x2007") ?? 0) === 10 ? "#ff5a4a" : "#fff");
      [["spalanie[kg/h]", "0x3710", 1, [270, 50]], ["moc[kW]", "0x3706", 1, [270, 75]], ["moc[%]", "0x4005", 0, [270, 100]], ["jasność", "0x2250", 0, [270, 125]], ["T. palnika", "0x226C", 0, [270, 175]]].forEach(([n, p, d, xy]) => { const t = rt([xy[0], xy[1], 200, 25], 1, 1); U(t, "t", () => n + "=" + num(p, d)); }); }
    else if (id.startsWith("co")) { pic(BASE + "img/panel_radiator.png", 80, 113); stText(225, 185, 250); const t70 = rt([71, 80, 26, 32], 2, 1); U(t70, "t", () => pv("0x22D5") === undefined ? "" : String(Math.round(pv("0x22D5")))); }
    else if (id === "cwu") { pic(BASE + "img/panel_tank_cwu.png", 100, 60); const t = rt([180, 50, 157, 104], 5, 1); U(t, "t", () => num("0x2110", 1)); }
    else if (id === "bufor") { pic(BASE + "img/panel_tank_buffer.png", 77, 65); let t = rt([0, 50, 300, 73], 4, 2); U(t, "t", () => num("0x2112", 1)); rt([320, 58, 67, 44], 3, 0, "0°C"); t = rt([0, 135, 300, 73], 4, 2); U(t, "t", () => num("0x2113", 1)); t = rt([320, 143, 67, 44], 3, 0); U(t, "t", () => Math.round(pv("0x2115") ?? 65) + "°C"); }
    else if (id === "solary") { pic(BASE + "img/panel_solar.png", 80, 57); let t = rt([0, 52, 90, 44], 3, 2); U(t, "t", () => num("0x2109", 1)); t = rt([0, 168, 150, 44], 3, 2); U(t, "t", () => num("0x2103", 1)); t = rt([256, 57, 200, 73], 4, 0); U(t, "t", () => num("0x2102", 1)); t = rt([258, 154, 200, 44], 3, 0); U(t, "t", () => "P=" + Math.round(pv("0x2101") ?? 0) + "W"); const e = stText(256, 116, 200); e.style.textAlign = "left"; e.style.left = "368px"; e.style.top = "112px"; e.style.width = "110px"; }
    else if (id === "kaskada") { [["MASTER", 58, "0x2001", "0x3511", "1"], ["SLAVE 1", 158, null, "0x3512", "2"]].forEach(([n, x, tp, np, nn]) => { pic(this._ic(14), x, 70); rt([x - 8, 180, 70, 20], 0, 1, n); const t = rt([x - 8, 100, 70, 50], 1, 1); U(t, "t", () => tp ? num(tp, 1) + "°" : "---"); rt([x + 17, 90, 45, 50], 0, 1, "7°"); const nt = rt([x + 22, 150, 45, 50], 0, 1, nn); }); rt([205, 195, 200, 70], 1, 1, "Stopień mocy 0"); }
    else if (id === "magazyn") { pic(BASE + "img/panel_warehouse.png", 100, 80); }
    if (modePid || def.pill) {
      const setv = () => { if (id === "kociol") { const r4 = pv("0x2004"); return r4 !== undefined && r4 >= 60 ? r4 : pv("0x2003"); } return def.pill ? pv(def.pill) : undefined; }, wide = id === "cwu";
      const bt = this._el("div", "badge", { left: "348px", top: "58px", width: "132px", height: "36px" }); if (id === "cwu") bt.style.top = "70px"; else if (id.startsWith("co")) bt.style.top = "65px";
      if (id === "kociol" || id === "cwu") { const bn = this._rt(bt, [10, -5, 36, 44], 3, 1); bn.style.left = "10px"; bn.style.top = "-3px"; U(bn, "t", () => setv() === undefined ? "0" : String(Math.round(setv()))); }
      const m = this._el("img", "", id === "kociol" ? { position: "absolute", left: "50px", top: "-5px" } : { position: "absolute", right: "10px", top: "0px" }); U(m, "img", () => { const p = prog(); const i = id === "kociol" ? (p === 1 || p === 3 ? 128 : 122) : (A.program_modes.find(x => x.v === p) || {}).icon; return i ? this._ic(i) : ""; }); bt.append(m);
      if (modePid) bt.onclick = () => this._modeDialog(id, modePid, prog()); box.append(bt); }
    const sc = A.schedules.circuits.find(c => c.id === def.sched);
    if (sc) { const key = ["Nd", "Pn", "Wt", "Sr", "Cz", "Pt", "Sb"][new Date().getDay()], pid = sc.pids[key];
      const sb = this._el("div", "badge", { left: "347px", top: "112px", width: "133px", height: "36px" }); const ruler = this._el("img", "", { position: "absolute", left: "9px", top: "16px" }); ruler.src = this._ic(158); sb.append(ruler);
      const blocks = []; for (let h = 0; h < 24; h++) { const sp = this._el("span", "", { position: "absolute", left: 11 + h * 4.1 + "px", top: "8px", width: "4.1px", height: "9px", background: "#e51d1d", display: "none" }); sb.append(sp); blocks.push(sp); }
      box._u.push(() => { const m = this._sched && this._sched[id]; if (m !== undefined) blocks.forEach((sp, h) => { const on = ((m >> h) & 1) ? "" : "none"; if (sp.style.display !== on) sp.style.display = on; }); });
      sb.onclick = () => this._go(this._stack.concat(["SCR:PROGRAM:Program:PROGRAM:-1"])); box.append(sb);
      const hr = new Date().getHours(); if (this._hass && pid && (!this._sched || this._sched[id] === undefined || this._schedAt !== hr)) { this._schedAt = hr; this._sched = this._sched || {}; this._hass.callWS(Object.assign({ type: "teklapelletcanv2/read", pids: [pid] }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { if (v[pid] !== undefined) { this._sched[id] = Math.round(v[pid]); this._rerender(); } }).catch(() => {}); } }
    const bar = this._el("div", "", { position: "absolute", left: 0, top: "226px", width: "480px", height: "46px", background: "linear-gradient(#3a3a3a,#2a2a2a)" }); box.append(bar);
    (def.bar || []).filter(b => !b.c || (pv(b.c) ?? 1) !== 0).forEach((b, i) => { const im = this._el("img", "", { position: "absolute", left: i * 40 + 20 + "px", top: "23px", transform: "translate(-50%,-50%)", maxHeight: "34px", maxWidth: "34px" });
      U(im, "img", () => this._ic(b.k === "anim" ? (b.fr || [8])[0] : b.k === "grate" ? 58 : b.k === "mixer" ? 105 : (pv(b.p) ?? 0) !== 0 ? 138 : 60)); U(im, "op", () => (pv(b.p) ?? 0) !== 0 ? "1" : "0"); bar.append(im); });
    for (let i = 0; i < 6; i++) bar.append(this._el("div", "", { position: "absolute", left: i * 40 + 39 + "px", top: 0, width: "1px", height: "46px", background: "#1a1a1a" }));
    const gear = this._el("div", "", { position: "absolute", left: "240px", top: 0, width: "240px", height: "46px", background: "linear-gradient(#444,#2e2e2e)", cursor: "pointer", borderLeft: "1px solid #1a1a1a" }); const gi = this._el("img", "", { position: "absolute", left: "50%", top: "50%", transform: "translate(-50%,-50%)", height: "34px" }); gi.src = this._ic(159); gear.append(gi);
    gear.onclick = () => this._go(this._stack.concat(["LISTA:" + def.list + ":" + def.t])); bar.append(gear);
    s.append(box); this._fit();
  }
  _rerender() { if (this._d && this._stage && this._layered(this._stack[this._stack.length - 1])) this._scr2(this._stage, this._layered(this._stack[this._stack.length - 1]), this._stack[this._stack.length - 1]); }
  // ===== Wyglad panelu: naglowek, lista przewijana, okna (wszystko w stalej scenie 480x272, skalowanej jednolicie) =====
  _chrome(box, left, leftCb, title) {
    const lvl = this.level, hd = this._el("div", "", { position: "absolute", left: 0, top: 0, width: "480px", height: "45px", background: "linear-gradient(#4a4a4a,#282828)", borderBottom: "1px solid #111" }); box.append(hd);
    const l = this._el("div", "t", { left: "10px", top: "8px", color: "#3bb7e8", font: "20px/28px " + FONT, cursor: leftCb ? "pointer" : "default" }, left); if (leftCb) l.onclick = leftCb; hd.append(l);
    hd.append(this._el("div", "t", { left: "110px", width: "260px", top: "8px", textAlign: "center", font: "20px/28px " + FONT }, title));
    const w = this._el("img", "", { position: "absolute", left: "392px", top: "11px", height: "24px" }); w.src = this._ic(lvl > 0 ? 90 + Math.min(3, lvl) : 94); hd.append(w);
    const home = this._el("div", "", { position: "absolute", left: "438px", top: "6px", width: "34px", height: "34px", cursor: "pointer" }); home.innerHTML = "<svg viewBox='0 0 24 24' width='34' height='34'><path fill='#3bb7e8' d='M12 3 2 12h3v8h5v-5h4v5h5v-8h3z'/></svg>"; home.onclick = () => this._go(["SCR:HOME:Ekran glowny:HOME:-1"]); hd.append(home);
    return hd;
  }
  _plist(s, o) {   // lista jak w panelu: wiersze 50 px, przewijana; o = {left, leftCb, title, rows:[{icon,label,value,chev,toggle,cb}]}
    const prev = s.querySelector(".plist"), st = prev ? prev.scrollTop : 0; s.innerHTML = "";
    const box = this._el("div", "scr l2", { background: "#2a2a2a", cursor: "default" }); box._u = []; box._sig = "plist:" + Math.random();
    this._chrome(box, o.left, o.leftCb, o.title);
    const body = this._el("div", "plist", { position: "absolute", left: 0, top: "50px", width: "480px", height: "222px", overflowY: "auto", overflowX: "hidden" }); box.append(body);
    o.rows.forEach(r => {
      const row = this._el("div", "prow", { height: "50px", position: "relative", cursor: r.cb ? "pointer" : "default" }); if (r.cb) row.onclick = r.cb;
      row.append(this._el("div", "", { position: "absolute", left: (r.icon ? 65 : 30) + "px", right: "30px", bottom: 0, height: "1px", background: "rgba(90,190,210,.30)" }));
      if (r.icon) { const im = this._el("img", "", { position: "absolute", left: "26px", top: "0px", height: "50px", mixBlendMode: "lighten" }); im.src = this._ic(r.icon); row.append(im); }
      row.append(this._el("div", "t", { left: (r.icon ? 69 : 30) + "px", top: 0, font: "26px/50px " + FONT, maxWidth: (r.value !== undefined ? 415 - String(r.value).length * 10 : 380) + "px", overflow: "hidden", textOverflow: "ellipsis" }, r.label));
      if (r.toggle !== undefined) { const tg = this._el("img", "", { position: "absolute", right: "30px", top: "15px", height: "20px" }); tg.src = this._ic(r.toggle ? 185 : 184); row.append(tg); }
      else if (r.chev) row.append(this._el("div", "t", { right: "30px", top: 0, font: "26px/50px " + FONT }, ">"));
      else if (r.value !== undefined) row.append(this._el("div", "t", { right: "30px", top: 0, font: "26px/50px " + FONT }, r.value));
      body.append(row);
    });
    s.append(box); body.scrollTop = st; this._fit(); return box;
  }
  _pol(t) { return ({ "Kociol": "Kocioł", "Ciepla woda": "Ciepła woda użytkowa", "Historia alarmow": "Historia alarmów", "Informacje o programie": "Informacje o programie", "Jezyk (Language)": "Język", "Alarm dzwiekowy (przelacznik)": "Alarm dźwiękowy", "Test wyjsc": "Test wyjść", "Siec": "Sieć", "Ogrzewanie 1": "Ogrzewanie obwód 1", "Ogrzewanie 2": "Ogrzewanie obwód 2", "Ogrzewanie 3": "Ogrzewanie obwód 3", "Ogrzewanie 4": "Ogrzewanie obwód 4", "Dodatkowy magazyn paliwa": "Dodatkowy magazyn paliwa" })[t] || t; }
  _menuView(s) {
    const M = this._d.M, A = this._d.A, rows = M.menu_rows.filter(r => this._visible(r)).map(r => {
      const am = A.menu.find(x => x.row === r.row) || {}, sw = r.row === 16;
      return { icon: am.icon_sel, label: this._pol(r.title_pl), chev: !(r.target === "DLG_PIN" || r.row === 15 || sw), toggle: sw ? ((this._pv("0x3506") ?? 0) ? 1 : 0) : undefined, cb: sw ? () => { this._write("0x3506", (this._pv("0x3506") ?? 0) ? 0 : 1).then(() => this._render()); } : r.row === 15 ? null : () => this._open(r) };
    });
    this._plist(s, { left: "EKRAN GŁ.", leftCb: () => this._go(["SCR:HOME:Ekran glowny:HOME:-1"]), title: "MENU", rows });
  }
  _dlg(title, body, buttons) {   // okno w stylu panelu wewnatrz sceny 480x272
    const scr = this._stage.querySelector(".scr"); if (!scr) return null; scr.querySelectorAll(".dlgx").forEach(e => e.remove());
    const o = this._el("div", "dlgx"), b = this._el("div", "box"); o.append(b);
    if (title) b.append(this._el("div", "tt", null, title)); b.append(body);
    const bb = this._el("div", "btns"); buttons.forEach(([t, cb, cls]) => { const x = this._el("div", "pb2 " + (cls || ""), null, t); x.onclick = () => { if (!cb || cb() !== false) o.remove(); }; bb.append(x); }); b.append(bb);
    o.onclick = ev => { if (ev.target === o) o.remove(); }; scr.append(o); return o;
  }
  _pbtn(sym, cb) { const b = this._el("div", "pbtn", null, sym); b.onclick = cb; return b; }
  _pinDialog() {
    const dg = [0, 0, 0, 0], body = this._el("div", "pin4"), nums = [];
    for (let i = 0; i < 4; i++) { const x = 45 + i * 80, up = this._pbtn("+", () => { dg[i] = (dg[i] + 1) % 10; nums[i].textContent = dg[i]; }), dn = this._pbtn("−", () => { dg[i] = (dg[i] + 9) % 10; nums[i].textContent = dg[i]; }), n = this._el("div", "t", { left: x - 14 + "px", width: "80px", top: "84px", textAlign: "center", font: "92px/104px " + FONT }, "0");
      Object.assign(up.style, { left: x + "px", top: "57px" }); Object.assign(dn.style, { left: x + "px", top: "188px" }); nums.push(n); body.append(up, n, dn); }
    this._dlg("Wpisz PIN", body, [["OK", () => { if (!this._unlock(dg.join(""))) { this._lvl = 0; this._lvlAt = 0; } this._render(); return true; }]]);
  }
  _fuelDialog() {
    const cap = this._pv("0x3600") || 135, res = this._pv("0x3603") ?? 0, err = this._el("div", "er", { position: "absolute", left: "196px", top: "166px" }); let cur = Math.round(this._pv("0x3601") ?? 0);
    const body = this._el("div", "fuel"), tank = this._el("img", "", { position: "absolute", left: "37px", top: "16px" }); tank.src = this._ic(54);
    const fill = this._el("div", "", { position: "absolute", left: "80px", width: "27px", bottom: "56px", background: "linear-gradient(90deg,#e8c24a,#d9a528)" }), val = this._el("div", "t", { left: "218px", top: "84px", font: "28px/36px " + FONT });
    const upd = () => { fill.style.height = Math.round(Math.min(1, cur / cap) * 150) + "px"; val.textContent = cur + "kg"; };
    const go = async d => { const nv = Math.max(0, Math.min(Math.round(cap), cur + d)); if (nv === cur) return; cur = nv; upd(); err.textContent = ""; const e = await this._write("0x3601", nv); if (e) err.textContent = e; };
    const p1 = this._pbtn("+", () => go(1)), m1 = this._pbtn("−", () => go(-1));
    Object.assign(p1.style, { left: "196px", top: "50px" }); Object.assign(m1.style, { left: "196px", top: "128px" });
    body.append(tank, fill, this._el("div", "t", { left: "186px", top: "6px", font: "26px/32px " + FONT }, "Paliwo"), val, p1, m1, err); upd();
    this._dlg(null, body, [["OK"]]);
  }
  _powerDialog() {
    const A = this._d.A, co = Math.max(0, Math.min(4, Math.round(this._cfgVal("0x2105") ?? 1))), cwu = (this._cfgVal("0x2106") ?? 0) !== 0, body = this._el("div", "pwr"), err = this._el("div", "er", { position: "absolute", left: "20px", top: "176px" });
    const icons = A.program_modes.map(m => m.icon); let y = 0;
    const rowK = this._el("div", "", { position: "absolute", left: "20px", top: "14px", width: "400px", height: "34px" }); rowK.append(this._el("div", "t", { left: 0, top: "4px", font: "22px/28px " + FONT }, "Kocioł"));
    const tg = this._el("img", "", { position: "absolute", left: "150px", top: "6px", height: "24px", cursor: "pointer" }); tg.src = this._ic((this._pv("0x2005") ?? 0) === 1 ? 185 : 184);
    tg.onclick = async () => { const on = (this._pv("0x2005") ?? 0) === 1, e = await this._write("0x2005", on ? 0 : 1); if (e) err.textContent = e; else { tg.src = this._ic(on ? 184 : 185); this._live["0x2005"] = on ? 0 : 1; } }; rowK.append(tg); body.append(rowK); y = 75;
    const mrow = (label, pid) => { const row = this._el("div", "", { position: "absolute", left: "20px", top: y + "px", width: "400px", height: "50px" }); row.append(this._el("div", "t", { left: 0, top: "12px", font: "22px/28px " + FONT }, label)); const cur = Math.round(this._pv(pid) ?? 0);
      const trackL = 156, step = 60; icons.forEach((ic, i) => { const im = this._el("img", "", { position: "absolute", left: trackL + i * step + "px", top: "0px", height: "34px", cursor: "pointer", opacity: i === cur ? "1" : ".75" }); im.src = this._ic(ic); im.onclick = async () => { const e = await this._write(pid, i); if (e) err.textContent = e; else { this._live[pid] = i; kn.style.left = trackL + i * step + 4 + "px"; } }; row.append(im); });
      row.append(this._el("div", "", { position: "absolute", left: trackL + 4 + "px", top: "40px", width: step * 3 + 16 + "px", height: "6px", background: "#2a2a2a", borderRadius: "3px" })); const kn = this._el("img", "", { position: "absolute", left: trackL + cur * step + 4 + "px", top: "34px", height: "18px" }); kn.src = this._ic(70); row.append(kn); body.append(row); y += 50; };
    for (let i = 1; i <= co; i++) mrow("Ogrzewanie " + i, "0x" + (0x2064 + i - 1).toString(16).toUpperCase()); if (cwu) mrow("Woda użytkowa", "0x2014"); body.append(err);
    this._dlg(null, body, [["OK"]]);
  }
  _modeDialog(id, pid, cur) {
    const A = this._d.A, modes = id === "kociol" ? [[0, "Harmonogram auto"], [1, "Harmonogram ręczny"], [2, "Auto"], [3, "Ręczny"]] : A.program_modes.map(m => [m.v, m.label]), wrap = this._el("div", "radios"), err = this._el("div", "er");
    modes.forEach(([v, l]) => { const b = this._el("div", "pb2" + (v === cur ? " sel" : ""), null, l); b.onclick = async () => { const e = await this._write(pid, v); if (e) err.textContent = e; else { this._live[pid] = v; wrap.closest(".dlgx").remove(); this._rerender(); } }; wrap.append(b); }); wrap.append(err);
    this._dlg(id === "kociol" ? "Tryb pracy kotła" : "Program", wrap, [["Anuluj"]]);
  }
  _head(t) { const e = document.createElement("div"); e.className = "hd"; if (this._stack.length > 1) { const b = document.createElement("button"); b.textContent = "<"; b.onclick = () => { this._go(this._stack.slice(0, -1)); }; e.append(b); } e.append(t); return e; }
  _row(p, n, v, cb) { const e = document.createElement("div"); e.className = "row"; e.innerHTML = '<span class="n"></span><span class="v"></span>'; e.children[0].textContent = n; e.children[1].textContent = v; if (cb) e.onclick = cb; else e.style.cursor = "default"; p.append(e); }
  _open(r) {
    if (r.target === "DLG_PIN") { this._pinDialog(); return; }
    if (r.target === "KONFIGURACJA") { this._go(this._stack.concat(["CFG"])); return; }
    const sn = SCREEN_BY_ROW[r.row], st = this._stack.slice();
    if (sn) st.push("SCR:" + sn + ":" + r.title_pl + ":" + r.target + ":" + r.row);
    else if (r.target === "KOCIOL") st.push("LISTA:0x00|KOCIOL|inst1:" + r.title_pl);
    else if (r.target) st.push(r.target);
    this._go(st);
  }
  _listKey(target, row) { const M = this._d.M, ks = Object.keys(M.lists).filter(k => k.split("|")[1] === target).sort(); return ks[target === "OGRZEWANIE" ? Math.min(Math.max(row - 2, 0), ks.length - 1) : 0]; }
  _screen(s, node, title, target, row) {
    const sc = this._d.S[node]; if (!sc) { this._go(["SCR:HOME:Ekran glowny:HOME:-1"]); return; }
    const box = document.createElement("div"); box.className = "scr"; box.style.backgroundImage = "url(" + BASE + "screens/" + node + ".png)";
    (sc.dynamic || []).forEach(f => { const e = document.createElement("div"); e.className = "dyn"; Object.assign(e.style, { left: f.rect[0] + "px", top: f.rect[1] + "px", width: f.rect[2] + "px", height: f.rect[3] + "px", color: f.color, font: FONT_PX[f.font] + "px/" + f.rect[3] + "px " + FONT, textAlign: ["left", "center", "right"][f.align] }); e._f = f; e.textContent = this._text(f); box.append(e); });
    const dialog = img => { const d = document.createElement("div"); d.className = "dlg"; d.style.backgroundImage = "url(" + BASE + "dialogs/" + img + ".png)"; box.append(d); return d; };
    box.onclick = ev => {
      if (box._swiped) { box._swiped = false; return; }
      const r = box.getBoundingClientRect(), k = 480 / r.width, x = (ev.clientX - r.left) * k, y = (ev.clientY - r.top) * k, dlg = box.querySelector(".dlg");
      if (node === "PROGRAM") { if (dlg) { if (x > 385 && y > 205 && y < 250) dlg.remove(); else if (dlg.dataset.k === "program_day" && x > 190 && x < 290 && y > 185 && y < 215) { dlg.dataset.k = "program_copy"; dlg.style.backgroundImage = "url(" + BASE + "dialogs/program_copy.png)"; } return; }
        if (y > 45 && x > 55 && x < 430) { const d = dialog("program_day"); d.dataset.k = "program_day"; return; } }
      if (node === "HOME") { if (dlg) { if (x > 385 && y > 205 && y < 250) dlg.remove(); return; }
        const hit = [["home_paliwo", x >= 70 && x < 135 && y > 195], ["home_zasilanie", x > 415 && y > 195], ["home_auto", x > 340 && y < 100 && y > 50], ["home_czas", x < 90 && y < 45], ["home_data", x > 160 && x < 320 && y < 45]].find(h => h[1]);
        if (hit) { dialog(hit[0]); return; }
        if (x < 70 && y > 195) this._go(["SCR:HOME:Ekran glowny:HOME:-1", "MENU"]); return; }
      if (x > 420 && y < 45) this._go(["SCR:HOME:Ekran glowny:HOME:-1"]);
      else if (x < 130 && y < 45) this._go(this._stack.slice(0, -1));
      else if (node === "KOCIOL" && x > 345 && y > 110 && y < 150) this._go(this._stack.concat(["SCR:PROGRAM:Program:PROGRAM:-1"]));
      else if (x > 240 && y > 225) { const key = this._listKey(target, +row); if (key) this._go(this._stack.concat(["LISTA:" + key + ":" + title])); }
    };
    if (node === "PROGRAM") { const page = n => { box.style.backgroundImage = "url(" + BASE + "screens/" + (n ? "PROGRAM2" : "PROGRAM") + ".png)"; };
      box.onwheel = ev => { ev.preventDefault(); page(ev.deltaY > 0 ? 1 : 0); }; let y0 = null; box.addEventListener("pointerdown", ev => { y0 = ev.clientY; }); box.addEventListener("pointerup", ev => { if (y0 !== null && Math.abs(ev.clientY - y0) > 30) { page(ev.clientY < y0 ? 1 : 0); box._swiped = true; } y0 = null; }); }
    s.append(box); this._fit();
  }
}
if (!customElements.get("teklapelletcan-card")) customElements.define("teklapelletcan-card", TeklaPelletCANCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "teklapelletcan-card", name: "TeklaPelletCAN (panel 1:1)", description: "Panel Estyma igneoTouch 1:1 z danymi na żywo z modułu TeklaPelletCANv2; PIN i zapis nastaw jak w panelu", preview: false });
