// DEV: renderuje karte (classic) w Chromium przy atrapie modulu i zapisuje zrzuty scen 480x272 do <out>/ours_<nazwa>.png
// uzycie: NODE_PATH=$(npm root -g) node compare.js <out> [filtr]   potem: python3 compare.py <out>
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const out = process.argv[2] || 'out', filt = process.argv[3] || ''; fs.mkdirSync(out, { recursive: true });
const H = "SCR:HOME:Ekran glowny:HOME:-1", S = (n, t, r) => [H, "SCR:" + n + ":" + t + ":X:" + r], L = (k, t) => [H, "MENU", "LISTA:" + k + ":" + t];
const cases = [
  { n: 'home', go: [H] }, { n: 'menu', go: [H, "MENU"] }, { n: 'menu_l1', scen: 'zerofull', go: [H, "MENU"], lvl: 900, scroll: 0 },
  { n: 'kociol', scen: 'kociol', go: S('KOCIOL', 'Kociol', 0) }, { n: 'palnik', scen: 'palnik', go: S('PALNIK', 'Palnik', 1) }, { n: 'co1', go: S('OGRZEWANIE1', 'Ogrzewanie 1', 2) }, { n: 'co2', scen: 'zerofull', go: S('OGRZEWANIE2', 'Ogrzewanie 2', 3) }, { n: 'cwu', scen: 'zerofull', go: S('CWU', 'Ciepla woda', 6) },
  { n: 'solary', scen: 'zerofull', go: S('SOLARY', 'Solary', 7) }, { n: 'bufor', scen: 'zerofull', go: S('BUFOR', 'Bufor', 8) }, { n: 'kaskada', scen: 'zerofull', go: S('KASKADA', 'Kaskada', 9) }, { n: 'magazyn', scen: 'zerofull', go: S('MAGAZYN', 'Magazyn', 10) },
  { n: 'kociol_set', scen: 'lists', go: L('0x00|KOCIOL|inst1', 'Kociol') }, { n: 'co1_set', go: L('0x01|OGRZEWANIE|inst1', 'Ogrzewanie 1') }, { n: 'cwu_set', go: L('0x05|CWU|inst1', 'Ciepla woda') }, { n: 'palnik_set', go: L('0x0A|PALNIK|inst1', 'Palnik') },
  { n: 'cfg', scen: 'lists', go: [H, "MENU", "CFG"] }, { n: 'pin', go: [H, "MENU"], dlg: '_pinDialog' }, { n: 'fuel', scen: 'fuel', go: [H], dlg: '_fuelDialog' }, { n: 'auto', scen: 'zero', go: [H], dlg: ['_modeDialog', 'kociol', '0x2002', 2] }, { n: 'czas', scen: 'zero', time: '2015-01-01T00:00:00', go: [H], dlg: ['_timeDialog', 'czas'] }, { n: 'data', scen: 'zero', time: '2015-01-01T00:00:00', go: [H], dlg: ['_timeDialog', 'data'] }, { n: 'power', scen: 'power', go: [H], dlg: '_powerDialog' },
  { n: 'test', go: [H, "MENU", "SCR:TEST_WYJSC:Test wyjsc:X:17"], lvl: 900 }, { n: 'stat', go: [H, "MENU", "SCR:STATYSTYKI:Statystyki:X:18"], lvl: 900 }, { n: 'siec', go: [H, "MENU", "SCR:SIEC:Siec:X:19"], lvl: 900, q: '&nonet=1' }, { n: 'inet', go: [H, "MENU", "SCR:INTERNET:Internet:X:20"], lvl: 900 },
  { n: 'program', scen: 'prog', go: [H, "SCR:KOCIOL:Kociol:KOCIOL:0", "SCR:PROGRAM:Program:PROGRAM:-1"] }, { n: 'dzien', scen: 'prog', go: [H, "SCR:KOCIOL:Kociol:KOCIOL:0", "SCR:PROGRAM:Program:PROGRAM:-1"], act: "el._root.querySelector('.plist').children[0].click()" }, { n: 'num', scen: 'lists', lvl: 900, go: [H, "MENU", "LISTA:0x00|KOCIOL|inst1:Kociol"], act: "el._root.querySelector('.plist').children[0].click()" }, { n: 'radio', scen: 'lists', lvl: 900, go: [H, "MENU", "LISTA:0x01|OGRZEWANIE|inst1:Ogrzewanie 1"], act: "[...el._root.querySelectorAll('.prow')].find(r => r.textContent.startsWith('Tryb pracy')).click()" }, { n: 'alarmy', lvl: 900, go: [H, "MENU", "SCR:ALARMY:Historia alarmow:X:11"] },
];
(async () => {
  const b = await chromium.launch(), scen = process.env.SCEN || 'zero';
  for (const c of cases) { if (filt && !c.n.includes(filt)) continue; try {
    const p = await b.newPage({ viewport: { width: 480, height: 272 } }); p.on('pageerror', e => console.log(c.n, 'err', e.message));
    await p.clock.install({ time: new Date(c.time || '2015-01-05T00:00:00') }); await p.goto('http://localhost:' + (process.env.CARD_PORT || 8130) + '/dev.html?s=' + (c.scen || scen)); await p.waitForTimeout(1500);
    await p.evaluate(([go, lvl, dlg, act]) => { const el = document.getElementById('c'); if (lvl) el._unlock(String(lvl)); el._go(go); if (dlg) { const a = [].concat(dlg); el[a[0]](...a.slice(1)); } }, [c.go, c.lvl || 0, c.dlg || null, null]); await p.waitForTimeout(900); if (c.act) { await p.evaluate(a => new Function('el', a)(document.getElementById('c')), c.act); await p.waitForTimeout(500); }
    await p.screenshot({ path: path.join(out, 'ours_' + c.n + '.png') }); await p.close(); } catch (e) { console.log(c.n, 'POMINIETO:', String(e.message).split('\n')[0]); } }
  await b.close();
})();
