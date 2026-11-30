// Test karty "modern" w Chromium z atrapa `hass` (bez prawdziwego HA): node tools/test/modern_card_shots.js <katalog_wyjsciowy> [dark|light]
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const ROOT = path.join(__dirname, '../../ha/custom_components/teklapelletcanv2/www');
const OUT = process.argv[2] || '/tmp/modern_shots', MODE = process.argv[3] || 'dark';
fs.mkdirSync(OUT, { recursive: true });
const srv = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(q.url.replace('/teklapelletcanv2/', '').split('?')[0]));
  if (q.url === '/') { r.setHeader('content-type', 'text/html'); return r.end(`<html><body style="margin:0;background:#222"><div id=w style="width:1000px"></div></body></html>`); }
  fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', f.endsWith('.js') ? 'text/javascript; charset=utf-8' : f.endsWith('.json') ? 'application/json' : f.endsWith('.webp') ? 'image/webp' : 'image/png'); r.end(d); }); });
srv.listen(0, async () => {
  const port = srv.address().port, A = JSON.parse(fs.readFileSync(path.join(ROOT, 'app.json')));
  const values = Object.assign({}, A.demo.values, A.demo.config, { '0x2002': 2, '0x2007': 5, '0x2251': 1, '0x2254': 1, '0x2277': 1, '0x2299': 1, '0x2278': 1, '0x22B9': 1, '0x4005': 62, '0x3710': 2.4, '0x2101': 1.2, '0x2109': 33, '0x2112': 55, '0x2113': 41, '0x3601': 80, '0x2064': 2, '0x2065': 2, '0x2014': 1 });
  const br = await chromium.launch(), pg = await br.newPage({ viewport: { width: 1000, height: 640 }, deviceScaleFactor: 1 });
  pg.on('console', m => { if (m.type() === 'error') console.log('console.error:', m.text()); }); pg.on('pageerror', e => console.log('PAGEERROR', e.message));
  await pg.goto(`http://localhost:${port}/`);
  await pg.addScriptTag({ content: `window.__writes=[];window.__hass={themes:{darkMode:${MODE === 'dark'}},connection:{subscribeMessage(cb,m){setTimeout(()=>cb({values:${JSON.stringify(values)},connected:true,level:0}),10);return Promise.resolve(()=>{});}},
    callWS(m){ if(m.type.endsWith('/read')) return Promise.resolve(Object.fromEntries(m.pids.map(p=>[p,(${JSON.stringify(values)})[p]??21]))); if(m.type.endsWith('/write')){window.__writes.push(m);return Promise.resolve({value:m.value});} if(m.type.endsWith('/alarms')) return Promise.resolve({alarms:[{n:1,code:12,text:'Przykładowy alarm',active:false,acked:true}]}); return Promise.reject({code:'x'}); }};` });
  await pg.addScriptTag({ url: `http://localhost:${port}/teklapelletcanv2/teklapelletcan-modern-card.js` });
  await pg.evaluate(() => { const c = document.createElement('teklapelletcan-modern-card'); c.setConfig({ mode: 'auto' }); document.getElementById('w').append(c); c.hass = window.__hass; window.__c = c; });
  const shot = async n => { await pg.waitForTimeout(500); await pg.screenshot({ path: `${OUT}/${n}.png`, clip: { x: 0, y: 0, width: 1000, height: 580 } }); };
  const click = sel => pg.evaluate(s => { const e = window.__c.shadowRoot.querySelector(s); if (e) e.click(); return !!e; }, sel);
  await pg.waitForTimeout(800); await shot('01_home');
  await click('[data-go=kociol]'); await shot('02_kociol');
  await click('[data-a=gear]'); await shot('03_kociol_nastawy');
  await click('[data-a=edit]'); await shot('04_edit');
  await click('[data-a=save]'); await pg.waitForTimeout(300);
  await click('[data-a=back]'); await click('[data-a=back]'); await click('[data-go=co1]'); await shot('05_co1');
  await click('[data-a=mode]'); await shot('06_tryb');
  await click('[data-a=close]'); await click('[data-go^="sched:"]'); await shot('07_harmonogram');
  await click('[data-a=pin]'); await shot('08_pin');
  await click('[data-a=menu]'); await shot('09_menu');
  console.log('writes:', JSON.stringify(await pg.evaluate(() => window.__writes)));
  await br.close(); srv.close();
});
