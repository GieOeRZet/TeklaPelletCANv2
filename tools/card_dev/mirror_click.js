// Test trybu LUSTRA (opcja karty `mirror: true`) - OBIE karty, PRAWDZIWA mysz (Playwright) na atrapie modulu.
// Wymaga serwerow: node server.js 8130 (classic) i node modern_server.js 8131 (modern).  NODE_PATH=$(npm root -g) node mirror_click.js
// Sprawdza: (1) w mirror zadne klikniecie (kazdy element z kursorem pointer + siatka klikniec po calym ekranie) nie wywoluje ws write/alarm_ack (zliczane w callWS atrapy = 0)
// i nie otwiera zadnego okna; (2) to samo bez ostatniej linii obrony (UI sam jest nieaktywny); (3) _write/callWS(write/alarm_ack) odrzucone; (4) poziom 0 na stale
// (level ignorowany, PIN niedostepny); (5) listy = wiersze poziomu 0; (6) odczyt dziala. Bez mirror: kontrola ze klikniecia faktycznie otwieraja okna (test nie jest pusty).
const { chromium } = require('playwright'); let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
const CARDS = [
  { n: 'classic', url: 'http://localhost:' + (process.env.CARD_PORT || 8130) + '/dev.html', vp: [480, 272], dlg: '.dlgx', rows: '.prow' },
  { n: 'modern', url: 'http://localhost:' + (process.env.MODERN_PORT || 8131) + '/dev_modern.html', vp: [960, 548], dlg: '.dlg', rows: '.it' },
];
const SCREENS_ND = ['home', 'menu', 'kociol', 'cwu:nastawy', 'program', 'alarmy'];   // bez bramki ws (UI samo): wybrane ekrany
const SCREENS = ['home', 'menu', 'kociol', 'kociol:nastawy', 'palnik:nastawy', 'co1', 'co1:nastawy', 'cwu', 'cwu:nastawy', 'config', 'program', 'alarmy', 'info', 'test_wyjsc', 'internet', 'siec', 'statystyki'];
(async () => { const b = await chromium.launch();
  for (const C of CARDS.filter(c => !process.argv[2] || c.n === process.argv[2])) {   // argument: classic | modern (obie karty rownolegle w dwoch procesach)
    const open = async (q) => { const p = await b.newPage({ viewport: { width: C.vp[0], height: C.vp[1] } }); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; }); await p.goto(C.url + '?s=full&w=' + C.vp[0] + q); await p.waitForTimeout(800); return p; };
    // pomocnicze w stronie: wspolrzedne elementow z kursorem pointer (shadow root karty), liczba otwartych okien, zapisujace wywolania ws
    const ptr = p => p.evaluate(() => { const el = document.getElementById('c'), r = el.shadowRoot, o = []; r.querySelectorAll('*').forEach(e => { const b = e.getBoundingClientRect(); if (b.width < 4 || b.height < 4 || getComputedStyle(e).cursor !== 'pointer') return; const x = b.left + b.width / 2, y = b.top + b.height / 2; if (x < 0 || y < 0 || x > innerWidth || y > innerHeight) return; const t = document.elementFromPoint(x, y); const hit = r.elementFromPoint ? r.elementFromPoint(x, y) : t; if (hit && (hit === e || e.contains(hit))) o.push([Math.round(x), Math.round(y)]); }); return o; });
    const nd = p => p.evaluate(sel => document.getElementById('c').shadowRoot.querySelectorAll(sel).length, C.dlg);
    const bad = p => p.evaluate(() => CALLS.filter(c => !/\/(read|alarms|network)$/.test(c.type)).map(c => c.type));
    const reset = (p, scr) => p.evaluate(s => { const el = document.getElementById('c'); el.setConfig({ screen: s, mirror: true, level: 3 }); }, scr).then(() => p.waitForTimeout(200));
    for (const noDefence of [false, true]) {
      const p = await open('&mirror=1&level=3&screen=home'); if (noDefence) await p.evaluate(() => { const el = document.getElementById('c'); el._mirrorHass = h => h; el._hass = el._hass._mirrorOf || el._hass; });
      let clicks = 0, dlgs = 0, wr = [];
      for (const scr of (noDefence ? SCREENS_ND : SCREENS)) { if (process.env.V) console.log('  ekran', scr, clicks, new Date().toISOString().slice(14, 19));
        await reset(p, scr); const pts = await ptr(p);
        for (let i = 0; i < pts.length; i++) { await reset(p, scr); const q = await ptr(p); if (!q[i]) continue; if (process.env.V2) console.log('   klik', scr, i, q[i]); await p.mouse.click(q[i][0], q[i][1]); await p.waitForTimeout(100); clicks++; dlgs += await nd(p) ? 1 : 0; wr = wr.concat(await bad(p)); }
        await reset(p, scr); const st = 40 * (C.vp[0] / 480);   // siatka klikniec po calym ekranie
        for (let y = st / 2; y < C.vp[1]; y += st) for (let x = st / 2; x < C.vp[0]; x += st) { await p.mouse.click(x, y); await p.waitForTimeout(15); clicks++; if (await nd(p)) { dlgs++; await reset(p, scr); } if (clicks % 25 === 0) await reset(p, scr); }
        wr = wr.concat(await bad(p));
      }
      ok(wr.length === 0, C.n + (noDefence ? ' (bez bramki ws)' : '') + ': 0 wywolan write/alarm_ack w callWS po ' + clicks + ' klikach ' + (wr.length ? wr.join(',') : ''));
      ok(dlgs === 0, C.n + (noDefence ? ' (bez bramki ws)' : '') + ': zadne okno nie otworzylo sie w mirror (otwarte: ' + dlgs + ')');
      await p.close();
    }
    // bramka funkcji: _write i callWS(write/alarm_ack) odrzucone, odczyt dziala
    let p = await open('&mirror=1&level=3&screen=cwu:nastawy');
    const g = await p.evaluate(async () => { const el = document.getElementById('c'); const e1 = await el._write('kociol.program', 1); let e2 = null, e3 = null, rd = null; try { await el._hass.callWS({ type: 'pelletcan/write', key: 'kociol.program', value: 1 }); } catch (e) { e2 = e.code; } try { await el._hass.callWS({ type: 'pelletcan/alarm_ack', n: 4 }); } catch (e) { e3 = e.code; } try { rd = await el._hass.callWS({ type: 'pelletcan/read', keys: ['kociol.program'] }); } catch (e) { rd = 'ERR'; } return { e1, e2, e3, rd: typeof rd, calls: CALLS.filter(c => !/\/(read|alarms|network)$/.test(c.type)).length, lvl: el.level, unlock: el._unlock('900'), lvl2: el.level }; });
    ok(typeof g.e1 === 'string' && g.e1.length > 0, C.n + ': _write zwraca blad w mirror: ' + g.e1); ok(g.e2 === 'mirror' && g.e3 === 'mirror', C.n + ': callWS write/alarm_ack odrzucone'); ok(g.rd === 'object', C.n + ': callWS read przechodzi'); ok(g.calls === 0, C.n + ': CALLS bez zapisu po probach');
    ok(g.lvl === 0 && g.unlock === false && g.lvl2 === 0, C.n + ': poziom 0 na stale mimo level=3 i proby PIN 900 (level=' + g.lvl + ', unlock=' + g.unlock + ')');
    // listy: mirror (level=3 w configu) = te same wiersze co poziom 0 bez mirror; level=3 bez mirror ma wiecej
    const cnt = async q => { const pp = await open(q + '&screen=cwu:nastawy'); const n = await pp.evaluate(sel => document.getElementById('c').shadowRoot.querySelectorAll(sel).length, C.rows); await pp.close(); return n; };
    const nM = await cnt('&mirror=1&level=3'), n0 = await cnt('&level=0'), n3 = await cnt('&level=3'); ok(nM === n0 && n3 > n0, C.n + ': lista cwu:nastawy w mirror = wiersze poziomu 0 (' + nM + ' = ' + n0 + '; level 3 bez mirror: ' + n3 + ')');
    await p.close();
    // menu: brak wiersza PIN, brak przycisku klucza z poziomem
    p = await open('&mirror=1&level=3&screen=menu'); const mt = await p.evaluate(() => document.getElementById('c').shadowRoot.textContent); ok(!/PIN/.test(mt), C.n + ': menu bez pozycji PIN'); await p.close();
    p = await open('&level=0&screen=menu'); const mt0 = await p.evaluate(() => document.getElementById('c').shadowRoot.textContent); ok(/PIN/.test(mt0), C.n + ': kontrola - bez mirror menu ma PIN'); await p.close();
    // kontrola: bez mirror klikniecia otwieraja okna (test nie jest pusty)
    p = await open('&level=1&screen=home'); let opened = 0; { const pts = await ptr(p); for (let i = 0; i < pts.length; i++) { await p.evaluate(() => document.getElementById('c').setConfig({ screen: 'home', level: 1 })); await p.waitForTimeout(250); const q = await ptr(p); if (!q[i]) continue; await p.mouse.click(q[i][0], q[i][1]); await p.waitForTimeout(150); if (await nd(p)) opened++; } } ok(opened >= 3, C.n + ': kontrola - bez mirror klikniecia na Pulpicie otwieraja okna (' + opened + ')'); await p.close();
  }
  console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); await b.close(); process.exit(fail ? 1 : 0); })();
