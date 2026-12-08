// Zrzuty przed/po dla wdrozenia RE 2026-12-08 (INFO, BUFOR, KASKADA, MAGAZYN) - obie karty.
// uzycie: NODE_PATH=$(npm root -g) node shots_re_info_bufor.js <katalog> <portClassic> <portModern> <przed|po>   (przed = serwery z CARD_WWW na starej wersji kart)
const { chromium } = require('playwright'); const fs = require('fs');
const [out, cp, mp, tag] = [process.argv[2] || 'out', process.argv[3] || 8130, process.argv[4] || 8131, process.argv[5] || 'po']; fs.mkdirSync(out, { recursive: true });
const H = "SCR:HOME:Ekran glowny:HOME:-1";
const SH = [['info', 're_info', 'INFO', 0, 12], ['info_serwis_brak_czerwony', 're_info_lux', 'INFO', 0, 12], ['info_model_spoza_tabeli', 're_info_unknown', 'INFO', 0, 12], ['bufor_L0', 're_bufor', 'BUFOR', 0, 8], ['bufor_L1', 're_bufor', 'BUFOR', 1, 8], ['bufor_T1_brak_danych_L1', 're_bufor_nodata', 'BUFOR', 1, 8], ['kaskada_brak_danych_slave', 're_kaskada', 'KASKADA', 0, 9], ['magazyn_3524_0', 're_magazyn', 'MAGAZYN', 0, 10], ['magazyn_3524_1', 're_magazyn2', 'MAGAZYN', 0, 10]];
(async () => { const b = await chromium.launch();
  for (const [n, scen, node, lvl, row] of SH) for (const card of ['classic', 'modern']) {
    const cl = card === 'classic', p = await b.newPage({ viewport: { width: 480, height: 272 }, deviceScaleFactor: cl ? 1 : 2 }); p.on('pageerror', e => console.log(card, n, 'err', e.message));
    await p.goto(`http://localhost:${cl ? cp : mp}/${cl ? 'dev.html' : 'dev_modern.html'}?real=1&s=${scen}${cl ? '' : '&mode=dark'}&level=${lvl}`); await p.waitForTimeout(1200);
    await p.evaluate(([cl, node, row, H]) => { const el = document.getElementById('c'), id = { INFO: 'info', BUFOR: 'bufor', KASKADA: 'kaskada', MAGAZYN: 'magazyn' }[node]; if (cl) el._go([H, "MENU", "SCR:" + node + ":" + node + ":X:" + row]); else { el._stack = ["HOME", "MENU"]; el._go(node === 'INFO' ? "INFO" : "SCR:" + id); } }, [cl, node, row, H]);
    await p.waitForTimeout(3500);
    if (node === 'KASKADA' && cl) for (let i = 0; i < 60 && !(await p.evaluate(() => [...document.getElementById('c')._root.querySelectorAll('.t')].some(e => e.textContent === '---' && getComputedStyle(e).display !== 'none'))); i++) await p.waitForTimeout(40);   // zrzut w fazie widocznej migania
    await p.screenshot({ path: `${out}/${card}_${n}_${tag}.png` }); await p.close(); }
  await b.close(); })();
