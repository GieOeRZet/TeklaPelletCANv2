// Test kontraktu API (REST + WS) na serwerze-atrapie + kontrola spojnosci dokument <-> firmware <-> atrapa.
// Uruchomienie: cd tools/mock && npm i && node e2e.js   (kod wyjscia 0 = OK). Nie wymaga sprzetu; NIE dowodzi, ze prawdziwy modul dziala (tylko ze atrapa i kontrakt sa spojne).
const { spawn } = require('child_process'), fs = require('fs'), path = require('path'), WebSocket = require('ws');
const ROOT = path.join(__dirname, '..', '..'), PORT = 18000 + Math.floor(Math.random() * 1000), B = 'http://127.0.0.1:' + PORT;
let fails = 0, n = 0;
const ok = (c, m) => { n++; if (!c) { fails++; console.log('FAIL', m); } };
const call = async (method, p, body, tok, raw) => { const r = await fetch(B + p, { method, headers: { ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(tok ? { Authorization: 'Bearer ' + tok } : {}) }, body: body === undefined ? undefined : (raw ? body : JSON.stringify(body)) }); let j = null; try { j = await r.json(); } catch (e) {} return { s: r.status, j }; };
const expect = (r, status, code, m) => ok(r.s === status && (code === undefined || r.j.code === code) && (r.j.ok === (status === 200)), `${m}: oczekiwano ${status} ${code || ''}, jest ${r.s} ${JSON.stringify(r.j)}`);

function staticChecks() {   // dokument <-> web.cpp <-> atrapa
  const web = fs.readFileSync(path.join(ROOT, 'esp/main/web.cpp'), 'utf8') + fs.readFileSync(path.join(ROOT, 'esp/main/ota.cpp'), 'utf8'), doc = fs.readFileSync(path.join(ROOT, 'docs/API_ESP.md'), 'utf8');
  const mock = fs.readFileSync(path.join(__dirname, 'server.js'), 'utf8').replace(/\\\//g, '/');
  const routes = [...web.matchAll(/reg\("([^"]+)", HTTP_(\w+)/g)].map(m => [m[1], m[2]]).filter(r => r[0] !== '/' && r[0] !== '/index.html' && r[0] !== '/ws');
  ok(routes.length > 40, 'za malo tras w web.cpp: ' + routes.length);
  for (const [r] of routes) { const base = r.replace('/*', '/'); ok(doc.includes(base.replace(/\/$/, '')), 'trasa bez opisu w docs/API_ESP.md: ' + r); ok(mock.includes(base.replace(/\/$/, '')) , 'trasa bez obslugi w atrapie: ' + r); }
  const codes = new Set([...web.matchAll(/(?:jerr|fail)\(r, "\d{3}[^"]*", "([a-z_0-9]+)"\)/g)].map(m => m[1]));
  for (const m of web.matchAll(/return "([a-z_]+)"; case|return "([a-z_]+)";/g)) codes.add(m[1] || m[2]);
  for (const c of codes) ok(doc.includes('`' + c + '`'), 'kod bledu bez opisu w docs/API_ESP.md: ' + c);
  ok(/kApiVersion = 2/.test(fs.readFileSync(path.join(ROOT, 'esp/main/config.hpp'), 'utf8')) && /api\*\*\*? wersja 2|API wersja 2/.test(doc), 'wersja API w dokumencie != config.hpp');
}

(async () => {
  staticChecks();
  const srv = spawn('node', [path.join(__dirname, 'server.js')], { env: { ...process.env, PORT: String(PORT) }, stdio: 'ignore' });
  try {
    for (let i = 0; i < 50; i++) { try { await fetch(B + '/api/identity'); break; } catch (e) { await new Promise(r => setTimeout(r, 100)); } }
    let r = await call('GET', '/api/identity'); ok(r.j.ok && r.j.api === 2 && /^tp-[0-9a-f]{12}$/.test(r.j.id) && 'setup_needed' in r.j, 'identity');
    expect(await call('GET', '/api/state'), 401, 'unauthorized', 'state bez tokenu');
    expect(await call('POST', '/api/pair', { password: 'zle', name: 'x' }), 401, 'bad_password', 'pair zle haslo');
    expect(await call('POST', '/api/pair', { password: 'demo', name: 'a"b' }), 400, 'bad_name', 'pair bad_name');
    const ro = (await call('POST', '/api/pair', { password: 'demo', name: 'Tylko odczyt' })).j; ok(ro.ok && ro.token.length >= 43 && ro.write === false, 'pair ro');
    const rw = (await call('POST', '/api/pair', { password: 'demo', name: 'Zapis', write: true })).j; ok(rw.ok && rw.write === true, 'pair rw');
    r = await call('GET', '/api/info', undefined, rw.token); ok(r.j.ok && r.j.client === true && r.j.write === true && r.j.can === 'ok' && r.j.api === 2, 'info');
    r = await call('GET', '/api/state', undefined, ro.token); ok(r.j.ok && typeof r.j.v['0x2001'] === 'number', 'state');
    // zapis: token tylko-odczyt
    expect(await call('PUT', '/api/param/0x2003', { value: 66 }, ro.token), 403, 'read_only_client', 'PUT ro');
    // zapis: guard (kody i statusy jak w web.cpp werr)
    r = await call('PUT', '/api/param/0x2003', { value: 66 }, rw.token); ok(r.s === 200 && r.j.v === 66, 'PUT 0x2003 66');
    expect(await call('PUT', '/api/param/0x2003', { value: 90 }, rw.token), 400, 'out_of_range', 'PUT zakres');
    expect(await call('PUT', '/api/param/0x2001', { value: 20 }, rw.token), 409, 'not_writable', 'PUT live');
    expect(await call('PUT', '/api/param/0x1234', { value: 1 }, rw.token), 404, 'unknown_pid', 'PUT nieznany');
    expect(await call('PUT', '/api/param/0x0005', { value: 1 }, rw.token), 409, 'no_encoding', 'PUT reset fabryczny');
    expect(await call('PUT', '/api/param/0x2003', { value: '66' }, rw.token), 400, 'bad_request', 'PUT wartosc tekstowa');
    expect(await call('PUT', '/api/param/0x2003', 'to nie json', rw.token, true), 400, 'bad_request', 'PUT zly JSON');
    for (const [pid, v, exp] of [['0x2032', 21.1, 21.1], ['0x2033', 15, 15], ['0x2034', 21.1, 21.1], ['0x2035', 30, 30], ['0x22C1', -2.5, -2.5], ['0x22C4', 3, 3], ['0x3747', -0.1, -0.1]]) { r = await call('PUT', '/api/param/' + pid, { value: v }, rw.token); ok(r.s === 200 && r.j.v === exp, `PUT skala ${pid}=${v}: ${JSON.stringify(r.j)}`); }
    expect(await call('PUT', '/api/param/0x2034', { value: 14.9 }, rw.token), 400, 'out_of_range', 'PUT CO3 ponizej min');
    r = await call('GET', '/api/params?pids=0x2034,0x2032,0x1234,0x2003', undefined, ro.token); ok(r.j.ok && r.j.values['0x2034'] === 21.1 && r.j.values['0x2003'] === 66 && !('0x1234' in r.j.values), 'params pids (nieznane pomijane)');
    expect(await call('GET', '/api/params?list=nie-ma', undefined, ro.token), 404, 'unknown_list', 'params unknown_list');
    // alarmy
    r = await call('GET', '/api/alarms?n=3', undefined, ro.token); ok(r.j.ok && r.j.count === 3 && r.j.alarms.length === 3 && ['n', 'code', 'active', 'acked', 'unconfirmed', 'ts'].every(k => k in r.j.alarms[0]) && r.j.alarms[0].acked === !r.j.alarms[0].unconfirmed, 'alarms ksztalt');
    const unc = r.j.alarms.find(a => a.unconfirmed); ok(!!unc, 'jest niepotwierdzony alarm');
    expect(await call('POST', '/api/alarms/ack', { n: unc.n }, ro.token), 403, 'read_only_client', 'ack ro');
    expect(await call('POST', '/api/alarms/ack', { n: 20 }, rw.token), 422, 'range', 'ack zakres'); expect(await call('POST', '/api/alarms/ack', {}, rw.token), 400, 'bad_request', 'ack bez n');
    r = await call('POST', '/api/alarms/ack', { n: unc.n }, rw.token); ok(r.s === 200 && r.j.n === unc.n && !r.j.already && ((r.j.reg >>> 17) & 1) === 0, 'ack ok'); r = await call('POST', '/api/alarms/ack', { n: unc.n }, rw.token); ok(r.j.already === true, 'ack ponowny = already');
    // czas
    expect(await call('POST', '/api/time', { epoch: 1 }, rw.token), 422, 'range', 'time zakres'); expect(await call('POST', '/api/time', { epoch: 1800000000 }, ro.token), 403, 'read_only_client', 'time ro');
    r = await call('POST', '/api/time', { epoch: 1800000000 }, rw.token); ok(r.j.ok && r.j.synced === true && r.j.boiler_timestamp === 1800000000, 'time ok'); r = await call('GET', '/api/time', undefined, ro.token); ok(r.j.available === true && r.j.boiler_timestamp === 1800000000, 'time get');
    // serwis: odblokowanie wymagane, zmiana uprawnienia klienta
    expect(await call('POST', '/api/clients/0', { write: false }, rw.token), 403, 'service_locked', 'clients bez odblokowania');
    expect(await call('POST', '/api/service/unlock', { password: 'zle' }, rw.token), 403, 'bad_password', 'unlock zle haslo'); expect(await call('POST', '/api/service/unlock', { password: 'demo' }, rw.token), 200, undefined, 'unlock');
    r = await call('GET', '/api/clients', undefined, rw.token); const iw = r.j.clients.findIndex(c => c.name === 'Zapis'); ok(iw >= 0 && r.j.clients[iw].write === true, 'clients lista');
    expect(await call('POST', '/api/clients/' + iw, { write: false }, rw.token), 200, undefined, 'clients write=false'); expect(await call('PUT', '/api/param/0x2003', { value: 65 }, rw.token), 403, 'read_only_client', 'PUT po odebraniu zapisu');
    expect(await call('POST', '/api/clients/99', { write: true }, rw.token), 404, 'unknown_client', 'clients nieznany');
    expect(await call('POST', '/api/ota/fw', 'x', rw.token, true), 400, 'bad_stream', 'OTA za maly plik');
    expect(await call('POST', '/api/dev/unlock', { password: 'x' }, rw.token), 403, 'bad_password', 'dev unlock bez hasla'); expect(await call('GET', '/api/dev/beta', undefined, rw.token), 403, 'dev_locked', 'beta zablokowane');
    r = await call('GET', '/api/update', undefined, ro.token); ok(r.j.ok && 'current' in r.j && 'latest' in r.j && typeof r.j.available === 'boolean', 'update'); r = await call('GET', '/api/diag', undefined, ro.token); ok(r.j.ok && 'heap_min' in r.j && 'can_age_ms' in r.j, 'diag');
    // WebSocket
    const tok = ro.token; await new Promise((res) => { const ws = new WebSocket(`ws://127.0.0.1:${PORT}/ws`); const got = []; const to = setTimeout(() => { ok(false, 'ws timeout ' + JSON.stringify(got)); ws.close(); res(); }, 4000);
      ws.on('open', () => ws.send(JSON.stringify({ t: 'auth', token: 'zly' }))); let step = 0;
      ws.on('message', d => { const m = JSON.parse(d); got.push(m.t);
        if (step === 0) { ok(m.t === 'err', 'ws zly token -> err'); step = 1; ws.send(JSON.stringify({ t: 'auth', token: tok })); }
        else if (step === 1 && m.t === 'hello') { step = 2; }
        else if (step === 2 && m.t === 'live') { ok(typeof m.v['0x2001'] === 'number', 'ws live'); ws.send(JSON.stringify({ t: 'sub', sets: ['kociol'] })); step = 3; call('PUT', '/api/param/0x2003', { value: 64 }, rw.token).then(() => {}); const w2 = tok; }
        else if (step === 3 && m.t === 'param') { ok(m.pid === '0x2003' && m.v === 64, 'ws param'); clearTimeout(to); ws.close(); res(); } });
      // klient zapisu po odebraniu zapisu: przywroc
      call('POST', '/api/clients/' + iw, { write: true }, rw.token); });
  } finally { srv.kill(); }
  console.log(`e2e: ${n} sprawdzen, bledow: ${fails}`); process.exit(fails ? 1 : 0);
})();
