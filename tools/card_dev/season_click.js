// Test pory roku na Home (MEASURED w emulatorze 2026-12-10): ikona lato/zima liczona z konfiguracja.outside_temperature_averaged z histereza 2 C wokol progu konfiguracja.summer_time_threshold_temp (domyslnie 18) - OBIE karty, atrapa modulu.
// Sekwencja: start zima; 17.9 -> zima; 18.0 -> LATO; 17 -> lato (zatrzask); 16.1 -> lato; 16.0 -> ZIMA; 17 -> zima; 18 -> lato; system.is_summer_time z kotla jest ignorowane.
// Wymaga serwerow: node server.js 8130 i node modern_server.js 8131.  NODE_PATH=$(npm root -g) node season_click.js [classic|modern]
const { chromium } = require('playwright'); let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
const CARDS = [{ n: 'classic', url: 'http://localhost:' + (process.env.CARD_PORT || 8130) + '/dev.html', vp: [480, 272] }, { n: 'modern', url: 'http://localhost:' + (process.env.MODERN_PORT || 8131) + '/dev_modern.html', vp: [960, 548] }];
(async () => { const b = await chromium.launch();
  for (const C of CARDS.filter(c => !process.argv[2] || c.n === process.argv[2])) {
    const p = await b.newPage({ viewport: { width: C.vp[0], height: C.vp[1] } }); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; });
    await p.goto(C.url + '?s=season&w=' + C.vp[0] + '&level=0'); await p.waitForTimeout(1500);
    const state = async (t, z) => { await p.evaluate(([t, z]) => { const el = document.getElementById('c'); el._live['konfiguracja.outside_temperature_averaged'] = t; el._live['konfiguracja.outside_temperature'] = t; if (z !== undefined) el._live['system.is_summer_time'] = z; if (el._render) el._render(); }, [t, z]); await p.waitForTimeout(500);
      return p.evaluate(() => { const r = document.getElementById('c')._root || document.getElementById('c').shadowRoot; const im = [...r.querySelectorAll('img')].map(e => e.getAttribute('src') || '').some(x => /bm\/180\.png$/.test(x)); const sw = [...r.querySelectorAll('img')].map(e => e.getAttribute('src') || '').some(x => /bm\/181\.png$/.test(x)); const tx = r.textContent; return im ? 'lato' : sw ? 'zima' : (tx.includes('☀') ? 'lato' : tx.includes('❄') ? 'zima' : '?'); }); };
    const seq = [[5, 'zima'], [17.9, 'zima'], [18, 'lato'], [17, 'lato'], [16.1, 'lato'], [16, 'zima'], [17, 'zima'], [18, 'lato']];
    for (const [t, exp] of seq) { const got = await state(t); ok(got === exp, `${C.n}: konfiguracja.outside_temperature_averaged = ${t} C -> ${exp} (widze: ${got})`); }
    const g = await state(5, 1); ok(g === 'zima', `${C.n}: system.is_summer_time = 1 z kotla jest ignorowane przy 5 C (widze: ${g})`);
    await p.close(); }
  await b.close(); console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); process.exit(fail ? 1 : 0); })();
