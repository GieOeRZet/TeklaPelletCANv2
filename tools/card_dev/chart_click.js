// Test okna charakterystyki (wiersze-wykresy list Kociol "Wentylator wspomagajacy" i Palnik "Moc dmuchawy modulacja", 5 punktow, zapis po OK) - OBIE karty, PRAWDZIWA mysza, atrapa modulu (nic do kotla).
// Wymaga serwerow: node server.js 8130 i node modern_server.js 8131.  NODE_PATH=$(npm root -g) node chart_click.js [classic|modern]
const { chromium } = require('playwright'); let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
const CARDS = [
  { n: 'classic', url: 'http://localhost:' + (process.env.CARD_PORT || 8130) + '/dev.html', vp: [480, 272], dlg: '.dlgx', rows: '.prow' },
  { n: 'modern', url: 'http://localhost:' + (process.env.MODERN_PORT || 8131) + '/dev_modern.html', vp: [960, 548], dlg: '.dlg', rows: '.it' },
];
(async () => { const b = await chromium.launch();
  for (const C of CARDS.filter(c => !process.argv[2] || c.n === process.argv[2])) {
    const open = async q => { const p = await b.newPage({ viewport: { width: C.vp[0], height: C.vp[1] } }); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; }); await p.goto(C.url + '?s=chart&w=' + C.vp[0] + q); await p.waitForTimeout(1500); return p; };
    const rowsTxt = p => p.evaluate(sel => [...document.getElementById('c').shadowRoot.querySelectorAll(sel)].map(e => e.textContent.replace(/\s+/g, ' ').trim()), C.rows);
    const click = async (p, sel, i = 0, fx = 0.5) => { const pt = await p.evaluate(([sel, i, fx]) => { const e = [...document.getElementById('c').shadowRoot.querySelectorAll(sel)][i]; e.scrollIntoView({ block: 'center' }); const r = e.getBoundingClientRect(); return [r.x + r.width * fx, r.y + r.height / 2]; }, [sel, i, fx]); await p.mouse.click(pt[0], pt[1]); await p.waitForTimeout(300); };
    const calls = p => p.evaluate(() => CALLS.filter(c => c.type.endsWith('/write')).map(c => c.key + '=' + c.value));
    for (const [scr, label, pids, vals] of [['palnik:nastawy', 'Moc dmuchawy modulacja', ['palnik.blower_char_1', 'palnik.blower_char_2', 'palnik.blower_char_3', 'palnik.blower_char_4', 'palnik.blower_char_5'], [30, 38, 48, 54, 61]], ['kociol:nastawy', 'Wentylator wspomagaj', ['palnik.exh_fan_char_1', 'palnik.exh_fan_char_2', 'palnik.exh_fan_char_3', 'palnik.exh_fan_char_4', 'palnik.exh_fan_char_5'], [20, 30, 40, 50, 60]]]) {
      // poziom 0: wiersz nie istnieje (poziom 1)
      let p = await open('&level=0&screen=' + scr); let t = await rowsTxt(p); ok(!t.some(x => x.includes(label)), `${C.n} ${scr}: poziom 0 - brak wiersza "${label}"`); await p.close();
      p = await open('&level=1&screen=' + scr); t = await rowsTxt(p); const i = t.findIndex(x => x.includes(label));
      ok(i >= 0, `${C.n} ${scr}: poziom 1 - jest wiersz "${label}" (${t.length} wierszy)`); if (i < 0) { await p.close(); continue; }
      ok(!/^\s*Moc dmuchawy modulacja \[%\]\s*\d/.test(t[i]), `${C.n} ${scr}: wiersz bez liczby (wykres), tekst: ${t[i]}`);
      await click(p, C.rows, i);
      const dlg = await p.evaluate(sel => { const d = document.getElementById('c').shadowRoot.querySelector(sel); return d ? d.textContent.replace(/\s+/g, ' ') : null; }, C.dlg);
      ok(dlg !== null, `${C.n} ${scr}: klikniecie otwiera okno charakterystyki`);
      const nums = await p.evaluate(sel => [...document.getElementById('c').shadowRoot.querySelector(sel).querySelectorAll('text, .t')].map(e => e.textContent.trim()).filter(x => /^\d+$/.test(x)), C.dlg);
      ok(vals.every(v => nums.includes(String(v))), `${C.n} ${scr}: okno pokazuje 5 wartosci ${vals.join('/')} (widoczne: ${nums.join(',')})`);
      await p.close();
    }
    // zapis: Palnik, wybierz punkt 3 (60 %), +1 x2, OK -> zapis tylko palnik.blower_char_3 = 50
    let p = await open('&level=1&screen=palnik:nastawy'); const t = await rowsTxt(p); const i = t.findIndex(x => x.includes('Moc dmuchawy modulacja'));
    await click(p, C.rows, i);
    if (C.n === 'modern') {
      await click(p, '.dlg rect[data-i]', 2); await click(p, '.dlg [data-d="1"]'); await click(p, '.dlg [data-d="1"]');
      await click(p, '.dlg .btn.pr');
    } else {
      // classic: kolumna 3. punktu (div 60 px, cursor:pointer), przycisk ^ = pierwszy obrazek bm168, OK = obrazek w .btns
      const ctr = (js) => p.evaluate(js);
      const col = await ctr(() => { const d = [...document.getElementById('c')._root.querySelectorAll('.dlgx div')].filter(e => e.style.width === '60px' && e.style.cursor === 'pointer')[2]; const r = d.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; });
      await p.mouse.click(col[0], col[1]); await p.waitForTimeout(200);
      const up = await ctr(() => { const i = [...document.getElementById('c')._root.querySelectorAll('.dlgx img')].filter(e => /bm\/168\.png/.test(e.getAttribute('src') || ''))[0]; const r = i.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; });
      await p.mouse.click(up[0], up[1]); await p.mouse.click(up[0], up[1]); await p.waitForTimeout(200);
      const okb = await ctr(() => { const i = document.getElementById('c')._root.querySelector('.dlgx .btns img'); const r = i.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }); await p.mouse.click(okb[0], okb[1]);
    }
    await p.waitForTimeout(500); const w = await calls(p);
    ok(w.length === 1 && w[0] === 'palnik.blower_char_3=50', `${C.n}: zapis tylko zmienionego punktu: ${JSON.stringify(w)} (oczek. ["palnik.blower_char_3=50"])`);
    await p.close();
  }
  await b.close(); console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); process.exit(fail ? 1 : 0); })();
