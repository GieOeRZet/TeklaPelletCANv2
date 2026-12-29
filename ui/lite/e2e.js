// Test portalu WWW na atrapie modulu z prawdziwym kontraktem API (tools/mock/server.js serwuje TEN SAM plik, ktory jest w firmware: esp/main/portal.html.gz).
// Uzycie: python3 tools/build_lite.py && NODE_PATH=$(npm root -g) node ui/lite/e2e.js [--shots]   (--shots: zrzuty strony demo do docs/zrzuty_www_lite/)
const { chromium } = require('playwright'), path = require('path'), fs = require('fs'), { spawn } = require('child_process');
const ROOT = path.resolve(__dirname, '..', '..'), SHOT = path.join(ROOT, 'docs', 'zrzuty_www_lite'), wait = ms => new Promise(r => setTimeout(r, ms));
let fails = 0, n = 0; const ok = (c, m) => { n++; if (!c) fails++; console.log((c ? 'PASS ' : 'FAIL ') + m); };
const srv = (port, env) => new Promise(r => { const p = spawn('node', ['server.js'], { cwd: path.join(ROOT, 'tools', 'mock'), env: Object.assign({}, process.env, { PORT: port }, env) }); p.stdout.on('data', () => r(p)); p.stderr.on('data', d => console.log(String(d))); });
(async () => {
  const A = await srv(8161, { MOCK_ABSENT: '1' }), B = await srv(8162, { MOCK_SETUP: '1' }), C = await srv(8163, { MOCK_CAN: '0' }), br = await chromium.launch(), errs = [];
  const page = async (url, vp) => { const p = await (await br.newContext({ viewport: vp || { width: 390, height: 844 } })).newPage(); p.reqs = []; p.on('pageerror', e => errs.push(e.message)); p.on('request', r => p.reqs.push(r.method() + ' ' + new URL(r.url()).pathname)); await p.goto(url); return p; };
  const go = async (p, r) => { await p.evaluate(x => go(x), r); await wait(700); }, row = (p, t) => p.locator('#app .row', { has: p.locator('.lb', { hasText: t }) }).first(), txt = p => p.locator('#app').innerText();
  const see = async (l, ms) => { try { await l.waitFor({ timeout: ms || 6000 }); return true; } catch (e) { return false; } };
  const toast = (p, t) => see(p.locator('#toast.on', { hasText: t }));
  try {
    // ---- pierwsza konfiguracja (bez tokenu)
    let p = await page('http://localhost:8162/'); ok(await see(p.getByText('Pierwsza konfiguracja')), 'modul nieskonfigurowany: kreator');
    await p.getByRole('button', { name: 'Szukaj sieci' }).click(); ok(await see(p.locator('select[aria-label="Znalezione sieci"]')), 'kreator: lista sieci bez tokenu');
    const pws = p.locator('input[type=password]'), save = p.getByRole('button', { name: 'Połącz i zapisz' }); await pws.nth(0).fill('zle'); await pws.nth(1).fill('haslo123'); await pws.nth(2).fill('inne1234'); await save.click(); ok(await toast(p, 'różnią'), 'kreator: rozne hasla odrzucone');
    await pws.nth(2).fill('haslo123'); await save.click(); ok(await see(p.locator('.rec')) && /^([A-Z2-9]{4}-){4}[A-Z2-9]{4}$/.test(await p.locator('.rec').innerText()), 'kreator: kod odzyskiwania pokazany');
    ok(await see(p.getByText('Sieć odrzuciła hasło'), 8000) && await pws.nth(1).inputValue() === 'haslo123' && await p.getByRole('button', { name: 'Zapisz bez sprawdzania' }).count() === 1, 'kreator: zle haslo Wi-Fi, formularz zostaje');
    await pws.nth(0).fill('dobre'); await save.click(); const rec = await p.locator('.rec').innerText(); ok(await see(p.locator('.ip'), 8000) && await p.locator('.ip').innerText() === '192.168.1.50' && await p.locator('a[href="http://192.168.1.50/"]').count() === 1, 'kreator: adres IP z domowej sieci'); ok(await p.locator('.rec').innerText() === rec, 'kreator: kod nadal widoczny obok adresu');
    if (process.argv.includes('--shot-setup')) await p.screenshot({ path: '/tmp/setup_ip.png' });
    await p.reload(); ok(await see(p.locator('.ip')), 'kreator: adres takze po odswiezeniu strony');
    // ---- logowanie tylko do odczytu
    p = await page('http://localhost:8161/'); await see(p.locator('.pri')); await p.fill('input[type=password]', 'zle'); await p.click('.pri'); ok(await see(p.getByText('Błędne hasło.')), 'zle haslo: komunikat');
    await p.fill('input[type=password]', 'demo'); await p.click('.pri'); ok(await see(p.locator('.hero .num')), 'logowanie: pulpit'); await wait(3500);
    ok(!p.reqs.some(r => /^(PUT|DELETE)/.test(r) || (/^POST/.test(r) && !/login/.test(r))), 'podglad niczego nie zapisuje');
    ok(await p.locator('.tile', { hasText: 'Ogrzewanie 2' }).count() === 1 && await p.locator('.tile', { hasText: 'Ogrzewanie 3' }).count() === 0, 'kafle wg konfiguracji kotla');
    await go(p, 's/kociol'); await row(p, 'Temperatura zadana').click(); await p.locator('.sh .pri').waitFor(); await p.getByRole('button', { name: '+', exact: true }).click(); await p.click('.sh .pri'); ok(await see(p.locator('.er', { hasText: 'tylko odczyt' })), 'zapis bez uprawnienia: jasny komunikat'); await p.keyboard.press('Escape');
    ok(await p.evaluate(() => !localStorage.tpc_tok && !!sessionStorage.tpc_tok), 'sesja tylko na czas karty');
    // ---- parowanie z zapisem
    await go(p, 'mod'); await p.locator('summary', { hasText: 'Dostęp' }).click(); await p.locator('details[open] input[type=password]').fill('demo'); await p.getByRole('button', { name: 'Zezwól na zmiany' }).click(); ok(await toast(p, 'może zmieniać'), 'parowanie z zapisem');
    ok(await p.evaluate(() => !!localStorage.tpc_tok && !sessionStorage.tpc_tok), 'token klienta zapamietany'); await wait(500);
    await go(p, 's/kociol'); await see(row(p, 'Temperatura zadana')); await wait(1500); const v0 = await row(p, 'Temperatura zadana').locator('.vl').innerText();
    await row(p, 'Temperatura zadana').click(); await p.getByRole('button', { name: '+', exact: true }).click(); await p.click('.sh .pri'); ok(await toast(p, 'Zapisano'), 'zapis nastawy'); await wait(300);
    const v1 = await row(p, 'Temperatura zadana').locator('.vl').innerText(); ok(parseInt(v1) === parseInt(v0) + 1, 'wartosc po zapisie ' + v0 + ' -> ' + v1);
    await row(p, 'Temperatura zadana').click(); await p.locator('.sh input[type=number]').fill('999'); await p.click('.sh .pri'); ok(await see(p.locator('.er', { hasText: 'poza zakresem' })), 'walidacja zakresu'); await p.keyboard.press('Escape');
    // ---- poziomy PIN
    ok(!(await txt(p)).includes('Wybieg pompy'), 'poziom 1 ukryty bez PIN'); await p.locator('#hd button', { hasText: 'PIN' }).click(); await p.fill('.sh input', '1111'); await p.click('.sh .pri'); ok(await see(p.locator('.er', { hasText: 'nieprawidłowy PIN' })), 'bledny PIN');
    await p.fill('.sh input', '900'); await p.click('.sh .pri'); ok(await see(row(p, 'Wybieg pompy')), 'PIN 900: nastawy poziomu 1'); ok((await txt(p)).includes('Wentylator wspomagający'), 'wiersz wykresu jako 5 punktow');
    await go(p, 's/palnik'); ok(!(await txt(p)).includes('Bezwładność'), 'poziom 2 dalej ukryty'); await go(p, 's/cwu'); ok(!(await txt(p)).includes('Potrzebna'), 'CWU bez wiersza Potrzebna');
    // ---- CO2 = wlasne rejestry (baza + 1), nieobecne parametry znikaja
    await go(p, 's/co2'); await see(row(p, 'Temperatura komfortowa')); await wait(1500); const w = p.waitForRequest(r => r.method() === 'PUT'); await row(p, 'Temperatura komfortowa').click(); await p.getByRole('button', { name: '+', exact: true }).click(); await p.click('.sh .pri'); ok((await w).url().endsWith('/co2.comf_temp_set'), 'CO2 zapisuje co2.comf_temp_set, nie rejestr CO1');
    await wait(9000); ok(!(await txt(p)).includes('dla -10'), 'parametr nieobecny w kotle zniknal');
    // ---- harmonogram
    await go(p, 'sch/co1'); await see(p.locator('.hrs')); const before = p.reqs.filter(r => /^PUT/.test(r)).length; await p.locator('.hrs button').nth(3).click(); await p.getByRole('button', { name: 'Kopiuj na cały' }).click(); ok(p.reqs.filter(r => /^PUT/.test(r)).length === before, 'harmonogram: edycja lokalna'); await p.getByRole('button', { name: 'Zapisz (7)' }).click(); ok(await toast(p, 'Zapisano'), 'harmonogram: zapis 7 dni'); ok(p.reqs.filter(r => /^PUT/.test(r)).length === before + 7, 'harmonogram: dokladnie 7 zapisow');
    // ---- alarmy, menu, ekrany poziomu 1
    await go(p, 'alarm'); await p.getByRole('button', { name: 'Potwierdź' }).first().click(); ok(await toast(p, 'potwierdzony'), 'potwierdzenie alarmu');
    await go(p, 'menu'); const m = await txt(p); ok(['Język panelu', 'Alarm dźwiękowy', 'Test wyjść', 'Statystyki', 'Sieć CAN', 'Internet kotła'].every(x => m.includes(x)), 'menu poziomu 1 kompletne');
    for (const [r, t] of [['test', 'Pompa kotłowa'], ['stat', 'tlen'], ['net', 'Kocioł'], ['inet', 'SSID'], ['info', 'igneoTouch'], ['cfg', 'Ilość obwodów']]) { await go(p, r); ok(await see(p.locator('#app', { hasText: t })), 'ekran ' + r); }
    await go(p, 'test'); const q0 = p.reqs.length; await p.locator('.seg').first().getByRole('button', { name: 'ON', exact: true }).click(); ok(await see(p.locator('.sh', { hasText: 'Wymusić' })) && !p.reqs.slice(q0).some(r => /^PUT/.test(r)), 'test wyjsc pyta przed zapisem'); await p.locator('.sh .btn').first().click();
    // ---- modul
    await go(p, 'mod'); const D = t => p.locator('details', { has: p.locator('summary', { hasText: t }) });
    await D('Aktualizacja').locator('summary').click(); ok(await see(p.getByText('Dostępna wersja 0.3.1')), 'aktualizacja: wykryte wydanie');
    await D('Zegar').locator('summary').click(); const tq = p.waitForRequest(r => r.method() === 'POST' && r.url().endsWith('/api/time')); await p.getByRole('button', { name: 'Ustaw czas' }).click(); const ep = JSON.parse((await tq).postData()).epoch; ok(Math.abs(ep - (Date.now() / 1000 - new Date().getTimezoneOffset() * 60)) < 5, 'zegar: czas lokalny');
    await D('Nazwa').locator('summary').click(); await D('Nazwa').locator('input').fill('Kotlownia'); await p.getByRole('button', { name: 'Zapisz nazwę' }).click(); ok(await see(p.locator('.sh', { hasText: 'Hasło modułu' })), 'operacja serwisowa pyta o haslo'); await p.fill('.sh input', 'demo'); await p.click('.sh .pri'); ok(await toast(p, 'Zapisano'), 'nazwa zapisana'); ok(await see(D('Kotlownia')), 'nowa nazwa widoczna');
    await D('Sparowani').locator('summary').click(); ok(await see(p.locator('details .row', { hasText: 'WWW' })), 'lista klientow');
    await D('Adres IP').locator('summary').click(); await wait(500); await D('Adres IP').locator('input[type=checkbox]').uncheck(); await p.getByRole('button', { name: 'Zastosuj' }).click(); ok(await see(p.locator('a[href*="#ip="]')), 'zmiana IP: odnosnik do potwierdzenia');
    await D('Antena').locator('summary').click(); await p.getByRole('button', { name: 'Przełącz na antenę zewnętrzną' }).click(); ok(await see(p.getByText('Antena: zewnętrzna, sygnał -58 dBm'), 8000) && await see(p.getByRole('button', { name: 'Przełącz na antenę wbudowaną' })), 'antena: przelaczenie i wynik');
    await D('Diagnostyka').locator('summary').click(); ok(await see(p.getByText('Wolna pamięć')), 'diagnostyka');
    const dev = p.locator('summary', { hasText: 'Konto DEV' }); ok(await dev.count() === 0, 'DEV/BETA ukryte bez PIN-u deweloperskiego');
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'brak przewijania w poziomie');
    // potwierdzenie IP z kotwicy
    const tk = await p.evaluate(() => localStorage.tpc_tok); const p2 = await page('http://localhost:8161/#ip=' + encodeURIComponent(tk)); ok(await toast(p2, 'adres potwierdzony') && !p2.url().includes(tk), 'nowy adres potwierdzony, token usuniety z paska'); await wait(300); ok(p2.reqs.includes('POST /api/net/confirm'), 'net/confirm wyslane');
    // odwolany token
    await p2.evaluate(() => { tok = 'x'.repeat(43); }); ok(await see(p2.locator('h2', { hasText: 'Logowanie' }), 8000), 'odwolany token: powrot do logowania');
    // ---- "Wyczysc alarmy" (konfiguracja.request_reset_alarm_memory) = rozkaz: pyta, dopiero potem zapisuje; kociol milczy = ostrzezenie zamiast pozornie biezacych wartosci
    await p.goto('http://localhost:8161/'); await see(p.locator('.hero .num')); await p.evaluate(() => { S.lvl = 2; S.lvlAt = Date.now(); }); await go(p, 'cfg'); const ca = row(p, 'Wyczyść alarmy'); ok(await see(ca) && await ca.getAttribute('role') !== 'switch' && await see(row(p, 'Dmuchawa z HALL')), 'Wyczysc alarmy: akcja, nie przelacznik');
    const qc = p.reqs.length; await ca.click(); ok(await see(p.locator('.sh', { hasText: 'całą pamięć alarmów' })) && !p.reqs.slice(qc).some(r => /^PUT/.test(r)), 'Wyczysc alarmy pyta przed zapisem'); await p.click('.sh .pri'); ok(await toast(p, 'wyczyszczone') && p.reqs.slice(qc).filter(r => /^PUT .*konfiguracja.request_reset_alarm_memory/.test(r)).length === 1, 'Wyczysc alarmy: jeden zapis konfiguracja.request_reset_alarm_memory');
    const p3 = await page('http://localhost:8163/'); await see(p3.locator('.pri')); await p3.fill('input[type=password]', 'demo'); await p3.click('.pri'); ok(await see(p3.locator('.ban.bad', { hasText: 'Kocioł nie odpowiada' }), 12000) && await p3.locator('#hd .dot.bad').count() === 1, 'kociol milczy: ostrzezenie i czerwona kropka');
    ok(![p, p2, p3].some(q => q.reqs.some(r => /0x[0-9a-f]{4}/i.test(r))), 'zadnego numeru rejestru w zapytaniach portalu');
    ok(!errs.length, 'brak bledow JS: ' + errs.join('; '));
    if (process.argv.includes('--shots')) {
      fs.rmSync(SHOT, { recursive: true, force: true }); fs.mkdirSync(SHOT, { recursive: true });
      const shot = async (theme, vp, L) => { const q = await (await br.newContext({ viewport: vp, deviceScaleFactor: 2, colorScheme: theme })).newPage(); await q.goto('file://' + path.join(__dirname, 'dist', 'index.html')); await q.fill('input[type=password]', 'demo'); await q.check('input[type=checkbox]'); await q.click('.pri'); await wait(1500); for (const [r, nm] of L) { await q.evaluate(x => { S.lvl = 1; S.lvlAt = Date.now(); go(x); }, r); await wait(1800); if (r === 'mod') await q.locator('summary', { hasText: 'Diagnostyka' }).click(); await wait(300); await q.screenshot({ path: path.join(SHOT, nm + '.png') }); } };
      await shot('dark', { width: 390, height: 844 }, [['home', '01_pulpit'], ['s/kociol', '02_kociol'], ['s/co1', '03_ogrzewanie'], ['sch/co1', '04_harmonogram'], ['menu', '05_menu'], ['test', '06_test_wyjsc'], ['mod', '07_modul']]); await shot('light', { width: 1100, height: 760 }, [['home', '08_pulpit_jasny_komputer'], ['mod', '09_modul_jasny_komputer']]);
    }
  } catch (e) { ok(false, 'przerwane: ' + e.message.split('\n')[0]); }
  await br.close(); A.kill(); B.kill(); C.kill(); console.log('sprawdzen: ' + n + ', bledow: ' + fails); process.exit(fails ? 1 : 0);
})();
