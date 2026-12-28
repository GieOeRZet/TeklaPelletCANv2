/* pelletcan-modern-card v1 - karta Lovelace "Modern Glass" (custom:pelletcan-modern-card).
   Ta sama funkcjonalnosc, dane, zachowania i poziomy PIN co karta classic (panel Estyma igneoTouch FW2213TK, 1:1 wg RE), ale w wygladzie aplikacji Android "Modern Glass":
   szklane kafle, motyw jasny/ciemny, akcent #8AB4F8 (ciemny) / #1F7AA0 (jasny), wskazniki jak diody LED (aktywny = akcent, nieaktywny = przygaszony, bez poswiaty), naglowek 44 px,
   Pulpit: kafel Kociol + kafle CO/CWU/Paliwo/Bufor/Solary + dolny pasek Pulpit/Kociol/CO/CWU/Power/Menu. Uklad poziomy o proporcjach panelu 480:272 skalowany do szerokosci karty.
   Opcje: entry_id, mode: auto|dark|light, mirror (true = LUSTRO: poziom 0 na stale, calkowicie bez zapisu, `level` i PIN ignorowane; domyslnie false), level (0..3, nadpisuje PIN), screen (home|menu|config|kociol|palnik|co1..co4|cwu|bufor|solary|kaskada|magazyn|alarmy|info|test_wyjsc|statystyki|siec|internet|program; po dwukropku ":nastawy" = lista nastaw).
   Dane: websocket integracji pelletcan/{subscribe,read,write,alarms,devices,network,alarm_ack}; pliki z /pelletcan/ (model.json, model.min.json, app.json, layout.json, rules.json, access_levels.json, bm/, img/, ic_t/). Zapis do kotla wylacznie po akcji uzytkownika. */
(() => {
const __V = (() => { try { const e = performance.getEntriesByType("resource").find(x => /pelletcan-(classic|modern)-card\.js\?v=/.test(x.name)); const m = e && /[?&]v=([\w.\-]+)/.exec(e.name); return m ? m[1] : ""; } catch (_) { return ""; } })();   // wersja z adresu skryptu karty (?v=) -> dane i grafiki z adresu wersjonowanego (cache 31 dni, wydanie = nowy adres); brak wersji = adres bez cache jak dotad
const BASE = __V ? "/pelletcan/v" + __V + "/" : "/pelletcan/", W = 480, H = 272;
const KEYED = new Set([105, 59, 8, 9, 10, 34, 35, 36, 37, 38, 40, 41, 42, 65, 66, 67]);   // wskazniki: wersje przezroczyste (ic_t) uzywane jako maska LED
const SCREEN_BY_ROW = { 0: "KOCIOL", 1: "PALNIK", 2: "OGRZEWANIE1", 3: "OGRZEWANIE2", 4: "OGRZEWANIE3", 5: "OGRZEWANIE4", 6: "CWU", 7: "SOLARY", 8: "BUFOR", 9: "KASKADA", 10: "MAGAZYN", 11: "ALARMY", 12: "INFO", 17: "TEST_WYJSC", 18: "STATYSTYKI", 19: "SIEC", 20: "INTERNET" };
const NODE2ID = { KOCIOL: "kociol", PALNIK: "palnik", OGRZEWANIE1: "co1", OGRZEWANIE2: "co2", OGRZEWANIE3: "co3", OGRZEWANIE4: "co4", CWU: "cwu", SOLARY: "solary", BUFOR: "bufor", KASKADA: "kaskada", MAGAZYN: "magazyn" };
const ID2NODE = {}; Object.keys(NODE2ID).forEach(k => { ID2NODE[NODE2ID[k]] = k; });
const MIR_BLOCK = new Set(["mode", "fuel", "pin", "clock", "edit", "day", "ot", "inettg", "inetedit", "ack"]), MIR_WS = /^pelletcan\/(read|alarms|network|devices)$/;   // LUSTRO: akcje zapisujace/otwierajace okna zapisu (neutralizowane po renderze) i jedyne komendy ws dozwolone w lustrze
const OPS = { ">=": (a, b) => a >= b, "!=": (a, b) => a != b, "==": (a, b) => a == b, "<=": (a, b) => a <= b, ">": (a, b) => a > b, "<": (a, b) => a < b };
const NO_READ = "Jeszcze nie odczytano tej wartości z kotła. Spróbuj za chwilę.";   // przelacznik bez odczytu: nie wiadomo, na co przelaczyc, wiec bez zapisu
const CLEAR_ALARMS = "konfiguracja.request_reset_alarm_memory";   // "Wyczyść alarmy" = rozkaz kasujacy cala pamiec alarmow kotla, nie ustawienie: zapis dopiero po potwierdzeniu
const CFG_DEFAULT = { "konfiguracja.heating_configuration": 2, "konfiguracja.hot_water_configuration": 1, "konfiguracja.buffer_configuration": 0, "konfiguracja.solar_configuration": 0, "konfiguracja.is_this_device_cascade_master": 0, "konfiguracja.additional_fuel_storage": 0 };
const LANGS = ["PL", "EN", "LT", "SK", "CZ", "ES", "RO", "EST"];
const KMODE = { 0: "H-AUTO", 1: "H-RĘCZ", 2: "AUTO", 3: "MAN" };   // tryb kotla: WLASNE etykiety modern, NIE z RE (decyzja wygladu). RE (uzupelnienia_edytory_progi.json mode_labels_home, MEASURED): panel pokazuje IKONY bm133/135/122/128 dla kociol.program = 0..3, a nazwy tekstowe H-AUTO/H-RECZ to INFERENCE (REJECTED jako dane RE); classic uzywa ikon
const KMODE_L = { 0: "Harmonogram auto", 1: "Harmonogram ręczny", 2: "Auto", 3: "Ręczny" };
// Wiersze-wykresy list NASTAW (RE; jak classic CHART_ROWS): Kociol idx 3 "Wentylator wspomagajacy [%]" (exh. fan char. 1..5) i Palnik idx 5 "Moc dmuchawy modulacja [%]" (blower char. 1..5 = krzywa modulacji dmuchawy, HARD: MULTIPASS-15 A2; w emulatorze panelu okno sie nie otwiera, wlaczone decyzja wlasciciela 2026-12-09); 5 punktow przy mocy kotla 20/40/60/80/100 %.
const CHART_ROWS = { "0x00|KOCIOL|inst1": { 3: { label: "Wentylator wspomagający [%]", level: 1, pids: ["palnik.exh_fan_char_1", "palnik.exh_fan_char_2", "palnik.exh_fan_char_3", "palnik.exh_fan_char_4", "palnik.exh_fan_char_5"] } }, "0x0A|PALNIK|inst1": { 5: { label: "Moc dmuchawy modulacja [%]", level: 1, pids: ["palnik.blower_char_1", "palnik.blower_char_2", "palnik.blower_char_3", "palnik.blower_char_4", "palnik.blower_char_5"] } } };
const CMODE = { 0: "Wył.", 1: "Eko", 2: "Harm.", 3: "Komfort" };
/* Etykiety wierszy widgetow warunkowych ponizej sa WLASNE, NIE z RE: w firmware ich nie ma (497 TypedText bez takich napisow; widgety to gole liczby, styk = bm177/178) - uzupelnienia_edytory_progi.json conditional_row_labels: MEASURED (skan) / REJECTED jako dane RE; zostawione swiadomie jako decyzja wygladu modern (classic ich nie rysuje). */
const POS_LABEL = { "235,52": "Pokojowa", "357,60": "Zadana pokojowa", "71,80": "T. maks.", "145,200": "Do czyszczenia rusztu", "320,58": "Góra zadana", "320,143": "Dół zadana", "0,80": "T1", "0,120": "T2", "0,160": "T3", "75,118": "Energia", "416,195": "Wymagana temp." };   // etykiety widgetow warunkowych bez szablonu tekstu (INFERENCE)
const GL = {   // glify 24x24 (kreska), styl Modern Glass
  home: '<path d="M4 11l8-7 8 7v9H4z"/>', boiler: '<rect x="6" y="3" width="12" height="18" rx="2"/><path d="M9 3V1.5M15 3V1.5M9 17h6"/>', co: '<path d="M6 5v14M10 5v14M14 5v14M18 5v14M4 8h16M4 16h16"/>',
  cwu: '<path d="M12 3C8 9 6 12 6 15a6 6 0 0012 0c0-3-2-6-6-12z"/>', power: '<path d="M12 3v8"/><path d="M6.5 7a8 8 0 1011 0"/>', menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  fuel: '<rect x="5" y="4" width="14" height="16" rx="3"/><path d="M5 13c3-2 5 2 7 0s4-2 7 0"/>', buf: '<path d="M6 4v13a6 3 0 0012 0V4"/><ellipse cx="12" cy="4" rx="6" ry="2"/>', sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/>',
  flame: '<path d="M12 21c-4 0-6-3-6-6 0-4 4-6 4-11 4 2 8 6 8 11 0 3-2 6-6 6z"/>', bell: '<path d="M6 17V11a6 6 0 0112 0v6l2 2H4z"/><path d="M10 21h4"/>', info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M19.1 4.9L17 7M7 17l-2.1 2.1"/>', key: '<circle cx="8" cy="12" r="4"/><path d="M12 12h9M18 12v4"/>', globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
  spk: '<path d="M4 9v6h4l5 4V5L8 9zM16 9c1.5 1.5 1.5 4.5 0 6"/>', play: '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M10 8l6 4-6 4z"/>', bars: '<path d="M5 20V10M10 20V4M15 20v-7M20 20V8"/>', net: '<circle cx="12" cy="5" r="2.5"/><circle cx="5" cy="19" r="2.5"/><circle cx="19" cy="19" r="2.5"/><path d="M12 7.5v4M12 11.5L6 17M12 11.5L18 17"/>',
  stack: '<path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5"/>', box: '<path d="M3 8l9-5 9 5v9l-9 5-9-5z"/><path d="M3 8l9 5 9-5M12 13v9"/>', back: '<path d="M15 5l-7 7 7 7"/>', chev: '<path d="M9 5l7 7-7 7"/>', clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>', wifi: '<path d="M2 9a15 15 0 0120 0M5 12.5a10 10 0 0114 0M8.5 16a5 5 0 017 0M12 19.5v.5"/>' };
const MENU_GL = { KOCIOL: "boiler", PALNIK: "flame", OGRZEWANIE: "co", CWU: "cwu", SOLARY: "sun", BUFOR: "buf", KASKADA: "stack", MAGAZYN: "box", ALARMY: "bell", INFO: "info", KONFIGURACJA: "gear", DLG_PIN: "key", TEST_WYJSC: "play", STATYSTYKI: "bars", SIEC: "net", INTERNET: "globe" };
const svg = (n, s) => `<svg viewBox="0 0 24 24" ${s ? `style="width:${s}px;height:${s}px"` : ""}>${GL[n] || ""}</svg>`;
const CSS = `
:host{display:block}
.card{position:relative;width:100%;overflow:hidden;border-radius:14px;background:#09141d;color:var(--tx);font-family:Roboto,system-ui,'Segoe UI',sans-serif;user-select:none;-webkit-user-select:none}
.card{--tx:#f0f1f2;--tx2:#b0b6bb;--mut:#858d93;--acc:#8ab4f8;--ok:#8bc34a;--warn:#ffc233;--bad:#e85c5c;--idle:#4a535b;--line:rgba(255,255,255,.12);--ink:255,255,255;--dlg:rgba(22,30,40,.92);--onacc:#08121c}
.card.light{--tx:#13202b;--tx2:#3f4e5a;--mut:#66737d;--acc:#1f7aa0;--ok:#3f7f16;--warn:#b5760a;--bad:#c23a3a;--idle:#b4c0c9;--line:rgba(19,32,43,.15);--ink:19,32,43;--dlg:rgba(244,248,251,.94);--onacc:#fff}
.stage{position:relative;width:${W}px;height:${H}px;transform-origin:0 0;background-size:cover;background-position:center;overflow:hidden}
.a{position:absolute}
.g{border-radius:14px;border:.5px solid rgba(234,235,238,.22);background:rgba(55,66,77,.28);backdrop-filter:blur(8px) saturate(1.25);-webkit-backdrop-filter:blur(8px) saturate(1.25);
 box-shadow:2px 2px .5px -3px rgba(255,255,255,.30) inset,-2px -2px .5px -2px rgba(255,255,255,.18) inset,0 0 6px 1px rgba(255,255,255,.05) inset,0 8px 22px rgba(0,0,0,.30),0 1px 6px rgba(0,0,0,.22);box-sizing:border-box}
.card.light .g{background:rgba(255,255,255,.45);border-color:rgba(255,255,255,.55);box-shadow:2px 2px .5px -3px rgba(255,255,255,.4) inset,0 0 6px 1px rgba(255,255,255,.12) inset,0 8px 22px rgba(21,25,45,.12),0 1px 6px rgba(21,25,45,.08)}
.g.on{background:rgba(80,100,120,.40)}.card.light .g.on{background:rgba(255,255,255,.62)}
.clk{cursor:pointer}.mro,.mro *{cursor:default!important}
.hd{position:absolute;left:0;right:0;top:0;height:44px;display:flex;align-items:center;gap:8px;padding:0 10px}
.hd .ttl{flex:1;min-width:0;font-size:17px;font-weight:600;line-height:18px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.hd .sub{display:block;font-size:9px;font-weight:400;color:var(--mut);line-height:11px;margin-top:1px}
.ib{display:flex;align-items:center;justify-content:center;gap:4px;height:30px;min-width:30px;padding:0 8px;border-radius:15px;cursor:pointer;font-size:11px;position:relative}
.ib svg,.nav svg{width:18px;height:18px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.ib .rd{position:absolute;right:4px;top:4px;width:7px;height:7px;border-radius:50%;background:var(--bad)}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--idle);margin-right:5px;vertical-align:middle}.dot.ok{background:var(--ok)}.dot.bad{background:var(--bad)}
.logo{height:20px;display:block}
.nav{position:absolute;left:8px;right:8px;top:230px;height:38px;display:flex;align-items:stretch;padding:2px 4px;border-radius:14px}
.nav .tab{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;cursor:pointer;color:var(--mut);font-size:9px;border-radius:10px}
.nav .tab.sel{color:var(--acc)}.nav .tab.pw{color:var(--mut)}.nav .tab.pw.on{color:var(--ok)}
.sc .g{box-shadow:2px 2px .5px -3px rgba(255,255,255,.30) inset,0 0 6px 1px rgba(255,255,255,.05) inset}
.tile{position:absolute;overflow:hidden;cursor:pointer}
.mt{position:relative;overflow:hidden;cursor:pointer;padding:6px 8px 5px 34px}.mt .ic{position:absolute;left:7px;top:15px;width:22px;height:22px;stroke:var(--tx2);fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}.mt.on .ic{stroke:var(--acc)}.mt .q{position:absolute;right:9px;top:6px;font-size:10px;line-height:12px;color:var(--acc)}
.mt .n{font-size:10px;font-weight:600;color:var(--tx2);line-height:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.mt .v{font-size:18px;font-weight:500;line-height:21px;white-space:nowrap}.mt .v small,.big small{font-size:.5em;color:var(--mut);font-weight:400;margin-left:2px}.mt .s{font-size:9.5px;color:var(--acc);line-height:11px;white-space:nowrap}.mt .s.m{color:var(--mut)}.mt .s.w{color:var(--warn)}
.big{font-size:44px;font-weight:300;line-height:48px;white-space:nowrap}.big.m{font-size:34px;line-height:38px}
.pill{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:9px;border:1px solid rgba(var(--ink),.28);background:rgba(var(--ink),.10);cursor:pointer;font-size:12px;line-height:16px;white-space:nowrap}.pill b{font-size:9px;font-weight:600;letter-spacing:.6px;color:var(--tx2)}
.stt{font-size:13px;color:var(--tx2);line-height:15px;white-space:nowrap}.stt.bad{color:var(--bad)}.stt.ok{color:var(--ok)}
.nd{animation:pcnd 1s step-end infinite}@keyframes pcnd{50%{opacity:0}}.kv{font-size:10.5px;line-height:13px;color:var(--tx2);white-space:nowrap}.kv b{color:var(--tx);font-weight:500}
.leds{position:absolute;left:0;right:0;bottom:7px;height:36px;display:flex;align-items:flex-end;padding:0 14px;gap:6px}
.slot{width:42px;text-align:center;font-size:8.5px;color:var(--mut);position:relative}.slot .lb{display:block;height:10px;line-height:10px}
.led{display:block;margin:0 auto;width:30px;height:24px;background:var(--idle);-webkit-mask:var(--m) center/contain no-repeat;mask:var(--m) center/contain no-repeat}.led.on{background:var(--acc)}
.slot .ar{position:absolute;right:2px;top:2px;font-size:9px;color:var(--acc)}
.sch{position:relative;height:22px;width:136px;border-radius:8px;border:1px solid rgba(var(--ink),.22);background:rgba(var(--ink),.06);cursor:pointer;display:grid;grid-template-columns:repeat(24,1fr);gap:0;padding:3px 4px 3px;box-sizing:border-box}.sch i{display:block;background:rgba(var(--ink),.14);margin:0 .5px;border-radius:1px}.sch i.on{background:var(--acc)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:5px;height:28px;padding:0 12px;border-radius:12px;cursor:pointer;font-size:12px;white-space:nowrap}
.btn svg{width:15px;height:15px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.btn.pr{background:var(--acc);color:var(--onacc);border-color:var(--acc);font-weight:600}
.sc{position:absolute;overflow-y:auto;overflow-x:hidden;scrollbar-width:none;touch-action:pan-y;overscroll-behavior:contain}.sc::-webkit-scrollbar{display:none}
.mg{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;padding:1px 1px 6px}
.mi{height:42px;display:flex;align-items:center;gap:8px;padding:0 9px;font-size:11.5px;cursor:pointer;position:relative}.mi svg{width:20px;height:20px;flex:none;stroke:var(--acc);fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}.mi .vv{margin-left:auto;color:var(--acc);font-weight:600;font-size:11px}.mi span{overflow:hidden;line-height:12px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.lst{padding:2px 12px 8px}.it{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:34px;border-bottom:1px solid var(--line);font-size:13px;cursor:pointer}.it:last-child{border-bottom:0}.it .vl{font-weight:600;white-space:nowrap;color:var(--tx)}.it.ro{cursor:default}
.sp{display:flex;align-items:center;gap:6px;padding:8px 0 2px;font-size:9px;letter-spacing:.9px;color:var(--mut);text-transform:uppercase}.sp svg{width:13px;height:13px;stroke:var(--mut);fill:none;stroke-width:2}
.sw{width:34px;height:19px;border-radius:10px;border:1.5px solid rgba(var(--ink),.45);position:relative;flex:none}.sw::after{content:"";position:absolute;left:2px;top:2px;width:12px;height:12px;border-radius:50%;background:var(--mut);transition:left .12s}.sw.on{background:var(--acc);border-color:var(--acc)}.sw.on::after{left:17px;background:var(--onacc)}
.ov{position:absolute;inset:0;z-index:20;background:rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;backdrop-filter:blur(3px);-webkit-backdrop-filter:blur(3px)}
.dlg{position:relative;min-width:300px;max-width:440px;max-height:250px;overflow:auto;padding:12px 16px 12px;background:var(--dlg);border-radius:16px;scrollbar-width:none}.dlg::-webkit-scrollbar{display:none}
.dlg h3{margin:0 0 8px;font-size:15px;font-weight:600;text-align:center}.dlg .val{font-size:34px;font-weight:300;text-align:center;line-height:38px}
.dlg .er{color:var(--bad);font-size:10.5px;min-height:12px;text-align:center}.dlg .ac{display:flex;justify-content:flex-end;gap:8px;margin-top:6px}
.dlg input[type=range]{width:100%;accent-color:var(--acc);margin:4px 0;height:20px}
.kbf{min-height:30px;line-height:30px;text-align:center;font-size:17px;border:1px solid var(--line);border-radius:10px;margin-bottom:6px;padding:0 8px;overflow:hidden;white-space:pre;text-overflow:ellipsis}.kbc{text-align:center;font-size:20px;height:26px;line-height:26px;color:var(--acc);white-space:pre}.kbg{display:grid;grid-template-columns:repeat(4,1fr);gap:5px}.kbg .btn{height:32px;font-size:13px;display:flex;align-items:center;justify-content:center}
.rg{display:flex;gap:6px;margin-top:4px}.rg .btn{flex:1;border:1px solid rgba(var(--ink),.25)}
.opt{display:flex;align-items:center;gap:10px;padding:7px 10px;margin:4px 0;border-radius:11px;border:1px solid var(--line);font-size:13px;cursor:pointer}.opt i{width:14px;height:14px;border-radius:50%;border:1.5px solid var(--mut);flex:none}.opt.sel{border-color:var(--acc)}.opt.sel i{border-color:var(--acc);background:radial-gradient(var(--acc) 45%,transparent 50%)}
.md{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.md .mb{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;height:50px;border-radius:12px;border:1px solid var(--line);cursor:pointer;font-size:10px;color:var(--tx2)}.md .mb.sel{border-color:var(--acc);background:rgba(var(--ink),.10);color:var(--tx)}.md .mb .led{width:24px;height:22px}.md .mb.sel .led{background:var(--acc)}
.kp{display:grid;grid-template-columns:repeat(3,52px);gap:4px;justify-content:center;margin-top:2px}.kp .btn{height:24px;border:1px solid rgba(var(--ink),.25);font-size:15px;padding:0}
.pd{display:flex;gap:10px;justify-content:center;height:22px;align-items:center;font-size:24px;letter-spacing:6px}
.pr1{display:flex;align-items:center;gap:8px;margin:6px 0;font-size:12px}.pr1 .lbl{width:92px}
.card .dlg,.card.light .dlg{background:var(--dlg)}
.nav .bs{flex:1;position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;cursor:pointer;border-radius:10px}.nav .bs.off{cursor:default}.nav .bs.act{background:rgba(var(--ink),.10)}
.bs .bl{position:absolute;left:50%;top:2px;width:24px;height:3px;margin-left:-12px;border-radius:2px;background:var(--idle)}.bs .bl.on{background:var(--acc)}
.bs .ic2{display:block;width:34px;height:22px;background:var(--tx2);-webkit-mask:var(--m) center/contain no-repeat;mask:var(--m) center/contain no-repeat;margin-top:3px}.bs.act .ic2{background:var(--tx)}.bs.off .ic2{display:none}
.bs .fw{position:relative;width:34px;height:20px;margin-top:2px}.bs .fw i{position:absolute;left:0;top:0;width:34px;height:20px;margin:0}.bs .kg{font-size:8.5px;line-height:10px;color:var(--tx2);height:10px}
.slot .ar2{position:absolute;right:0;bottom:12px;width:16px;height:6px;background:var(--c,var(--acc));-webkit-mask:var(--m) center/contain no-repeat;mask:var(--m) center/contain no-repeat}
.mu{color:var(--mut)}.ac2{color:var(--acc)}
.st{position:absolute;right:10px;top:46px;font-size:9px;color:var(--warn);z-index:3;pointer-events:none}
.ph{position:absolute;left:0;right:0;top:60px;text-align:center;font-size:13px;color:var(--mut)}
.alc{padding:8px 12px;margin-bottom:6px}.alc .r1{display:flex;justify-content:space-between;font-size:11px;color:var(--mut)}.alc .tx{font-size:13px;margin:2px 0}.alc .r3{display:flex;justify-content:space-between;align-items:center;font-size:10.5px}
.pgr{display:flex;align-items:center;gap:8px;height:30px;padding:0 10px;cursor:pointer;font-size:12px}.pgr .d{width:20px}.pgr .sch{flex:1;width:auto;height:18px;cursor:pointer}
.hrs{display:grid;grid-template-columns:repeat(24,1fr);gap:1px;margin:6px 0 2px;touch-action:none}.hrs i{height:34px;border-radius:2px;background:rgba(var(--ink),.14);cursor:pointer;position:relative}.hrs i.on{background:var(--acc)}.hrs i.cur{outline:2px solid var(--tx);outline-offset:1px}
.hrl{display:flex;justify-content:space-between;font-size:9px;color:var(--mut);padding:0 1px}
.ot{display:flex;align-items:center;gap:8px;min-height:36px;border-bottom:1px solid var(--line);font-size:12.5px}.ot .lb{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ot .seg{display:flex;border:1px solid rgba(var(--ink),.35);border-radius:9px;overflow:hidden}.ot .seg span{padding:4px 8px;font-size:10px;cursor:pointer;min-width:30px;text-align:center}.ot .seg span.sel{background:var(--acc);color:var(--onacc);font-weight:600}.ot input{width:70px;accent-color:var(--acc)}
`;
let LOAD = null;
function loadAll() {
  if (LOAD) return LOAD;
  LOAD = Promise.all([fetch(BASE + "model.json").then(r => r.json()), fetch(BASE + "access_levels.json").then(r => r.json()), fetch(BASE + "app.json").then(r => r.json()), fetch(BASE + "layout.json").then(r => r.json()), fetch(BASE + "rules.json").then(r => r.json()).catch(() => null)]).then(([M, L, A, LAY, RU]) => ({ M, L, A, LAY, RU, MM: null }));
  return LOAD;
}
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const fx = (v, d = 1) => (v === undefined || v === null || Number.isNaN(+v)) ? "…" : (+v).toFixed(d);
const R = v => Math.round(v);
const ledImg = n => BASE + (KEYED.has(n) ? "ic_t/" : "bm/") + n + ".png";
const inst = (key, n) => n > 1 ? key.replace(/^co1\./, "co" + n + ".") : key;   // parametr obwodu CO1 -> ten sam parametr obwodu n
const namePart = (key, k) => key.replace(/_part1$/, "_part" + (k + 1));   // nazwa obwodu CO zajmuje 3 parametry: czesc 1 -> czesc k+1
const parts = (key, n) => Array.from({ length: n }, (_, i) => key + (i + 1));   // tekst w n kolejnych parametrach (SSID, haslo)
class PelletCANModernCard extends HTMLElement {
  setConfig(c) {
    this._cfg = Object.assign({ mode: "auto" }, c || {}); this._live = {}; this._read = {}; this._absent = new Set(); this._absSeen = false; this._conn = null; this._lvl = 0; this._lvlAt = 0; if (this._hass) this._hass = this._mirrorHass(this._hass._mirrorOf || this._hass); this._sched = {}; this._pm = {}; this._ot = {}; this._reqAt = {}; this._last = null; this._almAny = false; this._almAt = 0; this._al = { list: null, idx: 0 };
    this._stack = this._d ? this._startStack(this._cfg.screen) : ["HOME"]; if (this._ovh) this._ovh.innerHTML = "";
    if (this._root) this._render();
  }
  connectedCallback() {
    if (!this._root) {
      this._root = this.attachShadow({ mode: "open" });
      this._root.innerHTML = `<style>${CSS}</style><div class="card"><div class="stage"><div class="a view" style="inset:0"></div><div class="ovh"></div></div></div>`;
      this._card = this._root.querySelector(".card"); this._stage = this._root.querySelector(".stage"); this._view = this._root.querySelector(".view"); this._ovh = this._root.querySelector(".ovh");
      this._ro = new ResizeObserver(() => this._fit()); this._ro.observe(this._card);
      this._stage.addEventListener("click", e => this._click(e));
      this._stage.addEventListener("pointerdown", e => { this._down = true; this._dragStart(e); }); window.addEventListener("pointerup", this._up = () => { this._down = false; this._dragEnd(); });
      this._stage.addEventListener("pointermove", e => this._dragMove(e)); this._stage.addEventListener("change", e => { const p = e.target.dataset && e.target.dataset.pw; if (p) { this._ot[p] = +e.target.value; this._write(p, +e.target.value).then(er => { if (er) this._err(er); }); } });   // suwak mocy w tescie wyjsc: zapis po puszczeniu
      this._stage.addEventListener("click", e => { if (this._moved) { e.stopPropagation(); e.preventDefault(); this._moved = false; } }, true);
      if (window.IntersectionObserver) { this._io = new IntersectionObserver(es => { this._vis = es[0].isIntersecting; if (this._vis) this._tick(); }); this._io.observe(this); }
    }
    loadAll().then(d => {
      this._d = d; this._stack = this._startStack(this._cfg && this._cfg.screen); clearInterval(this._timer); clearInterval(this._animT);
      this._timer = setInterval(() => { if (!document.hidden && this._vis !== false) this._tick(); }, 1000); this._animT = setInterval(() => this._anim(), 25); this._render();
    }).catch(e => { this._view.textContent = "Błąd ładowania karty: " + e; });
    this._subscribe();
  }
  disconnectedCallback() { clearInterval(this._timer); clearInterval(this._animT); if (this._ro) this._ro.disconnect(); if (this._io) this._io.disconnect(); if (this._up) window.removeEventListener("pointerup", this._up); if (this._unsub) { this._unsub.then(f => f()).catch(() => {}); this._unsub = null; } }
  set hass(h) { const first = !this._hass; this._hass = this._mirrorHass(h); if (this.isConnected && !this._unsub) this._subscribe(); if (first && this._d) this._enter(); const dm = !!(h && h.themes && h.themes.darkMode); if (this._dm !== dm) { this._dm = dm; this._theme(); } }
  getCardSize() { return 6; }
  static getStubConfig() { return {}; }
  _theme() { if (!this._card) return; const m = this._cfg.mode, light = m === "light" || (m !== "dark" && this._dm === false); this._card.classList.toggle("light", light); this._stage.style.backgroundImage = `url(${BASE}img/${light ? "bg_light" : "bg_dark"}.webp)`; }
  _fit() { if (!this._card) return; const k = this._card.clientWidth / W; this._stage.style.transform = `scale(${k})`; this._card.style.height = Math.round(H * k) + "px"; }
  get mirror() { return !!(this._cfg && this._cfg.mirror === true); }   // tryb LUSTRA: poziom 0 na stale, brak odblokowania PIN, brak jakiegokolwiek zapisu do kotla
  _mirrorHass(h) {   // LUSTRO: ostatnia linia obrony - przez callWS przechodza tylko komendy ODCZYTU; write, alarm_ack i kazda inna sa odrzucane bez wywolania ws
    if (!h || !this.mirror || h._mirrorOf) return h; const w = Object.create(h); w._mirrorOf = h; w.callWS = m => MIR_WS.test((m && m.type) || "") ? h.callWS(m) : Promise.reject({ code: "mirror", message: "Tryb lustra: zapis wyłączony" }); return w;
  }
  _ws(msg) { if (this.mirror && !MIR_WS.test((msg && msg.type) || "")) return Promise.reject({ code: "mirror", message: "Tryb lustra: zapis wyłączony" }); return this._hass.callWS(Object.assign(msg, this._cfg.entry_id ? { entry_id: this._cfg.entry_id } : {})); }
  _subscribe() {
    if (!this._hass || this._unsub || !this._hass.connection) return;
    const msg = { type: "pelletcan/subscribe", names: true }; if (this._cfg && this._cfg.entry_id) msg.entry_id = this._cfg.entry_id;
    this._unsub = this._hass.connection.subscribeMessage(ev => { this._live = ev.values || {}; this._conn = !!ev.connected; this._noBoiler = ev.boiler === false; this._tick(); }, msg);
    this._unsub.catch(() => { this._unsub = null; this._conn = null; });
  }
  get level() { if (this.mirror) return 0; if (this._cfg && this._cfg.level !== undefined && this._cfg.level !== null && this._cfg.level !== "") return +this._cfg.level; if (this._lvl > 0 && Date.now() - this._lvlAt > 300000) this._lvl = 0; return this._lvl || 0; }
  _unlock(pin) { if (this.mirror) return false; const t = (pin || "").replace(/^0+/, ""); const l = this._d.L.levels.find(x => String(+x.pin) === t); if (l) { this._lvl = l.level; this._lvlAt = Date.now(); return true; } return false; }
  _v(p) { const v = this._live[p]; if (v !== undefined) return v; const r = this._read[p]; return r; }   // live albo odczyt 'read'
  _cfgVal(p) { const v = this._live[p]; return v === undefined ? (this._read[p] ?? CFG_DEFAULT[p]) : v; }
  _visible(r) { if ((r.level_min || 0) > this.level) return false; return (r.config_cond || []).every(x => (OPS[x.op] || (() => true))(this._cfgVal(x.pid) ?? 0, x.val)); }
  _coCount() { return Math.max(0, Math.min(4, R(this._cfgVal("konfiguracja.heating_configuration") ?? 1))); }
  _cwuOn() { return (this._cfgVal("konfiguracja.hot_water_configuration") ?? 0) !== 0; }
  _bm(i) { return BASE + "bm/" + i + ".png"; }
  /* ---------- nawigacja ---------- */
  _startStack(n) {
    const [k0, sub] = String(n || "").toLowerCase().split(":"), k = k0.trim(), H0 = ["HOME"];
    if (!k || k === "home") return H0; if (k === "menu") return ["HOME", "MENU"]; if (k === "config" || k === "konfiguracja") return ["HOME", "MENU", "CFG"]; if (k === "program") return ["HOME", "PROGRAM:kociol"];
    const map = { alarmy: "ALM", info: "INFO", test_wyjsc: "TEST", statystyki: "STAT", siec: "NET", internet: "INET" };
    if (map[k]) { if (this.mirror && ((this._d.M.nodes[{ ALM: "ALARMY", INFO: "INFO", TEST: "TEST_WYJSC", STAT: "STATYSTYKI", NET: "SIEC", INET: "INTERNET" }[map[k]]] || {}).level_min || 0) > 0) return H0; return ["HOME", "MENU", map[k]]; }   // LUSTRO: ekran poziomu > 0 niedostepny nawet przez `screen`
    if (ID2NODE[k]) { const st = ["HOME", "MENU", "SCR:" + k]; if (sub === "nastawy") st.push("LIST:" + k); return st; }
    return H0;
  }
  _cur() { return this._stack[this._stack.length - 1]; }
  _go(v) { this._stack.push(v); this._closeDlg(); this._enter(); this._build(true); }
  _back() { if (this._stack.length > 1) this._stack.pop(); this._closeDlg(); this._enter(); this._build(true); }
  _toHome() { this._stack = ["HOME"]; this._closeDlg(); this._enter(); this._build(true); }
  _render() { if (!this._d || !this._stage) return; this._theme(); this._fit(); this._enter(); this._build(true); }
  _closeDlg() { if (this._ovh) this._ovh.innerHTML = ""; }
  _enter() {   // wejscie na ekran: odczyty z kotla przez modul (PID-y spoza zestawu live)
    const cur = this._cur(), [k, a] = cur.split(":");
    if (k === "HOME") { this._need(["kociol.set_manual_temp", "solary.power"]); this._schedLoad("kociol"); }
    else if (k === "SCR") { const id = a; this._latchReset(ID2NODE[id]); this._need(["kociol.set_manual_temp"].concat(this._screenPids(id))); if (this._d.A.schedules.circuits.find(c => c.id === id)) this._schedLoad(id); }
    else if (k === "MENU") this._poll(["system.language", "system.sound_alarm_activation"], 2);
    else if (k === "LIST" || k === "CFG" || k === "STAT") this._listLoad(cur);
    else if (k === "PROGRAM") this._progLoad(a);
    else if (k === "INFO") this._poll(((this._d.RU && this._d.RU.screens.INFO) || { pids: ["system.soft_version"] }).pids, this._absSeen ? 11 : 7);
    else if (k === "INET") this._poll(this._inetPids(), 3);
    else if (k === "NET") this._netLoad(0);
    else if (k === "ALM") this._almLoad(0);
  }
  _latchReset(node) {   // wejscie na ekran: zeruje zatrzask klauzuli vl (RE 2026-12-08: widocznosc T1-T3 bufora zatrzasnieta przy wejsciu) i kasuje stary cache read, zeby "wartosc przy wejsciu" byla pierwszym swiezym odczytem
    this._lat = {}; const RS = this._d && this._d.RU && this._d.RU.screens[node]; if (!RS) return;
    Object.keys(RS.w).forEach(k => RS.w[k].c.forEach(c => { if (c.t === "vl" && this._live[c.p] === undefined) { delete this._read[c.p]; delete this._reqAt[c.p]; } }));
  }
  _tick() {
    if (!this._d || !this._view || !this._cfg) return;   // stan karty powstaje w setConfig: obserwator widocznosci potrafi zawolac wczesniej
    this._alarmMark(); const [k, a] = this._cur().split(":"); if (k === "HOME") this._need(["co2.pump_state", "co3.pump_state", "co4.pump_state"].slice(0, Math.max(0, this._coCount() - 1)).concat(["kociol.set_manual_temp", "solary.power", "magazyn.is_fuel_reserve", "system.is_reset_required", "system.wifi_signal_strength", "system.wifi_connection_state", "konfiguracja.out_temp_radio_sensor_batt_volt", "konfiguracja.out_temp_radio_sensor_signal", "konfiguracja.out_temp_radio_sensor_time_since_last_rec", "konfiguracja.out_temp_radio_sensor_sw_ver_before_dot", "konfiguracja.out_temp_radio_sensor_sw_ver_after_dot"])); else if (k === "SCR") this._need(["kociol.set_manual_temp"].concat(this._screenPids(a)));   // pompy CO2..4 (co2.pump_state-C) i PID-y wskaznikow Home spoza zestawu live (RE: home_indicators.json); galaz SCR (odswiezanie PID-ow ekranu) byla przez pomylke w komentarzu - przywrocona
    if (!this._down && !this._ovh.querySelector(".dlg")) this._build(false);
  }
  _need(pids) {   // PID-y spoza zestawu live: odczyt ws 'read' (porcje po 12), nie czesciej niz co 5 s na PID, wynik w this._read
    if (!this._hass || !pids || !pids.length) return; const now = Date.now(), miss = pids.filter(p => this._live[p] === undefined && (!this._reqAt[p] || now - this._reqAt[p] > 5000)); if (!miss.length) return; miss.forEach(p => { this._reqAt[p] = now; });
    for (let i = 0; i < miss.length; i += 12) this._ws({ type: "pelletcan/read", keys: miss.slice(i, i + 12) }).then(v => { this._merge(v); this._build(false); }).catch(() => {});
  }
  _merge(v) {   // scalenie odpowiedzi ws 'read': nazwy parametrow -> wartosci; '_absent' = parametry nieobecne w kotle (modul/integracja; brak pola = starszy modul, zachowanie jak dotad); PID z wartoscia wychodzi z _absent
    if (!v || typeof v !== "object") return;
    for (const k of Object.keys(v)) if (k !== "_absent") { this._read[k] = v[k]; this._absent.delete(k); }
    if (Array.isArray(v._absent)) { this._absSeen = true; v._absent.forEach(p => { if (typeof p === "string" && p.includes(".") && !this._absent.has(p) && v[p] === undefined) { this._absent.add(p); delete this._read[p]; } }); }
  }
  _isAbsent(p) { return !!p && this._absent.has(p) && this._live[p] === undefined; }   // parametr nieobecny w kotle (wg _absent) i bez wartosci z feedu live
  _season() {   // pora roku jak w panelu (MEASURED w emulatorze 2026-12-10): flaga "Is summer time" system.is_summer_time liczona w PANELU ze sredniej temp. zewn. konfiguracja.outside_temperature_averaged z histereza 2 C wokol progu T = konfiguracja.summer_time_threshold_temp (domyslnie 18): lato od >= T, zima od <= T-2, pomiedzy poprzedni stan (start: zima)
    const x = this._v("konfiguracja.outside_temperature_averaged"); if (typeof x !== "number") return !!this._summer; const T = this._v("konfiguracja.summer_time_threshold_temp") ?? 18;
    if (x >= T) this._summer = true; else if (x <= T - 2) this._summer = false; return !!this._summer;
  }
  _rowAbsent(n) { return !!n.pid && this._isAbsent(n.pid); }
  _poll(pids, times) {   // kilka odczytow co 1,5 s (wartosci ustawiane w kotle przez inne klienty; modul czyta w tle)
    if (!this._hass || !pids.length) return; const cur = this._cur(), chunks = []; for (let i = 0; i < pids.length; i += 12) chunks.push(pids.slice(i, i + 12));
    const go = n => { chunks.forEach(c => this._ws({ type: "pelletcan/read", keys: c }).then(v => { this._merge(v); if (this._cur() === cur) this._build(false); }).catch(() => {})); if (n < times + (this._absSeen ? 4 : 0)) setTimeout(() => { if (this._cur() === cur) go(n + 1); }, 1500); };
    go(0);
  }
  async _write(pid, value) {
    if (this.mirror) return "Tryb lustra: zapis wyłączony";   // ostatnia linia obrony (przed ws)
    try { const r = await this._ws({ type: "pelletcan/write", key: pid, value }); this._read[pid] = r && r.value !== undefined ? r.value : value; this._live[pid] = this._read[pid]; return null; }
    catch (e) { const m = (e && (e.message || e.code)) || String(e); return m.length > 140 ? "Zapis nie powiódł się." : m; }
  }
  _alarmMark() {
    if (!this._hass || (this._almAt && Date.now() - this._almAt < 10000)) return; this._almAt = Date.now();
    this._ws({ type: "pelletcan/alarms", n: 8 }).then(r => { this._almAny = ((r && r.alarms) || []).some(a => a.active || (a.unconfirmed !== undefined ? a.unconfirmed : a.acked)); this._build(false); }).catch(() => {});
  }
  /* ---------- rysowanie ---------- */
  _build(force) {
    if (!this._d || !this._view) return; const cur = this._cur(); let html = "";
    try { html = this._viewHtml(cur); } catch (e) { html = `<div class="ph">Błąd widoku: ${esc(e.message)}</div>`; }
    const st = this._conn === false ? "offline - ostatnie wartości" : this._conn === null ? "brak danych z modułu" : this._noBoiler ? "kocioł nie odpowiada - ostatnie wartości" : "", full = html + "|" + st + "|" + this.level + "|" + (this._almAny ? 1 : 0);
    if (!force && full === this._last) return; this._last = full;
    const keep = [...this._view.querySelectorAll(".sc")].map(e => e.scrollTop); this._view.innerHTML = html + (st ? `<div class="st">${st}</div>` : "");
    this._view.querySelectorAll(".sc").forEach((e, i) => { if (keep[i]) e.scrollTop = keep[i]; }); this._anims = [...this._view.querySelectorAll("[data-fr]")]; this._anim(); if (this.mirror) this._mirrorStrip();
  }
  _mirrorStrip() {   // LUSTRO: akcje zapisu/okna zapisu staja sie nieaktywne (data-a="noop": dotkniecie nic nie robi, nawet nie przechodzi do kafla-rodzica), kursor domyslny, suwaki zablokowane
    this._view.querySelectorAll("[data-a]").forEach(e => { const a = e.dataset.a; if (MIR_BLOCK.has(a) || ((a === "bar" || a === "nav") && /^(power|fuel)$/.test(e.dataset.k || e.dataset.id || ""))) { e.dataset.a = "noop"; e.classList.add("mro"); } });
    this._view.querySelectorAll("input[type=range]").forEach(i => { i.disabled = true; i.classList.add("mro"); });
  }
  _anim() {   // klatki ikon: tempo wg firmware (pompa 75 ms, wentylator 150, podajniki 350, zapalarka 450, ruszt 625); timer 25 ms przestawia tylko maske/src
    if (!this._anims || document.hidden || this._vis === false) return; const now = Date.now();
    this._anims.forEach(e => { const f = e._f || (e._f = e.dataset.fr.split(",")), per = +e.dataset.per || 350; if (!e.dataset.an) return; const n = f[Math.floor(now / per) % f.length]; if (e._n !== n) { e._n = n; e.style.setProperty("--m", "url(" + ledImg(+n) + ")"); } });
  }
  _led(frames, on, per, label, extra) {
    const f0 = frames[0]; return `<div class="slot"><i class="led${on ? " on" : ""}" style="--m:url(${ledImg(f0)})" data-fr="${frames.join(",")}" data-per="${per}" ${on ? 'data-an="1"' : ""}></i>${extra || ""}<span class="lb">${esc(label || "")}</span></div>`;
  }
  _hdHtml(title, sub) {
    const home = title === null, conn = this._conn === true && !this._noBoiler, lv = this.level, w1 = this._v("konfiguracja.outside_temperature"), w2 = this._v("konfiguracja.outside_temperature_averaged"), wx = home && (this._v("konfiguracja.outside_temperature_sensor_configuration") ?? 1) !== 0 && w1 !== undefined ? `<span style="margin-right:12px">${this._season() ? "☀" : "❄"} ${fx(w1)}°C${w2 !== undefined ? " · śr. " + fx(w2) + "°C" : ""}</span>` : "";   // pogoda (jak Home panelu): konfiguracja.outside_temperature, srednia konfiguracja.outside_temperature_averaged, pora roku system.is_summer_time
    // WSKAZNIKI HOME wg RE (home_indicators.json: reset_wymagany, wifi, czujnik_radiowy_zewn; uzupelnienia_edytory_progi.json home_indicators): (a) system.is_reset_required != 0 -> ikona bm156 'reset wymagany' (MEASURED); (b) WiFi: system.wifi_connection_state 0 ukryta, 1 animacja laczenia bm153..155 (tempo INFERENCE), 2 wg sily system.wifi_signal_strength: <33 bm155, 33..65 bm154, >=66 bm153 (MEASURED + STRONG); (c) przy konfiguracja.outside_temperature_sensor_configuration == 2 wiersz czujnika radiowego: konfiguracja.out_temp_radio_sensor_signal %, konfiguracja.out_temp_radio_sensor_batt_volt mV, konfiguracja.out_temp_radio_sensor_time_since_last_rec s, wersja konfiguracja.out_temp_radio_sensor_sw_ver_before_dot.konfiguracja.out_temp_radio_sensor_sw_ver_after_dot (MEASURED). Uklad modern wlasny (naglowek), dane z RE.
    const ind = [], icn = (bm, extra, col) => `<i class="led on" ${extra || ""} style="${col ? "background:" + col + ";" : ""}--m:url(${ledImg(bm)});display:inline-block;width:16px;height:16px;margin:0 8px 0 0;vertical-align:middle"></i>`;
    if (home) { if ((this._v("system.is_reset_required") ?? 0) !== 0) ind.push(icn(156, 'title="Reset wymagany"', "var(--bad)"));
      const wm = this._v("system.wifi_connection_state"); if (wm) { const q = this._v("system.wifi_signal_strength") ?? 0; ind.push(wm === 1 ? icn(153, 'data-fr="153,154,155" data-per="400" data-an="1"') : icn(q < 33 ? 155 : q < 66 ? 154 : 153)); }
      if (this._v("konfiguracja.outside_temperature_sensor_configuration") === 2) { const g = p => this._v(p), a = g("konfiguracja.out_temp_radio_sensor_signal"), b = g("konfiguracja.out_temp_radio_sensor_batt_volt"), c = g("konfiguracja.out_temp_radio_sensor_time_since_last_rec"), d1 = g("konfiguracja.out_temp_radio_sensor_sw_ver_before_dot"), d2 = g("konfiguracja.out_temp_radio_sensor_sw_ver_after_dot"); if (a !== undefined || b !== undefined || c !== undefined) ind.push(`<span style="margin-right:12px" title="Czujnik radiowy">${a === undefined ? "…" : R(a) + "%"} ${b === undefined ? "…" : R(b) + "mV"} ${c === undefined ? "…" : R(c) + "s"}${d1 !== undefined && d2 !== undefined ? " v" + R(d1) + "." + R(d2) : ""}</span>`); } }
    const now = new Date(), clk = home ? `<span class="clk" data-a="clock" data-k="czas" style="margin:0 8px 0 12px;font-size:15px;font-weight:600">${now.getHours()}:${String(now.getMinutes()).padStart(2, "0")}</span><span class="clk mu" data-a="clock" data-k="data" style="font-size:11px">${["Niedziela", "Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota"][now.getDay()]}</span>` : "";   // zegar i dzien tygodnia jak w naglowku Home panelu; klik = okna Ustaw czas / Ustaw date
    const left = home ? `<img class="logo" src="${BASE}img/ergie_logo.png" alt="">${clk}` : `<div class="ib g clk" data-a="back">${svg("back")}</div>`;
    const mid = home ? `<div class="ttl" style="text-align:right;font-size:11px;font-weight:400;color:var(--tx2)">${ind.join("")}${wx}<span class="dot ${conn ? "ok" : this._conn === false || this._noBoiler ? "bad" : ""}"></span>${conn ? "Połączono" : this._noBoiler && this._conn ? "Kocioł nie odpowiada" : this._conn === false ? "Brak połączenia" : "Czekam na moduł"}</div>` : `<div class="ttl">${esc(title)}${sub ? `<span class="sub">${esc(sub)}</span>` : ""}</div>`;
    return `<div class="hd">${left}${mid}${lv > 0 ? `<div class="ib g clk" data-a="pin">${svg("key")}${lv}</div>` : ""}${home ? "" : `<div class="ib g clk" data-a="home">${svg("home")}</div>`}<div class="ib g clk" data-a="go" data-s="ALM">${svg("bell")}${this._almAny ? '<i class="rd"></i>' : ""}</div></div>`;
  }
  _fuelPx() {   // KROPKI PALIWA wg RE (uzupelnienia_edytory_progi.json fuel_dots, MEASURED + STRONG, setter 0x0802DA54): pct = floor(100*statystyki.how_much_fuel_left_in_tank/konfiguracja.tank_capacity) (calkowite; cap 0 -> 0), px = floor(29*pct/100); bitmapa 52 (34x29) odslaniana od dolu px wierszy => liczba kropek (0-2 px: 0, 3-6: 2, 7-10: 5, 11-15: 9, 16/17-20: 14, 21/22-24: 19, 25-29: 24; granice +-1). Zastepuje progi kg INFERENCE (nie uwzglednialy pojemnosci).
    const k = this._v("statystyki.how_much_fuel_left_in_tank"), cap = this._v("konfiguracja.tank_capacity"); if (k === undefined || !(cap > 0)) return 0; return Math.max(0, Math.min(29, Math.floor(29 * Math.floor(100 * R(k) / R(cap)) / 100)));
  }
  _fuelRes() {   // REZERWA wg RE (fuel_dots.reserve, STRONG): flaga magazyn.is_fuel_reserve ('Is fuel reserve'; raw 256 = 0 => maska 0xFF) != 0 => ikona 'E' (bm53), kg w kolorze ostrzegawczym, kropki ukryte. Bez magazyn.is_fuel_reserve w odczycie (starszy modul/kociol): poprzednia regula INFERENCE (konfiguracja.fuel_reserve > 0 i statystyki.how_much_fuel_left_in_tank <= konfiguracja.fuel_reserve)
    const f = this._v("magazyn.is_fuel_reserve"); if (f !== undefined) return (R(f) & 255) !== 0; const res = this._v("konfiguracja.fuel_reserve") ?? 0, kg = this._v("statystyki.how_much_fuel_left_in_tank"); return res > 0 && kg !== undefined && kg < res;   // MEASURED 2026-12-10: panel liczy magazyn.is_fuel_reserve = (statystyki.how_much_fuel_left_in_tank < konfiguracja.fuel_reserve), scisle
  }
  _navHtml(cur) {   // dolna belka = belka oryginalu (Home, classic _home): 7 pol menu | paliwo (kg) | palnik | CO1 | CO2 | CWU | zasilanie; LED wg home_indicators.json (RE); pola nieskonfigurowane (CO wg konfiguracja.heating_configuration, CWU wg konfiguracja.hot_water_configuration) puste i nieaktywne
    const v = p => this._v(p), on = p => (v(p) ?? 0) !== 0, co = this._coCount(), cwu = this._cwuOn(), st = R(v("palnik.state") ?? 0), ic = n => `<i class="ic2" style="--m:url(${this._bm(n)})"></i>`;
    const here = cur === "MENU" ? "menu" : cur.startsWith("SCR:") || cur.startsWith("LIST:") || cur.startsWith("PROGRAM:") ? cur.split(":")[1] : "";
    const slot = (k, inner, led, off) => `<div class="bs${off ? " off" : ""}${here === k ? " act" : ""}" ${off ? "" : `data-a="bar" data-k="${k}"`}>${led === undefined ? "" : `<i class="bl${led ? " on" : ""}"></i>`}${inner}</div>`;
    const kg = v("statystyki.how_much_fuel_left_in_tank"), low = this._fuelRes(), lv = low ? 0 : this._fuelPx() / 29;   // kropki i rezerwa wg RE (patrz _fuelPx / _fuelRes)
    const fuel = `<div class="fw">${low ? "" : `<i style="--m:url(${this._bm(51)});background:var(--tx2);-webkit-mask:var(--m) center/contain no-repeat;mask:var(--m) center/contain no-repeat"></i>`}<i style="--m:url(${this._bm(52)});background:var(--acc);-webkit-mask:var(--m) center/contain no-repeat;mask:var(--m) center/contain no-repeat;clip-path:inset(${((1 - lv) * 100).toFixed(2)}% 0 0 0)"></i>${low ? `<i style="--m:url(${this._bm(53)});background:var(--warn);-webkit-mask:var(--m) center/contain no-repeat;mask:var(--m) center/contain no-repeat"></i>` : ""}</div><span class="kg" style="${low ? "color:var(--warn)" : ""}">${kg === undefined ? "" : R(kg) + "kg"}</span>`;
    const lock = v("palnik.external_permission") === 0 ? `<i class="ic2" style="--m:url(${this._bm(72)});position:absolute;right:12px;top:5px;width:8px;height:12px;margin:0;background:var(--bad)"></i>` : "";
    return `<div class="nav g">${slot("menu", ic(77))}${slot("fuel", fuel)}${slot("palnik", ic(43) + lock, st !== 0 && st !== 9 && st !== 10)}${slot("co1", ic(144), co >= 1 && on("co1.program"), co < 1)}${slot("co2", ic(146), co >= 2 && on("co2.program"), co < 2)}${slot("cwu", ic(174), cwu && on("cwu.program") && on("kociol.on_off"), !cwu)}${slot("power", ic(115), on("kociol.on_off"))}</div>`;
  }
  _viewHtml(cur) {
    const [k, a] = cur.split(":"); let body = "";
    if (k === "HOME") return this._hdHtml(null) + this._homeHtml() + this._navHtml(cur);
    if (k === "MENU") body = this._menuHtml(); else if (k === "SCR") return this._scrHtml(a, cur); else if (k === "LIST") body = this._listHtml(cur); else if (k === "CFG") body = this._listHtml(cur); else if (k === "PROGRAM") body = this._progHtml(a);
    else if (k === "TEST") body = this._testHtml(); else if (k === "STAT") body = this._listHtml(cur); else if (k === "NET") body = this._netHtml(); else if (k === "INET") body = this._inetHtml(); else if (k === "INFO") body = this._infoHtml(); else if (k === "ALM") body = this._almHtml();
    const T = { MENU: "Menu", CFG: "Konfiguracja", PROGRAM: "Program", TEST: "Test wyjść", STAT: "Statystyki", NET: "Sieć", INET: "Internet", INFO: "Informacje", ALM: "Historia alarmów", LIST: "Nastawy" };
    let title = T[k] || "", sub = ""; if (k === "LIST") { const A = this._d.A.screens[a]; sub = A ? this._coTitle(a) : ""; } if (k === "PROGRAM") { const sc = this._d.A.schedules.circuits.find(c => c.id === a); sub = sc ? sc.title : ""; }
    return this._hdHtml(title, sub) + body + this._navHtml(cur);
  }
  _coTitle(id) { const A = this._d.A.screens[id]; if (!A) return id; if (/^co\d$/.test(id)) { const n = +id.slice(2); return this._coCount() <= 1 ? "Ogrzewanie" : "Ogrzewanie - obwód " + n; } return A.t; }
  /* ---------- Pulpit ---------- */
  _homeHtml() {
    const A = this._d.A, v = p => this._v(p), on = p => (v(p) ?? 0) !== 0, st = R(v("palnik.state") ?? 0), prog = R(v("kociol.program") ?? 2), r4 = v("kociol.set_result_temp"), r3 = v("kociol.set_manual_temp"), setv = r4 !== undefined && r4 >= 60 ? r4 : r3;
    const bt = R(v("kociol.image_selector") ?? 3), img = A.boiler_images[String(bt)] || 12, run = st !== 0 && st !== 9 && st !== 10;
    const bar = A.screens.palnik.bar.map(b => this._barItem(b, "palnik", true)).join("");
    const boiler = `<div class="tile g${run ? " on" : ""}" data-a="go" data-s="SCR:kociol" style="left:8px;top:48px;width:236px;height:178px">
      <img class="a" src="${this._bm(img)}" style="left:10px;top:12px;max-width:90px;max-height:112px;pointer-events:none" alt="">
      <div class="a" style="right:10px;top:9px"><div class="pill" data-a="mode" data-id="kociol">${setv === undefined ? "…" : R(setv)}<b>${KMODE[prog] || "…"}</b></div></div>
      <div class="a big" style="left:108px;top:40px">${fx(v("kociol.temp"))}<small>°C</small></div>
      <div class="a stt${st === 10 ? " bad" : ""}" style="left:108px;top:92px"><span class="dot${run ? " ok" : st === 10 ? " bad" : ""}"></span>${esc(A.status.burner[st] || "")}</div>
      <div class="a kv" style="left:108px;top:112px">${fx(v("palnik.current_burner_power"))} kW · ${fx(v("palnik.fuel_consumption"))} kg/h</div>
      <div class="leds" style="padding:0 8px;bottom:6px">${bar}</div></div>`;
    const tiles = []; const set = (x) => x === undefined ? "…" : fx(x);
    // Kafle obwodow (decyzja wlasciciela 2026-12-22): podswietlenie = pompa obwodu FAKTYCZNIE pracuje (co1.pump_state.. / cwu.pump_state / solary.pump_state), nie wlaczony tryb; podpis = stan z kotla (co1.status..; CWU nie ma stanu, wiec Grzanie/tryb), w rogu zadana. Classic i dolny pasek zostaja 1:1 z panelem (wg trybu)
    const goal = x => x === undefined ? "" : "→ " + fx(x, 0) + "°", mode = x => x === undefined ? "…" : CMODE[R(x)] || "…";
    for (let i = 1; i <= this._coCount(); i++) { const pm = v(inst("co1.program", i)), st = v(inst("co1.status", i)), off = pm === 0;
      tiles.push({ s: "SCR:co" + i, n: this._coCount() <= 1 ? "CO" : "CO " + i, g: "co", val: fx(v(inst("co1.temp_measured", i))), u: "°C", sub: off ? "Wyłączony" : (st !== undefined && A.status.ch[R(st)]) || mode(pm), q: off ? "" : goal(v(inst("co1.needed_temp", i))), m: 1, on: on(inst("co1.pump_state", i)) }); }
    if (this._cwuOn()) { const pump = on("cwu.pump_state"); tiles.push({ s: "SCR:cwu", n: "CWU", g: "cwu", val: fx(v("cwu.measured_temperature")), u: "°C", sub: v("cwu.program") === 0 ? "Wyłączona" : pump ? "Grzanie" : mode(v("cwu.program")), q: v("cwu.program") === 0 ? "" : goal(v("cwu.result_temperature")), m: 1, on: pump }); }
    const kg = v("statystyki.how_much_fuel_left_in_tank"), res = v("konfiguracja.fuel_reserve") ?? 0, cap = v("konfiguracja.tank_capacity"); tiles.push({ a: "fuel", n: "Paliwo", g: "fuel", val: fx(kg), u: "kg", sub: "≈ " + fx(cap, 1) + " kg", warn: this._fuelRes(), m: 1 });
    if ((this._cfgVal("konfiguracja.buffer_configuration") ?? 0) !== 0) tiles.push({ s: "SCR:bufor", n: "Bufor", g: "buf", val: fx(v("bufor.top_measured_temperature")), u: "°C", sub: fx(v("bufor.bottom_measured_temperature")) + " °C", m: 1 });
    if ((this._cfgVal("konfiguracja.solar_configuration") ?? 0) !== 0) tiles.push({ s: "SCR:solary", n: "Solary", g: "sun", val: fx(v("solary.temperature_1")), u: "°C", sub: fx(v("solary.power"), 0) + " W", m: 1, on: on("solary.pump_state") });
    if ((this._cfgVal("konfiguracja.is_this_device_cascade_master") ?? 0) !== 0) tiles.push({ s: "SCR:kaskada", n: "Kaskada", g: "stack", val: fx(v("kociol.temp")), u: "°C", sub: "stopień " + fx(v("kaskada.current_power_level"), 0), m: 1 });
    if ((this._cfgVal("konfiguracja.additional_fuel_storage") ?? 0) !== 0) tiles.push({ s: "SCR:magazyn", n: "Magazyn", g: "box", val: "", u: "", sub: "dod. magazyn paliwa", m: 1 });
    const grid = tiles.map(t => `<div class="mt g${t.on ? " on" : ""}" ${t.a ? `data-a="${t.a}"` : `data-a="go" data-s="${t.s}"`} style="height:55px"><svg class="ic" viewBox="0 0 24 24">${GL[t.g]}</svg><div class="n">${t.n}</div>${t.q ? `<div class="q">${t.q}</div>` : ""}<div class="v">${t.val}${t.u ? `<small>${t.u}</small>` : ""}</div><div class="s${t.m ? " m" : ""}${t.warn ? " w" : ""}">${t.sub}</div></div>`).join("");
    return boiler + `<div class="sc" style="left:252px;top:48px;width:220px;height:178px"><div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;padding:0 0 4px">${grid}</div></div>`;
  }
  _barItem(b, id, home) {   // wskaznik LED (klatki z panelu jako maska, kolor akcentu / przygaszony)
    const v = p => this._v(p), on = p => (v(p) ?? 0) !== 0, lb = (b.l || "").split(" ")[0];
    if (b.k === "pump") { if (id.startsWith("co") && v(inst("co1.room_temp_sensor_type", +id.slice(2))) === 5) return ""; return this._led([138, 139, 140, 141, 142, 143], on(b.p), 75, lb); }
    if (b.k === "mixer") { const m = R(v(b.p) ?? 0); if (m !== 1 && m !== 2) return ""; return this._led([105], true, 1e9, "Mieszacz", `<span class="ar">${m === 1 ? "◀" : "▶"}</span>`); }   // mieszacz widoczny tylko dla typu 1/2; strzalka wg bm 106/107
    if (b.k === "grate") return this._led([59, 59], true, 625, home ? "" : "Ruszt", `<i class="ar2" style="--m:url(${this._bm(R(v(b.p) ?? 0) === 2 ? 109 : 108)});--c:${R(v(b.p) ?? 0) === 2 ? "#c80028" : "#00a0c8"}"></i>`);   // ruszt i strzalki: w oryginale zawsze widoczne (vis=1 w kazdym stanie); strzalki 109 przy palnik.grate_move_indicator==2 (INFERENCE)
    if (b.k === "sens" || b.k === "sens2") { const r = this._rules("magazyn").filter(x => x.it.k === "img" && x.show && x.it.x === (b.k === "sens" ? 170 : 370)); if (!r.length) return ""; return this._led([30], r[0].bm === 30, 1e9, b.k === "sens" ? "Poziom" : "Rezerwa"); }   // czujniki Magazynu: bm29/30 wg regul (INFERENCE magazyn.level_sens_state: 0->29, 1->30)
    let label = home ? "" : lb; if (b.n && on(b.p)) { if (b.hm) { /* czas do czyszczenia pokazuje regula zapalarki */ label = ""; } else label = fx(v(b.n), b.nd ? 1 : 0); }
    if (b.hm) { const e = this._ruleLine(id, "145,200"); label = e || ""; }
    return this._led(b.fr, on(b.p), b.fr.length === 2 ? 350 : b.fr[0] === 8 ? 150 : b.fr[0] === 65 ? 450 : 350, label);
  }
  _kvt(tid, val) { const T = (this._d.LAY.texts[tid] || {}).pl || ""; return `<div class="kv">${esc(T.split("=")[0])}: <b>${esc(val)}</b></div>`; }
  _bars(id) {   // wskazniki ekranu wg RE/classic (nic ponad oryginal): CWU tylko pompa cwu.pump_state; Magazyn: silniki + czujniki (reguly)
    const d = (this._d.A.screens[id].bar || []).slice(); if (id === "cwu") return d.filter(b => b.p !== "cwu.circular_pump_state"); if (id === "magazyn") return d.concat([{ k: "sens" }, { k: "sens2" }]); return d;
  }
  _screenPids(id) {
    const RS = this._d.RU && this._d.RU.screens[ID2NODE[id]], base = { solary: ["solary.power", "solary.temperature_2", "solary.temperature_3", "solary.temperature_1", "solary.status"], co1: [], palnik: ["palnik.pause_blower_power_on_wood"], bufor: [], cwu: ["cwu.pump_state"], kociol: ["konfiguracja.energy_meter_type"] }[id] || [];
    return (RS ? RS.pids : []).concat(base);
  }
  /* ---------- widgety warunkowe wg rules.json ---------- */
  _rules(id) {   // ocena regul ekranu (www/rules.json, generator tools/gen_card_rules.py): widocznosc, tekst, bitmapa; port logiki karty classic (_ruleLayer)
    // RE 2026-12-08 (docs/DANE_MODEL_ZMIANY_2026-12-08.md pkt 2): klauzule vl, l; zrodla tekstu ver, tbl(+by+color), date, sw, calc, nodata; pole layoutu skip (id: klucz zestawu regul, np. "bufor" albo wprost wezel "INFO")
    const node = ID2NODE[id] || id, RS = this._d.RU && this._d.RU.screens[node], items = (this._d.LAY.screens[node] || []); if (!RS) return []; const LAY = this._d.LAY, Wd = RS.w, rv = p => { const v = this._live[p]; return v !== undefined ? v : this._read[p]; };
    const OPS2 = { "==": (a, b) => a === b, "!=": (a, b) => a !== b, ">=": (a, b) => a >= b, "<=": (a, b) => a <= b, ">": (a, b) => a > b, "<": (a, b) => a < b }, lat = (this._lat = this._lat || {});
    const rawv = (p, div) => { const l = this._live[p]; if (l !== undefined) return R(l * (div || 1)); const v = this._read[p]; return v === undefined ? undefined : R(v * (div || 1)); };   // "surowa" wartosc RE (20022 = brak danych): wartosci po nazwach sa przeliczone, wiec x div
    const hms = t => { t = ((R(t) % 65536) + 65536) % 65536; const z = n => String(n).padStart(2, "0"); return z(Math.floor(t / 3600)) + ":" + z(Math.floor(t / 60) % 60) + ":" + z(t % 60); };
    const nd = s => { if (!s.nodata || !s.p) return false; const v = rawv(s.p, s.nodata.div); return v !== undefined && s.nodata.raw.includes(v); };
    const calc = c => {   // MEASURED (RE 2026-12-08, 24 punkty): "%" bufora = floor(clamp(100*avg((T-lo)/(hi-lo)),0,100)); T w degC, lo = bufor.minimal_pump_temperature, hi = bufor.bottom_set_temperature; brak T/lo/hi (lub czujnik 20022 = brak danych: INFERENCE) -> wartosc PID bufor.internal_energy
      if (c.op !== "buffer_energy") return undefined; const T = c.ps.map(p => { const l = this._live[p]; if (l !== undefined) return +l; const v = this._read[p]; return v === undefined ? undefined : +v; }), lo = rv(c.lo), hi = rv(c.hi);
      if (T.some(t => t === undefined || t >= 2000) || lo === undefined || hi === undefined || !(hi > lo)) return undefined; return String(Math.floor(Math.min(100, Math.max(0, 100 * T.reduce((a, t) => a + (t - lo) / (hi - lo), 0) / T.length)) + 1e-9)); };
    const colorOf = s => { if (nd(s)) return s.nodata.color; if (s.color) { const v = rv(s.color.sel); const k = v === undefined ? undefined : String(R(v)); return k !== undefined && s.color.c && s.color.c[k] ? s.color.c[k] : s.color.def || ""; } return ""; };
    const fmt = s => {
      if (s.lit !== undefined) return s.lit;
      if (s.ver) { const v = rv(s.ver); if (v === undefined) return undefined; return (v >= 2100 ? Math.floor(v / 1000) + "." + String(R(v) % 1000).padStart(3, "0") : Math.floor(v / 100) + "." + String(R(v) % 100).padStart(2, "0")) + (s.sfx || ""); }   // STRONG+MEASURED: v<2100 %d.%d%d, v>=2100 %d.%d%d%d
      if (s.tbl) { const bv = rv(s.by), t = (this._d.RU.tables || {})[s.tbl]; return bv === undefined || !t ? undefined : t[String(R(bv))]; }   // MEASURED: nazwa z tabeli 23 wg system.parameters_set_number; numer spoza tabeli = brak linii
      if (s.date) { const v = rv(s.date); if (v === undefined) return undefined; const d = new Date(R(v) * 1000); return d.getUTCDate() + "." + (d.getUTCMonth() + 1) + "." + d.getUTCFullYear(); }   // MEASURED+STRONG: Unix UTC -> d.m.rrrr bez zer wiodacych
      if (s.sw) { const a = rv(s.sw[0]), b = rv(s.sw[1]); return a === undefined || b === undefined ? undefined : (s.pfx || "") + R(a) + "." + R(b); }
      if (s.p && nd(s)) return s.nodata.txt;   // MEASURED/STRONG: brak danych slave (20022) = "---"; miganie 500 ms = INFERENCE
      if (s.p && s.calc) { const cv = calc(s.calc); if (cv !== undefined) return cv + (s.u || ""); }
      if (s.p) { let v = rv(s.p); if (v === undefined) return undefined; if (s.dc && v >= 100) v /= 10; return (+v).toFixed(s.d) + (s.u || ""); }
      if (s.sel) { const v = rv(s.sel); if (v === undefined) return undefined; const k = String(R(v)); if (s.c[k]) return fmt(s.c[k]); if (s.auto && k === "2") { const m = this._sched[id]; return m === undefined ? undefined : fmt(s.auto[(m >> new Date().getHours()) & 1 ? 0 : 1]); } return undefined; }
      if (s.nm) { const vs = s.nm.map(rv); if (vs[0] === undefined) return undefined; let r = ""; for (const v of vs) { if (v === undefined) break; let end = false; for (const sh of [24, 16, 8, 0]) { const b = (v >>> sh) & 255; if (!b) { end = true; break; } r += String.fromCharCode(b); } if (end) break; } return r; }
      if (s.hm) { const v = rv(s.hm); return v === undefined ? undefined : Math.floor(R(v) / 60) + ":" + String(R(v) % 60).padStart(2, "0"); }
      if (s.hms) { const [pa, mul, pb, pc, pd] = s.hms, x = rv(pb), y = rv(pd); if (x) return rv(pa) === undefined ? undefined : hms(rv(pa) * mul - x); if (y) return rv(pc) === undefined ? undefined : hms(rv(pc) - y); return undefined; }
      return undefined;
    };
    const vis = wid => { const e = Wd[wid]; let res = []; for (const c of e.c) {
        if (c.t === "v") { const v = rv(c.p); if (v === undefined) continue; const k = String(R(v)); if (k in c.m) res.push(!!c.m[k]); else if (c.g !== undefined && R(v) !== 0) res.push(!!c.g); }
        else if (c.t === "v2") { const rs = c.a.map(([p, op, val]) => { const v = rv(p); return v === undefined ? undefined : OPS2[op](R(v), val); }); if (c.any) { if (rs.some(r => r === true)) res.push(true); else if (!rs.includes(undefined)) res.push(false); } else if (!rs.includes(undefined)) res.push(rs.every(Boolean)); }
        else if (c.t === "l") res.push(this.level >= (c.min || 0));   // MEASURED: "%" i "N degC" bufora tylko przy poziomie PIN >= 1
        else if (c.t === "vl") { const key = node + "|" + wid + "|" + c.p; if (lat[key] === undefined) { const v = rawv(c.p, c.div); if (v !== undefined) lat[key] = !(c.not || []).includes(v); } res.push(lat[key] === true); } }   // MEASURED: T1-T3 widoczne, gdy wartosc != 20022 w chwili wejscia na ekran; zatrzask do opuszczenia ekranu, brak wartosci = ukryty
      let r = res.length ? res.every(Boolean) : e.d === 1; if (e.g && Wd[e.g]) r = r && vis(e.g); return r; };
    const text = wid => { const c = Wd[wid].c.find(c => c.t === "x"); return c ? fmt(c.s) : undefined; };
    const out = []; items.forEach(it => { const e = Wd[it.id]; if (!e || it.skip) return; let show = vis(it.id), bm = it.bm, txt = null, col = "", ndf = false, feBm = null, chPx = null;
      for (const c of e.c) { if (c.t === "b") { const v = rv(c.p); bm = v !== undefined && String(R(v)) in c.m ? c.m[String(R(v))] : it.bm; } else if (c.t === "f") { const v = rv(c.p); if (!(v !== undefined && R(v) !== 0)) show = false; }
        else if (c.t === "bq") { const w = c.when, wv = w ? rv(w[0]) : 0, v = rv(c.p); if (v !== undefined && wv !== undefined && (!w || OPS2[w[1]](R(wv), w[2]))) { const r = c.r.find(([a, b]) => (a === null || R(v) >= a) && (b === null || R(v) <= b)); if (r) bm = r[2]; } }   // STRONG+MEASURED: bitmapa wg przedzialow wartosci (WiFi system.wifi_signal_strength)
        else if (c.t === "fe") { const v = rv(c.p); if (v !== undefined && R(v) === c.eq) feBm = c.i[Math.floor(Date.now() / c.per) % c.i.length]; }   // animacja klatek, nadrzedna wobec bq (tempo INFERENCE)
        else if (c.t === "ch") { const n = rv(c.num), d = rv(c.den); if (n !== undefined && d !== undefined) chPx = d > 0 ? Math.min(c.max, Math.floor(c.max * Math.floor(100 * n / d) / 100)) : 0; } }   // MEASURED+STRONG: px = floor(max*floor(100*num/den)/100), odslanianie od dolu
      if (feBm !== null) bm = feBm;
      if (it.k === "txt") { const cx = e.c.find(c => c.t === "x"), T = LAY.texts[it.tid]; let t = cx ? fmt(cx.s) : undefined; if (t === undefined || !T) show = false; else { ndf = nd(cx.s); if (cx.s.u && T.pl && T.pl.includes("\x02" + cx.s.u) && t.endsWith(cx.s.u) && !ndf) t = t.slice(0, -cx.s.u.length); txt = (T.pl || "\x02").replace("\x02", t); col = colorOf(cx.s); } }   // jednostka z regul nie dubluje jednostki z szablonu tekstu (np. tid 451)
      out.push({ it, show, bm, txt, col, nd: ndf, chPx, key: it.x + "," + it.y, tpl: it.k === "txt" && LAY.texts[it.tid] ? LAY.texts[it.tid].pl || "" : "" }); });
    return out;
  }
  _ruleLine(id, key) { const r = this._rules(id).find(x => x.key === key && x.show && x.txt !== null); return r ? r.txt : ""; }
  _kvLines(id) {   // wiersze tekstowe (etykieta, wartosc) z regul ekranu
    const out = [], v = p => this._v(p); const L = (l, val) => out.push(`<div class="kv">${esc(l)}: <b>${esc(val)}</b></div>`);
    this._rules(id).slice().sort((a, b) => a.it.y - b.it.y || a.it.x - b.it.x).forEach(r => {
      if (r.it.k === "txt") { if (!r.show || r.txt === null) return; const lab = POS_LABEL[r.key]; if (r.key === "145,200" || r.key === "23,80" || (id.startsWith("co") && r.key === "138,45")) return; if (id === "kaskada" || id === "magazyn") return; if (r.tpl.includes("=")) { const q = r.txt.split("="); out.push(`<div class="kv">${esc(q[0])}: <b>${esc(q.slice(1).join("="))}</b></div>`); } else if (lab) L(lab, r.txt); }
      else if (r.show && (r.bm === 177 || r.bm === 178) && id.startsWith("co")) L("Styk", r.bm === 177 ? "zwarty" : "rozwarty");
    });
    return out;
  }
  _schedHtml(id, today) {
    const m = this._sched[id]; return `<div class="sch" data-a="go" data-s="PROGRAM:${id}">${Array.from({ length: 24 }, (_, h) => `<i class="${m !== undefined && (m >> h) & 1 ? "on" : ""}"></i>`).join("")}</div>`;
  }
  _schedLoad(id) {
    const sc = this._d.A.schedules.circuits.find(c => c.id === id); if (!sc || !this._hass) return; const key = ["Nd", "Pn", "Wt", "Sr", "Cz", "Pt", "Sb"][new Date().getDay()], pid = sc.pids[key], hr = new Date().getHours();
    if (this._sched[id] !== undefined && this._schedAt === hr) return; this._schedAt = hr;
    this._ws({ type: "pelletcan/read", keys: [pid] }).then(v => { if (v[pid] !== undefined) { this._sched[id] = R(v[pid]); this._build(false); } }).catch(() => {});
  }
  /* ---------- ekran podrzedny: glowny kafel ---------- */
  _scrHtml(id, cur) {
    const A = this._d.A, def = A.screens[id], v = p => this._v(p), on = p => (v(p) ?? 0) !== 0, co = /^co\d$/.test(id), n = co ? +id.slice(2) : 0;
    const modePid = id === "kociol" ? "kociol.program" : def.mode, prog = modePid ? R(v(modePid) ?? -1) : null;
    let art = "", status = "", statusCls = "", big = "", pillHtml = "", lines = [], bars = this._bars(id);
    const stN = R(v("palnik.state") ?? 0), burnerTxt = A.status.burner[stN] || "";
    const artImg = (src, mw, mh) => `<img class="a" src="${src}" style="left:8px;top:8px;width:140px;height:128px;object-fit:contain;pointer-events:none" alt="">`;
    let title = this._coTitle(id);
    if (id === "kociol") { art = artImg(this._bm(A.boiler_images[String(R(v("kociol.image_selector") ?? 3))] || 12)); big = fx(v("kociol.temp")); }   // Kociol: w oryginale brak napisu statusu (status palnika tylko na Pulpicie i w Palniku)
    else if (id === "palnik") { art = artImg(BASE + "img/panel_burner.png") + (v("palnik.pause_blower_power_on_wood") !== undefined ? `<div class="a kv" style="left:14px;top:112px;font-weight:600">F${Math.max(1, Math.floor(v("palnik.pause_blower_power_on_wood") / 10))}</div>` : ""); status = burnerTxt; statusCls = stN === 10 ? "bad" : ""; }
    else if (co) { art = artImg(BASE + "img/panel_radiator.png"); const bg = this._rules(id).find(x => x.key === "23,80"); big = bg && bg.show && bg.txt !== null ? bg.txt : ""; const nm = this._ruleLine(id, "138,45"); if (nm) title = nm; }
    else if (id === "cwu") { art = artImg(BASE + "img/panel_tank_cwu.png"); big = fx(v("cwu.measured_temperature")); }
    else if (id === "bufor") art = artImg(BASE + "img/panel_tank_buffer.png");
    else if (id === "solary") { art = artImg(BASE + "img/panel_solar.png"); big = fx(v("solary.temperature_1")); const sv = v("solary.status"); status = sv === undefined ? "" : A.status.solar[R(sv)] || ""; }
    else if (id === "magazyn") art = `<img class="a" src="${BASE}img/panel_warehouse.png" style="left:8px;top:20px;width:150px;object-fit:contain;border-radius:8px;pointer-events:none" alt="">`;
    // pill: nastawa + tryb
    if (id === "kociol") { const r4 = v("kociol.set_result_temp"), r3 = v("kociol.set_manual_temp"), sv = r4 !== undefined && r4 >= 60 ? r4 : r3; pillHtml = `<div class="pill" data-a="mode" data-id="kociol">${sv === undefined ? "…" : R(sv)} °C<b>${KMODE[prog] || "…"}</b></div>`; }
    else if (modePid) { const sv = def.pill ? v(def.pill) : undefined; pillHtml = `<div class="pill" data-a="mode" data-id="${id}">${id === "cwu" ? fx(sv, 0) + " °C" : ""}<b>${CMODE[prog] || "…"}</b></div>`; }   // CO: w oryginale sama ikona trybu (bez liczby); CWU: liczba cwu.result_temperature + ikona
    // wiersze
    if (id === "kociol") { if (on("konfiguracja.return_to_boiler_temperature_sensor") && v("kociol.return_temp") !== undefined) lines.push(this._kvt(341, fx(v("kociol.return_temp")))); if (on("konfiguracja.pressure_sensor") && v("kociol.pressure") !== undefined) lines.push(this._kvt(339, fx(v("kociol.pressure"), 0))); if (v("konfiguracja.energy_meter_type") && v("statystyki.total_energy_produced") !== undefined) lines.push(this._kvt(340, fx(v("statystyki.total_energy_produced"), 0))); }   // etykiety i warunki jak classic (tid 341/339/340); Energia (340) widoczna wg typu licznika konfiguracja.energy_meter_type != 0 (MEASURED w emulatorze 2026-12-09: konfiguracja.energy_meter_type=2 i statystyki.total_energy_produced=0 -> "=0" widoczne; konfiguracja.energy_meter_type=0 i statystyki.total_energy_produced=12345 -> ukryte)
    else if (id === "palnik") [[345, "palnik.fuel_consumption", 1], [343, "palnik.current_burner_power", 1], [344, "palnik.power", 0], [336, "palnik.brightness", 0], [338, "palnik.feeder_temperature", 0]].forEach(([t, p, d]) => lines.push(this._kvt(t, fx(v(p), d))));
    else if (id === "solary") [["Temp. 2", "solary.temperature_2", 1, "°C"], ["Temp. 3", "solary.temperature_3", 1, "°C"], ["Moc", "solary.power", 0, "W"]].forEach(([l, p, d, u]) => lines.push(`<div class="kv">${l}: <b>${fx(v(p), d)} ${u}</b></div>`));
    lines = lines.concat(this._kvLines(id));
    if (id === "kaskada") return this._hdHtml(title, null) + this._cascHtml(id) + this._navHtml(cur);
    const sch = (def.sched && A.schedules.circuits.find(c => c.id === def.sched)) ? this._schedHtml(id) : "";
    const barHtml = bars.map(b => this._barItem(b, id, false)).join("");
    const gear = `<div class="a btn g clk" data-a="go" data-s="LIST:${id}" style="right:12px;bottom:10px">${svg("gear")}Nastawy</div>`;
    let right = "";
    if (id === "bufor") right = `<div class="a" style="left:162px;top:10px"><div class="kv">Góra</div><div class="big m">${fx(v("bufor.top_measured_temperature"))}<small>°C</small></div></div><div class="a" style="left:300px;top:10px"><div class="kv">Dół</div><div class="big m">${fx(v("bufor.bottom_measured_temperature"))}<small>°C</small></div></div><div class="a" style="left:162px;top:84px;display:grid;grid-auto-flow:column;grid-template-rows:repeat(4,auto);column-gap:22px;row-gap:1px">${lines.join("")}</div>`;
    else if (id === "palnik") right = `<div class="a stt${statusCls === "bad" ? " bad" : ""}" style="left:162px;top:8px;font-size:22px;font-weight:300;line-height:26px"><span class="dot${stN !== 0 && stN !== 9 && stN !== 10 ? " ok" : stN === 10 ? " bad" : ""}"></span>${esc(burnerTxt)}</div><div class="a" style="left:162px;top:42px;display:grid;grid-auto-flow:column;grid-template-rows:repeat(4,auto);column-gap:22px;row-gap:2px;font-size:12px">${lines.join("")}</div>`;
    else if (id === "magazyn") right = "";
    else right = `${status ? `<div class="a stt ${statusCls}" style="left:162px;top:8px"><span class="dot${statusCls === "ok" ? " ok" : statusCls === "bad" ? " bad" : ""}"></span>${esc(status)}</div>` : ""}${big ? `<div class="a big" style="left:162px;top:${status ? 24 : 14}px">${big}<small>°C</small></div>` : ""}<div class="a" style="left:162px;top:80px;display:flex;align-items:center;gap:8px">${pillHtml}${sch}</div><div class="a" style="left:162px;top:108px;display:grid;grid-template-columns:repeat(2,auto);column-gap:18px;row-gap:1px">${lines.join("")}</div>`;
    if (id === "palnik" || id === "bufor" || id === "magazyn") { /* bez pill */ }
    return this._hdHtml(title, null) + `<div class="tile g a" style="left:8px;top:48px;width:464px;height:178px;cursor:default">${art}${right}<div class="leds" style="right:120px">${barHtml}</div>${gear}</div>` + this._navHtml(cur);
  }
  _magSensors() {
    const r = this._rules("magazyn"), lvl = r.filter(x => x.it.k === "img" && x.show && x.it.x === 170), res = r.filter(x => x.it.k === "img" && x.show && x.it.x === 370);
    const sl = lvl.length ? lvl[0].bm === 30 : undefined, sr = res.length ? res[0].bm === 30 : undefined;
    return `<div class="a" style="left:176px;top:84px;display:flex;flex-direction:column;gap:3px"><div class="kv">Czujnik poziomu: <b>${sl === undefined ? "…" : sl ? "1" : "0"}</b></div><div class="kv">Czujnik rezerwy: <b>${sr === undefined ? "…" : sr ? "1" : "0"}</b></div></div>`;
  }
  _cascHtml(id) {
    const r = this._rules(id), mods = [[50, "MASTER"], [150, "SLAVE 1"], [250, "SLAVE 2"], [350, "SLAVE 3"]], cards = [];
    mods.forEach(([x0, nm]) => { const it = r.filter(e => e.it.k === "txt" && e.it.x >= x0 && e.it.x < x0 + 40); const get = y => it.find(e => e.it.y === y); const name = get(180); if (!name || !name.show) return; const t = get(100), s = get(90), nn = get(150);
      cards.push(`<div class="g" style="padding:8px 10px;text-align:center"><div class="kv" style="font-weight:600;color:var(--tx)">${esc(name.txt)}</div><div class="big m" style="font-size:26px;line-height:32px">${t && t.show && t.nd ? `<span class="nd" style="color:${esc(t.col)}">${esc(t.txt)}</span>` : (t && t.show ? esc((t.txt || "").replace("°", "")) : "…") + "<small>°C</small>"}</div><div class="kv">zadana: <b>${s && s.show ? esc(s.txt) + "C" : "…"}</b></div><div class="kv">ID: <b>${nn && nn.show ? esc(nn.txt) : "…"}</b></div></div>`); });
    const lines = r.filter(e => e.it.k === "txt" && e.show && e.it.y === 195 && e.txt).map(e => `<div class="kv"><b>${esc(e.txt)}</b></div>`).join("");
    return `<div class="a" style="left:8px;top:48px;width:464px;height:122px;display:grid;grid-template-columns:repeat(${Math.max(1, cards.length)},1fr);gap:6px">${cards.join("") || '<div class="ph">Brak modułów kaskady</div>'}</div><div class="tile g a" style="left:8px;top:176px;width:464px;height:50px;cursor:default;display:flex;align-items:center;justify-content:space-between;padding:0 14px"><div style="display:flex;gap:16px">${lines || '<div class="kv">…</div>'}</div><div class="btn g clk" data-a="go" data-s="LIST:kaskada">${svg("gear")}Nastawy</div></div>`;
  }
  /* ---------- Menu ---------- */
  _pol(t) { return ({ "Kociol": "Kocioł", "Ciepla woda": "Ciepła woda użytkowa", "Historia alarmow": "Historia alarmów", "Informacje o programie": "Informacje o programie", "Jezyk (Language)": "Język", "Alarm dzwiekowy (przelacznik)": "Alarm dźwiękowy", "Test wyjsc": "Test wyjść", "Siec": "Sieć", "Ogrzewanie 1": "Ogrzewanie obwód 1", "Ogrzewanie 2": "Ogrzewanie obwód 2", "Ogrzewanie 3": "Ogrzewanie obwód 3", "Ogrzewanie 4": "Ogrzewanie obwód 4", "Dodatkowy magazyn paliwa": "Dodatkowy magazyn paliwa" })[t] || t; }   // etykiety jak classic (_pol)
  _menuHtml() {
    const M = this._d.M, rv = p => this._v(p); const rows = this._menuRows = M.menu_rows.filter(r => this._visible(r) && !(this.mirror && r.target === "DLG_PIN"));   // LUSTRO: bez wiersza PIN
    const items = rows.map((r, i) => { const lg = r.row === 15, sw = r.row === 16, lv = rv("system.language"); let val = "";
      if (lg) val = lv === undefined ? "…" : LANGS[R(lv)] || String(R(lv)); else if (sw) val = `<span class="sw${rv("system.sound_alarm_activation") ? " on" : ""}"></span>`; else if (r.target === "DLG_PIN") val = this.level > 0 ? "poz. " + this.level : "";
      const g = lg ? "globe" : sw ? "spk" : MENU_GL[r.target] || "menu";
      return `<div class="mi g clk${this.mirror && (lg || sw) ? " mro" : ""}" data-a="${this.mirror && (lg || sw) ? "noop" : "menurow"}" data-i="${i}">${svg(g)}<span>${esc(this._pol(r.title_pl))}</span>${val ? `<em class="vv" style="font-style:normal">${val}</em>` : ""}</div>`; }).join("");
    return `<div class="sc" style="left:8px;top:48px;width:464px;height:178px"><div class="mg">${items}</div></div>` + "";
  }
  async _menuRow(i) {
    const r = this._menuRows[i]; if (!r) return; if (this.mirror && (r.row === 15 || r.row === 16 || r.target === "DLG_PIN")) return;
    if (r.row === 16) { if (this._v("system.sound_alarm_activation") === undefined) { this._err(NO_READ); return; } const e = await this._write("system.sound_alarm_activation", this._v("system.sound_alarm_activation") ? 0 : 1); if (e) this._err(e); this._build(true); return; }
    if (r.row === 15) { const lv = this._v("system.language"); if (lv !== undefined) { const e = await this._write("system.language", (R(lv) + 1) % LANGS.length); if (e) this._err(e); this._build(true); } return; }
    if (r.target === "DLG_PIN") { this._pinDlg(); return; } if (r.target === "KONFIGURACJA") { this._go("CFG"); return; }
    const sn = SCREEN_BY_ROW[r.row]; if (!sn) return; const map = { ALARMY: "ALM", INFO: "INFO", TEST_WYJSC: "TEST", STATYSTYKI: "STAT", SIEC: "NET", INTERNET: "INET" };
    this._go(map[sn] || "SCR:" + NODE2ID[sn]);
  }
  _err(e) { this._modal("Błąd", `<div class="er" style="font-size:12px">${esc(e)}</div>`, [["OK", null, 1]]); }
  /* ---------- listy nastaw (grupy poziomow 0..3 wg PIN), konfiguracja, statystyki ---------- */
  _mm() { const d = this._d; return d.MM ? Promise.resolve(d.MM) : (d._mmp = d._mmp || fetch(BASE + "model.min.json").then(r => r.json()).then(j => (d.MM = j))); }
  _norm(r) {
    const sc = ((this._d.MM.pids || {})[r.pid] || [])[5] || 1; let opts = null;
    if (Array.isArray(r.options)) { opts = {}; r.options.forEach(x => { opts[x.v] = x.label; }); } else if (r.options && typeof r.options === "object") { opts = {}; Object.keys(r.options).forEach(k => { opts[+k] = r.options[k]; }); } else if (Array.isArray(r.options_dialog)) { opts = {}; r.options_dialog.slice(1).forEach((x, i) => { opts[i] = x; }); }
    const pick = r.kind === "switch" && opts && Object.values(opts).some(x => x && x !== "Wyłączone" && x !== "Włączone");   // dwie nazwane opcje (konfiguracja.main_module_type BIG/STD, konfiguracja.ch_expansion_module_type STD/MINI) = okno wyboru jak w panelu i classic; app.json nie ma pola dialog
    return { pid: r.pid, label: (r.label_pl || r.label || r.name || "").trim(), min: (r.min ?? 0) * sc, max: (r.max ?? 0) * sc, step: ((r.step > 0 ? r.step : 1) * sc), sc, kind: r.kind, dialog: pick ? "radio" : r.dialog, opts, level: r.level_min || 0 };
  }
  _listRows(cur) {
    if (!this._d.MM) return null; const [k, id] = cur.split(":");
    if (k === "CFG") return (this._d.A.config || []).filter(r => (r.level_min || 0) <= this.level).map(r => this._norm(r));
    if (k === "STAT") return (this._d.MM.lists["0x11|STATYSTYKI|inst1"] || []).filter(r => r.pid).map(r => this._norm(r));
    const key = this._d.A.screens[id].list, CR = CHART_ROWS[key] || {}, rows = []; (this._d.MM.lists[key] || []).forEach((r, i) => { const c = CR[i]; if (c) { if ((c.level || 0) <= this.level) rows.push({ pid: "", label: c.label, level: c.level || 0, chart: 1, pids: c.pids }); return; }   // wiersz-wykres (okno charakterystyki 5 punktow)
      if (!r.pid || (r.level_min || 0) > this.level || r.kind === "chart_or_special") return; const n = this._norm(r); if (r.pid === "co1.circuit_name_part1") n.text = 1; rows.push(n); });   // wiersz Nazwa CO (co1.circuit_name_part1): tekst z 3 rejestrow, nie lista opcji
    const co = key.split("|")[1] === "OGRZEWANIE" ? parseInt(key.split("|")[0], 16) : 1;   // obwody CO2..CO4: listy w modelu maja nazwy obwodu 1
    rows.forEach(r => { if (r.pid) r.pid = inst(r.pid, co); }); return rows;
  }
  _listLoad(cur) { this._mm().then(() => { if (this._cur() !== cur) return; const rows = this._listRows(cur) || []; this._poll([].concat(...rows.map(r => r.chart ? r.pids : r.text ? [r.pid, namePart(r.pid, 1), namePart(r.pid, 2)] : [r.pid])), 6); this._build(true); }); }
  _fmtRow(n, v) { if (v === undefined) return "…"; if (n.opts && n.opts[R(v)] !== undefined) return n.opts[R(v)]; if (n.kind === "switch") return v ? "Włączone" : "Wyłączone"; return n.sc < 1 || n.step < 1 ? (+v).toFixed(1) : String(R(v)); }
  _listHtml(cur) {
    const rows = this._listRows(cur), ro = cur === "STAT"; if (!rows) { this._mm().then(() => this._build(true)); return `<div class="ph">Ładowanie…</div>`; }
    this._rowsCur = rows; let html = "";
    [0, 1, 2, 3].forEach(lv => { const g = rows.map((n, i) => [n, i]).filter(([n]) => (n.level || 0) === lv && !this._rowAbsent(n)); if (!g.length) return; if (lv > 0) html += `<div class="sp">${svg("key")}poziom ${lv}</div>`;
      g.forEach(([n, i]) => { const v = this._read[n.pid] ?? this._live[n.pid], sw = n.kind === "switch" && n.pid !== CLEAR_ALARMS && !(n.opts && n.dialog === "radio"); html += `<div class="it${ro ? " ro" : ""}" ${ro ? "" : `data-a="edit" data-i="${i}"`}><span>${esc(n.label)}</span>${sw ? `<span class="sw${v ? " on" : ""}"></span>` : `<span class="vl">${esc(n.chart || n.pid === CLEAR_ALARMS ? "›" : n.text ? this._nameText(n.pid) : this._fmtRow(n, v))}</span>`}</div>`; }); });
    return `<div class="sc g" style="left:8px;top:48px;width:464px;height:178px"><div class="lst">${html || '<div class="ph" style="position:static;padding:30px">Brak pozycji</div>'}</div></div>`;
  }
  /* ---------- okna (zapis do kotla dopiero po OK; zamkniecie poza oknem = anulowanie) ---------- */
  _modal(title, body, btns) {
    this._closeDlg(); const ov = document.createElement("div"), d = document.createElement("div"); ov.className = "ov"; d.className = "dlg g";
    if (title) { const h = document.createElement("h3"); h.textContent = title; d.append(h); }
    if (typeof body === "string") d.insertAdjacentHTML("beforeend", body); else d.append(body);
    const ac = document.createElement("div"); ac.className = "ac"; (btns || []).forEach(([t, cb, pr]) => { const b = document.createElement("div"); b.className = "btn g clk" + (pr ? " pr" : ""); b.textContent = t; b.onclick = () => { if (!cb || cb() !== false) ov.remove(); }; ac.append(b); }); d.append(ac);
    ov.append(d); ov.addEventListener("click", e => { if (e.target === ov) ov.remove(); }); this._ovh.append(ov); d._close = () => ov.remove(); return d;
  }
  _editRow(n) {
    if (this.mirror) return;   // LUSTRO
    if (!n) return; if (this.level < n.level) { this._pinDlg(); return; }
    const after = () => this._build(true);
    if (n.chart) return this._chartDlg(n, after);
    if (n.text) return this._nameDlg(n, after);
    if (n.pid === CLEAR_ALARMS) { this._modal(n.label, `<div style="text-align:center;font-size:13px;margin:6px 0 10px">Skasować całą pamięć alarmów kotła? Znikną też alarmy aktywne i ich blokady.</div>`, [["Anuluj"], ["Wyczyść", () => { this._write(n.pid, 1).then(e => { if (e) this._err(e); else { this._read[n.pid] = 0; after(); } }); }, 1]]); return; }
    if (n.kind === "switch" && !(n.opts && n.dialog === "radio")) { const cur = this._read[n.pid] ?? this._live[n.pid]; if (cur === undefined) { this._err(NO_READ); return; } this._write(n.pid, cur ? 0 : 1).then(e => { if (e) this._err(e); else after(); }); return; }
    if (n.opts) return this._optDlg(n, after); return this._numDlg(n, after);
  }
  _nameText(pid) {   // nazwa obwodu CO = 3 czesci po 4 znaki (u32 big-endian) w pid, pid+4, pid+8 (co1.circuit_name_part1/co1.circuit_name_part2/co1.circuit_name_part3 + instancja); urywa sie na pierwszym NUL (MEASURED); brak odczytu czesci 1 = "…" (jak classic _nameText)
    let o = ""; for (let k = 0; k < 3; k++) { const p = namePart(pid, k), v = this._read[p] ?? this._live[p]; if (v === undefined) return k === 0 ? "…" : o; if (!v) return o; for (const sh of [24, 16, 8, 0]) { const c = (v >>> sh) & 255; if (!c) return o; o += String.fromCharCode(c); } } return o;
  }
  _kbEl(st, mem) {   // KLAWIATURA ROLKOWA panelu (RE: uzupelnienia_edytory_progi.json text_editor_widget, MEASURED + STRONG) w ukladzie modern: pole tekstu, znak biezacy, ^ v OK(dopisz) <, ABC abc 123.0 ?!&. Zestawy BEZ zawijania: ABC=A..Z, abc=a..z, '123.0'=tylko 0..9 (bez kropki), '?!&'=33 znaki od spacji (skoki po '/', '@', '`'; v nie schodzi ponizej '!'); maly OK dopisuje takze spacje, '<' kasuje, limit st.max. mem = {set, idx} zostaje miedzy otwarciami (STRONG).
    const SETS = { "ABC": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abc": "abcdefghijklmnopqrstuvwxyz", "123.0": "0123456789", "?!&": " !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~" };
    const el = document.createElement("div"); el.innerHTML = `<div class="kbf" data-f></div><div class="kbc" data-c></div><div class="kbg">${[["up", "▲"], ["dn", "▼"], ["ok", "OK"], ["bk", "◀"], ["ABC", "ABC"], ["abc", "abc"], ["123.0", "123.0"], ["?!&", "?!&"]].map(([k, t]) => `<div class="btn g clk" data-k="${k}">${t}</div>`).join("")}</div>`;
    const f = el.querySelector("[data-f]"), c = el.querySelector("[data-c]"), ch = () => SETS[mem.set][mem.idx] || "", paint = () => { f.textContent = st.s + "\u200b"; c.textContent = ch() === " " ? "␣" : ch(); }; paint();
    el.addEventListener("click", e => { const b = e.target.closest("[data-k]"); if (!b) return; const k = b.dataset.k, L = SETS[mem.set].length;
      if (k === "up") mem.idx = Math.min(L - 1, mem.idx + 1); else if (k === "dn") mem.idx = Math.max(mem.set === "?!&" && mem.idx > 0 ? 1 : 0, mem.idx - 1);
      else if (k === "ok") { if (st.s.length < st.max) st.s += ch(); } else if (k === "bk") st.s = st.s.slice(0, -1); else { mem.set = k; mem.idx = 0; }
      paint(); if (el._chg) el._chg(); });
    return el;
  }
  _u32s(t, n) { return Array.from({ length: n }, (_, i) => { let v = 0; for (let j = 0; j < 4; j++) v = v * 256 + (t.charCodeAt(i * 4 + j) || 0); return v; }); }   // tekst ASCII -> n x u32 big-endian (4 znaki na rejestr)
  async _writeText(jobs, er) {   // zapis RAZ po zatwierdzeniu: zmienione u32 po kolei, potem odczyt zwrotny; zwraca true gdy OK, inaczej wpisuje komunikat bledu do er
    for (const [pid, v] of jobs) { const e = await this._write(pid, v); if (e) { er.textContent = pid + ": " + e; return false; } }
    if (jobs.length && this._hass) { try { const r = await this._ws({ type: "pelletcan/read", keys: jobs.map(j => j[0]) }); const bad = jobs.filter(([pid, v]) => r && r[pid] !== undefined && (R(r[pid]) >>> 0) !== v); if (bad.length) { er.textContent = "Odczyt zwrotny różni się od zapisanej wartości (" + bad[0][0] + ")"; return false; } } catch (e) { er.textContent = "Brak odczytu zwrotnego: " + ((e && (e.message || e.code)) || e); return false; } }
    return true;
  }
  _nameDlg(n, after) {   // okno "Nazwa" CO wg RE (name_dialog_co, MEASURED + STRONG): ASCII, max 12 znakow, pole startuje od BIEZACEJ nazwy, klawiatura rolkowa (_kbEl), zapis TYLKO po zatwierdzeniu: 3 x u32 big-endian w pid, pid+4, pid+8 (co1.circuit_name_part1/co1.circuit_name_part2/co1.circuit_name_part3 + instancja-1), tylko zmienione, z odczytem zwrotnym. ROZNICA: panel nie ma Anuluj (tap poza oknem nie zamyka); modern ma Anuluj i zamkniecie poza oknem (wspolne _modal) - bez zapisu.
    if (this.mirror) return; const c0 = this._nameText(n.pid), start = c0 === "…" ? "" : c0, st = { s: start, max: 12 }; this._kbm = this._kbm || {}; const mem = this._kbm.name = this._kbm.name || { set: "ABC", idx: 0 };
    const body = document.createElement("div"); body.append(this._kbEl(st, mem)); body.insertAdjacentHTML("beforeend", '<div class="er"></div>'); const er = body.querySelector(".er");
    const d = this._modal("Nazwa", body, [["Anuluj"], ["OK", () => { if (st.s === start) return true; const vals = this._u32s(st.s, 3), jobs = vals.map((v, k) => [namePart(n.pid, k), v]).filter(([pid, v]) => v !== (this._read[pid] ?? this._live[pid]));
      this._writeText(jobs, er).then(ok => { if (ok) { d._close(); after && after(); } }); return false; }, 1]]);
  }
  _inetEdit(k) {   // EDYTOR INTERNET (SSID system.ssid_part_1..6, haslo system.key_part_1..6) wg RE (internet_editor.json PASS 70 + uzupelnienia_edytory_progi.json internet_editor, MEASURED + STRONG): ta sama klawiatura rolkowa, max 24 znaki (6 x u32 big-endian), haslo JAWNE, dopisywanie do biezacej wartosci. ROZNICA SWIADOMA (decyzja wlasciciela 2026-12-08): panel zapisuje po kazdym znaku; karta edytuje lokalnie i zapisuje RAZ po 'Zatwierdz' (zmienione u32 + odczyt zwrotny). Lustro: edycja wylaczona.
    if (this.mirror) return; const pids = parts(k === "ssid" ? "system.ssid_part_" : "system.key_part_", 6); let cur = ""; for (const p of pids) { const v = this._read[p] ?? this._live[p]; if (!v) break; for (let sh = 24; sh >= 0; sh -= 8) { const c = (v >>> sh) & 255; if (c) cur += String.fromCharCode(c); } }
    const st = { s: cur, max: 24 }; this._kbm = this._kbm || {}; const mem = this._kbm.inet = this._kbm.inet || { set: "ABC", idx: 0 };
    const body = document.createElement("div"); body.append(this._kbEl(st, mem)); body.insertAdjacentHTML("beforeend", '<div class="er"></div>'); const er = body.querySelector(".er");
    const d = this._modal(k === "ssid" ? "SSID" : "Hasło", body, [["Anuluj"], ["Zatwierdź", () => { if (st.s === cur) return true; const jobs = this._u32s(st.s, 6).map((v, i) => [pids[i], v]).filter(([pid, v]) => v !== (((this._read[pid] ?? this._live[pid]) ?? 0) >>> 0));
      this._writeText(jobs, er).then(ok => { if (ok) { d._close(); this._build(true); } }); return false; }, 1]]);
  }
  _optDlg(n, after) {
    const keys = Object.keys(n.opts), cur0 = Math.round(this._read[n.pid] ?? this._live[n.pid] ?? -1); let sel = cur0;
    const body = document.createElement("div"); body.innerHTML = keys.map(k => `<div class="opt${+k === sel ? " sel" : ""}" data-k="${k}"><i></i>${esc(n.opts[k])}</div>`).join("") + '<div class="er"></div>';
    body.addEventListener("click", e => { const o = e.target.closest(".opt"); if (!o) return; sel = +o.dataset.k; body.querySelectorAll(".opt").forEach(x => x.classList.toggle("sel", +x.dataset.k === sel)); body.querySelector(".er").textContent = ""; });
    const d = this._modal(n.label, body, [["Anuluj"], ["OK", () => { if (sel === cur0 || sel < 0) return true; this._write(n.pid, sel).then(e => { if (e) body.querySelector(".er").textContent = e; else { d._close(); after(); } }); return false; }, 1]]);
  }
  _numDlg(n, after) {
    const cur0 = this._read[n.pid] ?? this._live[n.pid] ?? n.min, q = n.step, dec = q < 1, f = x => dec ? (+x).toFixed(1) : String(R(x)); let v = Math.min(n.max, Math.max(n.min, cur0));
    const body = document.createElement("div"); body.innerHTML = `<div class="val">${f(v)}</div><input type="range" min="${n.min}" max="${n.max}" step="${q}"><div class="rg" style="justify-content:space-between;font-size:10px;color:var(--mut);margin:0 2px"><span>${f(n.min)}</span><span>${f(n.max)}</span></div><div class="rg"><div class="btn g clk" data-d="-1" style="font-size:20px">−</div><div class="btn g clk" data-d="1" style="font-size:20px">+</div></div><div class="er"></div>`;
    const inp = body.querySelector("input"), val = body.querySelector(".val"); inp.value = v;
    const set = x => { v = Math.min(n.max, Math.max(n.min, Math.round(x / q) * q)); v = Math.round(v * 1000) / 1000; val.textContent = f(v); inp.value = v; body.querySelector(".er").textContent = ""; };
    inp.addEventListener("input", () => set(+inp.value)); body.querySelectorAll("[data-d]").forEach(b => { b.onclick = () => set(v + (+b.dataset.d) * q); });
    const d = this._modal(n.label, body, [["Anuluj"], ["OK", () => { if (v === cur0) return true; this._write(n.pid, v).then(e => { if (e) body.querySelector(".er").textContent = e; else { d._close(); after(); } }); return false; }, 1]]);
  }
  _chartDlg(n, after) {   // okno charakterystyki: 5 punktow (moc kotla 20/40/60/80/100 %), wybor punktu dotknieciem, +/- zmienia o 1 (0..100), zapis zmienionych PID-ow dopiero po OK
    const pids = n.pids, pv = p => this._read[p] ?? this._live[p], v0 = pids.map(pv), v = v0.slice(); let sel = 0;
    const body = document.createElement("div"); body.innerHTML = `<svg viewBox="0 0 335 118" style="width:100%;height:auto;display:block"></svg><div class="rg"><div class="btn g clk" data-d="-1" style="font-size:20px">−</div><div class="btn g clk" data-d="1" style="font-size:20px">+</div></div><div class="er"></div>`;
    const sv = body.querySelector("svg"), er = body.querySelector(".er"), X = i => 35 + 66 * i, Y = x => 92 - 0.75 * x;
    const paint = () => { let h = `<line x1="14" y1="92" x2="321" y2="92" stroke="var(--line)"/><line x1="14" y1="17" x2="321" y2="17" stroke="var(--line)" stroke-dasharray="3 4"/>`;
      if (v.every(x => x !== undefined)) h += `<polyline fill="none" stroke="var(--acc)" stroke-width="2.5" points="${v.map((x, i) => X(i) + "," + Y(x)).join(" ")}"/>`;
      pids.forEach((_, i) => { h += `<text x="${X(i)}" y="111" text-anchor="middle" font-size="11" fill="var(--mut)">${20 * (i + 1)} %</text>`; if (v[i] !== undefined) h += `<circle cx="${X(i)}" cy="${Y(v[i])}" r="${i === sel ? 7 : 5}" fill="${i === sel ? "var(--acc)" : "var(--dlg)"}" stroke="var(--acc)" stroke-width="2"/><text x="${X(i)}" y="${Y(v[i]) - 12}" text-anchor="middle" font-size="12" font-weight="${i === sel ? 700 : 400}" fill="var(--tx)">${Math.round(v[i])}</text>`; h += `<rect data-i="${i}" x="${X(i) - 33}" y="6" width="66" height="90" fill="transparent" style="cursor:pointer"/>`; });
      sv.innerHTML = h; if (v.some(x => x === undefined)) er.textContent = "Odczyt z kotła…"; else if (er.textContent === "Odczyt z kotła…") er.textContent = ""; };
    sv.addEventListener("click", e => { const t = e.target.closest("[data-i]"); if (t) { sel = +t.dataset.i; paint(); } });
    body.querySelectorAll("[data-d]").forEach(b => { b.onclick = () => { if (v[sel] === undefined) return; er.textContent = ""; v[sel] = Math.max(0, Math.min(100, Math.round(v[sel]) + (+b.dataset.d))); paint(); }; });
    paint(); const d = this._modal(n.label, body, [["Anuluj"], ["OK", () => { er.textContent = ""; (async () => { for (let i = 0; i < pids.length; i++) { if (v[i] === undefined || v[i] === v0[i]) continue; const e = await this._write(pids[i], v[i]); if (e) { er.textContent = pids[i] + ": " + e; return; } } d._close(); after(); })(); return false; }, 1]]);
    if (v.some(x => x === undefined)) { this._poll(pids, 3); const t = setInterval(() => { if (!d.isConnected) { clearInterval(t); return; } let ch = false; pids.forEach((p, i) => { const x = pv(p); if (v[i] === undefined && x !== undefined) { v[i] = x; v0[i] = x; ch = true; } }); if (ch) paint(); }, 800); }
  }
  _modeBtns(icons, labels, sel) { return icons.map((ic, i) => `<div class="mb${i === sel ? " sel" : ""}" data-v="${i}"><i class="led" style="--m:url(${this._bm(ic)})"></i>${labels[i]}</div>`).join(""); }
  _modeDlg(id) {
    if (this.mirror) return;   // LUSTRO
    const kot = id === "kociol", pid = kot ? "kociol.program" : this._d.A.screens[id].mode, c0 = Math.max(0, Math.min(3, R(this._v(pid) ?? 0))); let sel = c0;
    const icons = kot ? [133, 135, 123, 128] : [130, 126, 132, 124], labels = kot ? [KMODE_L[0], KMODE_L[1], KMODE_L[2], KMODE_L[3]] : [CMODE[0], CMODE[1], "Harmonogram", CMODE[3]];
    const body = document.createElement("div"); body.innerHTML = `<div class="md">${this._modeBtns(icons, labels, sel)}</div><div class="mu" style="font-size:11px;text-align:center;margin-top:8px;min-height:28px;white-space:pre-line"></div><div class="er"></div>`;
    const txt = body.querySelector(".mu"), tt = () => { txt.textContent = kot && sel === 2 ? ((this._d.LAY.texts[36] || {}).pl || "").replace(/\\n|\n/g, "\n") : ""; }; tt();
    body.querySelector(".md").addEventListener("click", e => { const b = e.target.closest(".mb"); if (!b) return; sel = +b.dataset.v; body.querySelectorAll(".mb").forEach(x => x.classList.toggle("sel", +x.dataset.v === sel)); tt(); });
    const d = this._modal(kot ? "Tryb kotła" : "Tryb - " + this._coTitle(id), body, [["Anuluj"], ["OK", () => { if (sel === c0) return true; this._write(pid, sel).then(e => { if (e) body.querySelector(".er").textContent = e; else { d._close(); this._build(true); } }); return false; }, 1]]);
  }
  _powerDlg() {
    if (this.mirror) return;   // LUSTRO
    const co = this._coCount(), cwu = this._cwuOn(); let kOn = (this._v("kociol.on_off") ?? 0) === 1; const kOn0 = kOn, pend = {};
    const rows = []; for (let i = 1; i <= co; i++) rows.push([co <= 1 ? "Ogrzewanie" : "Ogrzewanie " + i, inst("co1.program", i)]); if (cwu) rows.push(["Woda użytkowa", "cwu.program"]);
    const body = document.createElement("div"), icons = [130, 126, 132, 124];
    body.innerHTML = `<div class="pr1"><span class="lbl" style="font-weight:600">Kocioł</span><span class="sw${kOn ? " on" : ""}" data-sw style="cursor:pointer"></span><span class="mu" data-kt>${kOn ? "włączony" : "wyłączony"}</span></div>` + rows.map(([l, p]) => `<div class="pr1" data-p="${p}"><span class="lbl">${l}</span><div class="md" style="flex:1;gap:4px">${icons.map((ic, i) => `<div class="mb${i === Math.max(0, Math.min(3, R(this._v(p) ?? 0))) ? " sel" : ""}" data-v="${i}" style="height:34px;flex-direction:row;gap:4px"><i class="led" style="--m:url(${this._bm(ic)});width:16px;height:16px;margin:0"></i>${CMODE[i]}</div>`).join("")}</div></div>`).join("") + '<div class="er"></div>';
    body.addEventListener("click", e => { const sw = e.target.closest("[data-sw]"); if (sw) { kOn = !kOn; sw.classList.toggle("on", kOn); body.querySelector("[data-kt]").textContent = kOn ? "włączony" : "wyłączony"; return; }
      const b = e.target.closest(".mb"), r = e.target.closest("[data-p]"); if (!b || !r) return; pend[r.dataset.p] = +b.dataset.v; r.querySelectorAll(".mb").forEach(x => x.classList.toggle("sel", +x.dataset.v === pend[r.dataset.p])); });
    const apply = async d => { const jobs = []; if (kOn !== kOn0) jobs.push(["kociol.on_off", kOn ? 1 : 0]); Object.keys(pend).forEach(k => { if (pend[k] !== R(this._v(k) ?? -1)) jobs.push([k, pend[k]]); }); for (const [k, v] of jobs) { const e = await this._write(k, v); if (e) { body.querySelector(".er").textContent = k + ": " + e; return; } } d._close(); this._build(true); };
    const d = this._modal("Zasilanie", body, [["Anuluj"], ["OK", () => { const jobs = (kOn !== kOn0 ? 1 : 0) + Object.keys(pend).filter(k => pend[k] !== R(this._v(k) ?? -1)).length; if (!jobs) return true;
      if (kOn !== kOn0) { const c = this._modal("Potwierdź", `<div style="text-align:center;font-size:13px;margin:6px 0 10px">${kOn ? "Włączyć kocioł?" : "Wyłączyć kocioł?"}</div><div class="er"></div>`, [["Nie"], ["Tak", () => { this._ovh.innerHTML = ""; this._write("kociol.on_off", kOn ? 1 : 0).then(async e => { if (e) { this._err(e); return; } const rest = Object.keys(pend).filter(k => pend[k] !== R(this._v(k) ?? -1)); for (const k of rest) { const e2 = await this._write(k, pend[k]); if (e2) { this._err(k + ": " + e2); return; } } this._build(true); }); return false; }, 1]]); return false; }
      apply(d); return false; }, 1]]);
  }
  _fuelDlg() {
    if (this.mirror) return;   // LUSTRO
    const cap = this._v("konfiguracja.tank_capacity") || 135, res = this._v("konfiguracja.fuel_reserve") ?? 0; let cur = R(Math.min(cap, this._v("statystyki.how_much_fuel_left_in_tank") ?? 0)); const cur0 = cur;
    const body = document.createElement("div"); body.innerHTML = `<div class="val"><span data-v>${cur}</span> kg</div><input type="range" min="0" max="${R(cap)}" step="1"><div class="rg" style="justify-content:space-between;font-size:10px;color:var(--mut);margin:0 2px"><span>0</span><span>${res > 0 ? "rezerwa " + R(res) + " kg" : ""}</span><span>${R(cap)} kg</span></div><div class="rg">${[-15, -1, 1, 15].map(x => `<div class="btn g clk" data-d="${x}">${x > 0 ? "+" : "−"}${Math.abs(x)}</div>`).join("")}</div><div class="rg"><div class="btn g clk" data-feed style="flex:1">Podaj paliwo <span class="mu" data-cd style="margin-left:6px">0s</span></div></div><div class="er"></div>`;
    const inp = body.querySelector("input"), vv = body.querySelector("[data-v]"), er = body.querySelector(".er"), set = x => { cur = Math.max(0, Math.min(R(cap), R(x))); vv.textContent = cur; inp.value = cur; er.textContent = ""; }; inp.value = cur; inp.addEventListener("input", () => set(+inp.value)); body.querySelectorAll("[data-d]").forEach(b => { b.onclick = () => set(cur + +b.dataset.d); });
    const cd = body.querySelector("[data-cd]"), rd = async () => { if (!this._hass) return undefined; try { const v = await this._ws({ type: "pelletcan/read", keys: ["palnik.storage_feeder_left_time_during_refueling"] }); return v["palnik.storage_feeder_left_time_during_refueling"]; } catch (e) { return undefined; } }, show = n => { if (n !== undefined && cd.isConnected) cd.textContent = R(n) + "s"; };
    rd().then(show); setTimeout(() => rd().then(show), 1500);
    body.querySelector("[data-feed]").onclick = async () => { if (this._feeding) return; er.textContent = ""; const e = await this._write("test_wyjsc.storage_feeder", 2); if (e) { er.textContent = e; return; } this._feeding = true; const t0 = Date.now(); let seen = 0;   // 'Podaj paliwo' dziala od razu (MEASURED: test_wyjsc.storage_feeder=2); karta tylko sygnalizuje start, odliczanie palnik.storage_feeder_left_time_during_refueling
      const loop = async () => { const n = await rd(); show(n); if (n !== undefined && n > seen) seen = n; const el = (Date.now() - t0) / 1000, done = (seen > 0 && n !== undefined && n <= 0) || el > Math.max(seen, 30) + 10; if (!done && cd.isConnected) { setTimeout(loop, 1000); return; } this._feeding = false; }; setTimeout(loop, 1000); };
    const d = this._modal("Paliwo", body, [["Anuluj"], ["OK", () => { if (cur === cur0) return true; this._write("statystyki.how_much_fuel_left_in_tank", cur).then(e => { if (e) er.textContent = e; else { d._close(); this._build(true); } }); return false; }, 1]]);
  }
  _timeDlg(kind) {
    if (this.mirror) return;   // LUSTRO
   // okna "Ustaw czas" / "Ustaw date" z Home (classic _timeDialog): kolumny walca z biezacym czasem HA; tylko podglad - zapis zegara kotla (system.compatibility_timestamp, tor konfiguracja.is_automatic_time_synchronization) jest wylaczony (tylko reczna synchronizacja z aplikacji)
    const L = this._d.LAY, T = n => (L.texts[n] || {}).pl || "", now = new Date(), col = (arr, cur) => `<div style="text-align:center;min-width:56px">${arr.map(([t, c]) => `<div style="font-size:${c ? 24 : 15}px;line-height:${c ? 30 : 24}px;color:${c ? "var(--acc)" : "var(--mut)"};font-weight:${c ? 600 : 400}">${t}</div>`).join("")}</div>`;
    const wheel = (v, lo, hi, f) => [-1, 0, 1].map(d => (v + d < lo || v + d > hi) ? ["&nbsp;", 0] : [f(v + d), d === 0]);
    let body; if (kind === "czas") body = `<div style="display:flex;justify-content:center;gap:10px">${col(wheel(now.getHours(), 0, 23, x => String(x).padStart(2, "0")))}<div style="font-size:24px;line-height:30px;margin-top:24px">:</div>${col(wheel(now.getMinutes(), 0, 59, x => String(x).padStart(2, "0")))}</div>`;
    else { const M = T(335).split(/(?:\\n|\n)+/); body = `<div style="display:flex;justify-content:center;gap:18px">${col(wheel(now.getDate(), 1, 31, String))}${col(wheel(now.getMonth() + 1, 1, 12, x => M[x - 1] || x))}${col(wheel(now.getFullYear(), 2015, 2099, String))}</div>`; }
    this._modal(T(kind === "czas" ? 333 : 334), body + '<div class="mu" style="font-size:9.5px;text-align:center;margin-top:6px">podgląd bieżącego czasu HA (zapis zegara kotła wyłączony)</div>', [["OK", null, 1]]);
  }
  _pinDlg() {
    if (this.mirror) return;   // LUSTRO
    let pin = ""; const body = document.createElement("div"); body.innerHTML = `<div class="pd"></div><div class="er" style="text-align:center"></div><div class="kp">${[1, 2, 3, 4, 5, 6, 7, 8, 9, "⌫", 0, ""].map(k => k === "" ? "<span></span>" : `<div class="btn g clk" data-k="${k}">${k}</div>`).join("")}</div>`;
    const pd = body.querySelector(".pd"), er = body.querySelector(".er"), paint = () => { pd.textContent = pin.length ? "•".repeat(pin.length) : "○ ○ ○ ○"; }; paint();
    body.querySelector(".kp").addEventListener("click", e => { const b = e.target.closest("[data-k]"); if (!b) return; er.textContent = ""; if (b.dataset.k === "⌫") pin = pin.slice(0, -1); else if (pin.length < 6) pin += b.dataset.k; paint(); });
    const d = this._modal("Wpisz PIN", body, [["Anuluj"], ["OK", () => { if (this._unlock(pin)) { d._close(); this._build(true); this._enter(); return false; } this._lvl = 0; this._lvlAt = 0; er.textContent = "Błędny PIN"; pin = ""; paint(); this._build(true); return false; }, 1]]);
  }
  /* ---------- Program (harmonogram) ---------- */
  _progLoad(id) {
    const sc = this._d.A.schedules.circuits.find(c => c.id === id); if (!sc || !this._hass) return; const days = this._d.A.schedules.days, cur = this._cur(), M = this._pm[id] = {};   // wejscie na ekran = swiezy odczyt: edycja nie moze ruszyc od maski z poprzedniej wizyty
    const q = n => this._ws({ type: "pelletcan/read", keys: days.map(d => sc.pids[d]) }).then(v => { let got = 0; days.forEach(d => { const x = v[sc.pids[d]]; if (x !== undefined) { M[d] = R(x); got++; } }); if (this._cur() === cur && !this._ovh.querySelector(".dlg")) this._build(true); if (got < 7 && n < 6) setTimeout(() => this._cur() === cur && q(n + 1), 1500); }).catch(() => {}); q(0);
  }
  _progHtml(id) {
    const A = this._d.A, sc = A.schedules.circuits.find(c => c.id === id) || A.schedules.circuits[0], M = this._pm[sc.id] || {}, ab = { Pn: "Pn", Wt: "Wt", Sr: "Śr", Cz: "Cz", Pt: "Pt", Sb: "Sb", Nd: "Nd" };
    const rows = A.schedules.days.map(d => `<div class="pgr g clk" data-a="day" data-id="${sc.id}" data-d="${d}"><span class="d">${ab[d]}</span><div class="sch">${Array.from({ length: 24 }, (_, h) => `<i class="${M[d] !== undefined && (M[d] >> h) & 1 ? "on" : ""}"></i>`).join("")}</div></div>`).join("");
    return `<div class="sc" style="left:8px;top:48px;width:464px;height:178px"><div style="display:flex;flex-direction:column;gap:4px;padding:1px 1px 4px">${rows}</div><div class="hrl" style="padding:2px 30px 0 44px;justify-content:space-between"><span>0</span><span>6</span><span>12</span><span>18</span><span>24</span></div></div>`;
  }
  _dayDlg(id, d) {
    if (this.mirror) return;   // LUSTRO
    const A = this._d.A, sc = A.schedules.circuits.find(c => c.id === id), names = A.schedules.day_names, i = A.schedules.days.indexOf(d), read = () => (this._pm[id] || {})[d]; let hr = new Date().getHours(), m = read(), m0 = m;   // m === undefined: brak odczytu (nie 0!); edycja, Kopiuj i zapis dopiero po odczycie, jak w classic
    const body = document.createElement("div"); body.innerHTML = `<div class="hrs"></div><div class="hrl"><span>0</span><span>6</span><span>12</span><span>18</span><span>24</span></div><div class="rg" style="margin-top:8px"><div class="btn g clk" data-c="0">Eko</div><div class="btn g clk" data-c="1">Komfort</div><div class="btn g clk" data-copy>Kopiuj</div></div><div class="er"></div>`;
    const g = body.querySelector(".hrs"), paint = () => { g.innerHTML = Array.from({ length: 24 }, (_, h) => `<i class="${m !== undefined && (m >> h) & 1 ? "on" : ""}${h === hr ? " cur" : ""}"></i>`).join(""); };
    paint(); const pick = e => { const r = g.getBoundingClientRect(); hr = Math.max(0, Math.min(23, Math.floor((e.clientX - r.left) / r.width * 24))); paint(); }; let drag = false;
    g.addEventListener("pointerdown", e => { drag = true; g.setPointerCapture(e.pointerId); pick(e); }); g.addEventListener("pointermove", e => { if (drag) pick(e); }); g.addEventListener("pointerup", () => { drag = false; });
    body.querySelectorAll("[data-c]").forEach(b => { b.onclick = () => { if (m === undefined) return; m = +b.dataset.c ? (m | (1 << hr)) : (m & ~(1 << hr)); paint(); }; });   // przyciski eko/komfort ustawiaja bit godziny (INFERENCE); zapis maski dopiero po OK
    const er = body.querySelector(".er"); if (m === undefined) er.textContent = "Odczyt z kotła…";
    body.querySelector("[data-copy]").onclick = () => { if (m !== undefined) this._copyDlg(id, d, m); };
    const dd = this._modal(sc.title + " - " + names[i] + " (godz. " + hr + ")", body, [["Anuluj"], ["OK", () => { if (m === m0) return true; this._write(sc.pids[d], m).then(e => { if (e) er.textContent = e; else { this._pm[id][d] = m; dd._close(); this._build(true); } }); return false; }, 1]]);
    if (m === undefined) { let k = 0; const t = setInterval(() => { if (!dd.isConnected) { clearInterval(t); return; } const x = read(); if (x !== undefined) { clearInterval(t); m = m0 = x; er.textContent = ""; paint(); } else if (++k % 15 === 0) this._progLoad(id); }, 800); }   // odczyt nie doszedl (6 prob po 1,5 s): ponawiaj, dopoki okno otwarte
    const h3 = dd.querySelector("h3"), upd = () => { h3.textContent = sc.title + " - " + names[i] + " (godz. " + hr + ":00)"; }; g.addEventListener("pointermove", upd); g.addEventListener("pointerdown", upd);
  }
  _copyDlg(id, d, mask) {
    if (this.mirror) return;   // LUSTRO
    const days = this._d.A.schedules.days, ab = { Pn: "Pn", Wt: "Wt", Sr: "Śr", Cz: "Cz", Pt: "Pt", Sb: "Sb", Nd: "Nd" }, sc = this._d.A.schedules.circuits.find(c => c.id === id), M = this._pm[id], sel = {};
    const body = document.createElement("div"); body.innerHTML = `<div class="md" style="grid-template-columns:repeat(4,1fr)">${days.filter(x => x !== d).map(x => `<div class="mb" data-d="${x}" style="height:34px">${ab[x]}</div>`).join("")}</div><div class="er"></div>`;
    body.querySelector(".md").addEventListener("click", e => { const b = e.target.closest(".mb"); if (!b) return; sel[b.dataset.d] = !sel[b.dataset.d]; b.classList.toggle("sel", !!sel[b.dataset.d]); });
    const dd = this._modal("Kopiuj na inne dni", body, [["Anuluj"], ["OK", () => { const t = days.filter(x => sel[x]); if (!t.length) return true; (async () => { for (const x of t.concat([d])) { const e = await this._write(sc.pids[x], mask); if (e) { body.querySelector(".er").textContent = e; return; } M[x] = mask; } dd._close(); this._build(true); })(); return false; }, 1]]);
  }
  /* ---------- Test wyjsc, Siec, Internet, Info, Alarmy ---------- */
  _testHtml() {   // TEST WYJSC wg outputs_test.json (MEASURED): 22 wyjscia, A / OFF / ON (ruszt i mieszacze A / CLOSE / OPEN) = zapis PID testowego 0/1/2; Dm. i WentWyc maja suwak mocy 0..100
    const Rw = [["Pompa CWU", "test_wyjsc.hw1_pump"], ["Pompa cyrkulacyjna CWU", "test_wyjsc.hw1_circular_pump"], ["Pompa kotłowa", "test_wyjsc.boiler_pump"], ["Pompa solarna", "test_wyjsc.solar_pump"], ["Podajnik", "test_wyjsc.storage_feeder"], ["Ruszt", "test_wyjsc.grate", 1], ["Wymiennik", "test_wyjsc.exchanger_cleaner"], ["Zapalarka", "test_wyjsc.igniter"], ["Podajnik palnika", "test_wyjsc.feeder"], ["Magazyn paliwa transport(1)", "test_wyjsc.external_fuel_storage_motor_1"], ["Magazyn paliwa podajnik(2)", "test_wyjsc.external_fuel_storage_motor_2"], ["Dm.", "test_wyjsc.blower", 0, "test_wyjsc.blower_test_power", 100], ["WentWyc", "test_wyjsc.exhaust_fan", 0, "test_wyjsc.exhaust_fan_test_power", 50], ["Pompa CO1", "test_wyjsc.co1_pump"], ["Pompa CO2", "test_wyjsc.co2_pump"], ["Pompa CO3", "test_wyjsc.co3_pump"], ["Pompa CO4", "test_wyjsc.co4_pump"], ["Mieszacz CO1", "test_wyjsc.co1_mixer", 1], ["Mieszacz CO2", "test_wyjsc.co2_mixer", 1], ["Mieszacz CO3", "test_wyjsc.co3_mixer", 1], ["Mieszacz CO4", "test_wyjsc.co4_mixer", 1], ["Mieszacz powrotu", "test_wyjsc.boiler_return_mixer", 1]], sel = this._ot;
    const rows = Rw.map(([l, p, cl, pw, pd]) => { const cur = sel[p] || 0, caps = ["A"].concat(cl ? ["CLOSE", "OPEN"] : ["OFF", "ON"]);
      return `<div class="ot"><span class="lb">${esc(l)}</span>${pw ? `<input type="range" min="0" max="100" step="1" value="${sel[pw] ?? pd}" data-pw="${pw}" title="moc %">` : ""}<div class="seg">${caps.map((c, i) => `<span class="${cur === i ? "sel" : ""}" data-a="ot" data-p="${p}" data-v="${i}">${c}</span>`).join("")}</div></div>`; }).join("");
    return `<div class="sc g" style="left:8px;top:48px;width:464px;height:178px"><div class="lst">${rows}</div></div>`;
  }
  async _otPick(p, v) { if (this.mirror) return; const old = this._ot[p] || 0; this._ot[p] = v; this._build(true); const e = await this._write(p, v); if (e) { this._ot[p] = old; this._build(true); this._err(e); } }
  _netLoad(n) { if (!this._hass) return; const cur = this._cur(); this._ws({ type: "pelletcan/network" }).then(r => { this._net = (r && r.nodes) || []; if (this._cur() === cur) this._build(false); }).catch(() => {}); if (n < 12) setTimeout(() => { if (this._cur() === cur) this._netLoad(n + 1); }, 5000); }
  _netHtml() {   // SIEC wg inwentarza: nazwa klasy wezla + Node ID (nazwy wg RE: SLAVE, CAN IO, VIDE ROOM...)
    const nm = n => n >= 5 && n <= 7 ? "SLAVE " + (n - 4) : n === 8 ? "RADIO GATEWAY" : n >= 0x40 && n <= 0x47 ? "CAN IO " + (n - 0x40) : n === 0x50 ? "MODUL LAMBDA" : n === 0x51 ? "IO BOARD PRO" : n === 0x54 || n === 0x55 ? "FLOWMETER " + (n - 0x53) : n === 0x56 || n === 0x57 ? "CAN IO BIG" : n === 0x5A ? "VIDE GSM" : n === 0x5B ? "VIDE NET WIFI" : n === 0x5C ? "VIDE NET" : n >= 0x64 && n <= 0x67 ? "VIDE ROOM " + (n - 0x63) : n >= 0x6E && n <= 0x75 ? "CAN GATEWAY " + (n - 0x6E) : n >= 0x78 && n <= 0x7F ? "CAN IO MINI " + (n - 0x78) : "UNKNOWN";
    const list = (this._net || []).filter(x => x.name !== "Kocioł").map(x => +x.node).filter(n => n > 0).sort((a, b) => a - b).slice(0, 20);
    return `<div class="sc g" style="left:8px;top:48px;width:464px;height:178px"><div class="lst">${list.map(n => `<div class="it ro"><span>${nm(n)}</span><span class="vl">Node ID=${n}</span></div>`).join("") || `<div class="ph" style="position:static;padding:30px">${this._net ? "Brak urządzeń w sieci CAN" : "…"}</div>`}</div></div>`;
  }
  _inetPids() { return parts("system.ssid_part_", 6).concat(parts("system.key_part_", 6), ["system.wifi_enable", "system.wifi_serial", "system.wifi_pin", "system.remote_changes_enable", "system.wifi_connection_state", "system.wifi_signal_strength"]); }
  _inetHtml() {   // INTERNET wg internet_screen.json: SSID/PASSWORD = tekst w u32 big-endian (4 znaki na PID), SERIAL, PIN, przelaczniki WiFi (system.wifi_enable) i Zmiany zdalne (system.remote_changes_enable); edytor tekstu (klawiatura rolkowa) - OPEN w RE
    const V = p => this._v(p), txt = ps => { let o = ""; for (const p of ps) { const v = V(p); if (!v) break; for (let sh = 24; sh >= 0; sh -= 8) { const c = (v >>> sh) & 255; if (c) o += String.fromCharCode(c); } } return o; };
    const line = (l, v) => `<div class="it ro"><span>${l}</span><span class="vl">${esc(v)}</span></div>`, tg = (l, p) => `<div class="it" data-a="inettg" data-p="${p}"><span>${l}</span><span class="sw${V(p) ? " on" : ""}"></span></div>`;
    const q = V("system.wifi_signal_strength") ?? 100, ed = (l, k, v) => `<div class="it" data-a="inetedit" data-k="${k}"><span>${l}</span><span class="vl">${esc(v)}</span></div>`;
    return `<div class="sc g" style="left:8px;top:48px;width:464px;height:178px"><div class="lst">${ed("SSID", "ssid", txt(parts("system.ssid_part_", 6)) || "…")}${ed("PASSWORD", "pw", txt(parts("system.key_part_", 6)) || "…")}${line("SERIAL", V("system.wifi_serial") ? String(R(V("system.wifi_serial"))) : "…")}${line("PIN", V("system.wifi_pin") ? String(R(V("system.wifi_pin"))).slice(0, 6) : "…")}${tg("WiFi", "system.wifi_enable")}${tg("Zmiany zdalne", "system.remote_changes_enable")}${V("system.wifi_connection_state") === 2 ? line("Zasięg", q < 33 ? "słaby" : q < 66 ? "średni" : "dobry") : ""}</div></div>`;
  }
  async _inetTg(p) { if (this.mirror) return; if (this._v(p) === undefined) { this._err(NO_READ); return; } const e = await this._write(p, this._v(p) ? 0 : 1); if (e) this._err(e); else this._build(true); }
  _infoHtml() {   // INFO wg rules.json + layout.json (RE 2026-12-08): linia 1 "igneoTouch v<system.soft_version> TE", linia 2 nazwa modelu z tabeli 23 wg system.parameters_set_number (czerwona przy system.default_settings_request == 1, numer spoza tabeli = brak linii; MEASURED), linia Estyma stala, "Nastepny serwis d.m.rrrr" gdy system.next_service_date_timestamp != 0 (MEASURED+STRONG), liczba "1" w rogu (STRONG); linia 3 "videRoom PIN" pominieta (decyzja produktu 2026-12-08); ten sam uklad modern
    const r = this._rules("INFO"), g = x => r.find(e => e.it.id === x && e.show && e.txt !== null), ver = g("0x200162f8"), mod = g("0x200163d4"), svc = g("0x20016364") || g("info_service"), cr = g("0x2001639c");
    const v = this._read["system.soft_version"] ?? this._live["system.soft_version"], vtxt = ver ? ver.txt : v === undefined ? "" : "igneoTouch v" + (v >= 2100 ? Math.floor(v / 1000) + "." + String(R(v) % 1000).padStart(3, "0") : Math.floor(v / 100) + "." + String(R(v) % 100).padStart(2, "0")) + " TE";   // zapas bez rules.json
    return `<div class="tile g a" style="left:8px;top:48px;width:464px;height:178px;cursor:default;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px"><div style="font-size:20px;font-weight:300">${vtxt ? esc(vtxt) : "igneoTouch …"}</div>${mod ? `<div style="font-size:15px;${mod.col ? "color:" + esc(mod.col) : ""}">${esc(mod.txt)}</div>` : ""}<div class="mu" style="font-size:13px">Controller by Estyma (www.estyma.pl)</div>${svc ? `<div class="mu" style="font-size:12px">${esc(svc.txt)}</div>` : ""}${cr ? `<div class="mu a" style="right:10px;bottom:6px;font-size:10px">${esc(cr.txt)}</div>` : ""}</div>`;
  }
  _almLoad(n) { if (!this._hass) return; const cur = this._cur(); this._ws({ type: "pelletcan/alarms", n: 8 }).then(r => { this._al.list = (r && r.alarms) || []; if (this._cur() === cur && !this._ovh.querySelector(".dlg")) this._build(true); }).catch(() => {}); if (n < 12) setTimeout(() => { if (this._cur() === cur) this._almLoad(n + 1); }, 10000); }
  _almHtml() {   // HISTORIA ALARMOW: NR 1 = najnowszy; POTWIERDZ dla niepotwierdzonych (bit 17 = NIEPOTWIERDZONY, MEASURED); czas pierscienia = czas RTC panelu (jak UTC)
    const l = this._al.list, pad = n => String(n).padStart(2, "0"); if (!l) return `<div class="ph">…</div>`; if (!l.length) return `<div class="ph">Brak alarmów w historii</div>`;
    const cards = l.map((a, i) => { const d = a.ts ? new Date(a.ts * 1000) : null, unc = a.unconfirmed !== undefined ? a.unconfirmed : a.acked;
      return `<div class="alc g"><div class="r1"><span>NR: ${i + 1} · KOD: ${a.code}</span><span>${d ? "Powstanie: " + "" : ""}${d ? pad(d.getUTCDate()) + "." + pad(d.getUTCMonth() + 1) + "." + d.getUTCFullYear() + " " + d.getUTCHours() + ":" + pad(d.getUTCMinutes()) : ""}</span></div><div class="tx">${esc(a.text || "")}</div><div class="r3"><span style="color:${a.active ? "var(--bad)" : "var(--ok)"};font-weight:600">${a.active ? "AKTYWNY" : "NIEAKTYWNY"}</span>${unc && this.mirror ? '<span class="mu">niepotwierdzony</span>' : unc ? `<div class="btn g clk pr" data-a="ack" data-n="${a.n}" style="height:24px">POTWIERDŹ</div>` : '<span class="mu">potwierdzony</span>'}</div></div>`; }).join("");
    return `<div class="sc" style="left:8px;top:48px;width:464px;height:178px">${cards}</div>`;
  }
  async _ack(n) { if (this.mirror) return; try { await this._ws({ type: "pelletcan/alarm_ack", n }); this._almAt = 0; this._almLoad(11); } catch (e) { this._modal("POTWIERDŹ", `<div class="er" style="font-size:12px">${esc((e && e.message) || "Nie udało się potwierdzić alarmu (wymagany moduł ≥ 0.5.38 i zapis włączony w integracji).")}</div>`, [["OK", null, 1]]); } }
  /* ---------- zdarzenia ---------- */
  _click(e) {
    const t = e.target.closest("[data-a]"); if (!t || !this._view.contains(t)) return; const a = t.dataset.a, D = t.dataset; if (this.mirror && (MIR_BLOCK.has(a) || a === "noop" || ((a === "bar" || a === "nav") && /^(power|fuel)$/.test(D.k || D.id || "")))) return;   // LUSTRO
    if (a === "back") this._back(); else if (a === "go") this._go(D.s);
    else if (a === "bar") { const k = D.k; if (k === "power") this._powerDlg(); else if (k === "fuel") this._fuelDlg(); else { this._stack = k === "menu" ? ["HOME", "MENU"] : ["HOME", "SCR:" + k]; this._closeDlg(); this._enter(); this._build(true); } } else if (a === "home") this._toHome(); else if (a === "clock") this._timeDlg(D.k);
    else if (a === "nav") { const id = D.id; if (id === "power") this._powerDlg(); else if (id === "home") this._toHome(); else { this._stack = id === "menu" ? ["HOME", "MENU"] : ["HOME", "SCR:" + id]; this._closeDlg(); this._enter(); this._build(true); } }
    else if (a === "pin") this._pinDlg(); else if (a === "mode") this._modeDlg(D.id); else if (a === "fuel") this._fuelDlg();
    else if (a === "menurow") this._menuRow(+D.i); else if (a === "edit") this._editRow((this._rowsCur || [])[+D.i]);
    else if (a === "day") this._dayDlg(D.id, D.d); else if (a === "ot") this._otPick(D.p, +D.v); else if (a === "inettg") this._inetTg(D.p); else if (a === "inetedit") this._inetEdit(D.k); else if (a === "ack") this._ack(+D.n);
  }
  _dragStart(e) { this._moved = false; if (e.pointerType === "touch" || e.button) { this._dr = null; return; } const sc = e.target.closest && e.target.closest(".sc"); this._dr = sc && !e.target.closest("input") ? { sc, y: e.clientY, s: sc.scrollTop, moved: false } : null; }
  _dragMove(e) { const d = this._dr; if (!d) return; const k = this._card.clientWidth / W, dy = (e.clientY - d.y) / k; if (Math.abs(dy) > 4) { d.moved = true; this._moved = true; } if (d.moved) d.sc.scrollTop = d.s - dy; }
  _dragEnd() { this._dr = null; }
}
if (!customElements.get("pelletcan-modern-card")) customElements.define("pelletcan-modern-card", PelletCANModernCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "pelletcan-modern-card", name: "PelletCAN modern-card", description: "Panel Estyma igneoTouch w stylu Modern Glass (jak aplikacja Android): te same ekrany, dane i poziomy PIN co karta classic", preview: false });
})();
