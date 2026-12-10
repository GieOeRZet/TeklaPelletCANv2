// Pomiar ladowania karty classic na atrapie: liczba zadan i bajty (nieskompresowane) dla ekranu startowego i wejsc na kilka ekranow.
// node server.js 8130 &  NODE_PATH=$(npm root -g) node measure_load.js
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 480, height: 272 } });
  let log = []; p.on('response', async r => { try { const h = r.headers(); const len = +(h['content-length'] || 0) || (await r.body()).length; log.push([r.url().replace(/^http:\/\/localhost:\d+\/(www\/)?/, ''), len, r.status()]); } catch (e) {} });
  const rep = (t) => { const by = {}; let tot = 0; for (const [u, l] of log) { const k = u.replace(/\?.*/, '').replace(/[^/]*$/, m => /\.(png|woff2)$/.test(m) ? '*' + m.slice(m.lastIndexOf('.')) : m); by[k] = by[k] || [0, 0]; by[k][0]++; by[k][1] += l; tot += l; }
    console.log('== ' + t + ': ' + log.length + ' zadan, ' + Math.round(tot / 1024) + ' KB'); Object.entries(by).sort((a, c) => c[1][1] - a[1][1]).slice(0, 12).forEach(([k, v]) => console.log('  ' + String(Math.round(v[1] / 1024)).padStart(5) + ' KB  x' + String(v[0]).padEnd(3) + ' ' + k)); log = []; };
  await p.goto('http://localhost:8130/dev.html?s=demo&w=480&level=0'); await p.waitForLoadState('networkidle'); await p.waitForTimeout(2500); rep('start (dev.html, ekran domyslny)');
  for (const s of ['kociol', 'cwu', 'alarmy']) { await p.goto('http://localhost:8130/dev.html?s=demo&w=480&level=0&screen=' + s); await p.waitForLoadState('networkidle'); await p.waitForTimeout(1500); rep('ekran ' + s + ' (swieza karta)'); }
  await b.close(); })();
