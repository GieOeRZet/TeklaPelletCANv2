// Test wdrozen RE 2026-12-08 (docs/DANE_MODEL_ZMIANY_2026-12-08.md pkt 2 i 4): INFO (linia 2 = nazwa modelu z tabeli 23 wg system.parameters_set_number, data serwisu system.next_service_date_timestamp, liczba w rogu), BUFOR (T1-T3 zatrzasnieta przy wejsciu,
// "%" z calc, "N degC", poziom PIN >= 1), KASKADA ("---" czerwone migajace dla braku danych slave = 20022), MAGAZYN (magazyn.motor_1_state/3/4, bm29/bm30), silnik regul (bq, fe, ch, sw, date) - OBIE karty, atrapa modulu (zadnych zapisow do kotla).
// Wymaga serwerow: node server.js 8130 (classic) i node modern_server.js 8131 (modern).  NODE_PATH=$(npm root -g) node re_info_bufor_click.js [classic|modern]
const { chromium } = require('playwright'); let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
const CP = process.env.CARD_PORT || 8130, MP = process.env.MODERN_PORT || 8131, which = process.argv[2];
const H = "SCR:HOME:Ekran glowny:HOME:-1";
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => { const b = await chromium.launch();
  for (const C of [{ n: 'classic', port: CP, file: 'dev.html', vp: [480, 272] }, { n: 'modern', port: MP, file: 'dev_modern.html', vp: [480, 272] }].filter(c => !which || c.n === which)) {
    const cl = C.n === 'classic';
    const open = async (q, wait) => { const ctx = await b.newContext({ viewport: { width: C.vp[0], height: C.vp[1] }, timezoneId: 'Pacific/Kiritimati' }); const p = await ctx.newPage(); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; }); await p.goto(`http://localhost:${C.port}/${C.file}?real=1&${q}`); await p.waitForTimeout(wait || 1200); return p; };
    // wejscie na ekran (nawigacja jak z menu); node = wezel regul (INFO/BUFOR/KASKADA/MAGAZYN), id modern
    const enter = (p, node, lvl) => p.evaluate(([cl, node, H, lvl]) => { const el = document.getElementById('c'); if (lvl) el._unlock && el._unlock(String(lvl)); const id = { BUFOR: 'bufor', KASKADA: 'kaskada', MAGAZYN: 'magazyn' }[node];
      if (cl) { const row = { INFO: 12, BUFOR: 8, KASKADA: 9, MAGAZYN: 10 }[node]; el._go([H, "MENU", "SCR:" + node + ":" + node + ":X:" + row]); } else { el._stack = ["HOME", "MENU"]; el._go(node === 'INFO' ? "INFO" : "SCR:" + id); } }, [cl, node, H, lvl || 0]);
    const leave = p => p.evaluate(([cl, H]) => { const el = document.getElementById('c'); if (cl) el._go([H, "MENU"]); else el._back(); }, [cl, H]);
    const texts = p => p.evaluate(cl => { const el = document.getElementById('c'), r = el._root || el.shadowRoot; if (cl) return [...r.querySelectorAll('.scr .t')].filter(e => getComputedStyle(e).display !== 'none' && e.textContent.trim()).map(e => e.textContent + (e.style.color ? '|' + e.style.color : '')); return [r.querySelector('.view, #view') ? '' : ''].concat([...r.querySelectorAll('.tile, .kv, .big, .nd')].map(e => e.innerText.replace(/\s+/g, ' ') + (e.className === 'nd' ? '|' + e.style.color : ''))); }, cl);
    const all = async p => (await texts(p)).join(' || ');
    const setV = (p, o) => p.evaluate(o => Object.assign(V, o), o);
    const has = (s, re) => re.test(s);

    // ---------- 1. INFO ----------
    let p = await open('s=re_info'); await enter(p, 'INFO'); await p.waitForTimeout(2500); let t = await all(p);
    ok(has(t, /igneoTouch v2\.213 TE/), C.n + ' INFO: linia 1 "igneoTouch v2.213 TE" (system.soft_version = 2213)');
    ok(has(t, /Draco Bio Compact FBII 18kW/), C.n + ' INFO: linia 2 = nazwa modelu z tabeli 23 dla system.parameters_set_number = 180');
    ok(has(t, /Następny serwis 15\.1\.2027/), C.n + ' INFO: "Następny serwis 15.1.2027" (system.next_service_date_timestamp = 1800000000, UTC bez zer wiodacych)');
    ok(has(t, /Controller by Estyma/) && !/videRoom/i.test(t), C.n + ' INFO: linia Estyma stala, linia "videRoom PIN" pominieta');
    ok(cl ? (await texts(p)).some(x => x === '1') : has(t, /(^|\s)1(\s|$|\|)/), C.n + ' INFO: liczba "1" w rogu');
    // wszystkie 23 numery tabeli -> nazwa; numery spoza tabeli -> brak linii; kolor czerwony przy system.default_settings_request == 1
    const tbl = await p.evaluate(async () => (await (await fetch('/pelletcan/rules.json')).json()).tables.model_names); const bad = [];
    for (const [num, name] of Object.entries(tbl)) { await setV(p, { 'system.parameters_set_number': +num, 'system.default_settings_request': 0 }); await leave(p); await enter(p, 'INFO'); await p.waitForTimeout(1900); const s = await all(p); if (!s.includes(name)) bad.push(num); }
    ok(bad.length === 0 && Object.keys(tbl).length === 23, C.n + ' INFO: 23 numery tabeli -> nazwa modelu' + (bad.length ? ' (zle: ' + bad.join(',') + ')' : ''));
    const MN = Object.values(tbl); for (const num of [5, 999, 0]) { await setV(p, { 'system.parameters_set_number': num }); await leave(p); await enter(p, 'INFO'); await p.waitForTimeout(1900); const s = await all(p); ok(!MN.some(n => s.includes(n)) && /igneoTouch/.test(s), C.n + ' INFO: system.parameters_set_number = ' + num + ' (spoza tabeli) -> brak linii 2'); }
    await setV(p, { 'system.parameters_set_number': 1220, 'system.default_settings_request': 1, 'system.next_service_date_timestamp': 0, 'system.soft_version': 2118 }); await leave(p); await enter(p, 'INFO'); await p.waitForTimeout(1900); t = await all(p);
    ok(has(t, /Draco Bio Lux 22kW/) && has(t, /v2\.118 TE/) && !/Następny serwis/.test(t), C.n + ' INFO: 1220 -> "Draco Bio Lux 22kW", system.next_service_date_timestamp = 0 -> brak daty serwisu, v2.118');
    ok(cl ? has(t, /Draco Bio Lux 22kW\|(rgb\(255, 0, 0\)|#ff0000)/) : (await p.evaluate(() => { const r = document.getElementById('c')._root || document.getElementById('c').shadowRoot; const e = [...r.querySelectorAll('div')].find(x => /Draco Bio Lux/.test(x.textContent) && x.children.length === 0); return e && /rgb\(255, 0, 0\)|#ff0000/.test(e.style.color); })), C.n + ' INFO: system.default_settings_request == 1 -> nazwa modelu czerwona');
    for (const [v, e] of [[2213, '2.213'], [2100, '2.100'], [2099, '20.99'], [999, '9.99'], [1234, '12.34']]) { await setV(p, { 'system.soft_version': v }); await leave(p); await enter(p, 'INFO'); await p.waitForTimeout(1900); ok(has(await all(p), new RegExp('igneoTouch v' + e.replace('.', '\\.') + ' TE')), C.n + ' INFO: wersja ' + v + ' -> v' + e); }
    // data serwisu UTC (strefa przegladarki +14 h): 2026-12-31 23:59:59 UTC -> 31.12.2026, 2027-01-01 00:00:00 -> 1.1.2027
    for (const [ts, e] of [[1798761599, '31.12.2026'], [1798761600, '1.1.2027'], [1709251200, '1.3.2024']]) { await setV(p, { 'system.next_service_date_timestamp': ts }); await leave(p); await enter(p, 'INFO'); await p.waitForTimeout(1900); ok(has(await all(p), new RegExp('Następny serwis ' + e.replace(/\./g, '\\.'))), C.n + ' INFO: data serwisu ' + ts + ' -> ' + e + ' (UTC)'); }
    await p.context().close();
    // parametry nieobecne w kotle: system.parameters_set_number i system.next_service_date_timestamp -> brak linii 2 i daty (nic nie wymyslamy)
    p = await open('s=re_info&absent=system.parameters_set_number,system.next_service_date_timestamp'); await enter(p, 'INFO'); await p.waitForTimeout(2500); t = await all(p);
    ok(has(t, /igneoTouch v2\.213/) && !MN.some(n => t.includes(n)) && !/Następny serwis/.test(t), C.n + ' INFO + _absent: brak linii modelu i daty serwisu');
    await p.context().close();

    // ---------- 2. BUFOR ----------
    p = await open('s=re_bufor&level=1'); await enter(p, 'BUFOR'); await p.waitForTimeout(2000); t = await all(p);
    ok(has(t, /55\.1°C/) && has(t, /50\.2°C/) && has(t, /45\.4°C/) && !/°C°C/.test(t), C.n + ' BUFOR: T1-T3 = 55.1/50.2/45.4 °C (surowe dC x 0.1), bez zdublowanej jednostki');
    ok(has(t, /62%/) && !/%%/.test(t), C.n + ' BUFOR L1: "%" = 62 (wzor calc: bufor.top_measured_temperature=60, bufor.bottom_measured_temperature=40, T1-3, lo = bufor.minimal_pump_temperature = 25, hi = bufor.bottom_set_temperature = 65)');
    ok(has(t, /85°C/), C.n + ' BUFOR L1: "N°C" = bufor.required_source_temperature = 85 °C');
    ok(has(t, /60°C/) && has(t, /65°C/), C.n + ' BUFOR: bufor.top_result_temperature i bufor.bottom_set_temperature jako wartosci PID (60 / 65), nie stale "0°C"');
    // zatrzask przy wejsciu: po wejsciu 20022 NIE ukrywa (poll 5 s)
    await setV(p, { 'bufor.t1_measured_temperature': 2002.2, 'bufor.internal_energy': 47 }); await p.waitForTimeout(7500); t = await all(p);
    ok(/°C/.test(t) && has(t, /50\.2°C/) && has(t, /2002\.2°C/), C.n + ' BUFOR: po wejsciu T1 = 20022 nie znika (zatrzask)');
    // ponowne wejscie przy 20022 -> T1 ukryta, T2/T3 widoczne; po zmianie wartosci na dobra nadal ukryta do kolejnego wejscia
    await leave(p); await enter(p, 'BUFOR', 1); await p.waitForTimeout(2200); t = await all(p);
    ok(!/2002\.2/.test(t) && !/55\.1/.test(t) && has(t, /50\.2°C/) && has(t, /45\.4°C/), C.n + ' BUFOR: wejscie przy T1 = 20022 -> T1 ukryta, T2 i T3 widoczne');
    ok(has(t, /47%/), C.n + ' BUFOR: "%" przy T1 = 20022 (czujnik bez danych) = wartosc PID bufor.internal_energy (47), nie wzor: ' + (t.match(/\d+%/) || ['brak'])[0]);
    await setV(p, { 'bufor.t1_measured_temperature': 55.1 }); await p.waitForTimeout(7500); t = await all(p);
    ok(!/55\.1/.test(t), C.n + ' BUFOR: po wejsciu T1 wraca do 55.1, ale zostaje ukryta (zatrzask do ponownego wejscia)');
    await leave(p); await enter(p, 'BUFOR', 1); await p.waitForTimeout(2200); t = await all(p);
    ok(has(t, /55\.1°C/), C.n + ' BUFOR: ponowne wejscie -> T1 widoczna');
    await p.context().close();
    // poziom PIN: L0 bez "%" i "N°C", L1 z nimi; mirror = L0 nawet przy level=3
    for (const [q, exp, lab] of [['s=re_bufor&level=0', false, 'poziom 0'], ['s=re_bufor&level=1', true, 'poziom 1'], ['s=re_bufor&level=3', true, 'poziom 3'], ['s=re_bufor&level=3&mirror=1', false, 'tryb mirror (poziom 0)']]) {
      p = await open(q); await enter(p, 'BUFOR'); await p.waitForTimeout(2000); t = await all(p); const got = has(t, /62%/) && has(t, /85°C/); ok(got === exp && has(t, /55\.1°C/), C.n + ' BUFOR ' + lab + ': "%" i "N°C" ' + (exp ? 'widoczne' : 'ukryte') + ', T1-T3 widoczne niezaleznie od poziomu'); await p.context().close(); }
    // calc: wzor niezaleznie w tescie na wektorach (feed live w degC), fallback na bufor.internal_energy
    p = await open('s=re_bufor&level=1'); await enter(p, 'BUFOR', 0); await p.waitForTimeout(1800);
    const pct = async () => { const s = await all(p); const m = s.match(/(\d+)%/); return m ? +m[1] : null; };
    const calcExp = (T, lo, hi) => Math.floor(Math.min(100, Math.max(0, 100 * T.reduce((a, x) => a + (x - lo) / (hi - lo), 0) / T.length)) + 1e-9);
    const vecs = [[[60, 40, 55.1, 50.2, 45.4], 25, 65], [[70, 30, 50, 50, 50], 25, 65], [[30, 28, 27, 26, 25], 25, 65], [[80, 80, 80, 80, 80], 25, 65], [[45, 45, 45, 45, 45], 25, 65], [[60, 40, 55, 50, 45], 30, 70], [[20, 20, 20, 20, 20], 25, 65]]; let badc = [];
    for (const [T, lo, hi] of vecs) { await p.evaluate(([T, lo, hi, cl]) => { const el = document.getElementById('c'); ['bufor.top_measured_temperature', 'bufor.bottom_measured_temperature', 'bufor.t1_measured_temperature', 'bufor.t2_measured_temperature', 'bufor.t3_measured_temperature'].forEach((k, i) => { el._live[k] = T[i]; }); el._live['bufor.minimal_pump_temperature'] = lo; el._live['bufor.bottom_set_temperature'] = hi; el._live['bufor.internal_energy'] = 5; if (cl) el._rerender(); else el._build(true); }, [T, lo, hi, cl]); const g = await pct(); const e = calcExp(T, lo, hi); if (g !== e) badc.push(JSON.stringify(T) + ' ' + lo + '/' + hi + ': ' + g + ' oczek. ' + e); }
    ok(badc.length === 0, C.n + ' BUFOR: "%" = floor(clamp(100*avg((T-lo)/(hi-lo)),0,100)) na ' + vecs.length + ' wektorach' + (badc.length ? ' ' + badc.join('; ') : ''));
    await p.evaluate(cl => { const el = document.getElementById('c'); delete el._live['bufor.t3_measured_temperature']; delete el._read['bufor.t3_measured_temperature']; el._live['bufor.internal_energy'] = 41; if (cl) el._rerender(); else el._build(true); }, cl); await p.waitForTimeout(300);
    ok(await pct() === 41, C.n + ' BUFOR: brak T3 -> "%" z PID bufor.internal_energy (41)');
    await p.context().close();
    // brak parametrow T1 w kotle (_absent) -> T1 ukryta na stale
    p = await open('s=re_bufor&level=1&absent=bufor.t1_measured_temperature'); await enter(p, 'BUFOR'); await p.waitForTimeout(2500); t = await all(p);
    ok(!/55\.1/.test(t) && has(t, /50\.2°C/), C.n + ' BUFOR + _absent bufor.t1_measured_temperature: T1 ukryta, T2/T3 widoczne');
    await p.context().close();

    // ---------- 3. KASKADA ----------
    p = await open('s=re_kaskada'); await enter(p, 'KASKADA'); await p.waitForTimeout(2200);
    const kt = async () => cl ? await p.evaluate(() => { const r = document.getElementById('c')._root; return [...r.querySelectorAll('.t')].filter(e => /^(---|[\d.]+°)$/.test(e.textContent)).map(e => ({ t: e.textContent, d: getComputedStyle(e).display, c: e.style.color, l: e.style.left })); }) : await p.evaluate(() => { const r = document.getElementById('c')._root || document.getElementById('c').shadowRoot; return [...r.querySelectorAll('.nd')].map(e => ({ t: e.textContent, c: e.style.color, anim: e.getAnimations().length, op: getComputedStyle(e).opacity })); });
    if (cl) {
      const seen = new Set(); let colors = new Set(); for (let i = 0; i < 40; i++) { (await kt()).filter(x => x.t === '---').forEach(x => { seen.add(x.l + ':' + x.d); colors.add(x.c); }); await sleep(60); }
      const l = await kt(); ok(l.filter(x => x.t === '---').length >= 1, C.n + ' KASKADA: "---" przy braku danych slave (20022)');
      ok([...seen].some(s => /:none$/.test(s)) && [...seen].some(s => /:block$/.test(s)), C.n + ' KASKADA: "---" miga (widoczne i ukryte w ciagu 2,4 s: ' + [...seen].join(',') + ')');
      ok([...colors].every(c => /rgb\(255, 0, 0\)|#ff0000/.test(c)), C.n + ' KASKADA: "---" czerwone');
      ok(l.some(x => x.t === '62.5°') && l.some(x => x.t === '62.5°' && x.c === ''), C.n + ' KASKADA: MASTER pokazuje temperature i nie miga');
    } else { const l = await kt(); ok(l.length >= 1 && l.every(x => x.t === '---' && /rgb\(255, 0, 0\)|#ff0000/.test(x.c) && x.anim > 0), C.n + ' KASKADA: "---" czerwone, migajace (animacja CSS) dla brakow danych slave: ' + l.length + ' szt.'); }
    // dobre dane slave (kaskada.remote_boiler_1_temp = 51.3) -> temperatura, bez migania; MASTER bez zmian dla 0 ("0.0°")
    await setV(p, { 'kaskada.remote_boiler_1_temp': 51.3, 'kaskada.remote_boiler_3_temp': 49.9, 'kociol.temp': 0 }); await p.evaluate(() => { document.getElementById('c')._live['kociol.temp'] = 0; }); await leave(p); await enter(p, 'KASKADA'); await p.waitForTimeout(7200);   // odczyty spoza zestawu live odswiezane co 5 s
    t = cl ? (await kt()).map(x => x.t).join(' ') : await all(p);
    ok(cl ? has(t, /51\.3°/) && has(t, /49\.9°/) && has(t, /0\.0°/) && !/---/.test(t) : has(t, /51\.3/) && has(t, /49\.9/) && has(t, /0\.0/) && !/---/.test(t), C.n + ' KASKADA: poprawne dane slave -> 51.3 / 49.9, MASTER "0.0" ma zostac, brak "---"');
    await p.context().close();

    // ---------- 4. MAGAZYN ----------
    const mag = async (q) => { const pp = await open(q); await enter(pp, 'MAGAZYN'); await pp.waitForTimeout(1800); const r = await pp.evaluate(cl => { const el = document.getElementById('c'), rt = el._root || el.shadowRoot; if (cl) { const im = (id, x, y) => [...rt.querySelectorAll('img')].some(e => new RegExp('bm/' + id + '\\.png$').test(e.getAttribute('src') || '') && e.style.display !== 'none' && e.style.left === x + 'px' && e.style.top === y + 'px');
          return { l29: im(29, 170, 106), l30: im(30, 170, 106), r29: im(29, 370, 157), r30: im(30, 370, 157), m1: [36, 37, 38].some(i => im(i, 1, 235)), m2: [40, 41, 42].some(i => im(i, 40, 235)) }; }
        const slots = [...rt.querySelectorAll('.slot')].map(s => ({ n: s.querySelector('.lb').textContent, on: !!s.querySelector('.led.on') })); const k = n => slots.filter(s => s.n === n).map(s => s.on); return { m1: k('Silnik')[0], m2: k('Silnik')[1], lvl: k('Poziom')[0], res: k('Rezerwa')[0] }; }, cl); await pp.context().close(); return r; };
    let m = await mag('s=re_magazyn');   // magazyn.motor_1_state=1, magazyn.motor_2_state=0, magazyn.level_sens_state=0, magazyn.reserve_sensor=1, magazyn.reserve_sens_state=1
    if (cl) ok(m.m1 && !m.m2 && m.l29 && !m.l30 && m.r30 && !m.r29, C.n + ' MAGAZYN: magazyn.motor_1_state=1 -> podajnik 1 (bm36-38), magazyn.motor_2_state=0 ukryty, magazyn.level_sens_state=0 -> bm29 szara (170,106), magazyn.reserve_sensor=1/magazyn.reserve_sens_state=1 -> bm30 (370,157)');
    else ok(m.m1 === true && m.m2 === false && m.lvl === false && m.res === true, C.n + ' MAGAZYN: silnik 1 aktywny, silnik 2 nie, czujnik poziomu (magazyn.level_sens_state=0) nieaktywny, rezerwa (magazyn.reserve_sensor=1,magazyn.reserve_sens_state=1) aktywna');
    m = await mag('s=re_magazyn2');   // magazyn.motor_1_state=0, magazyn.motor_2_state=1, magazyn.level_sens_state=1, magazyn.reserve_sens_state=0
    if (cl) ok(!m.m1 && m.m2 && !m.l29 && m.l30 && m.r29 && !m.r30, C.n + ' MAGAZYN: magazyn.motor_2_state=1 -> podajnik 2 (bm40-42), magazyn.level_sens_state=1 -> bm30 zielona, magazyn.reserve_sens_state=0 -> bm29 (370,157)');
    else ok(m.m1 === false && m.m2 === true && m.lvl === true && m.res === false, C.n + ' MAGAZYN: silnik 2 aktywny, czujnik poziomu (magazyn.level_sens_state=1) aktywny, rezerwa (magazyn.reserve_sens_state=0) nieaktywna');

    // ---------- 5. SILNIK REGUL: bq, fe, ch, sw, date (dane syntetyczne; WiFi system.wifi_signal_strength/system.wifi_connection_state, kropki paliwa, czujnik radiowy) ----------
    p = await open('s=re_home'); await p.waitForTimeout(500);
    const RS = { w: { i1: { d: 0, c: [{ t: 'v', p: 'system.wifi_connection_state', m: { 0: 0 }, g: 1 }, { t: 'bq', p: 'system.wifi_signal_strength', when: ['system.wifi_connection_state', '==', 2], r: [[null, 32, 155], [33, 65, 154], [66, null, 153]] }, { t: 'fe', p: 'system.wifi_connection_state', eq: 1, i: [153, 154, 155], per: 400 }] },
      i2: { d: 1, c: [{ t: 'ch', num: 'statystyki.how_much_fuel_left_in_tank', den: 'konfiguracja.tank_capacity', max: 29 }] }, t1: { d: 1, c: [{ t: 'x', s: { sw: ['konfiguracja.out_temp_radio_sensor_sw_ver_before_dot', 'konfiguracja.out_temp_radio_sensor_sw_ver_after_dot'], pfx: 'v' } }] }, t2: { d: 1, c: [{ t: 'x', s: { date: 'system.next_service_date_timestamp' } }] } }, pids: [] };
    const IT = [{ id: 'i1', x: 75, y: 4, w: 32, h: 23, vis: 0, k: 'img', bm: 155 }, { id: 'i2', x: 86, y: 220, w: 34, h: 29, vis: 1, k: 'img', bm: 52 }, { id: 't1', x: 247, y: 33, w: 60, h: 20, vis: 1, k: 'txt', tid: 460 }, { id: 't2', x: 40, y: 232, w: 200, h: 20, vis: 1, k: 'txt', tid: 460 }];
    const run = async (vals, test) => p.evaluate(async ([RS, IT, vals, cl, test]) => { const el = document.getElementById('c'); Object.keys(vals).forEach(k => { el._live[k] = vals[k]; });
      if (cl) { const box = el._el('div', 'scr l3'); box._u = []; el._stage.innerHTML = ''; el._stage.append(box); el._ruleLayer(box, 'X', IT, 'x', RS, p => el._live[p]); const im = [...box.querySelectorAll('img')], tx = [...box.querySelectorAll('.t')]; return { src: im.map(i => (i.getAttribute('src') || '').replace(/.*bm\//, '')), disp: im.map(i => i.style.display), clip: im.map(i => i.style.clipPath), txt: tx.map(t => t.textContent) }; }
      el._d.RU.screens.TST = RS; el._d.LAY.screens.TST = IT; const r = el._rules('TST'); return { bm: r.map(x => x.bm), show: r.map(x => x.show), px: r.map(x => x.chPx), txt: r.map(x => x.txt) }; }, [RS, IT, vals, cl, test]);
    let r = await run({ 'system.wifi_connection_state': 2, 'system.wifi_signal_strength': 10 }); const bmOf = x => cl ? +x.src[0].replace('.png', '') : x.bm[0];
    const wf = []; for (const [sig, e] of [[10, 155], [32, 155], [33, 154], [65, 154], [66, 153], [100, 153]]) { r = await run({ 'system.wifi_connection_state': 2, 'system.wifi_signal_strength': sig }); if (bmOf(r) !== e) wf.push(sig + '->' + bmOf(r) + ' oczek. ' + e); }
    ok(wf.length === 0, C.n + ' silnik: klauzula bq (WiFi system.wifi_connection_state=2): <=32 -> 155, 33..65 -> 154, >=66 -> 153' + (wf.length ? ' ' + wf.join('; ') : ''));
    r = await run({ 'system.wifi_connection_state': 0, 'system.wifi_signal_strength': 50 }); ok(cl ? r.disp[0] === 'none' : r.show[0] === false, C.n + ' silnik: system.wifi_connection_state = 0 -> ikona ukryta (klauzula v)');
    r = await run({ 'system.wifi_connection_state': 1, 'system.wifi_signal_strength': 100 }); const fr = new Set(); for (let i = 0; i < 12; i++) { const x = await run({ 'system.wifi_connection_state': 1, 'system.wifi_signal_strength': 100 }); fr.add(bmOf(x)); await sleep(150); }
    ok([...fr].every(f => [153, 154, 155].includes(f)) && fr.size >= 2, C.n + ' silnik: klauzula fe (system.wifi_connection_state = 1) animuje klatki 153/154/155, nadrzedna wobec bq (widziane: ' + [...fr].join(',') + ')');
    const chb = []; for (const [kg, cap] of [[0, 135], [3, 135], [50, 135], [135, 135], [200, 135], [100, 200], [50, 0]]) { r = await run({ 'statystyki.how_much_fuel_left_in_tank': kg, 'konfiguracja.tank_capacity': cap, 'system.wifi_connection_state': 2, 'system.wifi_signal_strength': 10 }); const e = cap > 0 ? Math.min(29, Math.floor(29 * Math.floor(100 * kg / cap) / 100)) : 0; const px = cl ? 29 - (/inset\((\d+)px/.exec(r.clip[1]) || [0, 29])[1] : r.px[1]; if (px !== e) chb.push(kg + '/' + cap + ': ' + px + ' oczek. ' + e); }
    ok(chb.length === 0, C.n + ' silnik: klauzula ch: px = floor(29*floor(100*kg/cap)/100) (odslanianie od dolu)' + (chb.length ? ' ' + chb.join('; ') : ''));
    r = await run({ 'konfiguracja.out_temp_radio_sensor_sw_ver_before_dot': 0, 'konfiguracja.out_temp_radio_sensor_sw_ver_after_dot': 0, 'system.next_service_date_timestamp': 1800000000 }); ok(r.txt.includes('v0.0') && r.txt.includes('15.1.2027'), C.n + ' silnik: zrodlo sw -> "v0.0", date -> "15.1.2027" (' + r.txt.join('|') + ')');
    await p.context().close();
  }
  await b.close(); console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); process.exit(fail ? 1 : 0); })();
