// Test warunku wiersza "Energia" na ekranie Kociol (MEASURED w emulatorze 2026-12-09): widoczny wg typu licznika konfiguracja.energy_meter_type != 0, NIE wg wartosci statystyki.total_energy_produced - OBIE karty, atrapa modulu.
// Wymaga serwerow: node server.js 8130 i node modern_server.js 8131.  NODE_PATH=$(npm root -g) node energia_click.js [classic|modern]
const { chromium } = require('playwright'); let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
const CARDS = [{ n: 'classic', url: 'http://localhost:' + (process.env.CARD_PORT || 8130) + '/dev.html', vp: [480, 272] }, { n: 'modern', url: 'http://localhost:' + (process.env.MODERN_PORT || 8131) + '/dev_modern.html', vp: [960, 548] }];
// A: typ 2, energia 12345 -> widoczne 12345; B: typ 0, 12345 -> ukryte; C: typ 2, 0 -> widoczne "0"; D: typ 0, 0 -> ukryte
const EXP = { A: '12345', B: null, C: '0', D: null };
(async () => { const b = await chromium.launch();
  for (const C of CARDS.filter(c => !process.argv[2] || c.n === process.argv[2])) for (const k of 'ABCD') {
    const p = await b.newPage({ viewport: { width: C.vp[0], height: C.vp[1] } }); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; });
    await p.goto(C.url + '?s=energia_' + k + '&w=' + C.vp[0] + '&level=0&screen=kociol'); await p.waitForTimeout(1800);
    const txt = await p.evaluate(() => { const r = document.getElementById('c')._root || document.getElementById('c').shadowRoot; return r.textContent.replace(/\s+/g, ' '); });
    const m = C.n === 'classic' ? /Energia łącznie \[kWh\]=(\d+)/.exec(txt) : /(?:Energia[^0-9]{0,40})(\d+)\s*kWh|kWh[^0-9]{0,12}(\d+)/.exec(txt);
    const got = m ? (m[1] ?? m[2]) : null;
    ok(got === EXP[k], `${C.n} konfiguracja.energy_meter_type=${k === 'A' || k === 'C' ? 2 : 0}, statystyki.total_energy_produced=${k === 'A' || k === 'B' ? 12345 : 0}: Energia ${EXP[k] === null ? 'ukryta' : '= ' + EXP[k]} (widzę: ${got})`);
    await p.close(); }
  await b.close(); console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); process.exit(fail ? 1 : 0); })();
