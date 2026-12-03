// DEV: lokalny serwer karty HA (classic) z atrapa modulu - do porownan 1:1 ze zrzutami oryginalnego panelu. Bez zaleznosci: node server.js [port]
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..'), WWW = process.env.CARD_WWW || path.join(ROOT, 'custom_components', 'teklapelletcanv2', 'www');   // CARD_WWW: inny katalog www (np. stara wersja karty do porownan przed/po)
const MT = { js: 'text/javascript', json: 'application/json', png: 'image/png', woff2: 'font/woff2', html: 'text/html; charset=utf-8', webp: 'image/webp' };
const port = +(process.argv[2] || 8130);
http.createServer((q, r) => {
  const u = q.url.split('?')[0]; let f;
  if (u === '/dev.html') f = path.join(__dirname, 'dev.html'); else if (u.startsWith('/scen/')) f = path.join(__dirname, 'scen', path.basename(u)); else if (u === '/catalog.json') f = path.join(WWW, '..', 'catalog.json'); else if (u.startsWith('/teklapelletcanv2/')) f = path.join(WWW, u.slice(18)); else { r.writeHead(404); return r.end(); }
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': MT[f.split('.').pop()] || 'application/octet-stream', 'Cache-Control': 'no-store' }); r.end(d); });
}).listen(port, () => console.log('card_dev: http://localhost:' + port + '/dev.html?s=full'));
