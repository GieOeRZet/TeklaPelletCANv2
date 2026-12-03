// DEV: zrzuca DOM ekranow karty (obrazy: id bitmapy + polozenie; teksty: polozenie + tresc) do <out>/dom_<ekran>.json
// uzycie: NODE_PATH=$(npm root -g) node coverage.js <out> ; potem: python3 coverage.py <out>  (porownanie z inwentarzem RE -> docs/KARTA_POKRYCIE_RE.md)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const out = process.argv[2] || 'out'; fs.mkdirSync(out, { recursive: true });
const H = "SCR:HOME:Ekran glowny:HOME:-1", S = (n, t, r) => [H, "SCR:" + n + ":" + t + ":X:" + r];
// [klucz inwentarza, scenariusz zerowy (stan jak w emulatorze), scenariusz z warunkami, sciezka]
const cases = [['HOME', 'zerofull', 'warunki', [H], 0], ['KOCIOL', 'zerofull', 'warunki', S('KOCIOL', 'Kociol', 0)], ['PALNIK', 'zerofull', 'warunki', S('PALNIK', 'Palnik', 1)], ['OGRZEWANIE1', 'zerofull', 'warunki', S('OGRZEWANIE1', 'Ogrzewanie 1', 2)], ['OGRZEWANIE2', 'zerofull', 'warunki', S('OGRZEWANIE2', 'Ogrzewanie 2', 3)],
  ['OGRZEWANIE3', 'zerofull', 'warunki', S('OGRZEWANIE3', 'Ogrzewanie 3', 4)], ['OGRZEWANIE4', 'zerofull', 'warunki', S('OGRZEWANIE4', 'Ogrzewanie 4', 5)], ['CWU', 'zerofull', 'warunki', S('CWU', 'Ciepla woda', 6)], ['SOLARY', 'zerofull', 'warunki', S('SOLARY', 'Solary', 7)], ['BUFOR', 'zerofull', 'warunki', S('BUFOR', 'Bufor', 8)],
  ['KASKADA', 'zerocasc', 'warunki', S('KASKADA', 'Kaskada', 9)], ['MAGAZYN', 'zerocasc', 'warunki', S('MAGAZYN', 'Magazyn', 10)]];
const DUMP = () => { const el = document.getElementById('c'), sc = el._root.querySelector('.scr'); if (!sc) return null; const R = sc.getBoundingClientRect(), k = R.width / 480, o = { imgs: [], texts: [] };
  sc.querySelectorAll('*').forEach(n => { const cs = getComputedStyle(n); let vis = true; for (let a = n; a && a !== sc; a = a.parentElement) { if (getComputedStyle(a).display === 'none' || getComputedStyle(a).visibility === 'hidden') { vis = false; break; } } if (!vis) return; const r = n.getBoundingClientRect(), x = Math.round((r.left - R.left) / k), y = Math.round((r.top - R.top) / k);
    if (n.tagName === 'IMG') { const m = /\/(?:bm|ic|ic_t|img)\/([^/.]+)\.png/.exec(n.getAttribute('src') || ''); if (n.getAttribute('src')) o.imgs.push({ src: n.getAttribute('src').split('/').slice(-2).join('/'), bm: m ? m[1] : null, x, y, w: Math.round(r.width / k), h: Math.round(r.height / k) }); }
    else if (n.classList.contains('t') && n.textContent.trim()) { const rg = document.createRange(); rg.selectNodeContents(n); const g = rg.getBoundingClientRect(); o.texts.push({ x, y, w: Math.round(r.width / k), h: Math.round(r.height / k), gx: Math.round((g.left - R.left) / k), gy: Math.round((g.top - R.top) / k), gw: Math.round(g.width / k), gh: Math.round(g.height / k), t: n.textContent.trim().slice(0, 40) }); } }); return o; };
(async () => {
  const b = await chromium.launch();
  for (const [key, z, w, go] of cases) for (const [tag, scen] of [['zero', z], ['warunki', w]]) { try {
    const p = await b.newPage({ viewport: { width: 480, height: 272 } }); p.on('pageerror', e => console.log(key, 'err', e.message));
    await p.clock.install({ time: new Date('2015-01-05T00:00:00') }); await p.goto('http://localhost:8130/dev.html?s=' + scen); await p.waitForTimeout(1200);
    await p.evaluate(g => document.getElementById('c')._go(g), go); await p.waitForTimeout(1500);
    fs.writeFileSync(path.join(out, 'dom_' + key + '_' + tag + '.json'), JSON.stringify(await p.evaluate(DUMP))); await p.close(); } catch (e) { console.log(key, tag, 'POMINIETO', String(e.message).split('\n')[0]); } }
  await b.close();
})();
