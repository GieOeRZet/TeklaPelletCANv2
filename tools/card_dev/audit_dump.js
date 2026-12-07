// DEV (audyt classic): zrzuca z DZIALAJACEJ karty wiersze list NASTAW / KONFIGURACJI / STATYSTYK dla kazdego poziomu PIN 0-3 i instancji CO1-4
// (uzycie: NODE_PATH=$(npm root -g) node audit_dump.js out.json [port]); porownanie z RE: audit_lists.py
const { chromium } = require('playwright'), fs = require('fs');
const out = process.argv[2] || 'card_lists.json', port = process.argv[3] || 8130;
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 480, height: 272 } }); p.on('pageerror', e => console.log('err', e.message));
  await p.goto('http://localhost:' + port + '/dev.html?s=zero'); await p.waitForTimeout(1500);
  const R = await p.evaluate(async () => {
    const el = document.getElementById('c'); await el._mm(); const MM = el._d.MM, res = {}; const H = "SCR:HOME:Ekran glowny:HOME:-1";
    // przechwytuje wiersze przekazywane do _rowsView (po _norm, po przesunieciu instancji)
    let cap = null; const orig = el._rowsView.bind(el); el._rowsView = function (s, cur, title, rows, readPids, left, leftCb, ro) { cap = { title, left, rows: rows.map(r => Object.assign({}, r)), ro: !!ro }; return orig(s, cur, title, rows, readPids, left, leftCb, ro); };
    const keys = Object.keys(MM.lists);
    for (const lvl of [0, 1, 2, 3]) { el._cfg.level = lvl; for (const k of keys) {
      cap = null; el._stack = [H, "MENU"]; try { if (k.startsWith("0x10")) { el._stack = [H, "MENU", "CFG"]; el._render(); } else if (k.startsWith("0x11")) { el._stack = [H, "MENU", "SCR:STATYSTYKI:Statystyki:X:18"]; el._render(); } else { el._stack = [H, "MENU", "LISTA:" + k + ":" + (k.split("|")[1])]; el._render(); } } catch (e) { cap = { err: String(e) }; }
      const dom = [...el._stage.querySelectorAll('.prow')].map(r => ({ h: r.style.height, sep: !!r.querySelector('img') && !r.querySelector('.t'), t: [...r.querySelectorAll('.t')].map(x => x.textContent), tog: !!r.querySelector('img[src*="/184.png"],img[src*="/185.png"]') }));
      (res[lvl] = res[lvl] || {})[k] = { cap, dom }; } }
    return res;
  });
  fs.writeFileSync(out, JSON.stringify(R)); console.log('ok', out); await b.close();
})();
