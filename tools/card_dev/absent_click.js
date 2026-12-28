// Test ukrywania parametrow nieobecnych w kotle (docs/KARTA_ABSENT.md) - OBIE karty, PRAWDZIWA mysza (Playwright) na atrapie modulu z symulacja `?absent=...`.
// Wymaga serwerow: node server.js 8130 (classic) i node modern_server.js 8131 (modern).  NODE_PATH=$(npm root -g) node absent_click.js [classic|modern]
// Sprawdza: lista CO1 z absent co1.temp_for_m10c nie ma wiersza "-10" (ani etykiety), pozostale wiersze OK; grupa poziomu 1 bez wierszy znika razem z naglowkiem; wiersz Nazwa (co1.circuit_name_part1) znika;
// bez absent / z pustym '_absent: []' / ze starym modulem (bez pola) - wiersze jak dotad; '_absent' nie jest traktowane jak PID; PID, ktory dostal wartosc, wraca; Konfiguracja (konfiguracja.summer_time_threshold_temp); mirror to samo;
// klikniecie PRAWDZIWA mysza w wiersz po ukryciu sasiada otwiera okno wlasciwego parametru (indeksy wierszy nie przesunely sie).
const { chromium } = require('playwright'); let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
const CARDS = [
  { n: 'classic', url: 'http://localhost:' + (process.env.CARD_PORT || 8130) + '/dev.html', vp: [480, 272], dlg: '.dlgx', rows: '.prow' },
  { n: 'modern', url: 'http://localhost:' + (process.env.MODERN_PORT || 8131) + '/dev_modern.html', vp: [960, 548], dlg: '.dlg', rows: '.it' },
];
const L1 = ['co1.source', 'co1.delta_source', 'co1.room_temp_sensor_type', 'co1.max_temp', 'co1.sensor_use', 'co1.correction_factor', 'co1.temp_lowering', 'co1.min_ch_temp_for_pump', 'co1.mixer_opening_time', 'co1.permanent_pump', 'co1.tch_lowering_for_energy_consumption_reduction'];   // PID-y wierszy poziomu 1 listy CO1
(async () => { const b = await chromium.launch();
  for (const C of CARDS.filter(c => !process.argv[2] || c.n === process.argv[2])) {
    const open = async (q) => { const p = await b.newPage({ viewport: { width: C.vp[0], height: C.vp[1] } }); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; }); await p.goto(C.url + '?s=full&w=' + C.vp[0] + q); await p.waitForTimeout(1200); return p; };
    const txt = p => p.evaluate(sel => [...document.getElementById('c').shadowRoot.querySelectorAll(sel)].map(e => e.textContent.replace(/\s+/g, ' ').trim()), C.rows);
    const base = await open('&level=1&screen=co1:nastawy'); const t0 = await txt(base); await base.close();
    ok(t0.length >= 20 && t0.some(t => /-10/.test(t)) && t0.some(t => /Nazwa/.test(t)), C.n + ': baza (bez absent): lista CO1 poziom 1 ma wiersz -10 i Nazwa (' + t0.length + ' wierszy)');
    // 1) absent co1.temp_for_m10c
    let p = await open('&level=1&screen=co1:nastawy&absent=co1.temp_for_m10c'); let t = await txt(p);
    ok(!t.some(x => /-10/.test(x)), C.n + ': absent=co1.temp_for_m10c: brak wiersza "-10" (ani etykiety)'); ok(t.length === t0.length - 1, C.n + ': pozostale wiersze bez zmian (' + t.length + ' = ' + (t0.length - 1) + ')');
    ok(t.some(x => /-20/.test(x)) && t.some(x => / 0\s?°C/.test(x) || /dla\s+0/.test(x)), C.n + ': sasiednie wiersze (-20, 0) sa');
    ok(!t.some(x => /…/.test(x) && /-10/.test(x)), C.n + ': brak "..." przy ukrytym wierszu');
    // klikniecie w wiersz po ukrytym: otwiera okno wlasciwego parametru (indeks nie przesuniety)
    const lab = t.findIndex(x => /dla\s+0\s?°C/.test(x)); const pt = await p.evaluate(([sel, i]) => { const e = [...document.getElementById('c').shadowRoot.querySelectorAll(sel)][i]; e.scrollIntoView({ block: 'center' }); const r = e.getBoundingClientRect(); return [r.x + r.width / 3, r.y + r.height / 2]; }, [C.rows, lab]);
    await p.mouse.click(pt[0], pt[1]); await p.waitForTimeout(400); const dl = await p.evaluate(sel => [...document.getElementById('c').shadowRoot.querySelectorAll(sel)].map(e => e.textContent.replace(/\s+/g, ' ')).join('|'), C.dlg);
    ok(/dla\s+0\s?°C/.test(dl) && !/-10|-20/.test(dl), C.n + ': klik w wiersz za ukrytym otwiera okno "...0°C" (okno: ' + dl.slice(0, 50) + ')'); await p.close();
    // 2) cala grupa poziomu 1 absent + Nazwa: naglowek znika
    p = await open('&level=1&screen=co1:nastawy&absent=' + L1.join(',') + ',co1.circuit_name_part1'); t = await txt(p);
    const hdr = C.n === 'classic' ? 1 : 0, sp = await p.evaluate(() => document.getElementById('c').shadowRoot.querySelectorAll('.sp').length);   // classic: naglowek grupy to wiersz .prow; modern: osobny .sp
    ok(t.length === t0.length - L1.length - 1 - hdr && (C.n === 'classic' || sp === 0), C.n + ': grupa poziomu 1 bez wierszy znika razem z naglowkiem (' + t.length + ' = ' + (t0.length - L1.length - 1 - hdr) + ', .sp=' + sp + ')'); ok(!t.some(x => /Nazwa/.test(x)), C.n + ': wiersz Nazwa znika (czesc 1 nieobecna)');
    await p.close();
    // 3) absent= (pusta lista) i stary modul (bez pola): jak baza
    for (const [q, nm] of [['&absent=', "'_absent: []'"], ['', 'stary modul (bez pola)']]) { p = await open('&level=1&screen=co1:nastawy' + q); t = await txt(p); ok(t.length === t0.length, C.n + ': ' + nm + ': wszystkie wiersze jak dotad (' + t.length + ')'); await p.close(); }
    // 4) _merge: klucz '_absent' nie jest PID; PID z wartoscia wraca
    p = await open('&level=1&screen=co1:nastawy&absent=co1.temp_for_m10c'); const m = await p.evaluate(() => { const el = document.getElementById('c'); const a = Object.keys(el._read).filter(k => !k.includes('.')); const had = el._absent.has('co1.temp_for_m10c'); el._merge({ 'co1.temp_for_m10c': 7.5 }); const back = el._absent.has('co1.temp_for_m10c'); el._merge({ _absent: ['co1.temp_for_m10c', 'zly', 5] }); return { a, had, back, again: el._absent.has('co1.temp_for_m10c'), sz: el._absent.size }; });
    ok(m.a.length === 0 && m.had && !m.back && m.again && m.sz === 1, C.n + ': _merge: _absent nie trafia do _read, PID z wartoscia wychodzi z _absent, nieprawidlowe wpisy ignorowane (' + JSON.stringify(m) + ')');
    await p.close();
    // 5) Konfiguracja konfiguracja.summer_time_threshold_temp
    const cb = await open('&level=0&screen=config'); const c0 = await txt(cb); await cb.close(); p = await open('&level=0&screen=config&absent=konfiguracja.summer_time_threshold_temp'); t = await txt(p);
    ok(c0.some(x => /lato/i.test(x)) && t.length === c0.length - 1 && !t.some(x => /przełączenia na lato/i.test(x)), C.n + ': Konfiguracja: absent=konfiguracja.summer_time_threshold_temp ukrywa "Temperatura przelaczenia na lato" (' + c0.length + ' -> ' + t.length + ')'); await p.close();
    // 6) mirror: to samo
    p = await open('&mirror=1&screen=co1:nastawy&absent=co1.temp_for_m10c'); t = await txt(p); const pm = await open('&mirror=1&screen=co1:nastawy'); const tm = await txt(pm); await pm.close();
    ok(tm.length >= 10 && t.length === tm.length - 1 && !t.some(x => /-10/.test(x)), C.n + ': mirror: ukrywanie dziala tak samo (' + tm.length + ' -> ' + t.length + ')'); await p.close();
    // 7) real=1 (wartosci tylko przez 'read'): absent dziala takze przy odczycie przez read
    p = await open('&real=1&level=1&screen=co1:nastawy&absent=co1.temp_for_m10c'); t = await txt(p); ok(!t.some(x => /-10/.test(x)) && t.length === t0.length - 1, C.n + ': real=1 + absent: wiersz ukryty (' + t.length + ')'); await p.close();
  }
  await b.close(); console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); process.exit(fail ? 1 : 0);
})();
