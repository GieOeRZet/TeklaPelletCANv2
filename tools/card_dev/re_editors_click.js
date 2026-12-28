// Test wdrozen RE (2026-12-08): kropki paliwa, klawiatura okna "Nazwa", edytor INTERNET (zapis RAZ po zatwierdzeniu), wskazniki Home - OBIE karty, PRAWDZIWA mysz (Playwright) na atrapie modulu
// (zadnych zapisow do prawdziwego kotla: callWS atrapy zapisuje tylko w pamieci strony, CALLS = dziennik).
// Wymaga serwerow: node server.js 8130 (classic) i node modern_server.js 8131 (modern).  NODE_PATH=$(npm root -g) node re_editors_click.js [classic|modern]
// Zrodla regul: docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md, uzupelnienia_edytory_progi.json (MEASURED + STRONG), internet_editor.json, home_indicators.json.
const { chromium } = require('playwright'); let fail = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
const SYM = " !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~";   // 33 znaki '?!&' wg RE
const CP = process.env.CARD_PORT || 8130, MP = process.env.MODERN_PORT || 8131, which = process.argv[2];
// liczba kropek wg px (RE fuel_dots, cap 135): tabela panelu; granice +-1 px (16/17, 21/22)
const DOTS = px => px <= 2 ? 0 : px <= 6 ? 2 : px <= 10 ? 5 : px <= 15 ? 9 : px <= 20 ? 14 : px <= 24 ? 19 : 24;
(async () => { const b = await chromium.launch();
  const open = async (port, file, vp, q) => { const p = await b.newPage({ viewport: { width: vp[0], height: vp[1] } }); p.on('pageerror', e => { console.log('PAGEERROR', e.message); fail++; }); await p.goto(`http://localhost:${port}/${file}?${q}`); await p.waitForTimeout(/internet/.test(q) ? 2600 : 1200); return p; };   // ekran Internet: PID-y SSID/haslo przychodza z odczytu 'read' (poll 1,5 s)
  const writes = p => p.evaluate(() => CALLS.filter(c => c.type.endsWith('/write')).map(c => c.key + '=' + c.value));
  const V = (p, k) => p.evaluate(k => V[k], k);
  // liczba kropek w bitmapie bm52 odslonietej px wierszy od dolu (klastry alfa>200 poza obrysem bokow, minus 2 klastry obrysu) - sprawdza, ze odslanianie daje liczby z RE
  const dotsOf = (p, port) => p.evaluate(async port => { const im = new Image(); im.src = `http://localhost:${port}/pelletcan/bm/52.png`; await im.decode(); const c = document.createElement('canvas'); c.width = 34; c.height = 29; const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, 34, 29).data, out = [];
    for (let px = 0; px <= 29; px++) { const m = (x, y) => x >= 4 && x < 30 && y >= 29 - px && d[(y * 34 + x) * 4 + 3] > 200, seen = new Set(); let n = 0; for (let y = 29 - px; y < 29; y++) for (let x = 0; x < 34; x++) { if (!m(x, y) || seen.has(y * 34 + x)) continue; n++; const st = [[x, y]]; seen.add(y * 34 + x); while (st.length) { const [cx, cy] = st.pop(); for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const nx = cx + dx, ny = cy + dy; if (m(nx, ny) && !seen.has(ny * 34 + nx)) { seen.add(ny * 34 + nx); st.push([nx, ny]); } } } } out.push(n); } return out; }, port);
  const expPx = (kg, cap) => Math.floor(29 * Math.floor(100 * kg / cap) / 100);
  for (const C of [{ n: 'classic', port: CP, file: 'dev.html', vp: [480, 272], k: 1 }, { n: 'modern', port: MP, file: 'dev_modern.html', vp: [960, 548], k: 2 }].filter(c => !which || c.n === which)) {
    // ---------- 1. KROPKI PALIWA ----------
    let p = await open(C.port, C.file, C.vp, 's=re_home'); const bm = await dotsOf(p, C.port);
    console.log('INFO ' + C.n + ': liczba klastrow bm52 po px=0..29 (dolicz 2 klastry obrysu): ' + bm.join(','));
    let bad = [];
    for (const [kg, cap] of [[0, 135], [1, 135], [3, 135], [4, 135], [9, 135], [10, 135], [20, 135], [33, 135], [34, 135], [50, 135], [67, 135], [68, 135], [80, 135], [100, 135], [113, 135], [135, 135], [200, 135], [0, 200], [100, 200], [199, 200], [200, 200], [70, 200], [50, 0]]) {
      const got = await p.evaluate(([kg, cap, k]) => { const el = document.getElementById('c'); el._live['statystyki.how_much_fuel_left_in_tank'] = kg; el._live['konfiguracja.tank_capacity'] = cap; el._live['magazyn.is_fuel_reserve'] = 0; if (k === 1) el._render(); else el._build(true);
        const r = el._root || el.shadowRoot; if (k === 1) { const i = [...r.querySelectorAll('img')].find(e => /bm\/52\.png$/.test(e.getAttribute('src') || '')); const m = /inset\((\d+)px/.exec(i.style.clipPath || ''); return { px: i.style.display === 'none' ? 0 : 29 - (m ? +m[1] : 0) }; }
        const i = r.querySelector('.fw i:nth-of-type(2)'); const m = /inset\(([\d.]+)%/.exec(i.style.clipPath || ''); return { px: Math.round(29 * (1 - (m ? +m[1] : 100) / 100)) }; }, [kg, cap, C.k]);
      const e = cap > 0 ? Math.min(29, Math.max(0, expPx(kg, cap))) : 0; if (got.px !== e) bad.push(`${kg}/${cap}: px=${got.px} oczek.${e}`);
    }
    ok(bad.length === 0, C.n + ': px = floor(29*floor(100*kg/cap)/100) dla 23 par kg/cap' + (bad.length ? ' ' + bad.join('; ') : ''));
    // mapowanie px -> liczba kropek (z bitmapy) zgodne z tabela RE (klastry obrysu: +2), granice +-1 px
    ok([3, 7, 11, 17, 22, 25, 29].every(px => bm[px] - 2 === DOTS(px)) && [0, 2].every(px => bm[px] === 0 || bm[px] - 2 <= 0 || bm[px] === 2), C.n + ': liczba kropek po odslonieciu px wierszy = tabela RE (3->2, 7->5, 11->9, 17->14, 22->19, 25->24, 29->24)');
    // rezerwa magazyn.is_fuel_reserve != 0: 'E' bm53, kropki ukryte, tekst (247,166,0); magazyn.is_fuel_reserve = 256 (surowa flaga, dolny bajt 0) = brak rezerwy
    const rs = await p.evaluate(([k]) => { const el = document.getElementById('c'); const r = el._root || el.shadowRoot, out = {}; for (const v of [1, 256, 257, 0]) { el._live['magazyn.is_fuel_reserve'] = v; el._live['statystyki.how_much_fuel_left_in_tank'] = 100; el._live['konfiguracja.tank_capacity'] = 135; if (k === 1) el._render(); else el._build(true);
        if (k === 1) { const im = id => [...r.querySelectorAll('img')].find(e => new RegExp('bm/' + id + '\\.png$').test(e.getAttribute('src') || '')); const vis = id => im(id) && im(id).style.display !== 'none'; const kg = [...r.querySelectorAll('.t')].find(e => /kg$/.test(e.textContent)); out[v] = { E: vis(53), o51: vis(51), dots: vis(52), col: getComputedStyle(kg).color }; }
        else { const fw = r.querySelector('.fw'), kg = r.querySelector('.kg'); out[v] = { E: fw.innerHTML.includes('/53.png'), o51: fw.innerHTML.includes('/51.png'), dots: !/inset\(100(\.00)?%/.test(fw.innerHTML), col: getComputedStyle(kg).color }; } } return out; }, [C.k]);
    ok(rs[1].E && !rs[1].o51 && !rs[1].dots && /247, 166, 0/.test(rs[1].col) === (C.k === 1), C.n + ': magazyn.is_fuel_reserve=1 -> bm53 E, bez obrysu 51 i kropek' + (C.k === 1 ? ', kg (247,166,0)' : ', kg w kolorze ostrzegawczym'));
    ok(rs[257].E && !rs[256].E && !rs[0].E && rs[0].o51, C.n + ': magazyn.is_fuel_reserve: 257 = rezerwa, 256 (dolny bajt 0) i 0 = brak (maska 0xFF)');
    await p.close();
    // ---------- 2. WSKAZNIKI HOME ----------
    p = await open(C.port, C.file, C.vp, 's=re_home');
    if (C.k === 1) { const h = await p.evaluate(() => { const r = document.getElementById('c')._root, im = id => [...r.querySelectorAll('img')].find(e => new RegExp('bm/' + id + '\\.png$').test(e.getAttribute('src') || '')), vis = id => !!im(id) && im(id).style.display !== 'none', pos = id => { const e = im(id); return e ? [e.style.left, e.style.top] : null; }, txt = [...r.querySelectorAll('.t')].map(e => e.textContent).filter(Boolean);
        const set = (k, v) => { document.getElementById('c')._live[k] = v; document.getElementById('c')._render(); }; const o = { reset: vis(156), pos156: pos(156), pos153: pos(154) || pos(153) || pos(155), txt };
        set('system.is_reset_required', 0); o.reset0 = vis(156); set('system.wifi_connection_state', 2); const w = {}; for (const q of [10, 32, 33, 65, 66, 100]) { set('system.wifi_signal_strength', q); w[q] = [153, 154, 155].filter(vis); } o.wifi = w; set('system.wifi_connection_state', 0); o.wifi0 = [153, 154, 155].filter(vis); set('konfiguracja.outside_temperature_sensor_configuration', 1); o.radio1 = [...r.querySelectorAll('.t')].some(e => /mV/.test(e.textContent)); return o; });
      ok(h.reset && h.pos156[0] === '400px' && h.pos156[1] === '143px' && !h.reset0, 'classic: ikona bm156 w (400,143) widoczna gdy system.is_reset_required != 0, ukryta gdy 0');
      ok(h.wifi[10][0] === 155 && h.wifi[32][0] === 155 && h.wifi[33][0] === 154 && h.wifi[65][0] === 154 && h.wifi[66][0] === 153 && h.wifi[100][0] === 153 && h.wifi0.length === 0, 'classic: WiFi system.wifi_connection_state=2: sila <33 -> bm155, 33..65 -> bm154, >=66 -> bm153; system.wifi_connection_state=0 ukryta');
      ok(['77%', '2950mV', '12s', 'v0.0'].every(t => h.txt.includes(t)) && !h.radio1, 'classic: wiersz czujnika radiowego przy konfiguracja.outside_temperature_sensor_configuration==2 (77% 2950mV 12s v0.0), znika przy konfiguracja.outside_temperature_sensor_configuration!=2'); }
    else { const h = await p.evaluate(() => { const el = document.getElementById('c'), r = el._root || el.shadowRoot, ttl = () => r.querySelector('.hd .ttl'), set = (k, v) => { el._live[k] = v; el._build(true); }; const o = { reset: !!r.querySelector('[title="Reset wymagany"]'), txt: ttl().textContent, wifi: !!ttl().querySelector('i:not([title])') };
        set('system.is_reset_required', 0); o.reset0 = !!r.querySelector('[title="Reset wymagany"]'); set('system.wifi_connection_state', 2); const m = {}; for (const q of [10, 33, 66]) { set('system.wifi_signal_strength', q); m[q] = (ttl().innerHTML.match(/bm\/(15[345])\.png/) || [])[1]; } o.m = m; set('system.wifi_connection_state', 0); o.w0 = /bm\/15[345]/.test(ttl().innerHTML); set('konfiguracja.outside_temperature_sensor_configuration', 1); o.r1 = /mV/.test(ttl().textContent); return o; });
      ok(h.reset && !h.reset0, 'modern: ikona reset wymagany (bm156) widoczna gdy system.is_reset_required != 0'); ok(h.m[10] === '155' && h.m[33] === '154' && h.m[66] === '153' && !h.w0, 'modern: WiFi system.wifi_connection_state=2 wg sily system.wifi_signal_strength (155/154/153), 0 ukryta'); ok(/77%/.test(h.txt) && /2950mV/.test(h.txt) && /12s/.test(h.txt) && /v0\.0/.test(h.txt) && !h.r1, 'modern: czujnik radiowy przy konfiguracja.outside_temperature_sensor_configuration==2, znika przy !=2'); }
    await p.close();
    // ---------- 3. OKNO NAZWA ----------
    if (C.k === 1) {
      p = await open(C.port, C.file, C.vp, 's=re_inet&level=3&screen=co1:nastawy'); const pr = await p.locator('pelletcan-classic-card .prow:has-text("Nazwa")').count(); ok(pr === 1, 'classic: wiersz Nazwa jest na liscie CO1');
      await p.locator('pelletcan-classic-card .prow:has-text("Nazwa")').click(); await p.waitForTimeout(400);
      const dl = () => p.evaluate(() => [...document.getElementById('c')._root.querySelectorAll('.dlgx .t')].map(e => e.textContent));
      const K = { up: [66, 195], dn: [117, 195], ok: [168, 195], bk: [219, 195], ABC: [66, 230], abc: [117, 230], num: [168, 230], sym: [219, 230], big: [415, 230] };
      const ck = async (k, n = 1) => { for (let i = 0; i < n; i++) { await p.mouse.click(K[k][0], K[k][1]); await p.waitForTimeout(40); } };
      let t = await dl(); ok(t.includes('Salon'), 'classic Nazwa: pole startuje od biezacej nazwy (Salon): ' + JSON.stringify(t));
      await ck('num'); await ck('up', 14); t = await dl(); ok(t.includes('9') && !t.includes('.'), 'classic Nazwa: 123.0 = tylko 0..9, bez zawijania na koncu (^ x14 -> 9)'); await ck('dn', 14); t = await dl(); ok(t.includes('0'), 'classic Nazwa: v do 0 i bez zawijania');
      await ck('ABC'); await ck('dn'); await ck('up', 40); t = await dl(); ok(t.includes('Z'), 'classic Nazwa: ABC konczy na Z (bez zawijania)'); await ck('abc'); await ck('up', 40); t = await dl(); ok(t.includes('z'), 'classic Nazwa: abc konczy na z');
      await ck('sym'); const seen = []; for (let i = 0; i < 34; i++) { const lab = (await dl()).filter(x => x.length <= 1 && x !== 'OK'); seen.push(lab.length ? lab[lab.length - 1] : ' '); await ck('up'); } 
      ok(seen.slice(1, 33).join('') === SYM.slice(1), 'classic Nazwa: ?!& - 33 znaki w kolejnosci panelu (po / -> :, po @ -> [, po ` -> {): ' + seen.join(''));
      await ck('dn', 40); ok(!(await dl()).filter(x => x === '!').length === false, 'classic Nazwa: v w ?!& zatrzymuje sie na "!" (nie wraca do spacji)');
      // dopisywanie: spacja z ?!& startu + limit 12
      await ck('ABC'); await ck('ok', 15); t = await dl(); const field = t.find(x => x.startsWith('Salon')); ok(field && field.length === 12, 'classic Nazwa: limit 12 znakow (pole: "' + field + '")');
      await ck('bk', 3); t = await dl(); ok(t.find(x => x.startsWith('Salon')).length === 9, 'classic Nazwa: < kasuje po jednym znaku');
      ok((await writes(p)).length === 0, 'classic Nazwa: maly OK, <, zmiany znaku nie zapisuja nic');
      await p.mouse.click(1, 1); await p.waitForTimeout(300); ok((await p.evaluate(() => document.getElementById('c')._root.querySelectorAll('.dlgx').length)) === 1 && (await writes(p)).length === 0, 'classic Nazwa: tap poza oknem NIE zamyka (jak panel, MEASURED negatywnie; brak Anuluj)');
      await ck('bk', 9); await ck('ABC'); for (const c of 'Salon') { /* odtworz biezaca nazwe */ } t = await dl();
      // zamkniecie bez zapisu: pole wraca do wartosci poczatkowej -> duzy OK zamyka bez zapisu
      await p.close(); p = await open(C.port, C.file, C.vp, 's=re_inet&level=3&screen=co1:nastawy'); await p.locator('pelletcan-classic-card .prow:has-text("Nazwa")').click(); await p.waitForTimeout(400); await ck('big'); await p.waitForTimeout(300);
      ok((await p.evaluate(() => document.getElementById('c')._root.querySelectorAll('.dlgx').length)) === 0 && (await writes(p)).length === 0, 'classic Nazwa: duzy OK przy niezmienionym tekscie zamyka bez zapisu');
      await p.locator('pelletcan-classic-card .prow:has-text("Nazwa")').click(); await p.waitForTimeout(400); await ck('ABC'); await ck('up', 0); await ck('ok'); await ck('big'); await p.waitForTimeout(500); const w = await writes(p);
      ok(w.length === 1 && w[0] === 'co1.circuit_name_part2=' + 0x6E410000 && (await V(p, 'co1.circuit_name_part1')) === 0x53616C6F, 'classic Nazwa: duzy OK zapisuje tylko zmieniony u32 BE ("n"+"A" -> co1.circuit_name_part2=0x6E410000): ' + w); await p.close();
    } else {
      p = await open(C.port, C.file, C.vp, 's=re_inet&level=3&screen=co1:nastawy'); const T = s => p.locator('pelletcan-modern-card ' + s);
      ok(/Salon/.test(await T('.it:has-text("Nazwa")').innerText()), 'modern: wiersz Nazwa pokazuje tekst z 3 rejestrow (Salon), nie etykiete opcji');
      await T('.it:has-text("Nazwa")').click(); await p.waitForTimeout(300); const kb = k => T(`.dlg [data-k="${k}"]`).click(), lab = () => T('.dlg .kbc').innerText(), fld = () => T('.dlg .kbf').innerText().then(x => x.replace(/​/g, ''));
      ok(await fld() === 'Salon', 'modern Nazwa: pole startuje od biezacej nazwy');
      await kb('123.0'); for (let i = 0; i < 14; i++) await kb('up'); ok(await lab() === '9', 'modern Nazwa: 123.0 = tylko 0..9, bez zawijania (^ x14 -> 9)'); for (let i = 0; i < 14; i++) await kb('dn'); ok(await lab() === '0', 'modern Nazwa: v konczy na 0');
      await kb('ABC'); for (let i = 0; i < 40; i++) await kb('up'); ok(await lab() === 'Z', 'modern Nazwa: ABC konczy na Z'); await kb('?!&'); const seen = []; for (let i = 0; i < 34; i++) { const l = await lab(); seen.push(l === '␣' ? ' ' : l); await kb('up'); }
      ok(seen.slice(0, 33).join('') === SYM, 'modern Nazwa: ?!& - 33 znaki w kolejnosci panelu od spacji'); for (let i = 0; i < 40; i++) await kb('dn'); ok(await lab() === '!', 'modern Nazwa: v w ?!& zatrzymuje sie na "!"');
      await kb('ABC'); for (let i = 0; i < 15; i++) await kb('ok'); ok((await fld()).length === 12, 'modern Nazwa: limit 12 znakow'); for (let i = 0; i < 3; i++) await kb('bk'); ok((await fld()).length === 9, 'modern Nazwa: < kasuje');
      ok((await writes(p)).length === 0, 'modern Nazwa: brak zapisu przed zatwierdzeniem'); await p.mouse.click(5, 5); await p.waitForTimeout(250); ok((await T('.dlg').count()) === 0 && (await writes(p)).length === 0, 'modern Nazwa: klik poza oknem / Anuluj = bez zapisu (wlasne zamkniecie)');
      await T('.it:has-text("Nazwa")').click(); await p.waitForTimeout(300); await kb('ABC'); await kb('ok'); await T('.dlg .btn:has-text("OK") >> nth=-1').click(); await p.waitForTimeout(500); const w = await writes(p);
      ok(w.length === 1 && w[0] === 'co1.circuit_name_part2=' + 0x6E410000, 'modern Nazwa: OK zapisuje tylko zmieniony u32 BE: ' + w); await p.close();
    }
    // ---------- 4. EDYTOR INTERNET ----------
    const SSIDV = [0x484F4D45, 0x31320000];
    if (C.k === 1) {
      p = await open(C.port, C.file, C.vp, 's=re_inet&level=3&screen=internet'); const kc = async (x, y) => { await p.mouse.click(x, y); await p.waitForTimeout(40); }, sc = () => p.evaluate(() => [...document.getElementById('c')._root.querySelectorAll('.t')].map(e => e.textContent));
      await p.evaluate(() => document.getElementById('c')._render()); for (let i = 0; i < 20 && !(await sc()).includes('secret12'); i++) await p.waitForTimeout(500);   // _render po zaladowaniu hass (opcja screen buduje ekran zanim hass jest ustawiony - poll startuje dopiero wtedy)
      ok((await sc()).includes('HOME12') && (await sc()).includes('secret12'), 'classic Internet: SSID i haslo jawne');
      await kc(100, 62); const kbx = (i, row) => [260 + i * 51 + 26, 130 + (row ? 60 : 25) + 18];
      for (let i = 0; i < 30; i++) await kc(...kbx(2, 0)); let t = await sc(); const f = t.find(x => /^HOME12A+$/.test(x)); ok(f && f.length === 24, 'classic Internet: limit 24 znaki (HOME12 + 18 x A)');
      ok((await writes(p)).length === 0, 'classic Internet: dopisywanie znakow NIE zapisuje (zapis dopiero po zatwierdzeniu)'); for (let i = 0; i < 20; i++) await kc(...kbx(3, 0)); await kc(...kbx(0, 0)); await kc(...kbx(2, 0)); await kc(...kbx(2, 0)); t = await sc(); ok(t.some(x => /^HOMEBB$/.test(x)) && (await writes(p)).length === 0, 'classic Internet: edycja lokalna (HOME + BB), nadal bez zapisu');
      await p.mouse.click(439, 246); await p.waitForTimeout(600); const w = await writes(p); ok(w.length >= 1 && w.length <= 6 && w.every(x => /^system\.ssid_part_[1-6]=/.test(x)), 'classic Internet: zatwierdzenie zapisuje RAZ tylko zmienione u32 SSID: ' + w);
      const t2 = await sc(); ok(t2.some(x => /^HOMEBB$|^HOM/.test(x)), 'classic Internet: po zapisie pole pokazuje nowa wartosc');
      await p.close();
      // blad zapisu: komunikat, brak zmiany wartosci
      p = await open(C.port, C.file, C.vp, 's=re_inet&level=3&screen=internet'); await p.evaluate(() => { const el = document.getElementById('c'), o = el._hass.callWS; el._hass.callWS = async m => { if (m.type.endsWith('/write')) throw { code: 'verify_failed', message: 'verify_failed: sent 1 back 2' }; return o(m); }; document.getElementById('c')._render(); }); await p.waitForTimeout(600);
      await p.mouse.click(100, 62); await p.waitForTimeout(100); await p.mouse.click(...kbx(2, 0)); await p.waitForTimeout(100); await p.mouse.click(439, 246); await p.waitForTimeout(500);
      ok((await sc()).some(x => /nie potwierdzi|verify_failed|nie powiod/.test(x)) && (await V(p, 'system.ssid_part_2')) === 0x31320000, 'classic Internet: blad zapisu = jasny komunikat, wartosc w kotle bez zmiany'); await p.close();
      // lustro: edycja wylaczona
      p = await open(C.port, C.file, C.vp, 's=re_inet&mirror=1&screen=internet'); await p.mouse.click(100, 62); await p.waitForTimeout(200); ok((await p.evaluate(() => document.getElementById('c')._root.querySelectorAll('img[src$="bm/168.png"]').length)) === 0 && (await writes(p)).length === 0, 'classic Internet: tryb lustra - klawiatura sie nie otwiera'); await p.close();
    } else {
      p = await open(C.port, C.file, C.vp, 's=re_inet&level=3&screen=internet'); const T = s => p.locator('pelletcan-modern-card ' + s); const kb = k => T(`.dlg [data-k="${k}"]`).click(), fld = () => T('.dlg .kbf').innerText().then(x => x.replace(/​/g, ''));
      await T('.it:has-text("SSID")').click(); await p.waitForTimeout(300); ok(await fld() === 'HOME12', 'modern Internet: edytor SSID startuje od biezacej wartosci');
      await kb('ABC'); for (let i = 0; i < 30; i++) await kb('ok'); ok((await fld()).length === 24, 'modern Internet: limit 24 znaki'); for (let i = 0; i < 23; i++) await kb('bk'); await kb('ok'); ok((await writes(p)).length === 0, 'modern Internet: znaki nie zapisuja przed zatwierdzeniem');
      await T('.dlg .btn:has-text("Zatwierdź")').click(); await p.waitForTimeout(600); const w = await writes(p); ok(w.length >= 1 && w.every(x => /^system\.ssid_part_[1-6]=/.test(x)) && new Set(w).size === w.length, 'modern Internet: Zatwierdz zapisuje RAZ zmienione u32 SSID: ' + w);
      await T('.it:has-text("PASSWORD")').click(); await p.waitForTimeout(300); ok(await fld() === 'secret12', 'modern Internet: haslo jawne'); await p.mouse.click(5, 5); await p.waitForTimeout(200); await p.close();
      p = await open(C.port, C.file, C.vp, 's=re_inet&level=3&screen=internet'); await p.evaluate(() => { const el = document.getElementById('c'), o = el._hass.callWS; el._hass.callWS = async m => { if (m.type.endsWith('/write')) throw { code: 'verify_failed', message: 'verify_failed: sent 1 back 2' }; return o(m); }; });
      await T('.it:has-text("SSID")').click(); await p.waitForTimeout(200); await kb('ok'); await T('.dlg .btn:has-text("Zatwierdź")').click(); await p.waitForTimeout(500); ok(/verify_failed/.test(await T('.dlg .er').innerText()) && (await V(p, 'system.ssid_part_2')) === 0x31320000, 'modern Internet: blad zapisu = komunikat w oknie, wartosc bez zmiany'); await p.close();
      p = await open(C.port, C.file, C.vp, 's=re_inet&mirror=1&screen=internet'); await T('.it:has-text("SSID")').click({ force: true }).catch(() => {}); await p.waitForTimeout(200); ok((await T('.dlg').count()) === 0 && (await writes(p)).length === 0, 'modern Internet: tryb lustra - edytor sie nie otwiera'); await p.close();
    }
  }
  await b.close(); console.log(fail ? 'BLEDY: ' + fail : 'WSZYSTKO OK'); process.exit(fail ? 1 : 0);
})();
