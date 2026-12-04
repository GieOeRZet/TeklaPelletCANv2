// Test klikow karty modern (PRAWDZIWA mysz, Playwright) na atrapie modulu: sprawdza zapisy (window.CALLS). NODE_PATH=$(npm root -g) node modern_click.js
const { chromium } = require('playwright'), port = process.env.PORT || 8131; let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
(async () => { const b = await chromium.launch();
  const open = async (q, w = 1000) => { const p = await b.newPage({ viewport: { width: w, height: Math.round(w * 272 / 480) + 4 } }); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; }); await p.goto(`http://localhost:${port}/dev_modern.html?s=full&w=${w}&mode=dark` + q); await p.waitForTimeout(700); return p; };
  const writes = p => p.evaluate(() => CALLS.filter(c => c.type.endsWith('/write')).map(c => c.pid + '=' + c.value));
  const T = (p, sel) => p.locator('teklapelletcan-modern-card ' + sel);
  const click = async (p, sel, o) => { await T(p, sel).first().click(o); await p.waitForTimeout(250); };
  let p = await open('');
  // 1. Pulpit -> CO 1 -> Nastawy -> edycja liczby (+ i OK), zapis dopiero po OK
  await click(p, '.mt:has-text("CO 1")'); ok(await T(p, '.ttl').first().innerText().then(t => /Ogrzewanie/.test(t)), 'kafel CO 1 otwiera ekran Ogrzewanie');
  await click(p, '.btn:has-text("Nastawy")'); ok(/Nastawy/.test(await T(p, '.ttl').first().innerText()), 'Nastawy otwarte');
  await click(p, '.it >> nth=0'); ok(await T(p, '.dlg').count() === 1, 'okno edycji liczby');
  await click(p, '.dlg [data-d="1"]'); ok((await writes(p)).length === 0, 'plus nie zapisuje przed OK');
  await click(p, '.dlg .btn:has-text("OK")'); const w1 = await writes(p); ok(w1.length === 1 && /^0x2032=/.test(w1[0]), 'OK zapisuje nastawe CO1 (0x2032): ' + w1);
  await click(p, '.it >> nth=1'); await p.mouse.click(5, 5); ok(await T(p, '.dlg').count() === 0 && (await writes(p)).length === 1, 'klik poza oknem = anulowanie bez zapisu');
  await p.close();
  // 2. tryb kotla z pulpitu
  p = await open(''); await click(p, '.pill'); ok(await T(p, '.dlg .mb').count() === 4, 'okno trybu: 4 kolumny'); await click(p, '.dlg .mb >> nth=3'); ok((await writes(p)).length === 0, 'wybor trybu nie zapisuje przed OK'); await click(p, '.dlg .btn:has-text("OK")'); ok((await writes(p)).includes('0x2002=3'), 'OK zapisuje tryb 0x2002=3 (MAN)');
  await p.close();
  // 3. zasilanie z potwierdzeniem
  p = await open(''); await click(p, '.tab:has-text("Power")'); ok(await T(p, '.dlg').count() === 1, 'okno Zasilanie'); await click(p, '.dlg [data-sw]'); await click(p, '.dlg .btn:has-text("OK")'); ok(/Wyłączyć|Włączyć/.test(await T(p, '.dlg').innerText()) && (await writes(p)).length === 0, 'potwierdzenie przed zapisem'); await click(p, '.dlg .btn:has-text("Tak")'); ok((await writes(p)).some(x => /^0x2005=/.test(x)), 'zapis 0x2005 po potwierdzeniu: ' + await writes(p));
  await p.close();
  // 4. paliwo
  p = await open(''); await click(p, '.mt:has-text("Paliwo")'); await click(p, '.dlg [data-d="15"]'); ok((await writes(p)).length === 0, 'paliwo +15 nie zapisuje przed OK'); await click(p, '.dlg .btn:has-text("OK")'); ok((await writes(p)).some(x => /^0x3601=/.test(x)), 'OK zapisuje 0x3601'); await click(p, '.mt:has-text("Paliwo")'); await click(p, '.dlg [data-feed]'); ok((await writes(p)).includes('0x2259=2'), 'Podaj paliwo = 0x2259=2 od razu');
  await p.close();
  // 5. PIN: 900 -> poziom 1
  p = await open('&screen=menu'); await click(p, '.mi:has-text("PIN")'); for (const k of ['9', '0', '0']) await click(p, `.dlg [data-k="${k}"]`); await click(p, '.dlg .btn:has-text("OK")'); ok(/1/.test(await T(p, '.hd .ib:has(svg) >> nth=1').innerText().catch(() => '')) || await T(p, '.mi:has-text("Test wyjść")').count() === 1, 'PIN 900 odblokowuje poziom 1 (Test wyjsc w menu)');
  await p.close();
  // 6. alarmy POTWIERDZ
  p = await open('&screen=alarmy'); await click(p, '.btn:has-text("POTWIERDŹ")'); ok((await p.evaluate(() => CALLS.some(c => c.type.endsWith('/alarm_ack') && c.n === 4))), 'POTWIERDZ wysyla alarm_ack n=4'); await p.close();
  // 7. program: dzien -> komfort -> OK
  p = await open('&screen=program&level=1'); await click(p, '.pgr >> nth=0'); await click(p, '.dlg [data-c="1"]'); await click(p, '.dlg .btn:has-text("OK")'); ok((await writes(p)).some(x => /^0x2209=/.test(x)), 'dzien Pn kotla: zapis 0x2209 po OK: ' + await writes(p)); await p.close();
  // 8. test wyjsc
  p = await open('&screen=test_wyjsc&level=1'); await click(p, '.seg span:has-text("ON") >> nth=0'); ok((await writes(p)).includes('0x2296=2'), 'Test wyjsc: ON = 0x2296=2'); await p.close();
  // 9. instancja CO3: PID = baza + 2
  p = await open('&screen=co3:nastawy&level=1&s=full'); const row = T(p, '.it >> nth=0'); ok(await row.count() === 1, 'lista CO3'); await row.click(); await p.waitForTimeout(200); await click(p, '.dlg [data-d="1"]').catch(() => {}); await click(p, '.dlg .btn:has-text("OK")'); const w9 = await writes(p); ok(w9.length === 1 && /^0x2034=/.test(w9[0]), 'CO3: zapis na 0x2034 (0x2032+2): ' + w9); await p.close();
  console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); await b.close(); process.exit(fail ? 1 : 0); })();
