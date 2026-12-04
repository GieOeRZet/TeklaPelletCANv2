// Zrzuty karty modern (Playwright): NODE_PATH=$(npm root -g) node modern_shot.js <katalog> [filtr] ; ekrany z listy SHOTS, 390 px (telefon) i 1000 px (szeroki), motyw dark/light
const { chromium } = require('playwright'), fs = require('fs'), out = process.argv[2] || '/tmp/mshots', flt = process.argv[3] || '', port = process.env.PORT || 8131;
const SHOTS = [['home', 'home'], ['menu', 'menu'], ['kociol', 'kociol'], ['palnik', 'palnik'], ['co1', 'co1'], ['cwu', 'cwu'], ['bufor', 'bufor'], ['solary', 'solary'], ['kaskada', 'kaskada'], ['magazyn', 'magazyn'], ['alarmy', 'alarmy'], ['info', 'info'], ['statystyki', 'statystyki', 'l1'], ['siec', 'siec', 'l1'], ['internet', 'internet'], ['config', 'config'], ['test_wyjsc', 'test_wyjsc', 'l1'], ['program', 'program'], ['kociol_nastawy', 'kociol:nastawy'], ['cwu_nastawy_l1', 'cwu:nastawy', 'l1'], ['co1_nastawy_l3', 'co1:nastawy', 'l3']];
(async () => { fs.mkdirSync(out, { recursive: true }); const b = await chromium.launch(); 
  for (const [name, screen, lv] of SHOTS) { if (flt && !name.includes(flt)) continue;
    for (const [w, mode] of [[390, 'dark'], [1000, 'dark'], [390, 'light'], [1000, 'light']]) {
      const p = await b.newPage({ viewport: { width: w, height: Math.round(w * 272 / 480) + 4 } }), errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
      await p.goto(`http://localhost:${port}/dev_modern.html?s=${process.env.SCEN || 'full'}&screen=${screen}&mode=${mode}&w=${w}` + (lv ? '&level=' + lv.slice(1) : '')); await p.waitForTimeout(900);
      await p.screenshot({ path: `${out}/${name}_${w}_${mode}.png` }); if (errs.length) console.log(name, w, mode, errs.slice(0, 3)); await p.close(); } }
  await b.close(); })();
