// Test klikow karty modern (PRAWDZIWA mysz, Playwright) na atrapie modulu: sprawdza zapisy (window.CALLS). NODE_PATH=$(npm root -g) node modern_click.js
const { chromium } = require('playwright'), port = process.env.PORT || 8131; let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
(async () => { const b = await chromium.launch();
  const open = async (q, w = 1000) => { const p = await b.newPage({ viewport: { width: w, height: Math.round(w * 272 / 480) + 4 } }); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; }); await p.goto(`http://localhost:${port}/dev_modern.html?w=${w}&mode=dark` + (/[?&]s=/.test(q) ? '' : '&s=full') + q); await p.waitForTimeout(700); return p; };
  const writes = p => p.evaluate(() => CALLS.filter(c => c.type.endsWith('/write')).map(c => c.key + '=' + c.value));
  const T = (p, sel) => p.locator('pelletcan-modern-card ' + sel);
  const click = async (p, sel, o) => { await T(p, sel).first().click(o); await p.waitForTimeout(250); };
  let p = await open('');
  // 1. Pulpit -> CO 1 -> Nastawy -> edycja liczby (+ i OK), zapis dopiero po OK
  await click(p, '.mt:has-text("CO 1")'); ok(await T(p, '.ttl').first().innerText().then(t => /Ogrzewanie/.test(t)), 'kafel CO 1 otwiera ekran Ogrzewanie');
  await click(p, '.btn:has-text("Nastawy")'); ok(/Nastawy/.test(await T(p, '.ttl').first().innerText()), 'Nastawy otwarte');
  await click(p, '.it >> nth=0'); ok(await T(p, '.dlg').count() === 1, 'okno edycji liczby');
  await click(p, '.dlg [data-d="1"]'); ok((await writes(p)).length === 0, 'plus nie zapisuje przed OK');
  await click(p, '.dlg .btn:has-text("OK")'); const w1 = await writes(p); ok(w1.length === 1 && /^co1.comf_temp_set=/.test(w1[0]), 'OK zapisuje nastawe CO1 (co1.comf_temp_set): ' + w1);
  await click(p, '.it >> nth=1'); await p.mouse.click(5, 5); ok(await T(p, '.dlg').count() === 0 && (await writes(p)).length === 1, 'klik poza oknem = anulowanie bez zapisu');
  await p.close();
  // 1a. kafle Pulpitu: podswietlenie = pompa pracuje, nie wlaczony tryb (decyzja wlasciciela 2026-12-22)
  p = await open(''); const tile = async (n, live) => { await p.evaluate(v => { const c = document.querySelector('pelletcan-modern-card'); Object.assign(c._live, v); c._build(false); }, live); const t = T(p, `.mt:has-text("${n}")`).first(); return [(await t.getAttribute('class')).split(' ').includes('on'), await t.locator('.s').innerText() + ((await t.locator('.q').count()) ? ' ' + await t.locator('.q').innerText() : '')]; };
  let k = await tile('CO 1', { 'co1.program': 3, 'co1.pump_state': 1, 'co1.status': 1, 'co1.needed_temp': 31 }); ok(k[0] && k[1] === 'Grzanie → 31°', 'kafel CO: pompa pracuje = swieci, ' + k[1]);
  k = await tile('CO 1', { 'co1.pump_state': 0, 'co1.status': 3 }); ok(!k[0] && /^Oczekiwanie/.test(k[1]), 'kafel CO: tryb Komfort, pompa stoi = nie swieci, ' + k[1]);
  k = await tile('CO 1', { 'co1.program': 0 }); ok(!k[0] && k[1] === 'Wyłączony', 'kafel CO: tryb wylaczony');
  k = await tile('CWU', { 'cwu.program': 3, 'cwu.pump_state': 0, 'cwu.result_temperature': 55 }); ok(!k[0] && k[1] === 'Komfort → 55°', 'kafel CWU: pompa stoi = nie swieci'); k = await tile('CWU', { 'cwu.pump_state': 1 }); ok(k[0] && k[1] === 'Grzanie → 55°', 'kafel CWU: pompa pracuje = swieci');
  await p.close();
  // 2. tryb kotla z pulpitu
  p = await open(''); await click(p, '.pill'); ok(await T(p, '.dlg .mb').count() === 4, 'okno trybu: 4 kolumny'); await click(p, '.dlg .mb >> nth=3'); ok((await writes(p)).length === 0, 'wybor trybu nie zapisuje przed OK'); await click(p, '.dlg .btn:has-text("OK")'); ok((await writes(p)).includes('kociol.program=3'), 'OK zapisuje tryb kociol.program=3 (MAN)');
  await p.close();
  // 3. zasilanie z potwierdzeniem
  p = await open(''); await click(p, '.bs[data-k="power"]'); ok(await T(p, '.dlg').count() === 1, 'okno Zasilanie'); await click(p, '.dlg [data-sw]'); await click(p, '.dlg .btn:has-text("OK")'); ok(/Wyłączyć|Włączyć/.test(await T(p, '.dlg').innerText()) && (await writes(p)).length === 0, 'potwierdzenie przed zapisem'); await click(p, '.dlg .btn:has-text("Tak")'); ok((await writes(p)).some(x => /^kociol.on_off=/.test(x)), 'zapis kociol.on_off po potwierdzeniu: ' + await writes(p));
  await p.close();
  // 4. paliwo
  p = await open(''); await click(p, '.mt:has-text("Paliwo")'); await click(p, '.dlg [data-d="15"]'); ok((await writes(p)).length === 0, 'paliwo +15 nie zapisuje przed OK'); await click(p, '.dlg .btn:has-text("OK")'); ok((await writes(p)).some(x => /^statystyki.how_much_fuel_left_in_tank=/.test(x)), 'OK zapisuje statystyki.how_much_fuel_left_in_tank'); await click(p, '.mt:has-text("Paliwo")'); await click(p, '.dlg [data-feed]'); ok((await writes(p)).includes('test_wyjsc.storage_feeder=2'), 'Podaj paliwo = test_wyjsc.storage_feeder=2 od razu');
  await p.close();
  // 5. PIN: 900 -> poziom 1
  p = await open('&screen=menu'); await click(p, '.mi:has-text("PIN")'); for (const k of ['9', '0', '0']) await click(p, `.dlg [data-k="${k}"]`); await click(p, '.dlg .btn:has-text("OK")'); ok(/1/.test(await T(p, '.hd .ib:has(svg) >> nth=1').innerText().catch(() => '')) || await T(p, '.mi:has-text("Test wyjść")').count() === 1, 'PIN 900 odblokowuje poziom 1 (Test wyjsc w menu)');
  await p.close();
  // 6. alarmy POTWIERDZ
  p = await open('&screen=alarmy'); await click(p, '.btn:has-text("POTWIERDŹ")'); ok((await p.evaluate(() => CALLS.some(c => c.type.endsWith('/alarm_ack') && c.n === 4))), 'POTWIERDZ wysyla alarm_ack n=4'); await p.close();
  // 7. program: dzien -> komfort -> OK
  p = await open('&screen=program&level=1'); await click(p, '.pgr >> nth=0'); await click(p, '.dlg [data-c="0"]'); await click(p, '.dlg .btn:has-text("OK")'); if (!(await writes(p)).length) { await click(p, '.pgr >> nth=0'); await click(p, '.dlg [data-c="1"]'); await click(p, '.dlg .btn:has-text("OK")'); }   // jedna z dwoch zmian bitu godziny zawsze rozni sie od stanu poczatkowego
  ok((await writes(p)).some(x => /^kociol.schedule_monday=/.test(x)), 'dzien Pn kotla: zapis kociol.schedule_monday po OK: ' + await writes(p)); await p.close();
  // 7a. program przed odczytem (late): bez zapisu i bez zmiany; po odczycie zmienia sie tylko jedna godzina
  p = await open('&screen=program&level=1&real=1&late=3'); await click(p, '.pgr >> nth=0'); ok(/Odczyt z kot/.test(await T(p, '.dlg .er').innerText()), 'dzien przed odczytem: komunikat'); for (const c of ['1', '0']) await click(p, `.dlg [data-c="${c}"]`); await click(p, '.dlg [data-copy]'); ok(await T(p, '.dlg h3').innerText().then(t => !/Kopiuj/.test(t)), 'dzien przed odczytem: Kopiuj nie otwiera okna');
  await click(p, '.dlg .btn:has-text("OK")'); ok((await writes(p)).length === 0, 'dzien przed odczytem: OK nic nie zapisuje: ' + await writes(p)); await click(p, '.pgr >> nth=0'); await p.waitForTimeout(6500); ok(await T(p, '.dlg .hrs i.on').count() === 12, 'odczyt doszedl przy otwartym oknie: 12 godzin komfortu');
  const hr = await T(p, '.dlg .hrs i').evaluateAll(a => a.findIndex(x => x.classList.contains('cur'))), was = (258111 >> hr) & 1; await click(p, `.dlg [data-c="${was ? 0 : 1}"]`); await click(p, '.dlg .btn:has-text("OK")'); ok((await writes(p)).join() === 'kociol.schedule_monday=' + (258111 ^ (1 << hr)), 'po odczycie zapis zmienia jedna godzine: ' + await writes(p)); await p.close();
  // 7b. konfiguracja: BIG/STD = okno wyboru, zapis dopiero po OK; przelacznik bez odczytu nic nie wysyla
  p = await open('&screen=konfiguracja&level=3'); await click(p, '.it:has-text("Główny moduł IO")'); ok(await T(p, '.dlg .opt').count() === 2 && (await writes(p)).length === 0, 'Glowny modul IO: okno wyboru, bez zapisu'); await click(p, '.dlg .opt:has-text("STD")'); await click(p, '.dlg .btn:has-text("OK")'); ok((await writes(p)).join() === 'konfiguracja.main_module_type=1', 'Glowny modul IO: zapis po OK: ' + await writes(p)); await p.close();
  p = await open('&screen=konfiguracja&level=3&real=1&late=99'); await click(p, '.it:has-text("Autokonfiguracja")'); ok((await writes(p)).length === 0 && /nie odczytano/.test(await T(p, '.dlg').innerText()), 'przelacznik bez odczytu: komunikat zamiast zapisu: ' + await writes(p)); await p.close();
  // 8. test wyjsc
  p = await open('&screen=test_wyjsc&level=1'); await click(p, '.seg span:has-text("ON") >> nth=0'); ok((await writes(p)).includes('test_wyjsc.hw1_pump=2'), 'Test wyjsc: ON = test_wyjsc.hw1_pump=2'); await p.close();
  // 9. instancja CO3: PID = baza + 2
  p = await open('&screen=co3:nastawy&level=1&s=full'); const row = T(p, '.it >> nth=0'); ok(await row.count() === 1, 'lista CO3'); await row.click(); await p.waitForTimeout(200); await click(p, '.dlg [data-d="1"]').catch(() => {}); await click(p, '.dlg .btn:has-text("OK")'); const w9 = await writes(p); ok(w9.length === 1 && /^co3.comf_temp_set=/.test(w9[0]), 'CO3: zapis na co3.comf_temp_set (co1.comf_temp_set+2): ' + w9); await p.close();
  // 10. dolna belka oryginalu: menu / paliwo / palnik / CO / zasilanie, pola nieskonfigurowane nieaktywne (scenariusz owner: CO1 + CWU)
  p = await open('&s=owner'); ok(await T(p, '.nav .bs').count() === 7, 'belka: 7 pol'); ok(await T(p, '.nav .bs.off').count() === 1, 'belka (owner: CO1+CWU): puste tylko CO2'); await click(p, '.bs[data-k="menu"]'); ok(await T(p, '.mi').count() > 5, 'belka: menu otwiera MENU');
  await click(p, '.bs[data-k="fuel"]'); ok(/Paliwo/.test(await T(p, '.dlg h3').innerText()), 'belka: paliwo otwiera okno Paliwo'); await p.mouse.click(5, 5); await click(p, '.bs[data-k="palnik"]'); ok(/Palnik/.test(await T(p, '.ttl').first().innerText()), 'belka: palnik otwiera Palnik'); await click(p, '.bs[data-k="co1"]'); ok(/Ogrzewanie/.test(await T(p, '.ttl').first().innerText()), 'belka: CO1'); await click(p, '.bs[data-k="cwu"]'); ok(/Ciepła woda/.test(await T(p, '.ttl').first().innerText()), 'belka: CWU'); await click(p, '[data-a="home"]'); ok(await T(p, '.nav .bs').count() === 7 && await T(p, '.logo').count() === 1, 'przycisk Home wraca na Pulpit');
  await click(p, '[data-k="czas"]'); ok(/Ustaw czas/.test(await T(p, '.dlg h3').innerText()), 'zegar otwiera okno Ustaw czas (podglad)'); ok((await writes(p)).length === 0, 'okno czasu nie zapisuje'); await p.close();
  console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); await b.close(); process.exit(fail ? 1 : 0); })();
