// Test e2e + zrzuty (Playwright). Uzycie: NODE_PATH=$(npm root -g) node ui/lite/e2e.js
// Dziala na ui/lite/dist/index.html (file://, atrapa ?mock=1); zrzuty do docs/zrzuty_www_lite/.
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const ROOT = path.resolve(__dirname, '..', '..'), OUT = path.join(ROOT, 'docs', 'zrzuty_www_lite');
const URL = 'file://' + path.join(__dirname, 'dist', 'index.html');
fs.mkdirSync(OUT, { recursive: true });
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
(async () => {
  const br = await chromium.launch();
  const errs = [];
  async function page(q, vp) {
    const ctx = await br.newContext({ viewport: vp || { width: 390, height: 844 }, deviceScaleFactor: 2 });
    const p = await ctx.newPage();
    p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e)));
    p.on('dialog', d => d.accept());
    await p.goto(URL + '?mock=1' + (q || '')); await p.waitForSelector('.sec .bar'); await p.waitForTimeout(700);
    return p;
  }
  const sec = (p, t) => p.locator('.sec', { has: p.locator('.bar b', { hasText: new RegExp('^' + t + '$') }) });
  const open = async (p, t) => { const s = sec(p, t); if (!(await s.getAttribute('class')).includes('open')) await s.locator('.bar').click(); await p.waitForTimeout(400); return s; };
  const grp = async (s, t) => { const g = s.locator('.gh', { hasText: t }).first(); if (!((await g.locator('xpath=..').getAttribute('class')) || '').includes('open')) await g.click(); await s.page().waitForTimeout(500); };
  const shot = (p, n, full) => p.screenshot({ path: path.join(OUT, n + '.png'), fullPage: !!full });

  // 1. pelna konfiguracja (CO1+CO2, CWU, bufor, solary), poziom 0, mobilnie
  let p = await page();
  const titles = await p.locator('.bar b').allTextContents();
  ok(JSON.stringify(titles) === JSON.stringify(['Kocioł', 'Palnik', 'Ogrzewanie 1', 'Ogrzewanie 2', 'Ciepła woda', 'Bufor', 'Solary', 'Alarmy', 'Info', 'Konfiguracja']), 'sekcje poziom 0 wg konfiguracji: ' + titles.join(','));
  await shot(p, '01_mobil_poziom0_zwiniete');
  let k = await open(p, 'Kocioł'); await grp(k, 'Nastawy');
  ok(await k.locator('button.row .lb', { hasText: 'Temperatura zadana' }).count() === 1, 'Kociol: Nastawy poziom 0 widoczne');
  ok(await k.locator('.gh', { hasText: 'poziom 1' }).count() === 0, 'poziom 1 ukryty bez PIN');
  await shot(p, '02_mobil_kociol_nastawy', true);
  // 2. edycja liczby
  await k.locator('button.row', { hasText: 'Temperatura zadana' }).click(); await p.waitForSelector('.sh');
  await shot(p, '03_mobil_edycja_liczby');
  const before = await p.locator('.sh input[type=number]').inputValue();
  await p.locator('.adj button', { hasText: '+' }).click();
  const after = await p.locator('.sh input[type=number]').inputValue();
  ok(+after === +before + 1, 'przycisk + zwieksza (' + before + ' -> ' + after + ')');
  await p.locator('.sh .pri').click(); await p.waitForTimeout(700);
  ok(await p.locator('.sh').count() === 0, 'okno zamkniete po zapisie');
  ok((await k.locator('button.row', { hasText: 'Temperatura zadana' }).locator('.vl').textContent()).startsWith(String(+after)), 'wartosc po zapisie = ' + after);
  // poza zakresem
  await k.locator('button.row', { hasText: 'Temperatura zadana' }).click();
  await p.locator('.sh input[type=number]').fill('99'); await p.locator('.sh .pri').click(); await p.waitForTimeout(300);
  ok((await p.locator('.sh .er').textContent()).includes('poza zakresem'), 'walidacja zakresu w oknie');
  await p.locator('.sh .ft .btn').first().click();
  // tryb kotla i zasilanie
  await k.locator('.seg button', { hasText: 'MAN' }).click(); await p.waitForTimeout(800);
  ok((await k.locator('.seg button.on').textContent()) === 'MAN', 'tryb kotla MAN zapisany (atrapa)');
  // 3. CO / CWU: tryb, przelacznik
  const co1 = await open(p, 'Ogrzewanie 1'); await co1.locator('.seg button', { hasText: 'Eko' }).click(); await p.waitForTimeout(800);
  ok((await co1.locator('.seg button.on').textContent()) === 'Eko', 'CO1 tryb Eko');
  const cwu = await open(p, 'Ciepła woda'); await grp(cwu, 'Nastawy');
  await cwu.locator('button.row', { hasText: 'Zagrzej teraz' }).click(); await p.waitForSelector('.sh');
  await shot(p, '04_mobil_edycja_przelacznika');
  await p.locator('.sh input[type=checkbox]').check(); await p.locator('.sh .pri').click(); await p.waitForTimeout(700);
  ok((await cwu.locator('button.row', { hasText: 'Zagrzej teraz' }).locator('.vl').textContent()) === 'Włączone', 'przelacznik Zagrzej teraz = Wlaczone');
  // 4. PIN
  await p.locator('.top .btn').click(); await p.waitForSelector('.sh');
  await p.locator('.sh input.pin').fill('1111'); await p.locator('.sh .pri').click();
  ok((await p.locator('.sh .er').textContent()).includes('Nieprawidłowy'), 'zly PIN odrzucony');
  await p.locator('.sh input.pin').fill('900'); await p.locator('.sh .pri').click(); await p.waitForTimeout(500);
  ok((await p.locator('.top .btn').textContent()) === 'Poziom 1', 'PIN 900 -> poziom 1');
  const tt = await p.locator('.bar b').allTextContents(); ok(tt.includes('Test wyjść') && tt.includes('Statystyki') && tt.includes('Sieć'), 'sekcje poziomu 1 widoczne');
  const pal = await open(p, 'Palnik'); await grp(pal, 'poziom 1');
  ok(await pal.locator('.gh', { hasText: 'poziom 2' }).count() === 0, 'poziom 2 nadal ukryty na poziomie 1');
  await shot(p, '05_mobil_palnik_poziom1', true);
  // wybor z listy (CO1 Czujnik pokojowy, poziom 1)
  await grp(co1, 'poziom 1');
  await co1.locator('button.row', { hasText: 'Czujnik pokojowy' }).click(); await p.waitForSelector('.sh');
  await shot(p, '06_mobil_edycja_wyboru');
  await p.locator('.sh label.opt', { hasText: 'CAN' }).locator('input').check(); await p.locator('.sh .pri').click(); await p.waitForTimeout(700);
  ok((await co1.locator('button.row', { hasText: 'Czujnik pokojowy' }).locator('.vl').textContent()) === 'CAN', 'wybor z listy zapisany');
  // poziom 3
  await p.locator('.top .btn').click(); await p.locator('.sh input.pin').fill('7153'); await p.locator('.sh .pri').click(); await p.waitForTimeout(400);
  await grp(pal, 'poziom 2'); ok(await pal.locator('.gh', { hasText: 'poziom 2' }).count() === 1 && await pal.locator('.gh', { hasText: 'poziom 3' }).count() === 0, 'poziom 2 po PIN 7153; poziom 3: brak wierszy w danych RE (OPEN), grupa nie powstaje');
  await shot(p, '07_mobil_palnik_poziom3', true);
  // test wyjsc / statystyki / siec
  const tw = await open(p, 'Test wyjść'); await shot(p, '08_mobil_test_wyjsc', true);
  ok(await tw.locator('.tst').count() === 16, 'Test wyjsc: wiersze wg konfiguracji (' + await tw.locator('.tst').count() + ')');
  const stt = await open(p, 'Statystyki'); await grp(stt, 'Wartości');
  ok(await stt.locator('div.row').count() === 13, 'Statystyki: 13 wierszy tylko do odczytu');
  await open(p, 'Sieć'); await p.waitForTimeout(400); await shot(p, '09_mobil_siec_statystyki', true);
  // 5. alarmy + info
  const al = await open(p, 'Alarmy'); await p.waitForTimeout(500);
  ok(await al.locator('.al').count() === 3 && (await al.locator('.al').first().textContent()).includes('Uszkodzenie czujnika powrotu'), 'Alarmy: lista z tekstem z modelu');
  await open(p, 'Info');
  await p.evaluate(() => scrollTo(0, 0)); await shot(p, '10_mobil_alarmy_info', true);
  // konfiguracja
  const cf = await open(p, 'Konfiguracja'); await grp(cf, 'Nastawy'); await shot(p, '11_mobil_konfiguracja', true);
  await p.context().close();

  // 6. blad zapisu (token tylko do odczytu) i blad weryfikacji
  p = await page('&ro=1'); k = await open(p, 'Kocioł'); await grp(k, 'Nastawy');
  await k.locator('button.row', { hasText: 'Histereza załączenia' }).click(); await p.locator('.adj button', { hasText: '+' }).click(); await p.locator('.sh .pri').click(); await p.waitForTimeout(700);
  const er = await p.locator('.sh .er').textContent(); ok(er.includes('read_only_client') && er.includes('403'), 'blad zapisu z kodem: ' + er);
  await shot(p, '12_mobil_blad_zapisu'); await p.context().close();

  // 7. kaskada + magazyn (konfiguracja jak w karcie), desktop
  p = await page('&kas=1&mag=1&co=3&cwu=0&buf=0&sol=0', { width: 1280, height: 800 });
  const t2 = await p.locator('.bar b').allTextContents(); ok(t2.includes('Kaskada') && t2.includes('Dodatkowy magazyn paliwa') && t2.includes('Ogrzewanie 3') && !t2.includes('Ciepła woda') && !t2.includes('Bufor') && !t2.includes('Solary'), 'konfiguracja 3xCO + kaskada + magazyn: ' + t2.join(','));
  await open(p, 'Kaskada'); await open(p, 'Dodatkowy magazyn paliwa'); await open(p, 'Ogrzewanie 3');
  await shot(p, '13_desktop_kaskada_magazyn_co3', true); await p.context().close();
  // desktop pelny
  p = await page('', { width: 1280, height: 800 }); await open(p, 'Bufor'); await open(p, 'Solary'); await grp(sec(p, 'Solary'), 'Nastawy'); await shot(p, '14_desktop_bufor_solary', true);
  ok(await p.locator('.sec').first().evaluate(e => e.getBoundingClientRect().width) <= 760, 'desktop: kolumna max 760 px');
  // brak poziomej przewijalnosci na mobilnym
  await p.context().close();
  p = await page(); const sw = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth); ok(sw <= 0, 'mobil: brak przewijania poziomego (' + sw + ')'); await p.context().close();
  // 8. nieobecne parametry (docs/HA_ABSENT.md): wiersz znika calkowicie (etykieta i wartosc), po odpowiedzi PID wraca
  const CO10 = 'Temperatura CO dla -10';
  p = await page(); let c1 = await open(p, 'Ogrzewanie 1'); await grp(c1, 'Nastawy');
  const nBefore = +(await c1.locator('.gh', { hasText: 'Nastawy' }).first().locator('em').textContent());
  ok(await c1.locator('button.row', { hasText: CO10 }).count() === 1, 'przed: wiersz "' + CO10 + '" widoczny (Ogrzewanie 1)');
  await p.evaluate(() => scrollTo(0, 0)); await shot(p, '15_absent_przed_wiersz_widoczny', true); await p.context().close();
  p = await page('&absent=0x400C'); c1 = await open(p, 'Ogrzewanie 1'); await grp(c1, 'Nastawy'); await p.waitForTimeout(400);
  ok(await c1.locator('.row', { hasText: CO10 }).count() === 0 && !(await c1.textContent()).includes('-10'), 'absent 0x400C: wiersz znika calkowicie (etykieta i wartosc)');
  ok(+(await c1.locator('.gh', { hasText: 'Nastawy' }).first().locator('em').textContent()) === nBefore - 1, 'licznik grupy pomniejszony o 1');
  const c2 = await open(p, 'Ogrzewanie 2'); await grp(c2, 'Nastawy'); ok(await c2.locator('button.row', { hasText: CO10 }).count() === 1, 'CO2 (inny PID 0x400D) bez zmian');
  await p.evaluate(() => scrollTo(0, 0)); await shot(p, '16_absent_po_wiersz_ukryty', true);
  await p.evaluate(() => api.absent.clear()); await p.waitForTimeout(11500);   // odczyt cykliczny otwartej grupy (co ~10 s) wykrywa powrot parametru
  ok(await c1.locator('button.row', { hasText: CO10 }).count() === 1, 'po odpowiedzi PID wiersz wraca (odczyt cykliczny)');
  await p.context().close();
  // /api/state z 'absent' (zestaw live): wiersz kv "Energia" w Kotle znika
  p = await page('&abslive=0x3628'); k = await open(p, 'Kocioł');
  ok(await k.locator('.row', { hasText: 'Energia' }).count() === 0 && await k.locator('.row', { hasText: 'Ciśnienie' }).count() === 1, 'abslive: wiersz zywy "Energia" ukryty, "Ciśnienie" zostaje');
  await p.context().close();
  // grupa, w ktorej wszystkie wiersze sa nieobecne, znika (Statystyki, poziom 1)
  p = await page(); const stPids = await p.evaluate(() => D.lists.stat.map(r => r[0]).join(',')); await p.context().close();
  p = await page('&absent=' + stPids); await p.locator('.top .btn').click(); await p.locator('.sh input.pin').fill('900'); await p.locator('.sh .pri').click(); await p.waitForTimeout(400);
  const sts = await open(p, 'Statystyki'); ok(await sts.locator('.gh').count() === 1, 'przed odczytem grupa jest (PENDING)'); await sts.locator('.gh').click(); await p.waitForTimeout(700);
  ok(await sts.locator('.gh').count() === 0, 'grupa bez wierszy (wszystko nieobecne) znika'); await p.context().close();
  // starszy modul bez pola 'absent': bez zmian
  p = await page(); await p.evaluate(() => { const o = api.params; api.params = async q => { const r = await o(q); return { values: r.values }; }; });
  c1 = await open(p, 'Ogrzewanie 1'); await grp(c1, 'Nastawy'); ok(await c1.locator('button.row', { hasText: CO10 }).count() === 1, 'odpowiedz bez pola absent: zachowanie bez zmian');
  await p.context().close();
  ok(errs.length === 0, 'brak bledow konsoli' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await br.close(); console.log(fails ? 'BLEDY: ' + fails : 'WSZYSTKO OK'); process.exit(fails ? 1 : 0);
})();
