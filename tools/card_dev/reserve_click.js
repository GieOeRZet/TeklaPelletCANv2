// Regula rezerwy paliwa bez flagi magazyn.is_fuel_reserve z modulu (MEASURED w emulatorze 2026-12-10, analiza/tools/reserve_rule_probe.py): 'E' gdy paliwo statystyki.how_much_fuel_left_in_tank < rezerwa konfiguracja.fuel_reserve (SCISLE), rezerwa 0 = nigdy - OBIE karty, atrapa modulu.
// Wymaga serwerow: node server.js 8130 i node modern_server.js 8131.  NODE_PATH=$(npm root -g) node reserve_click.js [classic|modern]
const { chromium } = require('playwright'); let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
const CARDS = [{ n: 'classic', url: 'http://localhost:' + (process.env.CARD_PORT || 8130) + '/dev.html', vp: [480, 272] }, { n: 'modern', url: 'http://localhost:' + (process.env.MODERN_PORT || 8131) + '/dev_modern.html', vp: [960, 548] }];
(async () => { const b = await chromium.launch();
  for (const C of CARDS.filter(c => !process.argv[2] || c.n === process.argv[2])) {
    const p = await b.newPage({ viewport: { width: C.vp[0], height: C.vp[1] } }); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; });
    await p.goto(C.url + '?s=re_home&w=' + C.vp[0] + '&level=0'); await p.waitForTimeout(1500);
    const E = async (fuel, res) => p.evaluate(([fuel, res, k]) => { const el = document.getElementById('c'); delete el._live['magazyn.is_fuel_reserve']; delete el._read['magazyn.is_fuel_reserve']; el._live['statystyki.how_much_fuel_left_in_tank'] = fuel; el._live['konfiguracja.fuel_reserve'] = res; el._live['konfiguracja.tank_capacity'] = 135;
      if (k === 1) el._render(); else el._build(true); const r = el._root || el.shadowRoot; return k === 1 ? [...r.querySelectorAll('img')].some(i => /bm\/53\.png$/.test(i.getAttribute('src') || '') && i.style.display !== 'none') : !!el._fuelRes(); }, [fuel, res, C.n === 'classic' ? 1 : 2]);
    for (const [fuel, res, exp] of [[135, 40, false], [41, 40, false], [40, 40, false], [39, 40, true], [0, 40, true], [10, 0, false], [0, 0, false], [19, 20, true], [20, 20, false]]) { const got = await E(fuel, res); ok(got === exp, `${C.n}: bez magazyn.is_fuel_reserve, paliwo ${fuel} kg, rezerwa ${res} kg -> ${exp ? "E (rezerwa)" : "bez E"} (widze: ${got ? "E" : "bez E"})`); }
    await p.close(); }
  await b.close(); console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); process.exit(fail ? 1 : 0); })();
