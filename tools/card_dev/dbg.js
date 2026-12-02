const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 480, height: 272 } });
  await p.goto('http://localhost:8130/dev.html?s=zero'); await p.waitForTimeout(1500);
  const r = await p.evaluate(() => { const c = document.getElementById('c'); c._go(["SCR:HOME:Ekran glowny:HOME:-1", "SCR:PALNIK:Palnik:X:1"]); return new Promise(res => setTimeout(() => res([...c._stage.querySelectorAll('.t')].map(e => e.textContent + '@' + e.style.left + ',' + e.style.top)), 800)); });
  console.log(r.join('\n')); await b.close(); })();
