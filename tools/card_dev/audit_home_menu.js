// DEV (audyt classic): (1) kafle dolnej belki HOME dla 40 kombinacji konfiguracji (home_config.json) i (2) wiersze MENU dla 36 kombinacji poziom x konfiguracja (menu_rules_check.json / menu_sweep.json)
// uzycie: NODE_PATH=$(npm root -g) node audit_home_menu.js  -> wypisuje rozbieznosci
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const D = path.join(__dirname, '..', '..', 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data', 'ui_model'), J = f => JSON.parse(fs.readFileSync(path.join(D, f), 'utf8'));
const HC = J('home_config.json').combos, MR = J('menu_rules_check.json').combos, SW = J('menu_sweep.json'), port = process.argv[2] || 8130;
const KEY = Object.fromEntries(Object.entries(JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'data', 'keys.json'), 'utf8')).keys).map(([k, e]) => [e.pid.toUpperCase(), k])), names = cfg => Object.fromEntries(Object.entries(cfg).map(([p, v]) => [KEY[p.toUpperCase()] || p, v]));   // dane RE sa po numerach, karta zna nazwy
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 480, height: 272 } }); p.on('pageerror', e => console.log('err', e.message));
  await p.goto('http://localhost:' + port + '/dev.html?s=zero'); await p.waitForTimeout(1500); let bad = 0;
  for (const [k, c] of Object.entries(HC)) {
    const want = c.visible.filter(w => w.rect[1] === 197 && w.cls === 'btn' && (w.bmp === 73 || w.bmp === 74)).map(w => w.rect[0] + ':' + w.bmp).sort().join(' ');
    const got = await p.evaluate(cfg => { const el = document.getElementById('c'); el._live = Object.assign({}, el._live, cfg); el._lvl = 0; el._go(["SCR:HOME:Ekran glowny:HOME:-1"]); el._render(); return [...el._stage.querySelectorAll('.home > img')].filter(i => i.style.top === '197px' && i.style.display !== 'none').map(i => i.style.left.replace('px', '') + ':' + i.src.split('/').pop().replace('.png', '')).filter(x => /:(73|74)$/.test(x)).sort().join(' '); }, names(c.cfg));
    if (want !== got) { bad++; console.log('HOME kafle', k, 'RE', want, '| karta', got); }
  }
  console.log('HOME: kombinacji', Object.keys(HC).length, 'rozbieznych', bad);
  const ID = ['kociol', 'palnik', 'co1', 'co2', 'co3', 'co4', 'cwu', 'solary', 'bufor', 'kaskada', 'magazyn', 'alarmy', 'info', 'konfig', 'pin', 'jezyk', 'alarm_dzw', 'test', 'stat', 'siec', 'internet']; bad = 0;
  for (const c of MR) {
    const got = await p.evaluate(([lv, cfg]) => { const el = document.getElementById('c'); el._live = Object.assign({}, el._live, cfg); el._cfg.level = lv; return el._d.M.menu_rows.filter(r => el._visible(r)).map(r => r.row); }, [c.level, names(c.cfg)]);
    const want = c.actual.map(n => ID.indexOf(n === 'konfiguracja' ? 'konfig' : n)); const gs = got.join(), ws = want.join();
    if (gs !== ws) { bad++; console.log('MENU', c.level, JSON.stringify(c.cfg), 'RE', c.actual.join(), '| karta', got.map(i => ID[i]).join()); }
  }
  console.log('MENU (36 komb. menu_rules_check): rozbieznych', bad); bad = 0;
  for (const [k, c] of Object.entries(SW)) { if (!c || !c.config) continue; const cfg = {}; Object.entries(c.config).forEach(([a, v]) => { cfg[KEY[a.toUpperCase()] || a] = v; });
    const got = await p.evaluate(([lv, cfg]) => { const el = document.getElementById('c'); el._live = Object.assign({}, el._live, cfg); el._cfg.level = lv; return el._d.M.menu_rows.filter(r => el._visible(r)).map(r => r.row); }, [c.level, cfg]);
    if (got.join() !== c.rows_visible.join()) { bad++; console.log('SWEEP', k, 'RE', c.rows_visible.join(), '| karta', got.join()); } }
  console.log('MENU (menu_sweep): rozbieznych', bad); await b.close();
})();
