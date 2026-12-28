/* pelletcan-classic-card v0.2 - karta Lovelace: panel Estyma igneoTouch, zawartosc 1:1 wg firmware FW2213TK, dane na zywo z modulu.
   Typ karty: custom:pelletcan-classic-card   Opcje: entry_id (gdy kilka modulow), mirror (true = LUSTRO: poziom 0 na stale, calkowicie bez zapisu; domyslnie false), level (0-3, na sztywno; bez tego poziom ustawia PIN wpisany w menu: Menu > Poziom menu (PIN)), title.
   Home: skladany warstwowo z bitmap panelu (stan palnika z tabeli, zadana z AUTO/MAN, dolny pasek zalezny od konfiguracji konfiguracja.heating_configuration/konfiguracja.hot_water_configuration, paski stanu). Menu i listy nastaw: zakres wg poziomu PIN (900/999/... z access_levels.json); edycja nastaw przez okna (przelacznik, wybor, liczba z suwakiem i przyciskami +/-) i zapis przez integracje (dostepny dla kazdego uzytkownika, o ile konfiguracja integracji ma wlaczony zapis; modul robi odczyt zwrotny).
   Ekrany podrzedne (Kociol, Palnik, CO, CWU...) sa na razie obrazami z firmware z kilkoma zywymi polami - przebudowa warstwowa w toku. Szczegoly: ha/README.md. */
const __V = (() => { try { const e = performance.getEntriesByType("resource").find(x => /pelletcan-(classic|modern)-card\.js\?v=/.test(x.name)); const m = e && /[?&]v=([\w.\-]+)/.exec(e.name); return m ? m[1] : ""; } catch (_) { return ""; } })();   // wersja z adresu skryptu karty (?v=) -> dane i grafiki z adresu wersjonowanego (cache 31 dni, wydanie = nowy adres); brak wersji = adres bez cache jak dotad
const BASE = __V ? "/pelletcan/v" + __V + "/" : "/pelletcan/";
const FONT = "'RCond','Roboto Condensed','Arial Narrow',sans-serif";
if (document.fonts && !window.__tpcFont) { window.__tpcFont = 1;   // czcionka panelu (Roboto Condensed) dolaczona do karty; @font-face musi byc w dokumencie, nie w shadow DOM
  [["rc-latin.woff2", "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"], ["rc-latin-ext.woff2", "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF"]].forEach(([f, r]) => { try { const ff = new FontFace("RCond", "url(" + BASE + "fonts/" + f + ")", { unicodeRange: r }); ff.load().then(x => document.fonts.add(x)).catch(() => {}); } catch (e) {} }); }
const FONT_PX = [12, 20, 26, 36, 64, 92];
const SCREEN_BY_ROW = {0:"KOCIOL",1:"PALNIK",2:"OGRZEWANIE1",3:"OGRZEWANIE2",4:"OGRZEWANIE3",5:"OGRZEWANIE4",6:"CWU",7:"SOLARY",8:"BUFOR",9:"KASKADA",10:"MAGAZYN",11:"ALARMY",12:"INFO",17:"TEST_WYJSC",18:"STATYSTYKI",19:"SIEC",20:"INTERNET"};
const OPS = {">=":(a,b)=>a>=b,"!=":(a,b)=>a!=b,"==":(a,b)=>a==b,"<=":(a,b)=>a<=b,">":(a,b)=>a>b,"<":(a,b)=>a<b};
const inst = (key, n) => n > 1 ? key.replace(/^co1\./, "co" + n + ".") : key;   // parametr obwodu CO1 -> ten sam parametr obwodu n
const namePart = (key, k) => key.replace(/_part1$/, "_part" + (k + 1));   // nazwa obwodu CO zajmuje 3 parametry: czesc 1 -> czesc k+1
const parts = (key, n) => Array.from({ length: n }, (_, i) => key + (i + 1));   // tekst w n kolejnych parametrach (SSID, haslo)
// Wiersze-wykresy list NASTAW (RE, MEASURED w emulatorze L2: Kociol "Wentylator wspomagajacy [%]" i Palnik "Moc dmuchawy modulacja [%]" maja po prawej ikone wykresu bm 55 zamiast wartosci; firmware_row_table: typ 5, opcja STATYSTYKI). Klucz 0x48 (Kociol, idx 3) nie ma PID-u w modelu, wiec etykieta stad.
const CHART_ROWS = { "0x00|KOCIOL|inst1": { 3: { label: "Wentylator wspomagający [%]", level: 1, pids: ["palnik.exh_fan_char_1", "palnik.exh_fan_char_2", "palnik.exh_fan_char_3", "palnik.exh_fan_char_4", "palnik.exh_fan_char_5"] } }, "0x0A|PALNIK|inst1": { 5: { label: "Moc dmuchawy modulacja [%]", level: 1, pids: ["palnik.blower_char_1", "palnik.blower_char_2", "palnik.blower_char_3", "palnik.blower_char_4", "palnik.blower_char_5"] } } };   // pids = 5 punktow charakterystyki (moc palnika 20/40/60/80/100 %): Kociol "exh. fan char. 1..5" (MEASURED: okno pokazuje 20/30/40/50/60 = domyslne wartosci tych PID-ow, zapis po OK trafil w palnik.exh_fan_char_3). Palnik "blower char. 1..5" = palnik.blower_char_1..palnik.blower_char_5 (krzywa modulacji dmuchawy; HARD: raw-BIN trace MULTIPASS-15 A2, konstruktor wykresu 0x48520 punkty 0x4A..0x4E -> palnik.blower_char_1..palnik.blower_char_5 przy mocy kotla 20/40/60/80/100 %). Emulator L2: dotkniecie wiersza NIE otwiera okna (MEASURED negatywnie, 4 proby), ale wlasciciel na prawdziwym kotle ma te wartosci w kotle (krzywa 30/38/48/54/61, Draco Bio Compact FII 18) i chce je ustawiac - okno wlaczone decyzja wlasciciela 2026-12-09
const CLEAR_ALARMS = "konfiguracja.request_reset_alarm_memory";   // "Wyczyść alarmy" = rozkaz kasujacy cala pamiec alarmow kotla (takze aktywnych), nie ustawienie: wiersz bez przelacznika, zapis dopiero po potwierdzeniu
const OUT_ROWS = [["Pompa CWU", "test_wyjsc.hw1_pump"], ["Pompa cyrkulacyjna CWU", "test_wyjsc.hw1_circular_pump"], ["Pompa kotłowa", "test_wyjsc.boiler_pump"], ["Pompa solarna", "test_wyjsc.solar_pump"], ["Podajnik", "test_wyjsc.storage_feeder"], ["Ruszt", "test_wyjsc.grate", 1], ["Wymiennik", "test_wyjsc.exchanger_cleaner"], ["Zapalarka", "test_wyjsc.igniter"], ["Podajnik palnika", "test_wyjsc.feeder"], ["Magazyn paliwa transport(1)", "test_wyjsc.external_fuel_storage_motor_1"], ["Magazyn paliwa podajnik(2)", "test_wyjsc.external_fuel_storage_motor_2"], ["Dm.", "test_wyjsc.blower", 0, "test_wyjsc.blower_test_power", 100], ["WentWyc", "test_wyjsc.exhaust_fan", 0, "test_wyjsc.exhaust_fan_test_power", 50], ["Pompa CO1", "test_wyjsc.co1_pump"], ["Pompa CO2", "test_wyjsc.co2_pump"], ["Pompa CO3", "test_wyjsc.co3_pump"], ["Pompa CO4", "test_wyjsc.co4_pump"], ["Mieszacz CO1", "test_wyjsc.co1_mixer", 1], ["Mieszacz CO2", "test_wyjsc.co2_mixer", 1], ["Mieszacz CO3", "test_wyjsc.co3_mixer", 1], ["Mieszacz CO4", "test_wyjsc.co4_mixer", 1], ["Mieszacz powrotu", "test_wyjsc.boiler_return_mixer", 1]];   // Test wyjsc wg outputs_test.json (MEASURED): [podpis, PID testowy, 1 = pola A/CLOSE/OPEN, PID mocy suwaka, domyslna moc]
// Kody bledow modulu (docs/API_ESP.md, tabela bledow) -> komunikaty dla uzytkownika; kod nieznany = tekst z integracji
const ERR_PL = { can_timeout: "Kocioł nie odpowiedział (limit czasu CAN). Spróbuj ponownie.", no_can: "Moduł nie ma połączenia z kotłem (CAN).", read_only_client: "Moduł odrzucił zapis: token tylko do odczytu (włącz zapis dla tego klienta w ustawieniach modułu).", verify_failed: "Kocioł nie potwierdził zapisu (odczyt zwrotny różny od wysłanej wartości).", out_of_range: "Wartość poza zakresem dozwolonym przez moduł.", blocked: "Zapis tego parametru jest zablokowany.", no_encoding: "Moduł nie zna kodowania zapisu tego parametru (zaktualizuj moduł).", not_writable: "Parametr tylko do odczytu.", unknown_pid: "Nieznany parametr.", read_only_mode: "Moduł jest w trybie tylko do odczytu.", network: "Brak łączności z modułem.", bad_response: "Niepoprawna odpowiedź modułu." };
const CFG_DEFAULT = {"konfiguracja.heating_configuration":2,"konfiguracja.hot_water_configuration":1,"konfiguracja.buffer_configuration":0,"konfiguracja.solar_configuration":0,"konfiguracja.is_this_device_cascade_master":0,"konfiguracja.additional_fuel_storage":0};
const CSS = `:host{display:block}ha-card{overflow:hidden;background:#0f1218}
.wrap{position:relative;width:100%;background:#0f1218}.stage{position:relative;width:100%}
.scr{position:relative;width:480px;height:272px;background-size:480px 272px;cursor:pointer;transform-origin:0 0}.dlg{position:absolute;left:0;top:0;width:480px;height:272px;background-size:480px 272px}.dyn{position:absolute;white-space:nowrap;overflow:visible;font-stretch:condensed}
.list{max-width:480px;margin:0 auto;color:#e8ecf4;font:15px system-ui,sans-serif;min-height:272px;background:#1a1f2a}
.hd{display:flex;align-items:center;gap:10px;padding:10px 14px;border-bottom:1px solid #2a3040;font-weight:600}.hd button{background:none;border:0;color:#e8703a;font-size:20px;cursor:pointer}
.row{display:flex;justify-content:space-between;gap:8px;padding:12px 14px;border-bottom:1px solid #232938;cursor:pointer}.row:hover{background:#222a38}.row .v{color:#e8703a;white-space:nowrap}.mut{color:#8b93a7;padding:14px}
.t{position:absolute;color:#fff;white-space:pre;pointer-events:none}.plist{scrollbar-width:none;user-select:none;-webkit-user-select:none}.dlgx{user-select:none;-webkit-user-select:none}.plist::-webkit-scrollbar{display:none}.scr{font-family:'RCond','Roboto Condensed','Arial Narrow',sans-serif}.dlgx{position:absolute;inset:0;z-index:8;background:rgba(0,0,0,.81)}.dlgx .box{position:absolute;left:20px;top:25px;width:440px;height:242px;box-sizing:border-box;background:url(${BASE}ic/112.png) 0 0 no-repeat,url(${BASE}ic/113.png) 100% 0 no-repeat,url(${BASE}ic/114.png) 0 0 repeat-x;color:#fff;padding:0}.dlgx .tt{position:absolute;left:0;right:0;top:7px;text-align:center;font:26px/32px 'RCond','Roboto Condensed','Arial Narrow',sans-serif}.dlgx .btns{position:absolute;right:18px;bottom:19px;display:flex;gap:8px}.pb2{background:linear-gradient(#6a6a6a,#444);border:1px solid #2a2a2a;border-radius:4px;color:#eee;font:22px/36px 'RCond','Roboto Condensed','Arial Narrow',sans-serif;padding:0 6px;min-width:52px;box-sizing:border-box;height:36px;text-align:center;cursor:pointer}.pb2.sel{background:linear-gradient(#d9803a,#b4601f)}.pbtn{position:absolute;width:52px;height:36px;background:linear-gradient(#7a7a7a,#4d4d4d);border:1px solid #2a2a2a;border-radius:4px;color:#e6e6e6;text-shadow:0 0 1px #fff;font:bold 40px/32px 'RCond','Roboto Condensed','Arial Narrow',sans-serif;text-align:center;cursor:pointer}.pin4,.fuel,.pwr{position:absolute;left:0;top:0;right:0;bottom:0}.dlgx .radios{margin:50px 16px 60px;display:flex;flex-direction:column;gap:6px}.dlgx .num{margin:48px 24px 56px}.dlgx .er{color:#ff9a8a;font:15px/18px 'RCond','Roboto Condensed','Arial Narrow',sans-serif}.dlgx .big{font:54px/60px 'RCond','Roboto Condensed','Arial Narrow',sans-serif;text-align:center;color:#fff}.dlgx .rowb{display:flex;gap:6px;margin-top:6px}.dlgx .rowb button{flex:1;background:linear-gradient(#6a6a6a,#444);border:1px solid #2a2a2a;border-radius:4px;color:#eee;font:20px/30px 'RCond','Roboto Condensed','Arial Narrow',sans-serif;cursor:pointer}.badge{position:absolute;background:linear-gradient(#4a4a4a,#262626);border:1px solid #5a5a5a;border-radius:5px;color:#fff;cursor:pointer}.cell{position:absolute;top:197px;height:75px;background-size:100% 100%;cursor:pointer}.cell img{pointer-events:none}.home img{pointer-events:none}.home .dlgx img{pointer-events:auto}.st{position:absolute;right:6px;top:4px;font:11px system-ui,sans-serif;color:#ffb066;background:#000a;border-radius:6px;padding:2px 6px;pointer-events:none;z-index:5}`;
let LOAD = null;
function loadAll() {   // rdzen (menu, poziomy PIN, model aplikacji); ekrany obrazkowe i pelny model list ladowane na zadanie
  if (LOAD) return LOAD;
  LOAD = Promise.all([fetch(BASE + "model.json").then(r => r.json()), fetch(BASE + "access_levels.json").then(r => r.json()), fetch(BASE + "app.json").then(r => r.json()), fetch(BASE + "layout.json").then(r => r.json()), fetch(BASE + "rules.json").then(r => r.json()).catch(() => null)]).then(([M, L, A, LAY, RU]) => {
    const d = { S: {}, M, L, A, LAY, RU, MM: null }; (window.requestIdleCallback || (f => setTimeout(f, 300)))(() => [11, 12, 13, 28, 31, 32, 52, 58, 60, 72, 73, 74, 77, 85, 88, 91, 92, 93, 105, 115, 122, 128, 138, 144, 146, 158, 159].forEach(i => { new Image().src = BASE + "ic/" + i + ".png"; })); return d; });
  return LOAD;
}
class PelletCANClassicCard extends HTMLElement {
  setConfig(c) { this._cfg = Object.assign({}, c || {}); if (this._wrap) this._wrap.style.maxWidth = this._cfg.max_width ? this._cfg.max_width + "px" : ""; this._stack = this._cfg.screen && this._d ? this._startStack(this._cfg.screen) : ["SCR:HOME:Ekran glowny:HOME:-1"]; this._live = {}; this._read = {}; this._absent = new Set(); this._absSeen = false; this._conn = null; this._lvl = 0; this._lvlAt = 0; if (this._hass) this._hass = this._mirrorHass(this._hass._mirrorOf || this._hass); if (this._root) this._render(); }
  connectedCallback() {
    if (!this._root) { this._root = this.attachShadow({ mode: "open" }); this._root.innerHTML = "<style>" + CSS + "</style><ha-card><div class='wrap'><div class='stage'></div></div></ha-card>"; this._stage = this._root.querySelector(".stage"); this._wrap = this._root.querySelector(".wrap");
      new ResizeObserver(() => this._fit()).observe(this._wrap); if (window.IntersectionObserver) new IntersectionObserver(es => { this._vis = es[0].isIntersecting; if (this._vis) this._tick(); }).observe(this); }
    loadAll().then(d => { this._d = d; if (this._cfg && this._cfg.screen) this._stack = this._startStack(this._cfg.screen); clearInterval(this._timer); clearInterval(this._animT); this._timer = setInterval(() => { if (!document.hidden && this._vis !== false) this._tick(); }, 1000); this._animT = setInterval(() => this._animTick(), 25); this._render(); }).catch(e => { this._stage.textContent = "Błąd ładowania panelu: " + e; });
    this._subscribe();
  }
  _animTick() { if (document.hidden || this._vis === false || !this._stage) return; this._stage.querySelectorAll("img,.bl").forEach(e => { if (!e._af) return; const v = e._af(); if (v && e.getAttribute("src") !== v) e.setAttribute("src", v); }); }
  disconnectedCallback() { clearInterval(this._timer); clearInterval(this._animT); if (this._unsub) { this._unsub.then(f => f()).catch(() => {}); this._unsub = null; } }
  set hass(h) { this._hass = this._mirrorHass(h); if (this.isConnected && !this._unsub) this._subscribe(); }
  _mirrorHass(h) {   // LUSTRO: ostatnia linia obrony - przez callWS przechodza tylko komendy ODCZYTU (read/alarms/network); write, alarm_ack i kazda inna trafiaja na odrzucenie bez wywolania ws
    if (!h || !this.mirror || h._mirrorOf) return h; const w = Object.create(h); w._mirrorOf = h; w.callWS = m => /^pelletcan\/(read|alarms|network)$/.test((m && m.type) || "") ? h.callWS(m) : Promise.reject({ code: "mirror", message: "Tryb lustra: zapis wyłączony" }); return w;
  }
  _subscribe() {
    if (!this._hass || this._unsub || !this._hass.connection) return;
    const msg = { type: "pelletcan/subscribe", names: true }; if (this._cfg && this._cfg.entry_id) msg.entry_id = this._cfg.entry_id;
    this._unsub = this._hass.connection.subscribeMessage(ev => { this._live = ev.values || {}; this._conn = !!ev.connected; this._noBoiler = ev.boiler === false; this._tick(); }, msg);
    this._unsub.catch(() => { this._unsub = null; this._conn = null; });
  }
  getCardSize() { return 6; }
  static getStubConfig() { return {}; }
  get mirror() { return !!(this._cfg && this._cfg.mirror === true); }   // tryb LUSTRA: poziom 0 na stale, brak odblokowania PIN, brak jakiegokolwiek zapisu do kotla (opcja `level` ignorowana)
  get level() { if (this.mirror) return 0; if (this._cfg && this._cfg.level !== undefined) return +this._cfg.level; if (this._lvl > 0 && Date.now() - this._lvlAt > 300000) this._lvl = 0; return this._lvl || 0; }
  _unlock(pin) { if (this.mirror) return false; const t = (pin || "").replace(/^0+/, ""); const l = this._d.L.levels.find(x => String(+x.pin) === t); if (l) { this._lvl = l.level; this._lvlAt = Date.now(); return true; } return false; }
  _keyBtn() { const b = this._root.querySelector(".key"); if (b) b.textContent = "\u{1F511} " + (this.level || ""); }
  _cfgVal(pid) { const v = this._live[pid]; return v === undefined ? CFG_DEFAULT[pid] : v; }
  _visible(r) { if ((r.level_min || 0) > this.level) return false; return (r.config_cond || []).every(x => (OPS[x.op] || (() => true))(this._cfgVal(x.pid) ?? 0, x.val)); }
  _fit() { const sc = this._stage.querySelector(".scr"); if (!sc) return; const k = this._wrap.clientWidth / 480; sc.style.transform = "scale(" + k + ")"; this._stage.style.height = Math.round(272 * k) + "px"; }
  _liveVal(b) { const v = this._live[b.pid]; return v === undefined ? undefined : v; }
  _text(f) {
    const d = new Date();
    if (f.widget === "0x20016a24") return d.getHours() + ":" + String(d.getMinutes()).padStart(2, "0");          // HOME: zegar (czas HA)
    if (f.widget === "0x2001b398" && this._live["statystyki.how_much_fuel_left_in_tank"] !== undefined) return Math.round(this._live["statystyki.how_much_fuel_left_in_tank"]) + "kg";   // HOME: paliwo (statystyki.how_much_fuel_left_in_tank, kg)
    const b = (f.bind || []).find(x => this._liveVal(x) !== undefined); if (!b) return (f.template || "").replace("{}", "");
    const m = /(\d+\.(\d+))/.exec(f.sample || ""), dec = m ? m[2].length : 0; return (f.sample || "").replace(/-?\d+(\.\d+)?/, this._liveVal(b).toFixed(dec));
  }
  _alarmMark() {   // co ~10 s: czy w historii kotla jest alarm aktywny lub niepotwierdzony (ws alarms n=8); moduly >= 0.5.38 zwracaja unconfirmed, starsze acked = surowy bit 17
    if (!this._hass || (this._almAt && Date.now() - this._almAt < 10000)) return; this._almAt = Date.now();
    this._hass.callWS(Object.assign({ type: "pelletcan/alarms", n: 8 }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(r => { const was = this._almAny; this._almAny = ((r && r.alarms) || []).some(a => a.active || (a.unconfirmed !== undefined ? a.unconfirmed : a.acked)); if (was !== this._almAny && this._stack[this._stack.length - 1].startsWith("SCR:HOME")) this._tick(); }).catch(() => {});
  }
  _tick() {
    if (!this._stage || !this._stack) return;
    this._alarmMark();
    if (this._d && this._stack[this._stack.length - 1].startsWith("SCR:HOME")) this._home(this._stage); else if (this._d) this._rerender();
    this._stage.querySelectorAll(".dyn").forEach(e => { e.textContent = this._text(e._f); });
    let st = this._wrap.querySelector(".st"); const txt = this._conn === false ? "offline - ostatnie wartości" : this._conn === null ? "brak danych z modułu" : this._noBoiler ? "kocioł nie odpowiada - ostatnie wartości" : "";
    if (txt) { if (!st) { st = document.createElement("div"); st.className = "st"; this._wrap.append(st); } st.textContent = txt; } else if (st) st.remove();
  }
  _go(stack) { this._stack = stack; this._render(); }
  _startStack(n) {   // opcja konfiguracji `screen` (audyt/zrzuty): home | menu | config | program | kociol | palnik | co1..co4 | cwu | bufor | solary | kaskada | magazyn | alarmy | info | test_wyjsc | statystyki | siec | internet; po dwukropku ":nastawy" = lista nastaw ekranu (np. cwu:nastawy)
    const H = "SCR:HOME:Ekran glowny:HOME:-1", [k0, sub] = String(n || "").toLowerCase().split(":"), k = k0.replace(/^co(\d)$/, "ogrzewanie$1");
    if (!k || k === "home") return [H]; if (k === "menu") return [H, "MENU"]; if (k === "config" || k === "konfiguracja") return [H, "MENU", "CFG"]; if (k === "program") return [H, "SCR:PROGRAM:Program:PROGRAM:-1"];
    const row = this._d.M.menu_rows.find(r => (SCREEN_BY_ROW[r.row] || "").toLowerCase() === k); if (!row || (this.mirror && (row.level_min || 0) > 0)) return [H];   // LUSTRO: ekran poziomu > 0 niedostepny nawet przez `screen`
    const st = [H, "MENU", "SCR:" + SCREEN_BY_ROW[row.row] + ":" + row.title_pl + ":" + row.target + ":" + row.row], id = this._layered(st[2]), def = id && this._d.A.screens[id];
    if (sub === "nastawy" && def && def.list) st.push("LISTA:" + def.list + ":" + def.t);
    return st;
  }
  _render() {
    if (!this._d || !this._stage) return; const { M } = this._d, cur = this._stack[this._stack.length - 1], s = this._stage; s.innerHTML = ""; s.style.height = "";
    if (cur === "MENU") { this._menuView(s); return; }
    if (cur.startsWith("SCR:HOME")) { this._home(s); return; }
    if (this._layered(cur) && this._d.A.screens[this._layered(cur)]) { const lid = this._layered(cur); this._scr3(s, lid, cur); return; }
    if (cur.startsWith("CFG")) { this._cfgView(s); return; }
    if (cur.startsWith("SCR:PROGRAM")) { this._programView(s); return; }
    if (cur.startsWith("SCR:TEST_WYJSC")) { this._otT = {}; this._outTest(s); this._outTestRead(cur); return; }
    if (cur.startsWith("SCR:STATYSTYKI")) { this._statView(s, cur); return; }
    if (cur.startsWith("SCR:SIEC")) { this._siecView(s, cur); return; }
    if (cur.startsWith("SCR:INTERNET")) { this._inetView(s, cur); return; }
    if (cur.startsWith("SCR:INFO")) { this._infoView(s, cur); return; }
    if (cur.startsWith("SCR:ALARMY")) { this._alarmView(s, cur); return; }
    if (cur.startsWith("SCR:")) { const [, node, title, target, row] = cur.split(":"); if (!this._d.S[node]) { s.innerHTML = "<div class='list'><div class='mut'>Ładowanie…</div></div>"; fetch(BASE + "screens/" + node + ".json").then(r => r.ok ? r.json() : null).then(j => { if (j) this._d.S[node] = j; if (this._stack[this._stack.length - 1] === cur) this._render(); }).catch(() => {}); return; } this._screen(s, node, title, target, row); return; }
    if (cur.startsWith("LISTA:")) { const [, key, title] = cur.split(":"); this._listView(s, cur, key, title); return; }
    const m = document.createElement("div"); m.className = "list"; m.append(this._head((M.nodes[cur] || {}).title || cur)); s.append(m);
  }
  // ===== Home warstwowy (zywy), edycja nastaw, PIN =====
  _pv(p) { const v = this._live[p]; return v === undefined ? undefined : v; }
  _ic(id) { return BASE + "ic/" + id + ".png"; }
  _el(tag, cls, css, txt) { const e = document.createElement(tag); if (cls) e.className = cls; if (css) Object.assign(e.style, css); if (txt !== undefined) e.textContent = txt; return e; }
  _upd(box, el, kind, fn) {   // rejestruje aktualizator elementu: zapis do DOM tylko gdy wartosc sie zmienila
    const f = () => { const v = fn(); if (el._v === v) return; el._v = v; if (kind === "t") el.textContent = v; else if (kind === "img") { if (v) { if (el.getAttribute("src") !== v) el.src = v; el.style.display = ""; } else el.style.display = "none"; } else if (kind === "op") el.style.opacity = v; else if (kind === "col") el.style.color = v; else if (kind === "disp") el.style.display = v ? "" : "none"; else if (kind === "clip") el.style.clipPath = "inset(" + Math.round((1 - v) * 100) + "% 0 0 0)"; else if (kind === "clipt") el.style.clipPath = "inset(" + (29 - v) + "px 0 0 0)"; };   // clipt: odslonieto v wierszy (px) od dolu bitmapy 34x29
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
  _rtc(box, rect, font, align, text) {   // jak _rt, ale tekst wysrodkowany pionowo w prostokacie (tak rysuje panel pola tekstowe o wysokosci > fontu: MEASURED na oknach Paliwo/Zasilanie)
    const px = FONT_PX[font], e = this._el("div", "t", { left: rect[0] + "px", top: rect[1] + "px", width: rect[2] + "px", height: rect[3] + "px", display: "flex", alignItems: "center", justifyContent: ["flex-start", "center", "flex-end"][align], textAlign: ["left", "center", "right"][align], font: px + "px/1.2 " + FONT });
    if (text !== undefined) e.textContent = text; box.append(e); return e;
  }
  _pic(box, src, x, y, css) { const e = this._el("img", "", Object.assign({ position: "absolute", left: x + "px", top: y + "px" }, css)); if (src) e.src = src; box.append(e); return e; }
  _home(s) {
    // HOME wg danych RE: home_config.json (sloty/bitmapy/pozycje, MEASURED), home_indicators.json (reguly pasekow LED, kloda palnik.external_permission, pogoda konfiguracja.outside_temperature_sensor_configuration/system.is_summer_time), screens/HOME.json (prostokaty tekstow)
    const A = this._d.A, co = Math.max(0, Math.min(4, Math.round(this._cfgVal("konfiguracja.heating_configuration") ?? 1))), cwu = (this._cfgVal("konfiguracja.hot_water_configuration") ?? 0) !== 0, sig = JSON.stringify(["home", co, cwu, this.level]);
    if (this._mk(s, "home", sig)) return;
    const box = this._el("div", "scr home", { background: "#000", cursor: "default" }); box._sig = sig; box._u = [];
    const U = (el, k, fn) => this._upd(box, el, k, fn), pv = p => this._live[p], pic = (id, x, y, par) => this._pic(par || box, this._bm(id), x, y);
    const setv = () => { const r4 = pv("kociol.set_result_temp"), r3 = pv("kociol.set_manual_temp"); return r4 !== undefined && r4 >= 60 ? r4 : r3; }, prog = () => Math.round(pv("kociol.program") ?? 2), st = () => Math.round(pv("palnik.state") ?? 0), pe = p => this._live[p] ?? this._read[p], on = p => (pv(p) ?? 0) !== 0;
    const clock = this._rt(box, [0, 5, 55, 25], 1, 2); U(clock, "t", () => { const d = new Date(); return d.getHours() + ":" + String(d.getMinutes()).padStart(2, "0"); });
    const day = this._rt(box, [55, 5, 370, 25], 1, 1); [[clock, "czas", 0, 90], [day, "data", 160, 160]].forEach(([e, k, x, wd]) => { if (this.mirror) return; const h = this._el("div", "", { position: "absolute", left: x + "px", top: "0px", width: wd + "px", height: "45px", cursor: "pointer" }); h.onclick = () => this._timeDialog(k); box.append(h); });   // klik: czas (x<90) / data (160..320) jak w panelu (okna Ustaw czas / Ustaw date)
     U(day, "t", () => ["Niedziela", "Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota"][new Date().getDay()]);
    // pogoda (prawy gorny rog): widoczna gdy konfiguracja.outside_temperature_sensor_configuration != 0; ikona pory roku 180 (lato, system.is_summer_time==1) / 181; linie: konfiguracja.outside_temperature i srednia konfiguracja.outside_temperature_averaged
    const wv = () => (pv("konfiguracja.outside_temperature_sensor_configuration") ?? 1) !== 0 && pv("konfiguracja.outside_temperature") !== undefined, wi = pic(181, 360, 7); U(wi, "img", () => wv() ? this._bm(this._season() ? 180 : 181) : "");
    const w1 = this._rt(box, [403, 6, 100, 25], 1, 0), w2 = this._rt(box, [403, 28, 100, 25], 1, 0); U(w1, "t", () => wv() ? pv("konfiguracja.outside_temperature").toFixed(1) : ""); U(w2, "t", () => wv() && pv("konfiguracja.outside_temperature_averaged") !== undefined ? pv("konfiguracja.outside_temperature_averaged").toFixed(1) : "");
    // znacznik alarmu (widget 0x2001b29c, przycisk bm 2 = pomaranczowe kolo z "!", 27x27 w (433,143), domyslnie ukryty): widoczny, gdy w historii jest alarm AKTYWNY (bit 16) lub NIEPOTWIERDZONY (bit 17) - funkcja panelu 0x080472B0 (RE PASS 53); dotkniecie otwiera historie alarmow (INFERENCE: przycisk dotykowy, akcja nie zmierzona)
    const am = pic(2, 433, 143); am.style.cursor = "pointer"; am.style.pointerEvents = "auto"; U(am, "disp", () => !!this._almAny); am.onclick = () => this._go(this._stack.concat(["SCR:ALARMY:Historia alarmow:ALARMY:11"]));
    // WSKAZNIKI HOME wg RE (home_indicators.json: reset_wymagany, wifi, czujnik_radiowy_zewn; docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md pkt 2 i 3). PID-y spoza zestawu live modulu czytamy w tle (_homeExtra, pe = live albo odczyt).
    // (a) ikona 'reset wymagany' system.is_reset_required: bm156 27x27 w (400,143), widoczna gdy system.is_reset_required != 0 (MEASURED, setter 0x0802D2C0)
    const rr = pic(156, 400, 143); rr.style.pointerEvents = "none"; U(rr, "disp", () => (pe("system.is_reset_required") ?? 0) !== 0);
    // (b) ikona WiFi (75,4) 32x23: system.wifi_connection_state == 0 ukryta; 1 animacja laczenia bm153..155 (tempo INFERENCE: 400 ms/klatke); 2 wg sily system.wifi_signal_strength: <33 -> bm155, 33..65 -> bm154, >=66 -> bm153 (MEASURED 10/32/66/100 + STRONG setter 0x0802DB54)
    const wf = pic(155, 75, 4); wf.style.pointerEvents = "none"; U(wf, "img", () => { const m = pe("system.wifi_connection_state"); if (!m) return ""; if (m === 1) return this._bm([153, 154, 155][Math.floor(Date.now() / 400) % 3]); const q = pe("system.wifi_signal_strength") ?? 0; return this._bm(q < 33 ? 155 : q < 66 ? 154 : 153); });
    wf._af = () => pe("system.wifi_connection_state") === 1 ? this._bm([153, 154, 155][Math.floor(Date.now() / 400) % 3]) : null;   // animacja przez _animTick (25 ms)
    // (c) wiersz czujnika radiowego temp. zewn. przy konfiguracja.outside_temperature_sensor_configuration == 2 (CAN/radio): y=33, czcionka 0: '77%' (x247, konfiguracja.out_temp_radio_sensor_signal), '2950mV' (x277, konfiguracja.out_temp_radio_sensor_batt_volt), '12s' (x322, konfiguracja.out_temp_radio_sensor_time_since_last_rec), 'v0.0' (x367, konfiguracja.out_temp_radio_sensor_sw_ver_before_dot.konfiguracja.out_temp_radio_sensor_sw_ver_after_dot) - MEASURED
    [[247, 30, "konfiguracja.out_temp_radio_sensor_signal", v => Math.round(v) + "%"], [277, 45, "konfiguracja.out_temp_radio_sensor_batt_volt", v => Math.round(v) + "mV"], [322, 45, "konfiguracja.out_temp_radio_sensor_time_since_last_rec", v => Math.round(v) + "s"], [367, 60, null, () => "v" + Math.round(pe("konfiguracja.out_temp_radio_sensor_sw_ver_before_dot")) + "." + Math.round(pe("konfiguracja.out_temp_radio_sensor_sw_ver_after_dot"))]].forEach(([x, w, p, f]) => { const t = this._rt(box, [x, 33, w, 15], 0, 0); U(t, "t", () => { if (pe("konfiguracja.outside_temperature_sensor_configuration") !== 2) return ""; if (p ? pe(p) === undefined : pe("konfiguracja.out_temp_radio_sensor_sw_ver_before_dot") === undefined || pe("konfiguracja.out_temp_radio_sensor_sw_ver_after_dot") === undefined) return ""; return f(pe(p)); }); });
    this._homeExtra(box);
    const img = this._pic(box, "", 35, 38); U(img, "img", () => { const t = Math.round(pv("kociol.image_selector") ?? 3); return this._bm(A.boiler_images[String(t)] || 12); });
    img.onload = () => { const t = Math.round(pv("kociol.image_selector") ?? 3); if (t !== 3) { img.style.left = Math.round(76 - img.naturalWidth / 2) + "px"; img.style.top = Math.round(110 - img.naturalHeight / 2) + "px"; } else { img.style.left = "35px"; img.style.top = "38px"; } };   // typ 3 (bm 13) = MEASURED (35,38); typy 1/2 = INFERENCE (wysrodkowane)
    const temp = this._rt(box, [180, 35, 157, 104], 5, 1); U(temp, "t", () => pv("kociol.temp") === undefined ? "--" : pv("kociol.temp").toFixed(1));
    const stx = this._rt(box, [159, 130, 200, 44], 3, 1); U(stx, "t", () => A.status.burner[st()] || ""); U(stx, "col", () => st() === 10 ? "#ff5a4a" : "#fff");
    const bt = pic(6, 348, 58), bnum = this._rt(box, [358, 53, 36, 44], 3, 1), bm = pic(122, 398, 53);
    U(bnum, "t", () => setv() === undefined ? "0" : String(Math.round(setv()))); U(bm, "img", () => this._bm(({ 0: 133, 1: 135, 2: 122, 3: 128 })[prog()] || 122));
    [bt, bnum, bm].forEach(e => { e.style.cursor = this.mirror ? "default" : "pointer"; e.style.pointerEvents = "auto"; e.onclick = () => this._modeDialog("kociol", "kociol.program", prog()); });   // Home: dotkniecie kafla trybu = okno Auto (home_dlg_auto), jak w panelu

    // dolny pasek: 7 slotow co 69 px (x = 0, 69, ... 414), 68x75: tlo 73 (puste) / 74 (ze szczelina LED); ikony i paski wg RE
    const X = i => i * 69, slots = [{ k: "menu", bg: 73 }, { k: "fuel", bg: 73 }, { k: "burner", bg: 74 }, { k: "co", n: 1, on: co >= 1 }, { k: "co", n: 2, on: co >= 2 }, { k: "cwu", on: cwu }, { k: "power", bg: 74 }];
    slots.forEach((c, i) => {
      const live = c.on !== false, x = X(i), bg = c.bg || (live ? 74 : 73), t = pic(bg, x, 197); t.style.cursor = this.mirror && (c.k === "fuel" || c.k === "power") ? "default" : "pointer"; t.style.pointerEvents = "auto"; if (live) t.onclick = () => this._homeTap(c);
      if (!live) return;
      const led = (id, fn) => { const e = pic(id, x, 197); U(e, "disp", fn); e.style.pointerEvents = "none"; return e; }, ic = (id, ix, iy) => { const e = pic(id, ix, iy); e.style.pointerEvents = "none"; return e; };
      if (c.k === "menu") ic(77, 19, 226);
      else if (c.k === "fuel") { const o51 = ic(51, 86, 229), dots = ic(52, 86, 229), E = ic(53, 86, 229), kg = this._rt(box, [82, 202, 41, 15], 0, 1); kg.style.pointerEvents = "none";
        // KROPKI PALIWA wg RE (docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md pkt 2, uzupelnienia_edytory_progi.json fuel_dots; MEASURED + STRONG, setter 0x0802DA54): pct = floor(100*statystyki.how_much_fuel_left_in_tank/konfiguracja.tank_capacity) (calkowite, cap=0 -> 0), px = floor(29*pct/100); kontener 34x38 (86,220) ma wysokosc px, bitmapa 52 (34x29) odslaniana od dolu px wierszy => liczba kropek wynika z geometrii (0-2 px: 0, 3-6: 2, 7-10: 5, 11-15: 9, 16/17-20: 14, 21/22-24: 19, 25-29: 24; granice +-1). Zastepuje progi kg INFERENCE ze zdjec wlasciciela (te nie uwzgledniaja pojemnosci konfiguracja.tank_capacity).
        // REZERWA: flaga magazyn.is_fuel_reserve ('Is fuel reserve', raw 256 = 0 => maska 0xFF) != 0 => bm53 'E' zamiast obrysu bm51, tekst kg kolor (247,166,0), kropki ukryte. Gdy modul nie podaje magazyn.is_fuel_reserve (nie jest w zestawie live, czytamy ja w tle - patrz _homeExtra), zostaje poprzednia regula INFERENCE (konfiguracja.fuel_reserve > 0 i statystyki.how_much_fuel_left_in_tank <= konfiguracja.fuel_reserve).
        const px = () => { const k = pe("statystyki.how_much_fuel_left_in_tank"), cap = pe("konfiguracja.tank_capacity"); if (k === undefined || !(cap > 0)) return 0; const pct = Math.floor(100 * Math.round(k) / Math.round(cap)); return Math.max(0, Math.min(29, Math.floor(29 * pct / 100))); };
        const res = () => { const f = pe("magazyn.is_fuel_reserve"); if (f !== undefined) return (Math.round(f) & 255) !== 0; return (pe("konfiguracja.fuel_reserve") ?? 0) > 0 && (pe("statystyki.how_much_fuel_left_in_tank") ?? 0) < pe("konfiguracja.fuel_reserve"); };   // MEASURED 2026-12-10 (reserve_rule_probe.py): flaga panelu magazyn.is_fuel_reserve = paliwo statystyki.how_much_fuel_left_in_tank < rezerwa konfiguracja.fuel_reserve (SCISLE: 40 przy rezerwie 40 = brak, 39 = rezerwa; rezerwa 0 = nigdy)
        U(o51, "disp", () => !res()); U(dots, "clipt", () => res() ? 0 : px()); U(dots, "disp", () => !res() && px() > 0); U(E, "disp", () => res());
        U(kg, "t", () => pv("statystyki.how_much_fuel_left_in_tank") === undefined ? "" : Math.round(pv("statystyki.how_much_fuel_left_in_tank")) + "kg"); U(kg, "col", () => res() ? "#f7a600" : "#fff"); }
      else if (c.k === "burner") { led(31, () => { const s2 = st(); return s2 !== 0 && s2 !== 9 && s2 !== 10; }); ic(43, 158, 220); { const lk = led(72, () => pv("palnik.external_permission") === 0); lk.style.left = "185px"; lk.style.top = "220px"; } }
      else if (c.k === "co") { led(32, () => on(inst("co1.program", c.n))); ic(c.n === 1 ? 144 : 146, c.n === 1 ? 221 : 289, 221); }
      else if (c.k === "cwu") { led(32, () => on("cwu.program") && on("kociol.on_off")); ic(174, 360, 219); }
      else if (c.k === "power") { led(28, () => on("kociol.on_off")); ic(115, 428, 219); }
    });
    s.append(box); this._fit();
  }
  _homeExtra(box) {   // odczyt w tle PID-ow Home spoza zestawu live modulu (magazyn.is_fuel_reserve rezerwa, system.is_reset_required reset, system.wifi_signal_strength/system.wifi_connection_state WiFi, konfiguracja.out_temp_radio_sensor_batt_volt-konfiguracja.out_temp_radio_sensor_time_since_last_rec/konfiguracja.out_temp_radio_sensor_sw_ver_before_dot/konfiguracja.out_temp_radio_sensor_sw_ver_after_dot czujnik radiowy): co 10 s, dopoki ten ekran Home jest wyswietlony; brak PID w kotle (_absent) = element ukryty
    if (!this._hass) return; const ps = ["magazyn.is_fuel_reserve", "system.is_reset_required", "system.wifi_signal_strength", "system.wifi_connection_state", "konfiguracja.out_temp_radio_sensor_batt_volt", "konfiguracja.out_temp_radio_sensor_signal", "konfiguracja.out_temp_radio_sensor_time_since_last_rec", "konfiguracja.out_temp_radio_sensor_sw_ver_before_dot", "konfiguracja.out_temp_radio_sensor_sw_ver_after_dot"], go = () => { if (!box.isConnected || this._stage.querySelector(".scr.home") !== box) return;
      this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: ps }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { this._merge(v); if (box.isConnected) box._u.forEach(f => f()); }).catch(() => {}); setTimeout(go, 10000); }; go();
  }
  _homeTap(c) {
    if (c.k === "menu") this._go(this._stack.concat(["MENU"]));
    else if (c.k === "fuel") this._fuelDialog();
    else if (c.k === "power") this._powerDialog();
    else if (c.k === "burner") this._open({ row: 1, title_pl: "Palnik", target: "PALNIK" });
    else if (c.k === "co") this._open({ row: 1 + c.n, title_pl: "Ogrzewanie " + c.n, target: "OGRZEWANIE" });
    else if (c.k === "cwu") this._open({ row: 6, title_pl: "Ciepla woda", target: "CWU" });
  }
  _errText(e) { const c = e && e.code, m = (e && (e.message || e.code)) || String(e); return ERR_PL[c] || ERR_PL[m] || (m.length > 140 ? "Zapis nie powiódł się." : m); }
  async _write(pid, value) {
    if (this.mirror) return "Tryb lustra: zapis wyłączony";   // ostatnia linia obrony (przed ws)
    try { const r = await this._hass.callWS(Object.assign({ type: "pelletcan/write", key: pid, value }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})); this._read[pid] = r && r.value !== undefined ? r.value : value; this._live[pid] = this._read[pid]; return null; }
    catch (e) { return this._errText(e); }
  }
  _stepper(init, lo, hi, steps, onChange, fmt, temp) {   // edycja liczby jak w panelu (zrzuty list_number_dialogs_sheet / edit_number_enum_sheet): min i max nad koncami suwaka, wartosc 64 px posrodku, suwak (tor 163 + wypelnienie + galka 69), szeroki pasek - / +; wspolrzedne sceny 480x272
    const r3 = x => Math.round(x * 1000) / 1000; lo = r3(lo); hi = r3(hi); const w = this._modeBox(), T = this._d.LAY ? 0 : 0; let v = Math.min(hi, Math.max(lo, init)), tm = 0, mmf = x => Number.isInteger(lo) && Number.isInteger(hi) ? String(x) : x.toFixed(1); const frac = x => hi > lo ? (x - lo) / (hi - lo) : 0, q = Math.min(...steps.map(Math.abs).filter(x => x > 0)) || 1, dec = q < 1;
    const val = this._rt(w, [120, 66, 200, 76], 4, 1, fmt(v)); this._rt(w, [40, 112, 52, 34], 2, 1, mmf(lo)); this._rt(w, [340, 112, 52, 34], 2, 1, mmf(hi));
    const upd = (nv, fire, fromSlider) => { v = Math.min(hi, Math.max(lo, Math.round(nv / q) * q)); v = Math.round(v * 1000) / 1000; val.textContent = fmt(v); if (!fromSlider) sl.set(frac(v), false); if (fire) { clearTimeout(tm); tm = setTimeout(() => onChange(v), 250); } };
    const sl = this._slider(w, { x: 66, y: 132, track: 163, fill: 165, knob: 69, tw: 301, th: 16, kw: 46, kh: 46, pad: 9, frac: frac(v), onChange: f => upd(lo + f * (hi - lo), true, true) });
    const bar = this._el("div", "", { position: "absolute", left: "65px", top: "185px", width: "310px", height: "37px", display: "flex", gap: "1px" });
    [-1, 1].forEach(d => { const b = this._el("div", "", { flex: 1, background: "linear-gradient(#6a6a6a,#444)", border: "1px solid #2a2a2a", borderRadius: d < 0 ? "4px 0 0 4px" : "0 4px 4px 0", color: "#eee", font: "34px/34px " + FONT, textAlign: "center", cursor: "pointer", userSelect: "none" }, d < 0 ? "−" : "+"); b.onclick = () => upd(v + d * q, true); bar.append(b); });
    w.append(bar); w._get = () => v; return w;
  }
  _mm() { const d = this._d; return d.MM ? Promise.resolve(d.MM) : (d._mmp = d._mmp || fetch(BASE + "model.min.json").then(r => r.json()).then(j => (d.MM = j))); }
  _norm(r) {   // wiersz listy (model.min) lub konfiguracji (app.json) -> wspolny opis
    const sc = ((this._d.MM.pids || {})[r.pid] || [])[5] || 1, o = {}; let opts = null;
    if (Array.isArray(r.options)) { opts = {}; r.options.forEach(x => { opts[x.v] = x.label; }); }
    else if (r.options && typeof r.options === "object") { opts = {}; Object.keys(r.options).forEach(k => { opts[+k] = r.options[k]; }); }
    else if (Array.isArray(r.options_dialog)) { opts = {}; r.options_dialog.slice(1).forEach((x, i) => { opts[i] = x; }); }
    if (r.dialog === "slider") opts = null;   // okno liczby z suwakiem (list_dialogs.json: MEASURED w emulatorze); model.min ma tu "opcje" 1..n (np. Master stopien mocy, Numer profilu), ktore NIE sa oknem wyboru
    return { pid: r.pid, label: (r.label_pl || r.label || r.name || "").trim(), min: (r.min ?? 0) * sc, max: (r.max ?? 0) * sc, step: ((r.step > 0 ? r.step : 1) * sc), sc, kind: r.kind, dialog: r.dialog, opts, level: r.level_min || 0 };
  }
  _fmtRow(n, v) {
    if (v === undefined) return "…"; if (n.opts && n.opts[Math.round(v)] !== undefined) return n.opts[Math.round(v)];
    if (n.kind === "switch") return v ? "Włączone" : "Wyłączone"; return n.sc < 1 || n.step < 1 ? (+v).toFixed(1) : String(Math.round(v));
  }
  _chartRow(n) {   // okno charakterystyki (wiersze-wykresy list Kociol/Palnik) wg zrzutow emulatora (MEASURED): tytul = etykieta, czarne pole 335x180 w (40,62), 5 punktow (bm 56, zaznaczony bm 57) na x = 60/135/210/285/360 (os 20/40/60/80/100 pod polem), wartosc nad punktem, niebieska laczaca linia, przyciski ^ (390,72) i v (390,121) zmieniaja wartosc zaznaczonego punktu o 1 (0..100), dotkniecie punktu zaznacza go, zapis zmienionych PID-ow dopiero po OK. INFERENCE: kolumna dotyku szersza od punktu, brak zaznaczenia na starcie (jak na zrzucie)
    const pids = n.pids || []; if (this.mirror || pids.length !== 5) return; if (this.level < n.level) { this._pinDialog(); return; }
    const w = this._modeBox(), grp = this._el("div", "", { position: "absolute", left: 0, top: 0, width: "480px", height: "272px", pointerEvents: "none" }), err = this._el("div", "er", { position: "absolute", left: "48px", top: "66px" });
    const val = i => this._read[pids[i]] ?? this._live[pids[i]], v0 = pids.map((_, i) => val(i)), v = v0.slice(); let sel = -1, ov = null; const X = i => 60 + 75 * i, Y = x => 222 - 1.2 * x;
    w.append(this._el("div", "", { position: "absolute", left: "40px", top: "62px", width: "335px", height: "180px", background: "#000" })); w.append(grp);
    const paint = () => { grp.innerHTML = ""; const ok = v.every(x => x !== undefined);
      if (ok) for (let i = 0; i < 4; i++) { const x1 = X(i), y1 = Y(v[i]), x2 = X(i + 1), y2 = Y(v[i + 1]); grp.append(this._el("div", "", { position: "absolute", left: x1 + "px", top: y1 - 2 + "px", width: Math.hypot(x2 - x1, y2 - y1) + "px", height: "4px", background: "#29aad6", transformOrigin: "0 50%", transform: "rotate(" + Math.atan2(y2 - y1, x2 - x1) + "rad)" })); }
      pids.forEach((_, i) => { this._rtc(grp, [X(i) - 30, 241, 60, 26], 1, 1, String(20 * (i + 1))); if (v[i] === undefined) return; this._pic(grp, this._bm(i === sel ? 57 : 56), X(i) - 10, Y(v[i]) - 10); this._rtc(grp, [X(i) - 30, Y(v[i]) - 36, 60, 26], 1, 1, String(Math.round(v[i]))); }); if (!ok) { err.textContent = "Odczyt z kotła…"; } else if (err.textContent === "Odczyt z kotła…") err.textContent = ""; };
    pids.forEach((_, i) => { const h = this._el("div", "", { position: "absolute", left: X(i) - 30 + "px", top: "62px", width: "60px", height: "180px", cursor: "pointer" }); h.onclick = () => { sel = i; paint(); }; w.append(h); });
    const stepBtn = (y, glyph, d) => { const b = this._pic(w, this._bm(168), 390, y, { cursor: "pointer" }); this._pic(w, this._bm(glyph), 399, y + 12, { pointerEvents: "none" }); b.onclick = () => { if (sel < 0 || v[sel] === undefined) return; err.textContent = ""; v[sel] = Math.max(0, Math.min(100, Math.round(v[sel]) + d)); paint(); }; };
    stepBtn(72, 5, 1); stepBtn(121, 3, -1); w.append(err); paint();
    if (this._hass && v.some(x => x === undefined)) { const rd = k => this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: pids }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(r => { this._merge(r); pids.forEach((p, i) => { if (v0[i] === undefined && v[i] === undefined && r[p] !== undefined) { v0[i] = r[p]; v[i] = r[p]; } }); if (w.isConnected) { paint(); if (v.some(x => x === undefined) && k < 4) setTimeout(() => rd(k + 1), 1500); } }).catch(() => {}); rd(0); }
    ov = this._dlg(n.label, w, [["OK", () => { const jobs = pids.map((p, i) => [p, v[i], v0[i]]).filter(([p, a, b]) => a !== undefined && a !== b); if (!jobs.length) return true;
      (async () => { for (const [p, a] of jobs) { const e = await this._write(p, a); if (e) { err.textContent = p + ": " + e; return; } } ov && ov.remove(); })(); return false; }]]);
  }
  _textKb(w, ox, oy, mem, st, onChange) {   // KLAWIATURA ROLKOWA panelu (wspolny widget: okno Nazwa i ekran INTERNET) wg RE (uzupelnienia_edytory_progi.json text_editor_widget; MEASURED + STRONG; ctor 0x0802DF80, klik 0x0802E354): widget 205x95 w (ox,oy); znak biezacy 20x25 w (ox+20,oy); rzad 1 (y+25): ^ v OK(dopisz) <, rzad 2 (y+60): ABC abc 123.0 ?!&; przyciski 52x36 co 51 px, tlo bm168, ikony bm5 (^) bm3 (v) bm4 (<).
    // Zestawy BEZ zawijania (na koncu ^/v nic nie robi): ABC = A..Z, abc = a..z, '123.0' = TYLKO 0..9 (kropki nie ma mimo napisu), '?!&' = 33 znaki od spacji w kolejnosci panelu (skoki po '/', '@', '`'); v nie schodzi ponizej '!'. Maly OK dopisuje biezacy znak (takze spacje), '<' kasuje ostatni, limit st.max znakow (ignorowane dopisanie ponad limit). mem = {set, idx} - stan klawiatury zostaje miedzy otwarciami (STRONG).
    const SETS = { "ABC": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abc": "abcdefghijklmnopqrstuvwxyz", "123.0": "0123456789", "?!&": " !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~" };
    const lbl = this._rtc(w, [ox + 20, oy, 20, 25], 1, 1, ""), ch = () => SETS[mem.set][mem.idx] || "", paint = () => { lbl.textContent = ch(); };
    const btn = (x, y, glyph, text, cb) => { const b = this._pic(w, this._bm(168), x, y, { cursor: "pointer" }); if (glyph) this._pic(w, this._bm(glyph), x + (52 - (glyph === 4 ? 12 : 18)) / 2, y + (36 - (glyph === 4 ? 18 : 12)) / 2, { pointerEvents: "none" }); if (text) this._rtc(w, [x, y, 52, 36], 1, 1, text); b.onclick = cb; return b; };
    const step = d => { const L = SETS[mem.set].length, lo = mem.set === "?!&" && mem.idx > 0 ? 1 : 0; mem.idx = Math.max(lo, Math.min(L - 1, mem.idx + d)); paint(); };
    btn(ox, oy + 25, 5, null, () => step(1)); btn(ox + 51, oy + 25, 3, null, () => step(-1));
    btn(ox + 102, oy + 25, 0, "OK", () => { if (st.s.length < st.max) { st.s += ch(); onChange(); } }); btn(ox + 153, oy + 25, 4, null, () => { st.s = st.s.slice(0, -1); onChange(); });
    ["ABC", "abc", "123.0", "?!&"].forEach((t, i) => btn(ox + i * 51, oy + 60, 0, t, () => { mem.set = t; mem.idx = 0; paint(); }));
    paint();
  }
  _nameDialog(n, after) {   // LUSTRO: nie otwiera sie
    if (this.mirror) return;
   // edytor tekstu "Nazwa" (obwod CO) wg RE (uzupelnienia_edytory_progi.json name_dialog_co; MEASURED w emulatorze + STRONG kod; wczesniej MEASURED zrzut okna): ramka okna, tytul "Nazwa", pole tekstu (140,72) 200x25 wysrodkowane (font 1, biale) - startuje od BIEZACEJ nazwy i dopisuje do niej, klawiatura rolkowa od (40,152) (_textKb), duzy OK = zapis. ASCII 1 bajt/znak, MAX 12 znakow; zapis TYLKO po duzym OK: 3 x u32 big-endian (4 znaki na rejestr) w pid, pid+4, pid+8 (co1.circuit_name_part1/co1.circuit_name_part2/co1.circuit_name_part3 + instancja-1), tylko zmienione, kazdy z odczytem zwrotnym przez modul.
   // Zamykanie: jak w panelu (MEASURED negatywnie) BEZ Anuluj - tap poza oknem nie zamyka (nakladka okna 480x272 przechwytuje dotkniecie), zamyka tylko duzy OK; przy niezmienionym tekscie duzy OK zamyka bez zapisu. (Modern ma wlasne Anuluj.)
    const w = this._modeBox(), err = this._el("div", "er", { position: "absolute", left: "40px", top: "254px" }), cur0 = this._nameText(n.pid), start = cur0 === "…" ? "" : cur0, st = { s: start, max: 12 }; this._kbm = this._kbm || {}; const mem = this._kbm.name = this._kbm.name || { set: "ABC", idx: 0 };
    const field = this._rtc(w, [140, 72, 200, 25], 1, 1, st.s);
    this._textKb(w, 40, 152, mem, st, () => { field.textContent = st.s; });
    w.append(err); let ov = null;
    ov = this._dlg("Nazwa", w, [["OK", () => { const buf = st.s; if (buf === start) return true; const vals = [0, 1, 2].map(k => { let v = 0; for (let j = 0; j < 4; j++) v = v * 256 + (buf.charCodeAt(k * 4 + j) || 0); return v; });
      (async () => { for (let k = 0; k < 3; k++) { const pid = namePart(n.pid, k); if (vals[k] === (this._read[pid] ?? this._live[pid])) continue; err.textContent = ""; const e = await this._write(pid, vals[k]); if (e) { err.textContent = e; return; } }
        ov && ov.remove(); after && after(); })(); return false; }]]);
  }
  _merge(v) {   // scalenie odpowiedzi ws 'read': nazwy parametrow -> wartosci; '_absent' = parametry nieobecne w kotle (modul/integracja; brak pola = starszy modul, zachowanie jak dotad); PID z wartoscia wychodzi z _absent
    if (!v || typeof v !== "object") return; 
    for (const k of Object.keys(v)) if (k !== "_absent") { this._read[k] = v[k]; this._absent.delete(k); }
    if (Array.isArray(v._absent)) { this._absSeen = true; v._absent.forEach(p => { if (typeof p === "string" && p.includes(".") && !this._absent.has(p) && v[p] === undefined) { this._absent.add(p); delete this._read[p]; } }); }
  }
  _isAbsent(p) { return !!p && this._absent.has(p) && this._live[p] === undefined; }   // parametr nieobecny w kotle (wg _absent) i bez wartosci z feedu live
  _rowAbsent(n) { if (n.chart) return !!(n.pids && n.pids.length) && n.pids.every(p => this._isAbsent(p)); return !!n.pid && this._isAbsent(n.pid); }   // wiersz Nazwa (CO, 3 czesci): znika tylko gdy czesc 1 (n.pid) nieobecna
  _nameText(pid) {   // nazwa obwodu CO = 3 czesci po 4 znaki (u32 big-endian) w rejestrach pid, pid+4, pid+8 (co1.circuit_name_part1/co1.circuit_name_part2/co1.circuit_name_part3 + instancja); ciag urywa sie na pierwszym NUL (MEASURED emu_probe 2026-12-03); brak odczytu = "…"
    let o = ""; for (let k = 0; k < 3; k++) { const p = namePart(pid, k), v = this._read[p] ?? this._live[p]; if (v === undefined) return k === 0 ? "…" : o; if (!v) return o; for (const sh of [24, 16, 8, 0]) { const c = (v >>> sh) & 255; if (!c) return o; o += String.fromCharCode(c); } } return o;
  }
  _editRow(n, after) {
    if (this.mirror) return;   // LUSTRO: dotkniecie wiersza nic nie robi
    if (this.level < n.level) { this._pinDialog(); return; }
    if (n.text) { this._nameDialog(n, after); return; }
    const err = this._el("div", "er"), save = async v => { err.textContent = ""; const e = await this._write(n.pid, v); if (e) { err.textContent = e; return false; } after && after(); return true; };
    if (n.pid === CLEAR_ALARMS) { let ov = null; ov = this._dlg(n.label, this._el("div", "er", { color: "#fff", position: "absolute", left: "40px", top: "70px", width: "400px", fontSize: "24px" }, "Skasować całą pamięć alarmów kotła? Znikną też alarmy aktywne i ich blokady."), [["OK", () => { this._write(n.pid, 1).then(e => { if (e) this._dlg(n.label, this._el("div", "er", null, e), [["OK", () => true]]); else { ov && ov.remove(); this._read[n.pid] = 0; after && after(); } }); return false; }]]); return; }
    if (n.kind === "switch" && !(n.opts && n.dialog === "radio")) { const cur = this._read[n.pid] ?? this._live[n.pid]; if (cur === undefined) return; this._write(n.pid, cur ? 0 : 1).then(e => { if (e) this._dlg(n.label, this._el("div", "er", null, e), [["OK", () => true]]); else after && after(); }); return; }
    if (n.opts) { const w = this._modeBox(), keys = Object.keys(n.opts); let cur = Math.round(this._read[n.pid] ?? this._live[n.pid] ?? -1); const err2 = this._el("div", "er", { position: "absolute", left: "40px", top: "236px" }), rad = [];   // wybor jak w panelu: kolka (bitmapa 151 puste / 152 zaznaczone) i etykiety 26 px, OK zamyka
      const paint = () => rad.forEach(([k, im]) => { im.src = this._bm(+k === cur ? 152 : 151); });
      const cnt = keys.length, y0 = cnt <= 2 ? 70 : 74 - 2 * cnt, pitch = cnt <= 2 ? 38 : 40 - cnt;   // rozstaw opcji zalezy od ich liczby: 2 opcje = y 70/108 (rozstaw 38), 6 opcji = y 62..232 (rozstaw 34) - MEASURED w emulatorze (Czujnik pokojowy); 3-5 opcji = interpolacja (INFERENCE)
      keys.forEach((k, i) => { const y = y0 + i * pitch; const im = this._pic(w, this._bm(+k === cur ? 152 : 151), 105, y, { cursor: "pointer" }); rad.push([k, im]); this._rt(w, [145, y, 280, 31], 2, 0, n.opts[k]);
        const hit = this._el("div", "", { position: "absolute", left: "97px", top: y - 2 + "px", width: "333px", height: Math.min(37, pitch - 1) + "px", cursor: "pointer" }); hit.onclick = () => { err2.textContent = ""; cur = +k; paint(); }; w.append(hit); });   // wybor tylko zaznacza pole; do kotla idzie dopiero po OK
      w.append(err2); const orig = cur; let ov = null; ov = this._dlg(n.label, w, [["OK", () => { if (cur === orig || cur < 0) return true; this._write(n.pid, cur).then(e => { if (e) { err2.textContent = e; return; } this._live[n.pid] = cur; this._read[n.pid] = cur; ov && ov.remove(); after && after(); }); return false; }]]); return; }
    const cur = this._read[n.pid] ?? this._live[n.pid] ?? n.min, decimals = n.step < 1, st = [-n.step, n.step];
    const body = this._stepper(cur, n.min, n.max, st, () => {}, v => (decimals ? v.toFixed(1) : String(Math.round(v))), /°C|\[C\]|\[dC\]/.test(n.label)); body.append(err); err.style.cssText = "position:absolute;left:40px;top:228px";
    let ov = null; ov = this._dlg(n.label, body, [["OK", () => { const v = body._get(); if (v === cur) return true; save(v).then(ok => { if (ok) ov && ov.remove(); }); return false; }]]);   // suwak i +/- zmieniaja tylko wartosc w oknie; zapis do kotla dopiero po OK (zamkniecie poza oknem = anulowanie)
  }
  _rowsView(s, cur, title, rows, readPids, left, leftCb, ro) {
    ro = ro || this.mirror;   // LUSTRO: listy tylko do odczytu (dotkniecie wiersza nic nie robi, przelaczniki nieklikalne)
   // przelacznik bez odczytu = "…" (nie rysujemy stanu "wylaczony" z powietrza)
    const draw = () => this._plist(s, { left: left || "< MENU", leftCb: leftCb || (() => this._go(this._stack.slice(0, -1))), title, rows: [].concat(...[0, 1, 2, 3].map(lv => { const g = rows.filter(n => (n.level || 0) === lv && !this._rowAbsent(n)).map(n => { if (n.chart) return { label: n.label, chart: true, cb: ro ? null : () => this._chartRow(n) }; const v = this._read[n.pid] ?? this._live[n.pid], sw = n.kind === "switch" && n.pid !== CLEAR_ALARMS && !(n.opts && n.dialog === "radio"), unk = v === undefined; return { label: n.label, value: n.pid === CLEAR_ALARMS ? "" : n.text ? this._nameText(n.pid) : sw && !unk ? undefined : this._fmtRow(n, v), toggle: sw && !unk ? (v ? 1 : 0) : undefined, cb: ro ? null : () => this._editRow(n, draw) }; }); return g.length && lv > 0 ? [{ sep: lv }].concat(g) : g; })) });
    draw();
    if (this._hass) { const chunks = []; for (let i = 0; i < readPids.length; i += 12) chunks.push(readPids.slice(i, i + 12)); const poll = (n) => { chunks.forEach(c => this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: c }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { this._merge(v); if (this._stack[this._stack.length - 1] === cur && !this._stage.querySelector(".dlgx")) draw(); }).catch(() => {})); if (n < (this._absSeen ? 10 : 6)) setTimeout(() => { if (this._stack[this._stack.length - 1] === cur) poll(n + 1); }, 1500); }; poll(0); }
  }
  _listView(s, cur, key, title) {
    if (!this._d.MM) { s.innerHTML = "<div class='list'><div class='mut'>Ładowanie…</div></div>"; this._mm().then(() => { if (this._stack[this._stack.length - 1] === cur) this._render(); }); return; }
    const CR = CHART_ROWS[key] || {}, co = key.split("|")[1] === "OGRZEWANIE" ? parseInt(key.split("|")[0], 16) : 1, rows = [];   // obwody CO2..CO4: listy w model.min.json maja nazwy obwodu 1, wiec wiersz obwodu n dostaje nazwe obwodu n - bez tego zapis w CO2 trafialby w CO1
    (this._d.MM.lists[key] || []).forEach((r, i) => { const c = CR[i], lv = c && c.level !== undefined ? c.level : (r.level_min || 0); if (lv > this.level) return;
      if (c) { rows.push({ pid: "", label: c.label || (r.label_pl || "").trim(), level: lv, chart: true, pids: c.pids }); return; }   // wiersz-wykres (ikona bm 55)
      if (!r.pid || r.kind === "chart_or_special") return; const n = this._norm(r); if (r.pid === "co1.circuit_name_part1") n.text = 1; n.pid = inst(n.pid, co); rows.push(n); });
    this._rowsView(s, cur, "NASTAWY", rows, [].concat(...rows.map(r => r.text ? [r.pid, namePart(r.pid, 1), namePart(r.pid, 2)] : r.chart ? (r.pids || []) : r.pid ? [r.pid] : [])), "< " + (({ "Kociol": "KOCIOŁ", "Ciepla woda": "WODA", "Cwu": "WODA" })[title] || title.toUpperCase()));
  }
  _cfgView(s) {   // KONFIGURACJA = lista 0x10 z modelu RE (26 wierszy, jak NASTAWY: edytor wg list_dialogs - suwak / wybor radio / przelacznik); poprzednio z app.json (bez pola dialog: Glowny modul IO i Modul rozszerzajacy CO bledne jako przelaczniki, Ilosc obwodow i Numer profilu jako okna wyboru, brak wiersza konfiguracja.hall_activated)
    if (!this._d.MM) { s.innerHTML = "<div class='list'><div class='mut'>Ładowanie…</div></div>"; this._mm().then(() => { if (this._stack[this._stack.length - 1] === "CFG") this._render(); }); return; }
    const rows = (this._d.MM.lists["0x10|KONFIGURACJA|inst1"] || []).filter(r => r.pid && (r.level_min || 0) <= this.level).map(r => this._norm(r));
    this._rowsView(s, "CFG", "KONFIGURACJA", rows, rows.map(r => r.pid));
  }
  // ===== Ekrany podrzedne skladane warstwowo (Kociol, Palnik, Ogrzewanie, CWU, Bufor, Solary, Magazyn, Kaskada) =====
  _layered(cur) { const n = cur.startsWith("SCR:") ? cur.split(":")[1] : ""; return ({ KOCIOL: "kociol", PALNIK: "palnik", OGRZEWANIE1: "co1", OGRZEWANIE2: "co2", OGRZEWANIE3: "co3", OGRZEWANIE4: "co4", CWU: "cwu", BUFOR: "bufor", SOLARY: "solary", MAGAZYN: "magazyn", KASKADA: "kaskada" })[n] || null; }
  _scr2(s, id, cur) {
    const A = this._d.A, def = A.screens[id], lvl = this.level, pv = p => (p ? this._live[p] : undefined);
    const barOn = (def.bar || []).filter(b => !b.c || (pv(b.c) ?? 1) !== 0).map(b => b.p).join(","), sig = JSON.stringify(["l2", id, lvl, barOn]); if (this._mk(s, "l2", sig)) return;
    const box = this._el("div", "scr l2", { background: "#2a2a2a", cursor: "default" }); box._sig = sig; box._u = [];
    const U = (el, k, fn) => this._upd(box, el, k, fn), F = FONT, rt = (r, f, a, t) => this._rt(box, r, f, a, t), pic = (src, x, y, css) => this._pic(box, src, x, y, css);
    const modePid = id === "kociol" ? "kociol.program" : def.mode, prog = () => modePid ? Math.round(pv(modePid) ?? 0) : null;
    this._chrome(box, "< MENU", () => this._go(this._stack.slice(0, -1)), (id === "cwu" ? "Woda" : def.t).toUpperCase());
    const num = (p, d) => pv(p) === undefined ? "--" : (+pv(p)).toFixed(d), stName = () => id === "palnik" ? (A.status.burner[Math.round(pv("palnik.state") ?? 0)] || "") : def.status ? (A.status.ch[Math.round(pv(def.status) ?? 0)] || "") : def.state === "solar" ? (A.status.solar[Math.round(pv(def.stateP) ?? 0)] || "") : "";
    const stText = (x, y, w) => { const e = this._el("div", "t", { left: x + "px", top: y + "px", width: w + "px", textAlign: "center", font: "36px/42px " + F }); box.append(e); U(e, "t", stName); return e; };
    // obrazy w naturalnych rozmiarach i polozeniach jak w panelu (dopasowane do zrzutow oryginalu)
    if (id === "kociol") { const im = pic("", 40, 70); U(im, "img", () => this._ic(A.boiler_images[String(Math.round(pv("kociol.image_selector") ?? 3))] || 12)); rt([180, 65, 157, 104], 5, 1); const t = box.lastChild; U(t, "t", () => num("kociol.temp", 1)); }
    else if (id === "palnik") { pic(BASE + "img/panel_burner.png", 40, 90); rt([103, 127, 12, 15], 0, 2, "F1"); const e = stText(55, 48, 200); e.style.textAlign = "left"; U(e, "col", () => Math.round(pv("palnik.state") ?? 0) === 10 ? "#ff5a4a" : "#fff");
      [["spalanie[kg/h]", "palnik.fuel_consumption", 1, [270, 50]], ["moc[kW]", "palnik.current_burner_power", 1, [270, 75]], ["moc[%]", "palnik.power", 0, [270, 100]], ["jasność", "palnik.brightness", 0, [270, 125]], ["T. palnika", "palnik.feeder_temperature", 0, [270, 175]]].forEach(([n, p, d, xy]) => { const t = rt([xy[0], xy[1], 200, 25], 1, 1); U(t, "t", () => n + "=" + num(p, d)); }); }
    else if (id.startsWith("co")) { pic(BASE + "img/panel_radiator.png", 80, 113); stText(225, 185, 250); const t70 = rt([71, 80, 26, 32], 2, 1); U(t70, "t", () => pv("co1.max_temp") === undefined ? "" : String(Math.round(pv("co1.max_temp")))); }
    else if (id === "cwu") { pic(BASE + "img/panel_tank_cwu.png", 100, 60); const t = rt([180, 50, 157, 104], 5, 1); U(t, "t", () => num("cwu.measured_temperature", 1)); }
    else if (id === "bufor") { pic(BASE + "img/panel_tank_buffer.png", 77, 65); let t = rt([0, 50, 300, 73], 4, 2); U(t, "t", () => num("bufor.top_measured_temperature", 1)); t = rt([320, 58, 67, 44], 3, 0); U(t, "t", () => num("bufor.top_result_temperature", 0) + "°C"); t = rt([0, 135, 300, 73], 4, 2); U(t, "t", () => num("bufor.bottom_measured_temperature", 1)); t = rt([320, 143, 67, 44], 3, 0); U(t, "t", () => Math.round(pv("bufor.bottom_set_temperature") ?? 65) + "°C"); }
    else if (id === "solary") { pic(BASE + "img/panel_solar.png", 80, 57); let t = rt([0, 52, 90, 44], 3, 2); U(t, "t", () => num("solary.temperature_1", 1)); t = rt([0, 168, 150, 44], 3, 2); U(t, "t", () => num("solary.temperature_3", 1)); t = rt([256, 57, 200, 73], 4, 0); U(t, "t", () => num("solary.temperature_2", 1)); t = rt([258, 154, 200, 44], 3, 0); U(t, "t", () => "P=" + Math.round(pv("solary.power") ?? 0) + "W"); const e = stText(256, 116, 200); e.style.textAlign = "left"; e.style.left = "368px"; e.style.top = "112px"; e.style.width = "110px"; }
    else if (id === "kaskada") { [["MASTER", 58, "kociol.temp", "kaskada.master_power_level", "1"], ["SLAVE 1", 158, null, "kaskada.slave_1_power_level", "2"]].forEach(([n, x, tp, np, nn]) => { pic(this._ic(14), x, 70); rt([x - 8, 180, 70, 20], 0, 1, n); const t = rt([x - 8, 100, 70, 50], 1, 1); U(t, "t", () => tp ? num(tp, 1) + "°" : "---"); rt([x + 17, 90, 45, 50], 0, 1, "7°"); const nt = rt([x + 22, 150, 45, 50], 0, 1, nn); }); rt([205, 195, 200, 70], 1, 1, "Stopień mocy 0"); }
    else if (id === "magazyn") { pic(BASE + "img/panel_warehouse.png", 100, 80); }
    if (modePid || def.pill) {
      const setv = () => { if (id === "kociol") { const r4 = pv("kociol.set_result_temp"); return r4 !== undefined && r4 >= 60 ? r4 : pv("kociol.set_manual_temp"); } return def.pill ? pv(def.pill) : undefined; }, wide = id === "cwu";
      const bt = this._el("div", "badge", { left: "348px", top: "58px", width: "132px", height: "36px" }); if (id === "cwu") bt.style.top = "70px"; else if (id.startsWith("co")) bt.style.top = "65px";
      if (id === "kociol" || id === "cwu") { const bn = this._rt(bt, [10, -5, 36, 44], 3, 1); bn.style.left = "10px"; bn.style.top = "-3px"; U(bn, "t", () => setv() === undefined ? "0" : String(Math.round(setv()))); }
      const m = this._el("img", "", id === "kociol" ? { position: "absolute", left: "50px", top: "-5px" } : { position: "absolute", right: "10px", top: "0px" }); U(m, "img", () => { const p = prog(); const i = id === "kociol" ? (p === 1 || p === 3 ? 128 : 122) : (A.program_modes.find(x => x.v === p) || {}).icon; return i ? this._ic(i) : ""; }); bt.append(m);
      if (modePid && !this.mirror) bt.onclick = () => this._modeDialog(id, modePid, prog()); box.append(bt); }
    const sc = A.schedules.circuits.find(c => c.id === def.sched);
    if (sc) { const key = ["Nd", "Pn", "Wt", "Sr", "Cz", "Pt", "Sb"][new Date().getDay()], pid = sc.pids[key];
      const sb = this._el("div", "badge", { left: "347px", top: "112px", width: "133px", height: "36px" }); const ruler = this._el("img", "", { position: "absolute", left: "9px", top: "16px" }); ruler.src = this._ic(158); sb.append(ruler);
      const blocks = []; for (let h = 0; h < 24; h++) { const sp = this._el("span", "", { position: "absolute", left: 11 + h * 4.1 + "px", top: "8px", width: "4.1px", height: "9px", background: "#e51d1d", display: "none" }); sb.append(sp); blocks.push(sp); }
      box._u.push(() => { const m = this._sched && this._sched[id]; if (m !== undefined) blocks.forEach((sp, h) => { const on = ((m >> h) & 1) ? "" : "none"; if (sp.style.display !== on) sp.style.display = on; }); });
      sb.onclick = () => this._go(this._stack.concat(["SCR:PROGRAM:Program:PROGRAM:-1"])); box.append(sb);
      const hr = new Date().getHours(); if (this._hass && pid && (!this._sched || this._sched[id] === undefined || this._schedAt !== hr)) { this._schedAt = hr; this._sched = this._sched || {}; this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: [pid] }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { if (v[pid] !== undefined) { this._sched[id] = Math.round(v[pid]); this._rerender(); } }).catch(() => {}); } }
    const bar = this._el("div", "", { position: "absolute", left: 0, top: "226px", width: "480px", height: "46px", background: "linear-gradient(#3a3a3a,#2a2a2a)" }); box.append(bar);
    (def.bar || []).filter(b => !b.c || (pv(b.c) ?? 1) !== 0).forEach((b, i) => { const im = this._el("img", "", { position: "absolute", left: i * 40 + 20 + "px", top: "23px", transform: "translate(-50%,-50%)", maxHeight: "34px", maxWidth: "34px" });
      U(im, "img", () => this._ic(b.k === "anim" ? (b.fr || [8])[0] : b.k === "grate" ? 58 : b.k === "mixer" ? 105 : (pv(b.p) ?? 0) !== 0 ? 138 : 60)); U(im, "op", () => (pv(b.p) ?? 0) !== 0 ? "1" : "0"); bar.append(im); });
    for (let i = 0; i < 6; i++) bar.append(this._el("div", "", { position: "absolute", left: i * 40 + 39 + "px", top: 0, width: "1px", height: "46px", background: "#1a1a1a" }));
    const gear = this._el("div", "", { position: "absolute", left: "240px", top: 0, width: "240px", height: "46px", background: "linear-gradient(#444,#2e2e2e)", cursor: "pointer", borderLeft: "1px solid #1a1a1a" }); const gi = this._el("img", "", { position: "absolute", left: "50%", top: "50%", transform: "translate(-50%,-50%)", height: "34px" }); gi.src = this._ic(159); gear.append(gi);
    gear.onclick = () => this._go(this._stack.concat(["LISTA:" + def.list + ":" + def.t])); bar.append(gear);
    s.append(box); this._fit();
  }
  _scr3(s, id, cur) {   /* Kaskada i Magazyn: layout.json nie ma ich inwentarza (LAY.screens.KASKADA/MAGAZYN to w rzeczywistosci ekrany Alarmy/Info) - bierzemy tylko wspolna oprawe (naglowek, dolny pasek) z Solarow */   // ekrany Kociol/Palnik/Ogrzewanie/Woda: statyczne widgety z layout.json (inwentarz panelu), dynamika wg RE (card_bindings, home_indicators, screens_config)
    const A = this._d.A, def = A.screens[id], LAY = this._d.LAY, node = ({ kociol: "KOCIOL", palnik: "PALNIK", co1: "OGRZEWANIE1", co2: "OGRZEWANIE2", co3: "OGRZEWANIE3", co4: "OGRZEWANIE4", cwu: "CWU", solary: "SOLARY", bufor: "BUFOR", kaskada: "KASKADA", magazyn: "MAGAZYN" })[id], items = LAY.screens[node], RS = this._d.RU && this._d.RU.screens[node], RW = RS ? RS.w : {}, lvl = this.level, pv = p => (p ? this._live[p] : undefined);
    const sig = JSON.stringify(["l3", id, lvl]); if (this._mk(s, "l3", sig)) return;
    const box = this._el("div", "scr l3", { background: "#292829", cursor: "default" }); box._sig = sig; box._u = []; const U = (el, k, fn) => this._upd(box, el, k, fn), on = p => (pv(p) ?? 0) !== 0, bm = i => this._bm(i);
    const co = id.startsWith("co"), modePid = id === "kociol" ? "kociol.program" : def.mode, prog = () => modePid ? Math.round(pv(modePid) ?? 0) : null, num = (p, d) => pv(p) === undefined ? "--" : (+pv(p)).toFixed(d);
    const SKIP = new Set(["0x2001621c", "0x20016274", "0x20016248", "0x200162f8", "0x200167b0", "0x200167f4"].concat(id === "solary" ? ["0x20016944"] : []).concat(id === "kociol" ? ["0x20016894", "0x20016918", "0x20016944", "0x200169b4", "0x200169ec", "0x20016a24", "0x20016a5c", "0x20016a94", "0x20016af8", "0x20016b24"] : id === "palnik" ? ["0x200168ec", "0x200168c0", "0x20016a34", "0x20016944", "0x20016980", "0x200169bc", "0x200169f8"] : co ? ["0x20017820", "0x20017878", "0x200178a4", "0x200177ec"] : ["0x200174d0"]));
    // wspolna oprawa: tlo i obramowanie ekranu wg inwentarza (naglowek 79, dzielniki dolnego paska 170/171, przycisk nastaw 159)
    this._chrome(box, "< MENU", () => this._go(this._stack.slice(0, -1)), "");
    const gearBg = this._el("div", "", { position: "absolute", left: "240px", top: "225px", width: "240px", height: "47px", background: "linear-gradient(#000 0 1px,#8c8e8c 1px 2px,#524d52 2px,#292829)", boxShadow: "inset 1px 0 0 #636163,inset -1px 0 0 #393839", cursor: "pointer" }); gearBg.onclick = () => this._go(this._stack.concat(["LISTA:" + def.list + ":" + def.t])); box.append(gearBg);
    items.forEach(it => {
      if (!it.vis || RW[it.id] || SKIP.has(it.id) || it.y < 45 && it.k === "txt" && it.tid !== 40 && it.tid !== 41 && it.tid !== 42 && it.tid !== 46) return;
      if (it.k === "img" && it.y < 45 && it.bm === 79) return; if (it.k === "img") { if (it.bm === 158 || it.bm === 63) return; if (it.y >= 225 && it.bm === 159) { const g = this._pic(box, bm(159), it.x, it.y); g.style.pointerEvents = "none"; return; } this._pic(box, bm(it.bm), it.x, it.y).style.pointerEvents = "none"; return; }
      const T = LAY.texts[it.tid]; if (!T || !T.pl || T.pl === "<" || T.pl === "%" || /[\x00-\x08]/.test(T.pl)) return; if (it.tid >= 40 && it.tid <= 49) return; this._rt(box, [it.x, it.y, it.w, it.h], T.font, T.align, T.pl);
    });
    // tytul ekranu (tid 40..46: lewe wyrownanie, x z inwentarza)
    const tt = items.find(i => i.k === "txt" && LAY.texts[i.tid] && i.tid >= 40 && i.tid <= 49); if (id === "kaskada" || id === "magazyn") this._rt(box, [0, 10, 480, 25], 1, 1, LAY.texts[id === "kaskada" ? 58 : 48].pl); else if (tt) { const t = this._rt(box, [tt.x, tt.y, 260, 25], 1, 0, LAY.texts[tt.tid].pl); t.style.left = tt.x + "px"; }
    const modeBadge = (top, iconX, iconY, numRect) => {
      const b = this._pic(box, bm(6), 348, top); const m = this._pic(box, "", iconX, iconY);
      U(m, "img", () => { const p = prog(); const i = id === "kociol" ? ({ 0: 133, 1: 135, 2: 122, 3: 128 })[p] : (A.program_modes.find(x => x.v === p) || {}).icon; return i ? bm(i) : ""; });
      if (numRect) { const n = this._rt(box, numRect, 3, 1); U(n, "t", () => { if (id === "kociol") { const r4 = pv("kociol.set_result_temp"), v = r4 !== undefined && r4 >= 60 ? r4 : pv("kociol.set_manual_temp"); return v === undefined ? "--" : String(Math.round(v)); } return pv(def.pill) === undefined ? "0" : String(Math.round(pv(def.pill))); }); n.style.pointerEvents = "none"; }
      [b, m].forEach(e => { e.style.cursor = this.mirror && modePid ? "default" : "pointer"; if (modePid && !this.mirror) e.onclick = () => this._modeDialog(id, modePid, prog()); }); m.style.pointerEvents = "none";
    };
    // harmonogram dobowy (widget 347,112): tlo 6, linijka 158 (366,127), czerwone odcinki z maski dnia: 4 px na godzine od x=367, y=119, wys. 8
    const schedule = () => {
      const sc = A.schedules.circuits.find(c => c.id === def.sched); if (!sc) return; const key = ["Nd", "Pn", "Wt", "Sr", "Cz", "Pt", "Sb"][new Date().getDay()], pid = sc.pids[key];
      const sb = this._pic(box, bm(6), 347, 112); this._pic(box, bm(158), 366, 112 + 15).style.pointerEvents = "none"; const y0 = 112 + 7;   // kafel harmonogramu (347,112) wg inwentarza 0x2001649c na wszystkich ekranach, takze CWU (dawniej CWU 117 - bez podstawy w RE)
      const blocks = []; for (let h = 0; h < 24; h++) { const sp = this._el("div", "", { position: "absolute", left: 367 + h * 4 + "px", top: y0 + "px", width: "4px", height: "8px", background: "#ff0000", display: "none", pointerEvents: "none" }); box.append(sp); blocks.push(sp); }
      box._u.push(() => { const m = this._sched && this._sched[id]; if (m !== undefined) blocks.forEach((sp, h) => { const v = ((m >> h) & 1) ? "" : "none"; if (sp.style.display !== v) sp.style.display = v; }); });
      sb.style.cursor = "pointer"; sb.onclick = () => this._go(this._stack.concat(["SCR:PROGRAM:Program:PROGRAM:-1"]));
      const hr = new Date().getHours(); if (this._hass && pid && (!this._sched || this._sched[id] === undefined || this._schedAt !== hr)) { this._schedAt = hr; this._sched = this._sched || {}; this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: [pid] }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { if (v[pid] !== undefined) { this._sched[id] = Math.round(v[pid]); this._rerender(); } }).catch(() => {}); }
    };
    const frames = (ids, p, per) => () => on(p) ? bm(ids[Math.floor(Date.now() / per) % ids.length]) : "", anim = (el, fn) => { el._af = fn; U(el, "img", fn); };   // klatki ikon: okres wg firmware (tick 25 ms); src przestawia osobny timer 25 ms (_animTick), wiec nie czekamy na _tick co 1 s
    if (id === "kociol") {
      const im = this._pic(box, "", 40, 70); U(im, "img", () => bm(A.boiler_images[String(Math.round(pv("kociol.image_selector") ?? 3))] || 12)); im.onload = () => { if (Math.round(pv("kociol.image_selector") ?? 3) !== 3) { im.style.left = Math.round(81 - im.naturalWidth / 2) + "px"; im.style.top = Math.round(142 - im.naturalHeight / 2) + "px"; } };
      const t = this._rt(box, [180, 65, 157, 104], 5, 1); U(t, "t", () => num("kociol.temp", 1)); modeBadge(58, 398, 53, [358, 53, 36, 44]); schedule();
      const pump = this._pic(box, bm(138), 9, 239); anim(pump, () => on("kociol.pump_state") ? bm([138, 139, 140, 141, 142, 143][Math.floor(Date.now() / 75) % 6]) : bm(138));
      const k1 = this._rt(box, [230, 180, 200, 70], 1, 1); U(k1, "t", () => on("konfiguracja.return_to_boiler_temperature_sensor") && pv("kociol.return_temp") !== undefined ? "T. powrotu=" + num("kociol.return_temp", 1) : ""); const k2 = this._rt(box, [80, 180, 200, 70], 1, 1); U(k2, "t", () => on("konfiguracja.pressure_sensor") && pv("kociol.pressure") !== undefined ? "Ciśnienie=" + num("kociol.pressure", 0) : ""); const k3 = this._rt(box, [7, 43, 250, 70], 1, 0); if (this._hass && this._read["konfiguracja.energy_meter_type"] === undefined) this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: ["konfiguracja.energy_meter_type"] }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { this._merge(v); this._rerender(); }).catch(() => {});   // typ licznika: raz przy wejsciu na ekran (nie przez wspolny _rulePoll - jego filtr patrzy na _live, a wynik trafia do _read)
      U(k3, "t", () => on("konfiguracja.energy_meter_type") && pv("statystyki.total_energy_produced") !== undefined ? "Energia łącznie [kWh]=" + num("statystyki.total_energy_produced", 0) : "");   // widocznosc wg typu licznika konfiguracja.energy_meter_type != 0 (MEASURED w emulatorze 2026-12-09), nie wg wartosci statystyki.total_energy_produced
      const o35 = this._pic(box, bm(35), 40, 235); U(o35, "img", frames([34, 35], "palnik.exchanger_cleaning_request"));
    } else if (id === "palnik") {
      const stt = this._el("div", "t", { left: "55px", top: "48px", width: "200px", font: "36px/42px " + FONT }); box.append(stt); U(stt, "t", () => A.status.burner[Math.round(pv("palnik.state") ?? 0)] || ""); U(stt, "col", () => Math.round(pv("palnik.state") ?? 0) === 10 ? "#ff5a4a" : "#fff");
      [[345, "spalanie[kg/h]=", "palnik.fuel_consumption", 1, 50], [343, "moc[kW]=", "palnik.current_burner_power", 1, 75], [344, "moc[%]=", "palnik.power", 0, 100], [336, "jasność=", "palnik.brightness", 0, 125], [338, "T. palnika=", "palnik.feeder_temperature", 0, 175]].forEach(([tid, lbl, p, d, y]) => { const e = this._rt(box, [270, y, 200, 70], 1, 1); U(e, "t", () => lbl + num(p, d)); });
      const fan = this._pic(box, bm(8), 1, 235); anim(fan, frames([8, 9, 10], "palnik.blower", 150)); const f1 = this._pic(box, bm(38), 40, 235); anim(f1, frames([36, 37, 38], "palnik.storage_feeder", 350)); const f2 = this._pic(box, bm(42), 81, 235); anim(f2, frames([40, 41, 42], "palnik.burner_feeder", 350)); const ig = this._pic(box, bm(67), 122, 235); anim(ig, frames([65, 66, 67], "palnik.igniter", 450));
      const fl = this._rt(box, [103, 127, 12, 15], 0, 2); U(fl, "t", () => "F" + (pv("palnik.pause_blower_power_on_wood") === undefined ? 1 : Math.max(1, Math.floor(pv("palnik.pause_blower_power_on_wood") / 10))));   // tekst "F.." przy palniku: widget 0x20016ed8 (tid 457) powiazany z PID palnik.pause_blower_power_on_wood (bind_raw/PAL_2.json: wartosc 23 -> "F2"; przelicznik = INFERENCE)
      const gr = this._pic(box, bm(59), 161, 235), ga = this._pic(box, bm(108), 167, 230); anim(gr, () => bm([58, 59][Math.floor(Date.now() / 625) % 2])); U(ga, "img", () => bm(pv("palnik.grate_move_indicator") === 2 ? 109 : 108));   // ikona rusztu i strzalki sa w oryginale widoczne zawsze (vis=1 w kazdym zmierzonym stanie pid_diff_1_screen, takze palnik.grate_move_indicator = 0); strzalki 109 przy stanie 2 = INFERENCE
      const rpm = this._rt(box, [5, 200, 35, 70], 1, 1); U(rpm, "t", () => on("palnik.blower") ? String(Math.round(pv("palnik.blower"))) : ""); const ft = this._rt(box, [38, 200, 50, 70], 1, 1); U(ft, "t", () => on("palnik.storage_feeder") && on("palnik.storage_feeding_time") ? num("palnik.storage_feeding_time", 1) : "");   // MEASURED (emu_probe 2026-12-03): liczba pod wentylatorem = palnik.blower (nie palnik.blower_rpm), pod podajnikiem palnik.storage_feeding_time (g. 1 miejsce); widoczne gdy wartosc != 0 ORAZ podajnik pracuje (palnik.storage_feeder != 0) - obserwacja wlasciciela na prawdziwym panelu 2026-12-08 (na kotle palnik.storage_feeding_time zostaje np. 3.4 przy stojacym podajniku); pod wentylatorem bez zmian
    } else if (co) {
      const mp = def.mode; modeBadge(65, 423, 62, null); schedule();
      // napis statusu CO (widget 0x200177ec 'Ochrona kotla', 230,170) jest w oryginale osierocony (parent 0, nie rysowany) - MEASURED w emu_probe 2026-12-03; status CO pokazuje tylko kafel Pulpitu
      const pump = this._pic(box, bm(138), 9, 239), tp = inst("co1.room_temp_sensor_type", +id.slice(2)); anim(pump, () => (this._live[tp] ?? this._read[tp]) === 5 ? "" : on(def.bar[0].p) ? bm([138, 139, 140, 141, 142, 143][Math.floor(Date.now() / 75) % 6]) : bm(138));
    } else if (id === "cwu") {
      const t = this._rt(box, [180, 50, 157, 104], 5, 1); U(t, "t", () => num("cwu.measured_temperature", 1)); modeBadge(70, 423, 67, [352, 65, 63, 44]); schedule();
      const cp = this._pic(box, bm(138), 48, 240); anim(cp, () => on("cwu.pump_state") ? bm([138, 139, 140, 141, 142, 143][Math.floor(Date.now() / 75) % 6]) : "");   // pompa CWU (widget 0x20016894, vis=0 w inwentarzu): INFERENCE cwu.pump_state Hot water pump state
    } else if (id === "solary") {   // pola tekstowe wg inwentarza SOLARY (tid 461/462/463/17); PID-y z app.json (card_bindings/SOLARY.json jest pusty)
      let t = this._rt(box, [0, 52, 90, 44], 3, 2); U(t, "t", () => num("solary.temperature_1", 1)); t = this._rt(box, [0, 168, 150, 44], 3, 2); U(t, "t", () => num("solary.temperature_3", 1)); t = this._rt(box, [256, 57, 200, 73], 4, 0); U(t, "t", () => num("solary.temperature_2", 1)); t = this._rt(box, [258, 154, 200, 44], 3, 0); U(t, "t", () => "P=" + Math.round(pv("solary.power") ?? 0) + "W");
      t = this._rt(box, [280, 110, 240, 44], 3, 1); U(t, "t", () => A.status.solar[Math.round(pv("solary.status") ?? 0)] || ""); const pump = this._pic(box, bm(138), 9, 239); anim(pump, () => on("solary.pump_state") ? bm([138, 139, 140, 141, 142, 143][Math.floor(Date.now() / 75) % 6]) : "");
    } else if (id === "bufor") {   // tid 465 (duze wartosci), 464 (\x02°C): tekst obok gornej temp. = bufor.top_result_temperature, obok dolnej = bufor.bottom_set_temperature (silnik regul); ikona 139 (9,239) widoczna w inwentarzu
      let t = this._rt(box, [0, 50, 300, 73], 4, 2); U(t, "t", () => num("bufor.top_measured_temperature", 1)); t = this._rt(box, [0, 135, 300, 73], 4, 2); U(t, "t", () => num("bufor.bottom_measured_temperature", 1));   // (320,58) = bufor.top_result_temperature i (320,143) = bufor.bottom_set_temperature rysuje silnik regul (MEASURED emu_probe 2026-12-03)
      const pump = this._pic(box, bm(139), 9, 239); anim(pump, () => on("kociol.pump_state") ? bm([138, 139, 140, 141, 142, 143][Math.floor(Date.now() / 75) % 6]) : bm(139));
    }
    this._ruleLayer(box, node, items, id, RS, pv);
    s.append(box); this._fit();
  }
  _season() {   // pora roku jak w panelu (MEASURED w emulatorze 2026-12-10, docs/RE_UZUPELNIENIA_EDYTORY_PROGI): flage "Is summer time" system.is_summer_time LICZY PANEL (nie przyjmuje jej z CAN) ze sredniej temp. zewn. konfiguracja.outside_temperature_averaged (nie konfiguracja.outside_temperature) z histereza 2 C wokol progu T = konfiguracja.summer_time_threshold_temp (domyslnie 18): lato od >= T, zima od <= T-2, pomiedzy zostaje poprzedni stan (start: zima)
    const x = this._live["konfiguracja.outside_temperature_averaged"]; if (typeof x !== "number") return !!this._summer; const T = this._live["konfiguracja.summer_time_threshold_temp"] ?? this._read["konfiguracja.summer_time_threshold_temp"] ?? 18;
    if (x >= T) this._summer = true; else if (x <= T - 2) this._summer = false; return !!this._summer;
  }
  _rulePoll(pids) {   // PID-y regul spoza zestawu live: odczyt ws 'pelletcan/read' (porcje po 12), cache w this._read, odswiezanie co 5 s
    if (!this._hass || !pids || !pids.length) return; const miss = pids.filter(p => this._live[p] === undefined); if (!miss.length || (this._rpAt && Date.now() - this._rpAt < 5000)) return; this._rpAt = Date.now();
    for (let i = 0; i < miss.length; i += 12) this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: miss.slice(i, i + 12) }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { this._merge(v); this._rerender(); }).catch(() => {});
  }
  _ruleLayer(box, node, items, id, RS, pv) {   // widgety warunkowe ekranu wg www/rules.json (generator tools/gen_card_rules.py; reguly z pid_diff emulatora): widocznosc, bitmapa, tekst, polozenie, animacja klatek
    // RE 2026-12-08 (docs/DANE_MODEL_ZMIANY_2026-12-08.md pkt 2, rules.json ext.version 2): klauzule vl, l, bq, fe, ch; zrodla tekstu ver, tbl(+by+color), date, sw, calc, nodata; pola layoutu al, skip
    if (!RS) return; const LAY = this._d.LAY, W = RS.w, rv = p => { const v = this._live[p]; return v !== undefined ? v : this._read[p]; }, extra = id === "cwu" ? ["cwu.pump_state"] : [];
    const OPS2 = { "==": (a, b) => a === b, "!=": (a, b) => a !== b, ">=": (a, b) => a >= b, "<=": (a, b) => a <= b, ">": (a, b) => a > b, "<": (a, b) => a < b }, R = v => Math.round(v);
    const rawv = (p, div) => { const l = this._live[p]; if (l !== undefined) return R(l * (div || 1)); const v = this._read[p]; return v === undefined ? undefined : R(v * (div || 1)); };   // wartosc "surowa" jak w RE (20022 = brak danych): wartosci po nazwach sa przeliczone, wiec x div
    const lat = box._lat || (box._lat = {});   // klauzula vl: widocznosc zatrzasnieta przy wejsciu na ekran (box budowany od nowa przy kazdym wejsciu, wiec zatrzask znika z opuszczeniem ekranu)
    Object.keys(W).forEach(k => W[k].c.forEach(c => { if (c.t === "vl") { if (this._live[c.p] === undefined) delete this._read[c.p]; this._rpAt = 0; } }));   // wartosc "przy wejsciu" = pierwszy swiezy odczyt po wejsciu (nie stary cache)
    const hms = t => { t = ((R(t) % 65536) + 65536) % 65536;   // licznik 16-bitowy z zawinieciem (MEASURED w pid_diff: 1800 - 65535 -> 00:30:01, 1800 - 5678 -> 17:07:38)
       const z = n => String(n).padStart(2, "0"); return z(Math.floor(t / 3600)) + ":" + z(Math.floor(t / 60) % 60) + ":" + z(t % 60); };
    const nd = s => { if (!s.nodata || !s.p) return false; const v = rawv(s.p, s.nodata.div); return v !== undefined && s.nodata.raw.includes(v); };
    const calc = c => {   // MEASURED (RE 2026-12-08, 24 punkty): "%" bufora = floor(clamp(100*avg((T-lo)/(hi-lo)),0,100)); T w degC, lo = bufor.minimal_pump_temperature, hi = bufor.bottom_set_temperature; brak T/lo/hi (lub czujnik 20022 = brak danych: INFERENCE) -> wartosc PID bufor.internal_energy
      if (c.op !== "buffer_energy") return undefined; const T = c.ps.map(p => { const l = this._live[p]; if (l !== undefined) return +l; const v = this._read[p]; return v === undefined ? undefined : +v; }), lo = rv(c.lo), hi = rv(c.hi);
      if (T.some(t => t === undefined || t >= 2000) || lo === undefined || hi === undefined || !(hi > lo)) return undefined; return String(Math.floor(Math.min(100, Math.max(0, 100 * T.reduce((a, t) => a + (t - lo) / (hi - lo), 0) / T.length)) + 1e-9)); };
    const colorOf = s => { if (nd(s)) return s.nodata.color; if (s.color) { const v = rv(s.color.sel); const k = v === undefined ? undefined : String(R(v)); return k !== undefined && s.color.c && s.color.c[k] ? s.color.c[k] : s.color.def || ""; } return ""; };
    const fmt = s => {
      if (s.lit !== undefined) return s.lit;
      if (s.ver) { const v = rv(s.ver); if (v === undefined) return undefined; return (v >= 2100 ? Math.floor(v / 1000) + "." + String(R(v) % 1000).padStart(3, "0") : Math.floor(v / 100) + "." + String(R(v) % 100).padStart(2, "0")) + (s.sfx || ""); }   // STRONG+MEASURED (RE 2026-12-08): v<2100 %d.%d%d, v>=2100 %d.%d%d%d
      if (s.tbl) { const bv = rv(s.by), t = ((this._d.RU && this._d.RU.tables) || {})[s.tbl]; return bv === undefined || !t ? undefined : t[String(R(bv))]; }   // MEASURED (RE 2026-12-08): nazwa z tabeli 23 wg system.parameters_set_number; numer spoza tabeli = brak linii
      if (s.date) { const v = rv(s.date); if (v === undefined) return undefined; const d = new Date(R(v) * 1000); return d.getUTCDate() + "." + (d.getUTCMonth() + 1) + "." + d.getUTCFullYear(); }   // MEASURED+STRONG: Unix UTC -> d.m.rrrr bez zer wiodacych
      if (s.sw) { const a = rv(s.sw[0]), b = rv(s.sw[1]); return a === undefined || b === undefined ? undefined : (s.pfx || "") + R(a) + "." + R(b); }
      if (s.p && nd(s)) return s.nodata.txt;   // MEASURED/STRONG (RE 2026-12-08): brak danych slave (20022) = "---"; migotanie 500 ms = INFERENCE
      if (s.p && s.calc) { const cv = calc(s.calc); if (cv !== undefined) return cv + (s.u || ""); }
      if (s.p) { let v = rv(s.p); if (v === undefined) return undefined; if (s.dc && v >= 100) v /= 10; return (+v).toFixed(s.d) + (s.u || ""); }   // dc: nastawy CO3/CO4 modul oddaje w dC, CO1/CO2 w C
      if (s.sel) { const v = rv(s.sel); if (v === undefined) return undefined; const k = String(R(v)); if (s.c[k]) return fmt(s.c[k]); if (s.auto && k === "2") { const m = this._sched && this._sched[id]; return m === undefined ? undefined : fmt(s.auto[(m >> new Date().getHours()) & 1 ? 0 : 1]); } return undefined; }
      if (s.nm) { const vs = s.nm.map(rv); if (vs[0] === undefined) return undefined; let r = ""; for (const v of vs) { if (v === undefined) break; let end = false; for (const sh of [24, 16, 8, 0]) { const b = (v >>> sh) & 255; if (!b) { end = true; break; } r += String.fromCharCode(b); } if (end) break; } return r; }   // 3 czesci po 4 znaki (u32 big-endian), ciag urywa sie na pierwszym NUL (MEASURED emu_probe 2026-12-03)
      if (s.hm) { const v = rv(s.hm); return v === undefined ? undefined : Math.floor(R(v) / 60) + ":" + String(R(v) % 60).padStart(2, "0"); }
      if (s.hms) { const [pa, mul, pb, pc, pd] = s.hms, x = rv(pb), y = rv(pd); if (x) return rv(pa) === undefined ? undefined : hms(rv(pa) * mul - x); if (y) return rv(pc) === undefined ? undefined : hms(rv(pc) - y); return undefined; }
      return undefined;
    };
    const tw = t => { let w = 0; for (const c of t) w += c === "." ? 9 : c === "-" ? 11 : 18; return w; };   // szerokosc tekstu czcionki 3 (36 px) wg pomiaru rect w pid_diff: '0.0' = 45, '70.0' = 63, '-10.0' = 74, '150.0' = 81
    const clauses = (wid, f) => W[wid].c.filter(f);
    const vis = wid => {
      const e = W[wid]; let res = []; for (const c of e.c) {
        if (c.t === "v") { const v = rv(c.p); if (v === undefined) continue; const k = String(R(v)); if (k in c.m) res.push(!!c.m[k]); else if (c.g !== undefined && R(v) !== 0) res.push(!!c.g); }
        else if (c.t === "v2") { const rs = c.a.map(([p, op, val]) => { const v = rv(p); return v === undefined ? undefined : OPS2[op](R(v), val); }); if (c.any) { if (rs.some(r => r === true)) res.push(true); else if (!rs.includes(undefined)) res.push(false); } else if (!rs.includes(undefined)) res.push(rs.every(Boolean)); }
        else if (c.t === "l") res.push(this.level >= (c.min || 0));   // MEASURED (RE 2026-12-08): "%" i "N degC" bufora tylko przy poziomie PIN >= 1
        else if (c.t === "vl") { const key = wid + "|" + c.p; if (lat[key] === undefined) { const v = rawv(c.p, c.div); if (v !== undefined) lat[key] = !(c.not || []).includes(v); } res.push(lat[key] === true); }   // MEASURED (RE 2026-12-08): T1-T3 widoczne, gdy wartosc != 20022 w chwili wejscia na ekran; zatrzask do opuszczenia ekranu, brak wartosci = ukryty
      }
      let r = res.length ? res.every(Boolean) : e.d === 1; if (e.g && W[e.g]) r = r && vis(e.g); return r;
    };
    const text = wid => { const c = W[wid].c.find(c => c.t === "x"); return c ? fmt(c.s) : undefined; };
    items.slice().sort((a, b) => (a.k === "img" ? 0 : 1) - (b.k === "img" ? 0 : 1)).forEach(it => {   // bitmapy pod tekstami (kolejnosc adresow w inwentarzu nie jest kolejnoscia rysowania panelu)
      const e = W[it.id]; if (!e || it.skip) return; const isImg = it.k === "img", T = isImg ? null : LAY.texts[it.tid];   // skip: widget nierysowany (INFO linia 3 "videRoom PIN", decyzja produktu 2026-12-08)
      const el = isImg ? this._pic(box, "", it.x, it.y) : this._rt(box, [it.x, it.y, it.w, it.h], T.font, it.al !== undefined ? it.al : T.align); if (isImg) el.style.pointerEvents = "none";
      const px = T ? Math.round(FONT_PX[T.font] * 0.165) : 0;
      const f = () => {
        const vv = vis(it.id); let show = vv, x = it.x, y = it.y, src = null, txt = null, feSrc = null, chPx = null;
        for (const c of e.c) {
          if (c.t === "b") { const v = rv(c.p); src = v !== undefined && String(R(v)) in c.m ? c.m[String(R(v))] : it.bm; }
          else if (c.t === "p") { const v = rv(c.p); if (v !== undefined && String(R(v)) in c.m) { x = c.m[String(R(v))][0]; y = c.m[String(R(v))][1]; } }
          else if (c.t === "a") { const t0 = text(c.w); x = c.dx + tw(t0 === undefined ? "0.0" : t0); }
          else if (c.t === "f") { const v = rv(c.p); if (v !== undefined && R(v) !== 0) src = c.i[Math.floor(Date.now() / c.per) % c.i.length]; else show = false; }
          else if (c.t === "bq") { const w = c.when, wv = w ? rv(w[0]) : 0, v = rv(c.p); if (v !== undefined && wv !== undefined && (!w || OPS2[w[1]](R(wv), w[2]))) { const r = c.r.find(([a, b]) => (a === null || R(v) >= a) && (b === null || R(v) <= b)); if (r) src = r[2]; } }   // STRONG+MEASURED: bitmapa wg przedzialow wartosci (WiFi: system.wifi_signal_strength)
          else if (c.t === "fe") { const v = rv(c.p); if (v !== undefined && R(v) === c.eq) feSrc = c.i[Math.floor(Date.now() / c.per) % c.i.length]; }   // animacja klatek, nadrzedna wobec bq (tempo INFERENCE)
          else if (c.t === "ch") { const n = rv(c.num), d = rv(c.den); if (n !== undefined && d !== undefined) chPx = d > 0 ? Math.min(c.max, Math.floor(c.max * Math.floor(100 * n / d) / 100)) : 0; }   // MEASURED+STRONG: px = floor(max*floor(100*num/den)/100), odslanianie od dolu
        }
        if (feSrc !== null) src = feSrc;
        if (isImg && chPx !== null) { const cp = "inset(" + Math.max(0, it.h - Math.min(chPx, it.h)) + "px 0 0 0)"; if (el.style.clipPath !== cp) el.style.clipPath = cp; }
        if (!isImg) { const cx = e.c.find(c => c.t === "x"); let t = cx ? fmt(cx.s) : undefined, col = cx ? colorOf(cx.s) : "", blink = 0; if (t === undefined) show = false; else { if (cx.s.u && T.pl && T.pl.includes("\x02" + cx.s.u) && t.endsWith(cx.s.u) && !nd(cx.s)) t = t.slice(0, -cx.s.u.length); txt = (T.pl || "\x02").replace("\x02", t); if (nd(cx.s)) blink = cx.s.nodata.blink || 0; }   // jednostka z regul nie dubluje jednostki z szablonu tekstu (np. tid 451 "\x02degC")
          if (blink && Math.floor(Date.now() / blink) % 2 === 1) show = false; if (el._col !== col) { el._col = col; el.style.color = col; } }
        if (el._s !== show) { el._s = show; el.style.display = show ? "" : "none"; }
        if (isImg) { const b = src === null ? it.bm : src; if (show && el._b !== b) { el._b = b; el.src = this._bm(b); } el.style.left = x + "px"; el.style.top = y + "px"; }
        else { if (txt !== null && el.textContent !== txt) el.textContent = txt; el.style.left = x + "px"; el.style.top = it.y + px + "px"; }
      };
      f(); box._u.push(f); if (e.c.some(c => c.t === "f" || c.t === "fe")) { el._af = () => (f(), null); } if (e.c.some(c => c.t === "x" && c.s.nodata)) { el.classList.add("bl"); el._af = () => (f(), null); }   // miganie tekstu "---" (500 ms) przez _animTick
    });
    box._u.push(() => this._rulePoll(RS.pids.concat(extra))); this._rulePoll(RS.pids.concat(extra));
  }
  _rerender() { const cur = this._stack[this._stack.length - 1], lid = this._d && this._stage && this._layered(cur); if (lid) this._scr3(this._stage, lid, cur); }
  // ===== Wyglad panelu: naglowek, lista przewijana, okna (wszystko w stalej scenie 480x272, skalowanej jednolicie) =====
  _bm(id) { return BASE + "bm/" + id + ".png"; }
  _chrome(box, left, leftCb, title, lx) {   // naglowek panelu: bitmapa 79 (480x45), "<" i tytul wg rect z firmware, ikona poziomu (94 / klucz 91-93), dom
    const lvl = this.level, hd = this._el("div", "", { position: "absolute", left: 0, top: 0, width: "480px", height: "45px" }); box.append(hd);
    this._pic(hd, this._bm(79), 0, 0);
    const l = this._el("div", "t", { left: (lx ?? 12) + "px", top: "8px", color: "#3bb7e8", font: "20px/25px " + FONT, cursor: leftCb ? "pointer" : "default", pointerEvents: leftCb ? "auto" : "none" }, left); if (leftCb) l.onclick = leftCb; hd.append(l);
    hd.append(this._el("div", "t", { left: "110px", width: "260px", top: "10px", textAlign: "center", font: "20px/25px " + FONT }, title));
    this._pic(hd, this._bm(lvl > 0 ? 90 + Math.min(3, lvl) : 94), 390, 9);
    const home = this._el("div", "", { position: "absolute", left: "430px", top: "0px", width: "50px", height: "45px", cursor: "pointer" }); home.onclick = () => this._go(["SCR:HOME:Ekran glowny:HOME:-1"]); hd.append(home);
    return hd;
  }
  _toggle(parent, x, y, on, cb) {   // przelacznik panelu: tor 184 (wyl.) / 185 (wl., zielony) w (+9,+5) i galka 70 (33x33) po lewej (0) lub prawej (29) stronie
    const g = this._el("div", "", { position: "absolute", left: x + "px", top: y + "px", width: "62px", height: "33px", cursor: cb ? "pointer" : "default" });
    this._pic(g, this._bm(on ? 185 : 184), 9, 5).style.pointerEvents = "none"; this._pic(g, this._bm(70), on ? 29 : 0, 0).style.pointerEvents = "none"; if (cb) g.onclick = e => { e.stopPropagation(); cb(); }; parent.append(g); return g;
  }
  _slider(parent, o) {   // suwak panelu: tor (163 / 186) + wypelnienie z gradientem (165 / 187) przyciete maska do srodka galki + galka (69 / 70); o = {x,y,track,fill,knob,tw,th,kw,kh,pad,frac,onChange,onDone}
    const pd = o.pad || 0, g = this._el("div", "", { position: "absolute", left: o.x - pd + "px", top: o.y + "px", width: o.tw + 2 * pd + "px", height: o.kh + "px", touchAction: "none", cursor: "pointer" });
    const ty = Math.round((o.kh - o.th) / 2), tr = this._pic(g, this._bm(o.track), pd, ty), fl = this._pic(g, this._bm(o.fill), pd, ty), kn = this._pic(g, this._bm(o.knob), 0, 0), span = o.tw + 2 * pd - o.kw;
    [tr, fl, kn].forEach(e => { e.style.pointerEvents = "none"; }); if (o.stretch) { fl.style.width = o.tw + "px"; fl.style.height = o.th + "px"; }   // wypelnienie z innej bitmapy rozciagane do toru
    const set = (f, fire) => { f = Math.max(0, Math.min(1, f)); if (o.snap) f = Math.round(f * (o.snap - 1)) / (o.snap - 1); const kx = f * span; kn.style.left = kx + "px"; fl.style.clipPath = "inset(0 " + Math.max(0, o.tw + pd - (kx + o.kw / 2)) + "px 0 0)"; o.frac = f; if (fire && o.onChange) o.onChange(f); };
    set(o.frac, false); let drag = false; const pos = e => { const r = g.getBoundingClientRect(), k = r.width / (o.tw + 2 * pd); set(((e.clientX - r.left) / k - o.kw / 2) / span, true); };
    g.onpointerdown = e => { drag = true; g.setPointerCapture(e.pointerId); pos(e); }; g.onpointermove = e => { if (drag) pos(e); }; g.onpointerup = () => { if (drag && o.onDone) o.onDone(o.frac); drag = false; };
    g.set = set; parent.append(g); return g;
  }
  _scrollable(el) {   // przewijanie jak w panelu: przeciaganie (mysz) i dotyk z bezwladnoscia + kolko; bez paska; klikniecie po przeciagnieciu jest wyciszane. Dotyk obslugiwany zdarzeniami touch (passive:false + preventDefault), bo w HA/telefonie gest bywa przejmowany przez strone, zanim zadziala pointer events
    el.style.overflow = "hidden"; el.style.touchAction = "none"; el.style.overscrollBehavior = "contain"; let y0 = null, s0 = 0, v = 0, last = 0, moved = false, raf = 0;
    const clamp = t => Math.max(0, Math.min(el.scrollHeight - el.clientHeight, t)), kf = () => el.getBoundingClientRect().height / el.offsetHeight || 1;
    const down = y => { cancelAnimationFrame(raf); y0 = y; s0 = el.scrollTop; moved = false; v = 0; last = y; };
    const move = (y, cap) => { if (y0 === null) return false; const k = kf(), dy = (y - y0) / k; if (Math.abs(dy) > 4) { if (!moved) { moved = true; if (cap) cap(); } el.scrollTop = clamp(s0 - dy); v = (last - y) / k; last = y; } return moved; };
    const end = () => { if (y0 === null) return; y0 = null; if (moved) { let vel = v; const step = () => { vel *= 0.93; if (Math.abs(vel) < 0.3) return; el.scrollTop = clamp(el.scrollTop + vel); raf = requestAnimationFrame(step); }; step(); } };
    el.onpointerdown = e => { if (e.pointerType === "touch") return; down(e.clientY); };
    el.onpointermove = e => { if (e.pointerType === "touch") return; move(e.clientY, () => { try { el.setPointerCapture(e.pointerId); } catch (x) {} }); };
    el.onpointerup = e => { if (e.pointerType !== "touch") end(); }; el.onpointercancel = e => { if (e.pointerType !== "touch") end(); };
    el.addEventListener("touchstart", e => { if (e.touches.length === 1) down(e.touches[0].clientY); }, { passive: true });
    el.addEventListener("touchmove", e => { if (e.touches.length === 1 && move(e.touches[0].clientY)) e.preventDefault(); }, { passive: false });
    el.addEventListener("touchend", end, { passive: true }); el.addEventListener("touchcancel", end, { passive: true });
    el.addEventListener("click", e => { if (moved) { e.stopPropagation(); e.preventDefault(); moved = false; } }, true);
    el.onwheel = e => { e.preventDefault(); el.scrollTop = clamp(el.scrollTop + e.deltaY); };
  }
  _outTest(s) {   // TEST WYJSC wg panelu (outputs_test.json, MEASURED): 22 wyjscia, trzy pola A / OFF / ON (ruszt i mieszacze A / CLOSE / OPEN) = zapis PID testowego 0/1/2; Dm. i WentWyc maja suwak mocy 0..100
    const R = OUT_ROWS;
    this._ot = this._ot || {}; const sel = this._ot, st0 = (s.querySelector(".plist") || {}).scrollTop || 0;
    const box = this._el("div", "scr l2", { background: "#292829", cursor: "default" }); box._u = []; box._sig = "outtest";
    this._chrome(box, "< MENU", () => this._go(this._stack.slice(0, -1)), "TEST WYJŚĆ");
    const body = this._el("div", "plist", { position: "absolute", left: 0, top: "50px", width: "480px", height: "222px" }); box.append(body);
    R.forEach(([label, pid, cl, pw, pd]) => { const row = this._el("div", "", { position: "relative", height: "50px" }), cur = sel[pid] || 0, caps = ["A"].concat(cl ? ["CLOSE", "OPEN"] : ["OFF", "ON"]);   // wiersz 50 px: kreska u gory, podpis pola (12 px) wyzej, pole wyboru 30x31 (bitmapa 19 puste / 20 z haczykiem) nizej, jak na zrzucie panelu
      row.append(this._el("div", "", { position: "absolute", left: "30px", right: "30px", top: 0, height: "1px", background: "rgba(90,190,210,.30)" })); row.append(this._el("div", "t", { left: "30px", top: "0px", font: "26px/52px " + FONT, maxWidth: (pw ? 105 : 285) + "px", overflow: "hidden" }, label));
      caps.forEach((c, i) => { const x = 320 + i * 40; row.append(this._el("div", "t", { left: x - 15 + "px", width: "60px", textAlign: "center", top: "3px", font: "12px/12px " + FONT }, c)); const f = this._pic(row, this._bm(cur === i ? 20 : 19), x, 17, { cursor: this.mirror ? "default" : "pointer" });
        if (!this.mirror) f.onclick = async () => { const old = cur; (this._otT = this._otT || {})[pid] = 1; sel[pid] = i; this._outTest(s); const e = await this._write(pid, i); if (e) { sel[pid] = old; this._outTest(s); this._dlg("Test wyjść", this._el("div", "er", { margin: "60px 24px" }, e), [["OK"]]); } }; });
      if (pw) { const sl = this._slider(row, { x: 137, y: 17, track: 186, fill: "165s", stretch: true, knob: 70, tw: 168, th: 11, kw: 33, kh: 33, pad: 9, frac: (sel[pw] ?? pd) / 100, onChange: f => { (this._otT = this._otT || {})[pw] = 1; sel[pw] = Math.round(f * 100); }, onDone: async f => { const e = await this._write(pw, Math.round(f * 100)); if (e) this._dlg("Test wyjść", this._el("div", "er", { margin: "60px 24px" }, e), [["OK"]]); } }); sl.style.zIndex = 1; if (this.mirror) { sl.onpointerdown = sl.onpointermove = sl.onpointerup = null; sl.style.cursor = "default"; sl.style.pointerEvents = "none"; } }
      body.append(row); });
    s.innerHTML = ""; s.append(box); this._scrollable(body); body.scrollTop = st0; this._fit();
  }
  _outTestRead(cur) {   // stan pol A/OFF/ON i suwakow mocy z kotla (odczyt PID testowych: dolny bajt 0/1/2, jak stany wyjsc; brak odpowiedzi = zostaje A) - kilka prob co 1,5 s, bez zapisu
    if (!this._hass) return; const sel = this._ot = this._ot || {}, pids = [].concat(...OUT_ROWS.map(r => [r[1]].concat(r[3] ? [r[3]] : [])));
    const go = n => { for (let i = 0; i < pids.length; i += 12) this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: pids.slice(i, i + 12) }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => {
      OUT_ROWS.forEach(r => { const t = v[r[1]]; if (t !== undefined && (Math.round(t) & 255) <= 2 && !this._otT[r[1]]) sel[r[1]] = Math.round(t) & 255; if (r[3] && v[r[3]] !== undefined && !this._otT[r[3]]) sel[r[3]] = Math.max(0, Math.min(100, Math.round(v[r[3]]))); });
      if (this._stack[this._stack.length - 1] === cur && !this._stage.querySelector(".dlgx")) this._outTest(this._stage); }).catch(() => {}); if (n < 3) setTimeout(() => { if (this._stack[this._stack.length - 1] === cur) go(n + 1); }, 1500); };
    go(0);
  }
  _programView(s) {   // ekran PROGRAM z danych: 7 dni (Pn..Nd) = maska 24 bity z PID-ow harmonogramu obwodu (bit h = godzina h, 1 = komfort = czerwony pasek), przewijany; dotkniecie dnia = okno edycji
    const A = this._d.A, prev = this._stack[this._stack.length - 2] || "", id = this._layered(prev) || "kociol", sc = A.schedules.circuits.find(c => c.id === id) || A.schedules.circuits[0], days = A.schedules.days, names = A.schedules.day_names, ab = { Pn: "Pn", Wt: "Wt", Sr: "Śr", Cz: "Cz", Pt: "Pt", Sb: "Sb", Nd: "Nd" };
    this._pm = this._pm || {}; const M = this._pm[sc.id] = this._pm[sc.id] || {}, prevBody = s.querySelector(".plist"), st0 = prevBody ? prevBody.scrollTop : 0;
    const box = this._el("div", "scr l2", { background: "#292829", cursor: "default" }); box._u = []; box._sig = "prog:" + sc.id;
    this._chrome(box, "< " + sc.title.toUpperCase(), () => this._go(this._stack.slice(0, -1)), "PROGRAM");
    const body = this._el("div", "plist", { position: "absolute", left: 0, top: "45px", width: "480px", height: "227px" }); box.append(body);
    const X0 = 65, PH = 15, draw = () => { const keep = body.scrollTop; body.innerHTML = "";
      days.forEach((d, i) => { const row = this._el("div", "", { position: "relative", height: "55px", cursor: this.mirror ? "default" : "pointer" }), m = M[d];
        row.append(this._el("div", "t", { left: "19px", top: "18px", font: "22px/32px " + FONT }, ab[d]));
        for (let h = 0; h < 24; h++) if (m !== undefined) { const on = (m >> h) & 1; row.append(this._el("div", "", { position: "absolute", left: X0 + h * PH + "px", top: on ? "18px" : "31px", width: PH + "px", height: on ? "15px" : "2px", background: "#ff0000" })); }   // wymiary wg zrzutu prog_kociol: komfort = slupek 15 px (y 18..32 w wierszu), eko = cienki pasek 2 px
        row.append(this._el("div", "", { position: "absolute", left: X0 + "px", top: "33px", width: Math.round(24 * PH) + "px", height: "1px", background: "#ffffff" }));
        for (let h = 0; h <= 24; h++) row.append(this._el("div", "", { position: "absolute", left: Math.round(X0 + h * PH) + "px", top: "33px", width: "1px", height: h % 6 ? "3px" : "5px", background: "#ffffff" }));
        [0, 6, 12, 18, 24].forEach(h => row.append(this._el("div", "t", { left: Math.round(X0 + h * PH) - 20 + "px", width: "40px", textAlign: "center", top: "39px", font: "17px/20px " + FONT }, String(h))));
        row.append(this._el("div", "", { position: "absolute", left: 0, top: 0, right: 0, bottom: 0 })); if (!this.mirror) row.onclick = () => this._dayDialog(sc, d, names[i], M, draw); body.append(row); }); body.scrollTop = keep; };
    s.innerHTML = ""; s.append(box); this._scrollable(body); draw(); body.scrollTop = st0; this._fit();
    if (this._hass) { const pids = days.map(d => sc.pids[d]), q = n => this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: pids }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { let got = 0; days.forEach(d => { const x = v[sc.pids[d]]; if (x !== undefined) { M[d] = Math.round(x); got++; } }); if (this._stack[this._stack.length - 1].startsWith("SCR:PROGRAM") && !this._stage.querySelector(".dlgx")) draw(); if (got < 7 && n < 6) setTimeout(() => this._stack[this._stack.length - 1].startsWith("SCR:PROGRAM") && q(n + 1), 1500); }).catch(() => {}); q(0); }
  }
  _dayDialog(sc, d, name, M, redraw) {
    if (this.mirror) return;
   // okno dnia wg zrzutu program_day_dialog i pomiaru (program_screen.json, MEASURED): tytul, galka godziny z numerem, slupki 15 px/h od x=60 (komfort = slupek, eko = pasek 2 px), przyciski eko / komfort (bitmapa 168 + ikony), Kopiuj (bitmapa 6) i OK. Eko/Komfort ustawiaja bit godziny pod galka i PRZESUWAJA galke o +1 (zmierzone 6 -> 7), same NIE wysylaja CAN; zapis maski do PID dnia dopiero przy OK i tylko gdy wartosc sie zmienila; zamkniecie poza OK = anulowanie
    let hr = new Date().getHours(), m = M[d]; const orig = M[d], A = this._d.A, ic = lbl => (A.program_modes.find(x => x.label === lbl) || {}).icon, w = this._modeBox(), err = this._el("div", "er", { position: "absolute", left: "30px", top: "238px" }), grp = this._el("div", "", { position: "absolute", left: 0, top: 0, width: "480px", height: "272px", pointerEvents: "none" });
    this._rt(w, [0, 32, 480, 25], 1, 1, name); w.append(grp);
    const paint = () => { grp.innerHTML = ""; const add = (l, t, wd, h, bg) => grp.append(this._el("div", "", { position: "absolute", left: l + "px", top: t + "px", width: wd + "px", height: h + "px", background: bg }));
      if (m !== undefined) for (let h = 0; h < 24; h++) { const on = (m >> h) & 1; add(60 + h * 15, on ? 95 : 108, 15, on ? 15 : 2, "#ff2929"); }
      add(60, 110, 360, 1, "#fff"); for (let h = 0; h <= 24; h++) { add(60 + h * 15, 110, 1, h % 6 ? 3 : 5, "#fff"); if (h % 6 === 0) { const t = this._rt(grp, [60 + h * 15 - 20, 116, 40, 20], 0, 1, String(h)); t.style.font = "17px/20px " + FONT; } }
      const k = this._el("div", "", { position: "absolute", left: 59 + hr * 15 + "px", top: "87px", width: "12px", height: "26px", border: "2px solid #fff", borderRadius: "6px" }); grp.append(k); const t = this._rt(grp, [59 + hr * 15 - 12, 62, 40, 25], 1, 1, String(hr)); };
    const bar = this._el("div", "", { position: "absolute", left: "60px", top: "85px", width: "360px", height: "35px", touchAction: "none", cursor: "pointer" }); let drag = false;
    const pick = e => { const r = bar.getBoundingClientRect(), k = r.width / 360; hr = Math.max(0, Math.min(23, Math.floor((e.clientX - r.left) / k / 15))); paint(); };
    bar.onpointerdown = e => { drag = true; bar.setPointerCapture(e.pointerId); pick(e); }; bar.onpointermove = e => { if (drag) pick(e); }; bar.onpointerup = () => { drag = false; }; w.append(bar);
    const setH = c => { if (m === undefined) { err.textContent = "Odczyt z kotła…"; return; } err.textContent = ""; m = c ? (m | (1 << hr)) : (m & ~(1 << hr)); hr = Math.min(23, hr + 1); paint(); };
    [[174, "Eko", 0, 183], [254, "Komfort", 1, 263]].forEach(([x, lbl, c, ix]) => { const b = this._pic(w, this._bm(168), x, 149, { cursor: "pointer" }); const i = ic(lbl); if (i) this._pic(w, this._bm(i), ix, 148, { pointerEvents: "none" }); b.onclick = () => setH(c); });
    const cp = this._pic(w, this._bm(6), 173, 193, { cursor: "pointer" }); this._rt(w, [173, 199, 134, 25], 1, 1, "Kopiuj").style.pointerEvents = "none"; cp.onclick = () => { if (m === undefined) { err.textContent = "Odczyt z kotła…"; return; } this._copyDialog(sc, d, m, M, redraw); };
    w.append(err); paint(); let ov = null;
    ov = this._dlg(null, w, [["OK", () => { if (m === undefined || m === orig) return true; this._write(sc.pids[d], m).then(e => { if (e) { err.textContent = e; return; } M[d] = m; redraw(); ov && ov.remove(); }); return false; }]]);
  }
  _copyDialog(sc, d, mask, M, redraw) {
    if (this.mirror) return;
   // "Kopiuj na inne dni" wg zrzutu program_copy_sequence (MEASURED): dwie kolumny dni, pola wyboru (bitmapa 19 / 20), OK zapisuje maske dnia do zaznaczonych dni NATYCHMIAST i tylko tam, gdzie wartosc sie rozni (jedna ramka na dzien), po czym oba okna sie zamykaja. INFERENCE: kopiowana jest maska z okna dnia (takze niezapisana), a niezatwierdzona zmiana biezacego dnia jest przy tym zapisana (panel: brak pomiaru)
    const days = this._d.A.schedules.days, ab = { Pn: "Pn", Wt: "Wt", Sr: "Śr", Cz: "Cz", Pt: "Pt", Sb: "Sb", Nd: "Nd" }, w = this._modeBox(), sel = {}, err = this._el("div", "er", { position: "absolute", left: "30px", top: "238px" });
    this._rt(w, [0, 32, 480, 25], 1, 1, "Kopiuj na inne dni");
    days.forEach((dd, i) => { const col = i < 4 ? 0 : 1, y = 91 + (i % 4) * 45 - 15 + (col ? 0 : 0); this._rt(w, [col ? 265 : 115, y - 8, 40, 25], 1, 0, ab[dd]); const f = this._pic(w, this._bm(19), col ? 305 : 155, y - 15, { cursor: "pointer" }); f.onclick = () => { sel[dd] = !sel[dd]; f.src = this._bm(sel[dd] ? 20 : 19); }; });
    w.append(err); let ov = null; ov = this._dlg(null, w, [["OK", () => { const t = days.filter(x => (sel[x] && x !== d) || (x === d && M[d] !== mask)).filter(x => M[x] !== mask); (async () => { for (const x of t) { const e = await this._write(sc.pids[x], mask); if (e) { err.textContent = ab[x] + ": " + e; redraw(); return; } M[x] = mask; } ov && ov.remove(); redraw(); })(); return false; }]]);
  }
  _plist(s, o) {   // lista jak w panelu: wiersze 50 px, separator poziomu (klucz 1/2/3 na srodku), przewijanie przeciaganiem
    const prev = s.querySelector(".plist"), st = prev ? prev.scrollTop : 0; s.innerHTML = "";
    const box = this._el("div", "scr l2", { background: "#292829", cursor: "default" }); box._u = []; box._sig = "plist:" + Math.random();
    this._chrome(box, o.left, o.leftCb, o.title, o.lx);
    const body = this._el("div", "plist", { position: "absolute", left: 0, top: "50px", width: "480px", height: "222px" }); box.append(body);
    o.rows.forEach(r => {
      if (r.sep) { const row = this._el("div", "prow", { height: "40px", position: "relative" }); this._pic(row, this._bm(90 + r.sep), 221, 8).style.pointerEvents = "none"; row.append(this._el("div", "", { position: "absolute", left: "30px", right: "30px", bottom: 0, height: "1px", background: "rgba(90,190,210,.30)" })); body.append(row); return; }
      const row = this._el("div", "prow", { height: "50px", position: "relative", cursor: r.cb ? "pointer" : "default" }); if (r.cb) row.onclick = r.cb;
      row.append(this._el("div", "", { position: "absolute", left: (r.icon ? 65 : 30) + "px", right: "30px", top: 0, height: "1px", background: "linear-gradient(90deg,rgba(41,190,200,0),rgba(41,190,200,.15) 7%,rgba(41,190,200,.75) 29%,rgba(41,190,200,1) 50%,rgba(41,190,200,.75) 71%,rgba(41,190,200,.25) 88%,rgba(41,190,200,0))", opacity: ".25" }));   // kreska u gory wiersza (y=50+50k), gradient poziomy (MEASURED na zrzutach list)
      if (r.icon) { const im = this._el("img", "", { position: "absolute", left: "25px", top: "0px", height: "50px", mixBlendMode: "lighten", pointerEvents: "none" }); im.src = this._ic(r.icon); row.append(im); }
      row.append(this._el("div", "t", { left: (r.icon ? 69 : 30) + "px", top: "1px", font: "26px/50px " + FONT, maxWidth: (r.toggle !== undefined ? 360 : r.value !== undefined ? 415 - String(r.value).length * 10 : 380) + "px", overflow: "hidden", textOverflow: "ellipsis" }, r.label));
      if (r.toggle !== undefined) this._toggle(row, 398, 8, !!r.toggle, null);
      else if (r.chart) this._pic(row, this._bm(55), 415, 7).style.pointerEvents = "none";
      else if (r.chev) row.append(this._el("div", "t", { right: "30px", top: "-2px", font: "26px/50px " + FONT }, ">"));
      else if (r.value !== undefined) row.append(this._el("div", "t", { right: "31px", top: "1px", font: "26px/50px " + FONT }, r.value));
      body.append(row);
    });
    s.append(box); this._scrollable(body); body.scrollTop = st; this._fit(); return box;
  }
  _pol(t) { return ({ "Kociol": "Kocioł", "Ciepla woda": "Ciepła woda użytkowa", "Historia alarmow": "Historia alarmów", "Informacje o programie": "Informacje o programie", "Jezyk (Language)": "Język", "Alarm dzwiekowy (przelacznik)": "Alarm dźwiękowy", "Test wyjsc": "Test wyjść", "Siec": "Sieć", "Ogrzewanie 1": "Ogrzewanie obwód 1", "Ogrzewanie 2": "Ogrzewanie obwód 2", "Ogrzewanie 3": "Ogrzewanie obwód 3", "Ogrzewanie 4": "Ogrzewanie obwód 4", "Dodatkowy magazyn paliwa": "Dodatkowy magazyn paliwa" })[t] || t; }
  _menuView(s, noPoll) {
    const M = this._d.M, A = this._d.A, rv = p => this._read[p] ?? this._pv(p), LANGS = ["PL", "EN", "LT", "SK", "CZ", "ES", "RO", "EST"];   // wiersz Jezyk: wartosc PID system.language (0..7 = kolejnosc kolumn tekstow panelu), dotkniecie = nastepny jezyk; Alarm dzwiekowy: przelacznik PID system.sound_alarm_activation
    const setv = async (pid, v) => { const e = await this._write(pid, v); if (e) this._dlg(null, this._el("div", "er", null, e), [["OK", () => true]]); else this._menuView(this._stage, true); };
    const rows = M.menu_rows.filter(r => this._visible(r) && !(this.mirror && r.target === "DLG_PIN")).map(r => {   // LUSTRO: bez wiersza PIN, Jezyk i Alarm dzwiekowy tylko jako wskazanie

      const am = A.menu.find(x => x.row === r.row) || {}, sw = r.row === 16, lg = r.row === 15, lv = rv("system.language");
      return { icon: am.icon_sel, label: this._pol(r.title_pl), chev: !(r.target === "DLG_PIN" || lg || sw), toggle: sw ? (rv("system.sound_alarm_activation") ? 1 : 0) : undefined, value: lg ? (lv === undefined ? "" : LANGS[Math.round(lv)] || String(Math.round(lv))) : undefined, cb: this.mirror && (sw || lg) ? null : sw ? () => setv("system.sound_alarm_activation", rv("system.sound_alarm_activation") ? 0 : 1) : lg ? (() => { if (lv !== undefined) setv("system.language", (Math.round(lv) + 1) % LANGS.length); }) : () => this._open(r) };
    });
    this._plist(s, { left: "EKRAN GŁ.", lx: 16, leftCb: () => this._go(["SCR:HOME:Ekran glowny:HOME:-1"]), title: "MENU", rows });
    if (!noPoll) this._poll("MENU", ["system.language", "system.sound_alarm_activation"], () => this._menuView(this._stage, true), 2);
  }
  _poll(cur, pids, redraw, times) {   // odczyt PID-ow z kotla przez modul (kilka razy co 1,5 s; porcje po 12), po odczycie ponowne rysowanie ekranu
    if (!this._hass || !pids.length) return; const chunks = []; for (let i = 0; i < pids.length; i += 12) chunks.push(pids.slice(i, i + 12));
    const go = n => { chunks.forEach(c => this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: c }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { this._merge(v); if (this._stack[this._stack.length - 1] === cur && !this._stage.querySelector(".dlgx")) redraw(); }).catch(() => {})); if (n < times) setTimeout(() => { if (this._stack[this._stack.length - 1] === cur) go(n + 1); }, 1500); };
    go(0);
  }
  _plain(s, title, mkBody) {   // ekran z naglowkiem panelu i cialem wg inwentarza widgetow: mkBody(box) dokleja elementy; zwraca box
    const box = this._el("div", "scr l2", { background: "#292829", cursor: "default" }); box._u = []; box._sig = "plain:" + Math.random();
    this._chrome(box, "< MENU", () => this._go(this._stack.slice(0, -1)), title); mkBody(box); s.innerHTML = ""; s.append(box); this._fit(); return box;
  }
  _statView(s, cur) {   // STATYSTYKI (poziom 1): lista tylko do odczytu - wiersze jak w panelu (dialog "nie_otwarto"), wartosci z PID-ow listy 0x11|STATYSTYKI|inst1
    if (!this._d.MM) { s.innerHTML = "<div class='list'><div class='mut'>Ładowanie…</div></div>"; this._mm().then(() => { if (this._stack[this._stack.length - 1] === cur) this._render(); }); return; }
    const rows = (this._d.MM.lists["0x11|STATYSTYKI|inst1"] || []).filter(r => r.pid).map(r => this._norm(r));
    this._rowsView(s, cur, "STATYSTYKI", rows, rows.map(r => r.pid), "< MENU", null, true);
  }
  _infoView(s, cur) {   // INFO wg rules.json + layout.json (RE 2026-12-08, docs/DANE_MODEL_ZMIANY_2026-12-08.md pkt 4.1): linia 1 "igneoTouch v<system.soft_version> TE"; linia 2 nazwa modelu z tabeli 23 wg system.parameters_set_number (czerwona przy system.default_settings_request == 1, numer spoza tabeli = brak linii; MEASURED); linia 4 stala; liczba w rogu stala "1" (STRONG); "Nastepny serwis d.m.rrrr" (system.next_service_date_timestamp != 0; MEASURED+STRONG); linia 3 "videRoom PIN" POMINIETA (decyzja produktu 2026-12-08)
    const RS = this._d.RU && this._d.RU.screens.INFO, items = this._d.LAY.screens.INFO, pv = p => this._live[p];
    const draw = () => {
      if (RS && items) { this._plain(s, "INFO", box => this._ruleLayer(box, "INFO", items, "info", RS, pv)); return; }
      const v = this._read["system.soft_version"] ?? this._live["system.soft_version"], ver = v === undefined ? "" : v >= 2100 ? Math.floor(v / 1000) + "." + String(Math.round(v) % 1000).padStart(3, "0") : Math.floor(v / 100) + "." + String(Math.round(v) % 100).padStart(2, "0");   // zapas bez rules.json
      this._plain(s, "INFO", box => { if (ver) this._rt(box, [40, 50, 175, 25], 1, 0, "igneoTouch v" + ver + " TE"); this._rt(box, [40, 147, 388, 32], 2, 0, "Controller by Estyma (www.estyma.pl)"); });
    };
    draw(); this._poll(cur, RS ? RS.pids : ["system.soft_version"], draw, this._absSeen ? 11 : 7);
  }
  _siecView(s, cur) {   // SIEC wg inwentarza: lista przewijana 20 wierszy po 28 px od y=50, w kazdym separator (bitmapa 71) i kolumny x=15/150/260/340; wiersz = nazwa klasy | "Node ID=n" (| "SW v.." | "T=.." - modul tego nie zna)
    const nm = n => n >= 5 && n <= 7 ? "SLAVE " + (n - 4) : n === 8 ? "RADIO GATEWAY" : n >= 0x40 && n <= 0x47 ? "CAN IO " + (n - 0x40) : n === 0x50 ? "MODUL LAMBDA" : n === 0x51 ? "IO BOARD PRO" : n === 0x54 || n === 0x55 ? "FLOWMETER " + (n - 0x53) : n === 0x56 || n === 0x57 ? "CAN IO BIG" : n === 0x5A ? "VIDE GSM" : n === 0x5B ? "VIDE NET WIFI" : n === 0x5C ? "VIDE NET" : n >= 0x64 && n <= 0x67 ? "VIDE ROOM " + (n - 0x63) : n >= 0x6E && n <= 0x75 ? "CAN GATEWAY " + (n - 0x6E) : n >= 0x78 && n <= 0x7F ? "CAN IO MINI " + (n - 0x78) : "UNKNOWN";
    const draw = () => {
      const st0 = (s.querySelector(".plist") || {}).scrollTop || 0, list = (this._net || []).filter(x => x.name !== "Kocioł").map(x => +x.node).filter(n => n > 0).sort((a, b) => a - b).slice(0, 20);
      const box = this._plain(s, "SIEĆ", box => { const body = this._el("div", "plist", { position: "absolute", left: 0, top: "50px", width: "480px", height: "222px" }); box.append(body);
        for (let k = 0; k < 20; k++) { const row = this._el("div", "", { position: "relative", height: "28px" }); this._pic(row, this._bm(71), 10, 0).style.pointerEvents = "none"; if (list[k] !== undefined) { this._rt(row, [15, 2, 135, 25], 1, 0, nm(list[k])); this._rt(row, [150, 2, 110, 25], 1, 0, "Node ID=" + list[k]); } body.append(row); } });
      const body = box.querySelector(".plist"); this._scrollable(body); body.scrollTop = st0;
    };
    const load = n => { if (!this._hass) return; this._hass.callWS(Object.assign({ type: "pelletcan/network" }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(r => { this._net = (r && r.nodes) || []; if (this._stack[this._stack.length - 1] === cur) draw(); }).catch(() => {}); if (n < 12) setTimeout(() => { if (this._stack[this._stack.length - 1] === cur) load(n + 1); }, 5000); };
    draw(); load(0);
  }
  _inetView(s, cur) {   // INTERNET wg internet_screen.json / internet_editor.json / inwentarza: SSID (system.ssid_part_1..6) i PASSWORD (system.key_part_1..6) = tekst w u32 big-endian (4 znaki na PID, max 24 znaki), SERIAL system.wifi_serial, PIN system.wifi_pin (6 znakow, NIE edytory), przelaczniki WiFi system.wifi_enable i Zmiany zdalne system.remote_changes_enable (dotkniecie zapisuje PID), ikona zasiegu przy system.wifi_connection_state=2.
    // EDYTOR TEKSTU (RE: uzupelnienia_edytory_progi.json internet_editor, MEASURED w emulatorze + STRONG; internet_editor.json PASS 70): stukniecie pola SSID (35,50,315,25) / PASSWORD (37,80,365,25) pokazuje klawiature rolkowa 205x95 w (260,130) (_textKb, ten sam widget co okno Nazwa), haslo JAWNE, max 24 znaki, dopisywanie do biezacej wartosci pola.
    // ROZNICA SWIADOMA (decyzja wlasciciela 2026-12-08, PLAN_GLOWNY): panel zapisuje po KAZDYM malym OK i '<' (6 kluczy, na CAN tylko zmienione chunki); karta edytuje LOKALNIE i zapisuje RAZ po przycisku OK (bm110, nasz dodatek w (413,228); klawiatura panelu nie ma duzego OK), zmienione u32 po kolei z odczytem zwrotnym i komunikatem bledu. Tryb lustra: edycja wylaczona. Zmiana ekranu = porzucenie niezatwierdzonych zmian.
    const V = p => this._read[p] ?? this._live[p];
    const txt = ps => { let o = ""; for (const p of ps) { const v = V(p); if (!v) break; for (let sh = 24; sh >= 0; sh -= 8) { const c = (v >>> sh) & 255; if (c) o += String.fromCharCode(c); } } return o; };
    const tg = async pid => { const e = await this._write(pid, V(pid) ? 0 : 1); if (e) this._dlg(null, this._el("div", "er", null, e), [["OK", () => true]]); else draw(); };
    const F = { ssid: { pids: parts("system.ssid_part_", 6), rect: [35, 50, 315, 25], tx: [85, 50, 265, 25], lab: "SSID:", lr: [35, 50, 45, 25] }, pw: { pids: parts("system.key_part_", 6), rect: [37, 80, 365, 25], tx: [137, 80, 265, 25], lab: "PASSWORD:", lr: [35, 80, 100, 25] } };
    const E = this._inet = { sel: null, buf: {}, err: "", busy: false }; this._kbm = this._kbm || {}; const mem = this._kbm.inet = this._kbm.inet || { set: "ABC", idx: 0 };   // nowe wejscie na ekran = czysty bufor
    const val = k => E.buf[k] !== undefined ? E.buf[k] : txt(F[k].pids);
    const save = async () => {
      if (E.busy || this.mirror) return; E.busy = true; E.err = ""; const jobs = [];
      for (const k of Object.keys(E.buf)) { const t = E.buf[k]; F[k].pids.forEach((pid, i) => { let v = 0; for (let j = 0; j < 4; j++) v = v * 256 + (t.charCodeAt(i * 4 + j) || 0); if (v !== ((V(pid) ?? 0) >>> 0)) jobs.push([pid, v]); }); }
      for (const [pid, v] of jobs) { const e = await this._write(pid, v); if (e) { E.err = pid + ": " + e; break; } }
      if (!E.err && jobs.length && this._hass) { try { const r = await this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: jobs.map(j => j[0]) }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})); const bad = jobs.filter(([pid, v]) => r && r[pid] !== undefined && (Math.round(r[pid]) >>> 0) !== v); if (bad.length) E.err = "Odczyt zwrotny różni się od zapisanej wartości (" + bad[0][0] + ")"; else jobs.forEach(([pid, v]) => { this._read[pid] = v; }); } catch (e) { E.err = "Brak odczytu zwrotnego: " + this._errText(e); } }
      E.busy = false; if (!E.err) { E.buf = {}; E.sel = null; } if (this._stack[this._stack.length - 1] === cur) draw();
    };
    const draw = () => this._plain(s, "INTERNET", box => {
      Object.keys(F).forEach(k => { const f = F[k]; this._rt(box, f.lr, 1, 0, f.lab); this._rt(box, f.tx, 1, 0, val(k));
        if (this.mirror) return; const h = this._el("div", "", { position: "absolute", left: f.rect[0] + "px", top: f.rect[1] + "px", width: f.rect[2] + "px", height: f.rect[3] + "px", cursor: "pointer" }); h.onclick = () => { if (E.busy) return; E.sel = k; E.err = ""; draw(); }; box.append(h);
        if (E.sel === k) box.append(this._el("div", "", { position: "absolute", left: f.tx[0] + "px", top: f.tx[1] + 24 + "px", width: f.tx[2] + "px", height: "1px", background: "#fff", pointerEvents: "none" })); });   // podkreslenie wybranego pola = nasz dodatek (panel nie zaznacza pola)
      this._rt(box, [35, 110, 190, 25], 1, 0, V("system.wifi_serial") ? "SERIAL: " + Math.round(V("system.wifi_serial")) : "SERIAL:"); this._rt(box, [35, 140, 120, 25], 1, 0, V("system.wifi_pin") ? "PIN: " + String(Math.round(V("system.wifi_pin"))).slice(0, 6) : "PIN:");
      this._rt(box, [35, 170, 105, 25], 1, 0, "WiFi"); this._toggle(box, 155, 168, !!V("system.wifi_enable"), this.mirror ? null : () => tg("system.wifi_enable"));
      this._rt(box, [35, 200, 120, 25], 1, 0, "Zmiany zdalne"); this._toggle(box, 155, 198, !!V("system.remote_changes_enable"), this.mirror ? null : () => tg("system.remote_changes_enable"));
      if (V("system.wifi_connection_state") === 2) { const q = V("system.wifi_signal_strength") ?? 100; this._pic(box, this._bm(q < 33 ? 155 : q < 66 ? 154 : 153), 435, 50).style.pointerEvents = "none"; }
      if (this.mirror) return;
      if (E.sel) { const st = { get s() { return E.buf[E.sel] !== undefined ? E.buf[E.sel] : val(E.sel); }, set s(x) { E.buf[E.sel] = x; }, max: 24 };
        this._textKb(box, 260, 130, mem, st, () => draw());
        const ok = this._pic(box, this._bm(110), 413, 228, { cursor: "pointer" }); ok.onclick = () => { if (!Object.keys(E.buf).length) { E.sel = null; draw(); return; } save(); }; }
      if (E.err) this._rt(box, [35, 232, 370, 25], 0, 0, E.err).style.color = "#ff5a4a";
    });
    draw(); this._poll(cur, parts("system.ssid_part_", 6).concat(parts("system.key_part_", 6), ["system.wifi_enable", "system.wifi_serial", "system.wifi_pin", "system.remote_changes_enable", "system.wifi_connection_state", "system.wifi_signal_strength"]), () => { if (!Object.keys(E.buf).length && !E.busy) draw(); }, 3);
  }
  _alarmView(s, cur) {   // HISTORIA ALARMOW wg alarms.json, inwentarza (okno wpisu przy (50,64), separatory bitmapa 71 y=63/249, strzalki (420,100)/(420,170) = bitmapa 168 + znaczek 5/3, przycisk bitmapa 6) i zrzutow alarmy_*.png. NR 1 = najnowszy; strzalki tylko od poziomu 1: gorna NR-1 (nowszy), dolna NR+1 (starszy)
    const al = this._al = { list: (this._al || {}).list || null, idx: 0, ct: {} }, pad = n => String(n).padStart(2, "0");
    const ctRead = n => { al.ct[n] = null; if (!this._hass) return; const pid = "alarmy.confirm_timestamp_" + n; this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: [pid] }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(v => { if (v[pid] !== undefined) { al.ct[n] = Math.round(v[pid]); if (this._stack[this._stack.length - 1] === cur && !this._stage.querySelector(".dlgx")) draw(); } else delete al.ct[n]; }).catch(() => { delete al.ct[n]; }); };   // czas potwierdzenia wpisu n (rejestr alarmy.confirm_timestamp_0+n, odczyt przez modul; brak odpowiedzi = bez linii)
    const draw = () => this._plain(s, "HISTORIA ALARMÓW", box => {
      this._pic(box, this._bm(71), 50, 63).style.pointerEvents = "none"; this._pic(box, this._bm(71), 50, 249).style.pointerEvents = "none";
      const a = al.list && al.list[al.idx]; if (!a) return;
      const d = a.ts ? new Date(a.ts * 1000) : null;   // czas pierscienia = czas RTC panelu (jak UTC): 975542400 = 30.11.2000 0:00
      this._rt(box, [50, 84, 52, 25], 1, 0, "NR: " + (al.idx + 1)); this._rt(box, [150, 84, 300, 25], 1, 0, "KOD: " + a.code); this._rt(box, [50, 114, 500, 25], 1, 0, a.text || "");
      this._rt(box, [50, 144, 150, 25], 1, 0, "Powstanie:"); if (d) { this._rt(box, [200, 144, 120, 25], 1, 2, pad(d.getUTCDate()) + "." + pad(d.getUTCMonth() + 1) + "." + d.getUTCFullYear()); this._rt(box, [320, 144, 80, 25], 1, 2, d.getUTCHours() + ":" + pad(d.getUTCMinutes())); }
      const unconf = a.unconfirmed !== undefined ? a.unconfirmed : a.acked;   // moduly >= 0.5.38: unconfirmed (bit 17 = NIEPOTWIERDZONY, MEASURED); starsze: acked = surowy bit 17
      if (unconf && !this.mirror) { const b = this._pic(box, this._bm(6), 166, 168); b.style.cursor = "pointer"; this._rt(box, [166, 174, 134, 25], 1, 1, "POTWIERDŹ").style.pointerEvents = "none";
        b.onclick = async () => { try { await this._hass.callWS(Object.assign({ type: "pelletcan/alarm_ack", n: a.n }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})); delete al.ct[a.n]; load(0); } catch (e) { this._dlg("POTWIERDŹ", this._el("div", "er", { margin: "60px 24px" }, (e && (ERR_PL[e.code] || e.message)) || "Nie udało się potwierdzić alarmu (wymagany moduł ≥ 0.5.38 i zapis włączony w integracji)."), [["OK", () => true]]); } }; }   // zapis: zerowanie bitu 17 rejestru alarmu alarmy.register_0+n w module (jak panel)
      if (!unconf) { const t = al.ct[a.n]; if (t > 0) { const c = new Date(t * 1000); this._rt(box, [50, 174, 150, 25], 1, 0, "Potwierdz.:"); this._rt(box, [200, 174, 120, 25], 1, 2, pad(c.getUTCDate()) + "." + pad(c.getUTCMonth() + 1) + "." + c.getUTCFullYear()); this._rt(box, [320, 174, 80, 25], 1, 2, c.getUTCHours() + ":" + pad(c.getUTCMinutes())); } else if (t === undefined) ctRead(a.n); }   // po potwierdzeniu panel dopisuje linie "Potwierdz.: DD.MM.RRRR G:MM" (alarms.json screen; czas z alarmy.confirm_timestamp_0+n, 0 = brak); przycisk znika
      const st = this._rt(box, [123, 209, 220, 25], 1, 1, a.active ? "AKTYWNY" : "NIEAKTYWNY"); st.style.color = a.active ? "#f00" : "#0f0";
      if (this.level >= 1) [[100, 5, -1], [170, 3, 1]].forEach(([y, ch, dir]) => { const g = this._el("div", "", { position: "absolute", left: "420px", top: y + "px", width: "52px", height: "36px", cursor: "pointer" }); const bg = this._pic(g, this._bm(168), 0, 0); this._pic(g, this._bm(ch), 17, 12).style.pointerEvents = "none"; bg.style.pointerEvents = "none";
        g.onpointerdown = () => { bg.src = this._bm(169); }; g.onpointerup = g.onpointerleave = () => { bg.src = this._bm(168); }; g.onclick = () => { const k = al.idx + dir; if (k >= 0 && k < al.list.length) { al.idx = k; draw(); } }; box.append(g); });
    });
    const load = n => { if (!this._hass) return; this._hass.callWS(Object.assign({ type: "pelletcan/alarms", n: 8 }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})).then(r => { al.list = (r && r.alarms) || []; al.idx = Math.min(al.idx, Math.max(0, al.list.length - 1)); if (this._stack[this._stack.length - 1] === cur && !this._stage.querySelector(".dlgx")) draw(); }).catch(() => {}); if (n < 12) setTimeout(() => { if (this._stack[this._stack.length - 1] === cur) load(n + 1); }, 10000); };
    draw(); load(0);
  }
  _dlg(title, body, buttons) {   // okno w stylu panelu wewnatrz sceny 480x272
    const scr = this._stage.querySelector(".scr"); if (!scr) return null; scr.querySelectorAll(".dlgx").forEach(e => e.remove());
    const o = this._el("div", "dlgx"), b = this._el("div", "box"); o.append(b);
    if (title) b.append(this._el("div", "tt", null, title)); b.append(body);
    const bb = this._el("div", "btns"); buttons.forEach(([t, cb, cls]) => { const x = t === "OK" ? this._el("img", "", { cursor: "pointer", display: "block" }) : this._el("div", "pb2 " + (cls || ""), null, t); if (t === "OK") x.src = this._bm(110);   // OK = bitmapa panelu 110 (52x36) w (390,212)
 x.onclick = () => { if (!cb || cb() !== false) o.remove(); }; bb.append(x); }); b.append(bb);
    o.onclick = ev => { if (ev.target === o) o.remove(); }; scr.append(o); return o;
  }
  _pbtn(sym, cb) { const b = this._el("div", "pbtn", null, sym); b.onclick = cb; return b; }
  _pinDialog() {   // LUSTRO: okno PIN nie otwiera sie
    if (this.mirror) return;
   // okno PIN wg zrzutu panelu (dialog_pin.png, MEASURED dopasowaniem bitmap): przyciski 168 + glif 119 (+) / 104 (-) w x=65+80i, y=82 i 212, cyfry 92 px wysrodkowane w kolumnie, tytul i OK jak w innych oknach
    const dg = [0, 0, 0, 0], w = this._modeBox(), nums = [];
    for (let i = 0; i < 4; i++) { const x = 65 + i * 80, n = this._rtc(w, [x - 14, 114, 80, 104], 5, 1, "0"); nums.push(n);
      [[82, 119, 1], [212, 104, 9]].forEach(([y, g, d]) => { const b = this._pic(w, this._bm(168), x, y, { cursor: "pointer" }); this._pic(w, this._bm(g), x, y, { pointerEvents: "none" }); b.onclick = () => { dg[i] = (dg[i] + d) % 10; nums[i].textContent = dg[i]; }; }); }
    this._dlg("Wpisz PIN", w, [["OK", () => { const code = dg.join(""); if (code === "0000") { this._lvl = 0; this._lvlAt = 0; } else this._unlock(code); this._render(); return true; }]]);   // RE (FUN 0x08037E74, MEASURED level3_pin): 0000 = poziom 0, 900/999/7153 = 1/2/3, kazdy inny kod = poziom BEZ ZMIANY (nie zerowanie)
  }
  _timeDialog(kind) {
    if (this.mirror) return;
   // okna "Ustaw czas" / "Ustaw date" z Home (dialogs.HOME: tytuly tid 333/334, kolumny walca tid 433/434 oraz 430/335/429, bitmapy 24/21/22/23; wspolrzedne w scenie (inwentarz + (5,12)); biale pole czasu i pasek wyboru wg zrzutow home_dlg_czas/data - MEASURED). Tylko podglad biezacego czasu HA: zapis zegara kotla (system.compatibility_timestamp, tor konfiguracja.is_automatic_time_synchronization) jest wylaczony - tylko reczna synchronizacja z aplikacji
    const L = this._d.LAY, T = n => L.texts[n] || { font: 1, align: 0, pl: "" }, w = this._modeBox(), now = new Date(), B = "#008aff", N = "#313031", row = (rect, t, d, col) => { const e = this._rt(w, [rect[0], rect[1] + d * 50, rect[2], 25], 1, T(rect[3]).align, t); e.style.color = col; return e; };
    this._rt(w, [197, 32, 87, 25], 1, 1, T(kind === "czas" ? 333 : 334).pl);
    if (kind === "czas") {
      w.append(this._el("div", "", { position: "absolute", left: "140px", top: "69px", width: "173px", height: "144px", background: "#fff" })); [[145, 79], [232, 79]].forEach(([x, wd]) => w.append(this._el("div", "", { position: "absolute", left: x + "px", top: "133px", width: wd + "px", height: "32px", background: "#f7f7f7" })));
      [[170, now.getHours(), 23, 433], [257, now.getMinutes(), 59, 434]].forEach(([x, v, mx, tid]) => [-1, 0, 1].forEach(d => { const k = v + d; if (k < 0 || k > mx) return; row([x, 140, 20, tid], String(k).padStart(2, "0"), d, d ? N : B); }));
    } else {
      w.append(this._el("div", "", { position: "absolute", left: "99px", top: "68px", width: "279px", height: "158px", background: "#fff" })); this._pic(w, this._bm(24), 99, 68); this._pic(w, this._bm(21), 99, 165); this._pic(w, this._bm(22), 97, 132); [[99, 3], [151, 8], [288, 8], [375, 3]].forEach(([x, wd]) => this._pic(w, this._bm(23), x, 68, { width: wd + "px", height: "158px", objectFit: "none", objectPosition: "0 0" }));   // widgety 3/8 px: bitmapa 23 (8x158) przycieta do szerokosci widgetu
      const M = T(335).pl.split(/(?:\\n|\n)+/), yr = now.getFullYear();
      [[113, now.getDate(), 1, 31, 430, v => String(v)], [170, now.getMonth() + 1, 1, 12, 335, v => M[v - 1]], [307, yr, 2015, 2099, 429, v => String(v)]].forEach(([x, v, lo, hi, tid, f]) => [-1, 0, 1].forEach(d => { const k = v + d; if (k < lo || k > hi) return; row([x, 140, 40, tid], f(k), d, d ? N : B); }));
    }
    this._dlg(null, w, [["OK"]]);
  }
  _fuelDialog() {
    if (this.mirror) return;
   // okno Paliwo wg inwentarza layout.json dialogs.HOME (wspolrzedne + (5,12) = polozenie na scenie, MEASURED dopasowaniem bitmap do zrzutu): zbiornik 54, tor 48 + wypelnienie 49 (przyciete od gory wg poziomu), uchwyt suwaka 50 (kropka + strzalki), przyciski 168 + glify 119/104, przycisk 168 + 39 i "0s" (podajnik - bez dzialania), znacznik rezerwy "E"
    const cap = this._pv("konfiguracja.tank_capacity") || 135, res = this._pv("konfiguracja.fuel_reserve") ?? 0, w = this._modeBox(); let cur = Math.round(Math.min(cap, this._pv("statystyki.how_much_fuel_left_in_tank") ?? 0)); const cur0 = cur;
    const err = this._rtc(w, [216, 189, 240, 18], 0, 0, ""); err.style.color = "#ff9a8a";
    this._pic(w, this._bm(54), 55, 42); this._pic(w, this._bm(48), 99, 85); const fill = this._pic(w, this._bm(49), 99, 85), hdl = this._pic(w, this._bm(50), 109, 65);
    if (res > 0) { const h = Math.round(Math.min(1, res / cap) * 155); w.append(this._el("div", "", { position: "absolute", left: "95px", top: 238 - h + "px", width: "4px", height: h + "px", background: "#f7a600" })); const E = this._rtc(w, [82, 215, 10, 25], 1, 0, "E"); E.style.color = "#f7a600"; }
    this._rtc(w, [206, 32, 68, 32], 2, 0, "Paliwo"); const val = this._rtc(w, [202, 112, 90, 32], 2, 1, ""), btn = (x, y, glyph, gx, gy) => { const b = this._pic(w, this._bm(168), x, y, { cursor: glyph === 39 ? "default" : "pointer" }); const g = this._pic(w, this._bm(glyph), gx, gy, { pointerEvents: "none" }); return b; };
    const upd = () => { const f = cap > 0 ? cur / cap : 0; fill.style.clipPath = "inset(" + ((1 - f) * 100).toFixed(1) + "% 0 0 0)"; hdl.style.top = Math.round(65 + (1 - f) * 152) + "px"; val.textContent = cur + "kg"; };
    const save = async () => { err.textContent = ""; const e = await this._write("statystyki.how_much_fuel_left_in_tank", cur); if (e) err.textContent = e; };
    const go = d => { const nv = Math.max(0, Math.min(Math.round(cap), cur + d)); if (nv === cur) return; cur = nv; upd(); };   // +/-/suwak zmieniaja tylko wartosc w oknie; zapis statystyki.how_much_fuel_left_in_tank dopiero po OK
    btn(215, 72, 119, 215, 72).onclick = () => go(1); btn(215, 152, 104, 215, 152).onclick = () => go(-1); const fb = btn(215, 212, 39, 226, 221), z = this._rtc(w, [274, 212, 50, 32], 2, 2, "0s"); z.style.color = "#949694"; fb.style.cursor = "pointer";
    // przycisk "Podaj paliwo" (widget 0x2001adf8, MEASURED w emulatorze: dotkniecie ustawia test_wyjsc.storage_feeder = 2 "Burner storage feeder test ON" i palnik.refueling_need_request = 1; licznik palnik.storage_feeder_left_time_during_refueling = czas podawania, ktory pozostal [s]); jak w starym esphome: karta tylko sygnalizuje start, resztę robi kociol (bez zapisu powrotu do Automatu)
    const rd = async () => { if (!this._hass) return undefined; try { const v = await this._hass.callWS(Object.assign({ type: "pelletcan/read", keys: ["palnik.storage_feeder_left_time_during_refueling"] }, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})); return v["palnik.storage_feeder_left_time_during_refueling"]; } catch (e) { return undefined; } };
    const show = n => { if (n !== undefined && z.isConnected) z.textContent = Math.round(n) + "s"; };
    rd().then(show); setTimeout(() => rd().then(show), 1500); if (this._feeding) fb.src = this._bm(169);
    fb.onclick = async () => { if (this._feeding) return; err.textContent = ""; const e = await this._write("test_wyjsc.storage_feeder", 2); if (e) { err.textContent = e; return; } this._feeding = true; fb.src = this._bm(169); const t0 = Date.now(); let seen = 0;   // karta tylko wysyla sygnal startu; podawaniem i jego koncem steruje kociol (tak jak w panelu), karta jedynie pokazuje odliczanie palnik.storage_feeder_left_time_during_refueling
      const loop = async () => { const n = await rd(); show(n); if (n !== undefined && n > seen) seen = n; const el = (Date.now() - t0) / 1000, done = (seen > 0 && n !== undefined && n <= 0) || el > Math.max(seen, 30) + 10; if (!done) { setTimeout(loop, 1000); return; } this._feeding = false; if (fb.isConnected) fb.src = this._bm(168); };
      setTimeout(loop, 1000); };
    const hit = this._el("div", "", { position: "absolute", left: "95px", top: "60px", width: "75px", height: "190px", touchAction: "none", cursor: "pointer" }); let drag = false;   // suwak: uchwyt (kropka y = gora wypelnienia + 1) przesuwany pionowo, zakres 0..pojemnosc (konfiguracja.tank_capacity), krok 1 kg
    const pos = e => { const r = hit.getBoundingClientRect(), k = r.height / 190, y = (e.clientY - r.top) / k + 60; cur = Math.round(Math.max(0, Math.min(1, 1 - (y - 86) / 152)) * cap); upd(); };
    hit.onpointerdown = e => { drag = true; hit.setPointerCapture(e.pointerId); pos(e); }; hit.onpointermove = e => { if (drag) pos(e); }; hit.onpointerup = () => { drag = false; }; w.append(hit);
    upd(); let ov = null; ov = this._dlg(null, w, [["OK", () => { if (cur === cur0) return true; err.textContent = ""; this._write("statystyki.how_much_fuel_left_in_tank", cur).then(e => { if (e) err.textContent = e; else { this._live["statystyki.how_much_fuel_left_in_tank"] = cur; ov && ov.remove(); this._rerender(); } }); return false; }]]);
  }
  _stops(wrap, o) {   // wybor trybu jak w panelu: 4 ikony nad torem 186 + wypelnienie 187 + galka 70 (33x33) zatrzaskujaca sie na 4 pozycjach; wspolrzedne sceny 480x272 (wrap przesuniety o srodek ramki)
    const sl = this._slider(wrap, { x: o.tx, y: o.ty - 11, track: 186, fill: 187, knob: 70, tw: 181, th: 11, kw: 33, kh: 33, pad: 9, snap: 4, frac: o.cur / 3, onDone: f => o.pick(Math.round(f * 3)) });
    o.icons.forEach((ic, i) => { const im = this._pic(wrap, this._bm(ic), o.ix[i], o.iy, { cursor: "pointer" }); im.onclick = () => { sl.set(i / 3, false); o.pick(i); }; });
    return sl;
  }
  _modeBox(dx, dy) { return this._el("div", "", { position: "absolute", left: (dx ?? -20) + "px", top: (dy ?? -25) + "px", width: "480px", height: "272px" }); }   // domyslnie wspolrzedne sceny; okna Home/tryb: wspolrzedne inwentarza + (5,12) = scena (MEASURED), stad _modeBox(-15, -13)
  _powerDialog() {
    if (this.mirror) return;
   // okno Zasilanie jak w panelu: Kociol (przelacznik) + po wierszu na obwod (Ogrzewanie 1..n, Woda uzytkowa) z suwakiem trybu 0..3 (wyl., eko, harmonogram, komfort)
    const co = Math.max(0, Math.min(4, Math.round(this._cfgVal("konfiguracja.heating_configuration") ?? 1))), cwu = (this._cfgVal("konfiguracja.hot_water_configuration") ?? 0) !== 0, w = this._modeBox(-15, -13), err = this._el("div", "er", { position: "absolute", left: "40px", top: "236px" }), T = n => (this._d.LAY.texts[n] || {}).pl;
    this._rt(w, [30, 35, 130, 50], 1, 0, T(5) || "Kocioł");
    const pend = {}; let kOn = (this._pv("kociol.on_off") ?? 0) === 1; const kOn0 = kOn;   // zmiany tylko lokalnie; zapis (kociol.on_off, tryby obwodow) dopiero po OK - jak w panelu
    const mkTg = () => { const old = w.querySelector(".tgl"); if (old) old.remove(); const t = this._toggle(w, 160, 34, kOn, () => { kOn = !kOn; mkTg(); }); t.classList.add("tgl"); }; mkTg();
    // okno Zasilanie ma STALE gniazda (MEASURED w emulatorze, zrzuty dla konfiguracja.heating_configuration = 0/1/2/4 i konfiguracja.hot_water_configuration = 0/1): Ogrzewanie 1 (y=100, gdy konfiguracja.heating_configuration >= 1), Ogrzewanie 2 (y=150, gdy >= 2), Woda uzytkowa (y=200, gdy konfiguracja.hot_water_configuration != 0); wiersze NIE przesuwaja sie w gore, a obwody 3 i 4 nie maja tu wiersza (jak na Pulpicie)
    const rows = []; for (let i = 1; i <= Math.min(co, 2); i++) rows.push(["Ogrzewanie " + i, inst("co1.program", i), [131, 126, 132, 124], i - 1]); if (cwu) rows.push([T(2) || "Woda użytkowa", "cwu.program", [130, 127, 132, 124], 2]);
    rows.forEach(([label, pid, icons, slot]) => { const dy = slot * 50; this._rt(w, [30, 100 + dy, 135, 50], 1, 0, label);
      this._stops(w, { tx: 169, ty: 120 + dy, iy: 83 + dy, ix: [164, 217, 269, 330], icons, cur: Math.max(0, Math.min(3, Math.round(this._pv(pid) ?? 0))), pick: v => { err.textContent = ""; pend[pid] = v; } }); });
    w.append(err); let ov = null; ov = this._dlg(null, w, [["OK", () => { const jobs = []; if (kOn !== kOn0) jobs.push(["kociol.on_off", kOn ? 1 : 0]); Object.keys(pend).forEach(k => { if (pend[k] !== Math.round(this._pv(k) ?? -1)) jobs.push([k, pend[k]]); }); if (!jobs.length) return true; (async () => { for (const [k, v] of jobs) { const e = await this._write(k, v); if (e) { err.textContent = k + ": " + e; return; } this._live[k] = v; } ov && ov.remove(); this._rerender(); })(); return false; }]]);
  }
  _modeDialog(id, pid, cur) {
    if (this.mirror) return;
   // okno trybu z kafla (kociol: harmonogram auto / reczny / AUTO / MAN; CO i CWU: wyl. / eko / harmonogram / komfort) - ten sam suwak z 4 pozycjami co w oknie Zasilanie
    const w = this._modeBox(-15, -13), err = this._el("div", "er", { position: "absolute", left: "40px", top: "236px" }), kot = id === "kociol", icons = kot ? [133, 135, 123, 128] : [131, 126, 132, 124], c0 = Math.max(0, Math.min(3, Math.round(cur ?? 0))); let sel = c0;
    const txt = this._rt(w, [0, 55, 480, 157], 2, 1, (this._d.LAY.texts[36] || {}).pl.replace(/\\n|\n/g, "\n")); txt.style.lineHeight = "32px"; txt.style.top = parseFloat(txt.style.top) - 4 + "px"; txt.style.display = kot && c0 === 2 ? "" : "none";   // dwie linie co 32 px (zrzut home_dlg_auto)
    this._stops(w, { tx: 139, ty: 215, iy: 178, ix: [130, 181, 237, 291], icons, cur: c0, pick: v => { err.textContent = ""; sel = v; txt.style.display = kot && v === 2 ? "" : "none"; } });   // wybor tylko zaznacza; zapis dopiero po OK
    w.append(err); let ov = null; ov = this._dlg(null, w, [["OK", () => { if (sel === c0) return true; this._write(pid, sel).then(e => { if (e) { err.textContent = e; return; } this._live[pid] = sel; ov && ov.remove(); this._rerender(); }); return false; }]]);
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
if (!customElements.get("pelletcan-classic-card")) customElements.define("pelletcan-classic-card", PelletCANClassicCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "pelletcan-classic-card", name: "PelletCAN classic-card", description: "Panel Estyma igneoTouch 1:1 z danymi na żywo z modułu PelletCAN; PIN i zapis nastaw jak w panelu", preview: false });
