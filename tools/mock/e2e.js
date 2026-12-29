// Test kontraktu API (REST + WS) na serwerze-atrapie + kontrola spojnosci dokument <-> firmware <-> atrapa.
// Uruchomienie: cd tools/mock && npm i && node e2e.js   (kod wyjscia 0 = OK). Nie wymaga sprzetu; NIE dowodzi, ze prawdziwy modul dziala (tylko ze atrapa i kontrakt sa spojne).
const { spawn } = require('child_process'), fs = require('fs'), path = require('path'), WebSocket = require('ws');
const ROOT = path.join(__dirname, '..', '..'), PORT = 18000 + Math.floor(Math.random() * 1000), B = 'http://127.0.0.1:' + PORT;
let fails = 0, n = 0; const KEYTEXT = [];   // odpowiedzi API kluczy: zadna nie moze zawierac adresu rejestru (0x + 4 cyfry hex)
const ok = (c, m) => { n++; if (!c) { fails++; console.log('FAIL', m); } };
const call = async (method, p, body, tok, raw) => { const r = await fetch(B + p, { method, headers: { ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(tok ? { Authorization: 'Bearer ' + tok } : {}) }, body: body === undefined ? undefined : (raw ? body : JSON.stringify(body)) }); const t = await r.text(); let j = null; try { j = JSON.parse(t); } catch (e) {} if (/^\/api\/(keys|v|p)([/?]|$)/.test(p)) KEYTEXT.push([p, t]); return { s: r.status, j, t }; };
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

const DM = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/device_model.json'), 'utf8')), KJ = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/keys.json'), 'utf8'));
const keyOf = pid => Object.keys(KJ.keys).find(k => KJ.keys[k].pid.toLowerCase() === pid.toLowerCase());
function keysStatic() {   // data/keys.json <-> model: kazdy PID ma dokladnie jeden klucz; format kluczy; brak adresow w kluczach
  const pids = Object.keys(DM.pids.items).map(x => x.toLowerCase()), kp = Object.values(KJ.keys).map(e => e.pid.toLowerCase());
  ok(pids.length === kp.length && new Set(kp).size === kp.length && pids.every(p => kp.includes(p)), 'keys.json: kazdy PID modelu ma dokladnie jeden klucz'); ok(KJ.count === pids.length, 'keys.json: count');
  ok(Object.keys(KJ.keys).every(k => /^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$/.test(k) && !/0x[0-9a-f]{4}/i.test(k) && k.length <= 63), 'keys.json: format kluczy');
  const inc = fs.readFileSync(path.join(ROOT, 'esp/components/tekla_core/gen/model_keys.inc'), 'utf8'); ok(Object.keys(KJ.keys).every(k => inc.includes('"' + k + '"')), 'model_keys.inc zawiera wszystkie klucze z keys.json');
  const FZ = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'keys_freeze.json'), 'utf8')); ok(inc.includes('"' + KJ.catalog.hash + '"') && FZ.version === KJ.catalog.version && Object.keys(FZ.previous.renamed).every(k => !KJ.keys[k]), 'slownik: odcisk w firmware, stare nazwy usuniete');
  const groups = new Set(Object.keys(KJ.keys).map(k => k.split('.')[0])); for (const g of ['kociol', 'palnik', 'co1', 'co2', 'co3', 'co4', 'cwu', 'bufor', 'solary', 'kaskada', 'magazyn', 'statystyki', 'konfiguracja', 'alarmy', 'test_wyjsc', 'system']) ok(groups.has(g), 'grupa kluczy: ' + g);
}
async function keysTests(ro, rw, svc) {
  keysStatic(); let r = await call('GET', '/api/identity'); ok(r.j.keys === KJ.catalog.version && r.j.keys >= 2, 'identity.keys = wersja slownika');
  expect(await call('GET', '/api/keys'), 401, 'unauthorized', 'keys bez tokenu'); expect(await call('GET', '/api/v'), 401, 'unauthorized', 'v bez tokenu'); expect(await call('GET', '/api/p?keys=kociol.temp'), 401, 'unauthorized', 'p bez tokenu'); expect(await call('PUT', '/api/p/kociol.set_manual_temp', { value: 66 }), 401, 'unauthorized', 'PUT p bez tokenu');
  r = await call('GET', '/api/keys', undefined, ro.token); ok(r.j.ok && r.j.schema === 1 && r.j.version === KJ.catalog.version && r.j.hash === KJ.catalog.hash && r.j.count === KJ.count && r.j.keys.length === KJ.count, 'keys lista'); const F = ['key', 'type', 'unit', 'mode', 'min', 'max', 'step', 'kind', 'level_min', 'writable', 'stream', 'scale_unconfirmed'];
  ok(r.j.keys.every(k => F.length === Object.keys(k).length && F.every(f => f in k)), 'keys: komplet pol metadanych (bez PID)'); const km = Object.fromEntries(r.j.keys.map(k => [k.key, k]));
  ok(km['kociol.set_manual_temp'].min === 60 && km['kociol.set_manual_temp'].max === 80 && km['kociol.set_manual_temp'].writable === true && km['kociol.set_manual_temp'].mode === 'setting' && km['kociol.set_manual_temp'].unit === '°C', 'keys: kociol.set_manual_temp');
  ok(km['co1.comf_temp_set'].min === 15 && km['co1.comf_temp_set'].max === 30 && km['co1.comf_temp_set'].step === 0.1 && km['co1.comf_temp_set'].type === 'u16', 'keys: zakres po skalowaniu (15..30, krok 0.1)');
  ok(km['kociol.temp'].writable === false && km['kociol.temp'].stream === true && km['kociol.temp'].mode === 'live' && km['kociol.temp'].type === 's16', 'keys: kociol.temp (live, s16, niezapisywalny)');
  ok(km['system.default_settings_request'].writable === false && km['system.parameters_set_number'].writable === false, 'keys: 0x0004/0x0005 niezapisywalne'); ok(km[keyOf('0x2166')].scale_unconfirmed === false && km[keyOf('0x2166')].unit === '°C' && km[keyOf('0x2166')].max === 50, 'keys: 0x2166 skala 0.1 z konwencji nazw (STRONG), bez flagi niepotwierdzonej'); ok(r.j.keys.every(k => k.scale_unconfirmed === false) && km['palnik.lambda_oxygen'].step === 0.01 && km['palnik.lambda_oxygen_averaged'].step === 0.1, 'keys: slownik v2 bez niepotwierdzonych skal'); ok(KJ.scale_by_name_convention.includes(keyOf('0x2166')) && !KJ.scale_unconfirmed.includes(keyOf('0x2166')), 'keys.json: 0x2166 w scale_by_name_convention');
  r = await call('GET', '/api/keys?group=co2', undefined, ro.token); ok(r.j.ok && r.j.count === r.j.keys.length && r.j.count > 20 && r.j.keys.every(k => k.key.startsWith('co2.')), 'keys?group=co2'); expect(await call('GET', '/api/keys?group=a.b', undefined, ro.token), 400, 'bad_request', 'keys zla grupa');
  // /api/v: jak /api/state, ale w kluczach
  r = await call('GET', '/api/v', undefined, ro.token); const st = (await call('GET', '/api/state', undefined, svc.token)).j.v; ok(r.j.ok && typeof r.j.v['kociol.temp'] === 'number' && Object.keys(r.j.v).every(k => KJ.keys[k]) && Object.keys(r.j.v).length === Object.keys(st).length, 'v: klucze zamiast PID, ta sama liczba pozycji co /api/state');
  // odczyt wartosci (przeskalowane) i nieznane klucze
  r = await call('GET', '/api/p?keys=kociol.set_manual_temp,co1.comf_temp_set,nie.istnieje,0x2003,kociol.temp', undefined, ro.token); ok(r.j.ok && r.j.values['kociol.set_manual_temp'] === 66 && r.j.values['co1.comf_temp_set'] === 21.1 && r.j.values['kociol.temp'] > 0 && !('nie.istnieje' in r.j.values) && JSON.stringify(r.j.unknown) === '["nie.istnieje"]', 'p keys: wartosc przeskalowana (21.1 degC zapisane wczesniej, nie 211), unknown bez adresow: ' + r.t);
  expect(await call('GET', '/api/p', undefined, ro.token), 400, 'bad_request', 'p bez parametrow'); expect(await call('GET', '/api/p?group=a.b', undefined, ro.token), 400, 'bad_request', 'p zla grupa');
  r = await call('GET', '/api/p?group=co3', undefined, ro.token); ok(r.j.ok && Object.keys(r.j.values).length === Object.keys(KJ.keys).filter(k => k.startsWith('co3.')).length, 'p group=co3');
  for (const [k, v] of Object.entries(r.j.values)) if (km[k].writable && km[k].mode === 'setting' && km[k].kind === 'number' && !/schedule|circuit_name/.test(k)) ok(v >= km[k].min - 1e-9 && v <= km[k].max + 1e-9, `domyslna wartosc ${k}=${v} poza zakresem po skalowaniu ${km[k].min}..${km[k].max}`);   // skala odczytu = skala zakresu
  // zapis przez klucz: wartosc w jednostkach inzynierskich, modul sam skaluje; guard jak dla PID-ow
  expect(await call('PUT', '/api/p/co1.comf_temp_set', { value: 21.1 }, ro.token), 403, 'read_only_client', 'PUT p ro');
  for (const [k, v, exp] of [['kociol.set_manual_temp', 66, 66], ['co1.comf_temp_set', 21.1, 21.1], ['co2.comf_temp_set', 21.1, 21.1], ['co3.comf_temp_set', 15, 15], ['co4.comf_temp_set', 30, 30], ['co3.comf_temp_set', 21.13, 21.1], [keyOf('0x22C1'), -2.5, -2.5], [keyOf('0x3747'), -0.1, -0.1], ['palnik.max_feeding', 2.5, 2.5]]) { r = await call('PUT', '/api/p/' + k, { value: v }, rw.token); ok(r.s === 200 && r.j.v === exp, `PUT p ${k}=${v}: ${r.t}`); const g = await call('GET', '/api/p?keys=' + k, undefined, ro.token); ok(g.j.values[k] === exp, `odczyt po zapisie ${k} = ${exp}: ${g.t}`); }
  expect(await call('PUT', '/api/p/co3.comf_temp_set', { value: 14.9 }, rw.token), 400, 'out_of_range', 'PUT p ponizej min'); expect(await call('PUT', '/api/p/co3.comf_temp_set', { value: 30.1 }, rw.token), 400, 'out_of_range', 'PUT p powyzej max'); expect(await call('PUT', '/api/p/palnik.max_feeding', { value: 0.5 }, rw.token), 400, 'out_of_range', 'PUT p max_feeding < 1 s');
  expect(await call('PUT', '/api/p/kociol.temp', { value: 20 }, rw.token), 409, 'not_writable', 'PUT p live'); expect(await call('PUT', '/api/p/system.default_settings_request', { value: 1 }, rw.token), 409, 'no_encoding', 'PUT p reset fabryczny'); expect(await call('PUT', '/api/p/system.parameters_set_number', { value: 1 }, rw.token), 409, 'no_encoding', 'PUT p numer zestawu');
  expect(await call('PUT', '/api/p/nie.istnieje', { value: 1 }, rw.token), 404, 'unknown_key', 'PUT p nieznany klucz'); expect(await call('PUT', '/api/p/0x2003', { value: 1 }, rw.token), 404, 'unknown_key', 'PUT p adres zamiast klucza'); expect(await call('PUT', '/api/p/kociol.set_manual_temp', { value: '66' }, rw.token), 400, 'bad_request', 'PUT p wartosc tekstowa');
  expect(await call('PUT', '/api/p/kociol.set_manual_temp', 'to nie json', rw.token, true), 400, 'bad_request', 'PUT p zly JSON');
  await call('PUT', '/api/p/kociol.set_manual_temp', { value: 65 }, rw.token);
  // zadna odpowiedz API kluczy nie zawiera adresu rejestru
  ok(KEYTEXT.length > 20, 'zebrano odpowiedzi API kluczy: ' + KEYTEXT.length); for (const [p, t] of KEYTEXT) ok(!/0x[0-9A-Fa-f]{4}/.test(t), 'ADRES REJESTRU w odpowiedzi ' + p + ': ' + (t.match(/.{0,30}0x[0-9A-Fa-f]{4}.{0,10}/) || [''])[0]);
  // WebSocket w kluczach: auth z "fmt":"keys" -> live i param bez PID
  await new Promise(res => { const ws = new WebSocket(`ws://127.0.0.1:${PORT}/ws`), txt = []; const to = setTimeout(() => { ok(false, 'ws keys timeout ' + txt.join('|').slice(0, 200)); ws.close(); res(); }, 4000); let got = false;
    ws.on('open', () => ws.send(JSON.stringify({ t: 'auth', token: ro.token, fmt: 'keys' })));
    ws.on('message', d => { const t = d.toString(), m = JSON.parse(t); txt.push(t); ok(!/0x[0-9A-Fa-f]{4}/.test(t), 'ws keys: adres w ramce ' + t.slice(0, 80));
      if (m.t === 'live' && !got) { got = true; ok(typeof m.v['kociol.temp'] === 'number' && Object.keys(m.v).every(k => KJ.keys[k]), 'ws keys: live w kluczach'); ws.send(JSON.stringify({ t: 'sub', sets: ['kociol'], fmt: 'keys' })); call('PUT', '/api/p/co1.comf_temp_set', { value: 22.5 }, rw.token); }
      else if (m.t === 'param') { ok(m.key === 'co1.comf_temp_set' && m.v === 22.5 && !('pid' in m), 'ws keys: param {key, v przeskalowane}: ' + t); clearTimeout(to); ws.close(); res(); } }); });
}

(async () => {
  staticChecks();
  const srv = spawn('node', [path.join(__dirname, 'server.js')], { env: { ...process.env, PORT: String(PORT), MOCK_ABSENT: '0' }, stdio: 'ignore' });
  try {
    for (let i = 0; i < 50; i++) { try { await fetch(B + '/api/identity'); break; } catch (e) { await new Promise(r => setTimeout(r, 100)); } }
    let r = await call('GET', '/api/identity'); ok(r.j.ok && r.j.api === 2 && /^tp-[0-9a-f]{12}$/.test(r.j.id) && 'setup_needed' in r.j, 'identity');
    expect(await call('GET', '/api/state'), 401, 'unauthorized', 'state bez tokenu');
    expect(await call('POST', '/api/pair', { password: 'zle', name: 'x' }), 401, 'bad_password', 'pair zle haslo');
    expect(await call('POST', '/api/pair', { password: 'demo', name: 'a"b' }), 400, 'bad_name', 'pair bad_name');
    const ro = (await call('POST', '/api/pair', { password: 'demo', name: 'Tylko odczyt' })).j; ok(ro.ok && ro.token.length >= 43 && ro.write === false, 'pair ro');
    const rw = (await call('POST', '/api/pair', { password: 'demo', name: 'Zapis', write: true })).j; ok(rw.ok && rw.write === true, 'pair rw');
    const rwsvc = (await call('POST', '/api/pair', { password: 'demo', name: 'Zapis serwis', write: true })).j; ok(rwsvc.ok, 'pair rwsvc');
    r = await call('GET', '/api/info', undefined, rw.token); ok(r.j.ok && r.j.client === true && r.j.write === true && r.j.can === 'ok' && r.j.api === 2, 'info');
    // numery rejestrow: tylko odczyt i tylko po odblokowaniu serwisowym; odblokowanie dotyczy jednej sesji; zapis po numerze usuniety zawsze
    const svc = (await call('POST', '/api/login', { password: 'demo' })).j; ok(svc.ok && svc.token, 'sesja z hasla');
    for (const u of ['/api/state', '/api/state?all=1', '/api/params?pids=0x2003', '/api/params?list=0x00|KOCIOL|inst1']) for (const [t, w] of [[ro.token, 'ro'], [rw.token, 'rw'], [svc.token, 'haslo']]) { r = await call('GET', u, undefined, t); expect(r, 403, 'service_locked', u + ' bez odblokowania (' + w + ')'); ok(!('v' in r.j) && !('values' in r.j), 'odmowa bez danych ' + u); }
    expect(await call('POST', '/api/service/unlock', { password: 'demo' }, svc.token), 200, undefined, 'unlock svc');
    r = await call('GET', '/api/state', undefined, svc.token); ok(r.j.ok && typeof r.j.v['0x2001'] === 'number', 'state po odblokowaniu'); expect(await call('GET', '/api/state', undefined, rw.token), 403, 'service_locked', 'odblokowanie nie przechodzi na inne sesje');
    expect(await call('PUT', '/api/param/0x2003', { value: 66 }), 401, 'unauthorized', 'PUT po numerze bez tokenu'); expect(await call('PUT', '/api/param/0x2003', { value: 66 }, svc.token), 410, 'keys_only', 'PUT po numerze w trybie serwisowym');
    await call('POST', '/api/service/unlock', { password: 'demo' }, rwsvc.token); expect(await call('PUT', '/api/param/0x2003', { value: 66 }, rwsvc.token), 410, 'keys_only', 'PUT po numerze: token z zapisem i odblokowany serwis');
    for (const [k, v] of [['kociol.set_manual_temp', 66], [keyOf('0x2032'), 21.1], [keyOf('0x2034'), 21.1]]) { r = await call('PUT', '/api/p/' + k, { value: v }, rw.token); ok(r.s === 200 && r.j.v === v, 'PUT ' + k + ' ' + r.t); }
    r = await call('GET', '/api/params?pids=0x2034,0x2032,0x1234,0x2003', undefined, svc.token); ok(r.j.ok && r.j.values['0x2034'] === 21.1 && r.j.values['0x2003'] === 66 && !('0x1234' in r.j.values), 'params pids (nieznane pomijane)');
    expect(await call('GET', '/api/params?list=nie-ma', undefined, svc.token), 404, 'unknown_list', 'params unknown_list');
    // ---- API kluczy (klucze opisowe zamiast PID; wartosci przeskalowane) - przed testami odbierajacymi uprawnienie zapisu
    await keysTests(ro, rw, svc);
    // alarmy
    r = await call('GET', '/api/alarms?n=3', undefined, ro.token); ok(r.j.ok && r.j.count === 3 && r.j.alarms.length === 3 && ['n', 'code', 'active', 'acked', 'unconfirmed', 'ts'].every(k => k in r.j.alarms[0]) && r.j.alarms[0].acked === !r.j.alarms[0].unconfirmed, 'alarms ksztalt');
    const unc = r.j.alarms.find(a => a.unconfirmed); ok(!!unc, 'jest niepotwierdzony alarm');
    expect(await call('POST', '/api/alarms/ack', { n: unc.n }, ro.token), 403, 'read_only_client', 'ack ro');
    expect(await call('POST', '/api/alarms/ack', { n: 20 }, rw.token), 422, 'range', 'ack zakres'); expect(await call('POST', '/api/alarms/ack', {}, rw.token), 400, 'bad_request', 'ack bez n');
    r = await call('POST', '/api/alarms/ack', { n: unc.n }, rw.token); ok(r.s === 200 && r.j.n === unc.n && !r.j.already && ((r.j.reg >>> 17) & 1) === 0, 'ack ok'); r = await call('POST', '/api/alarms/ack', { n: unc.n }, rw.token); ok(r.j.already === true, 'ack ponowny = already');
    // ---- parametry nieobecne w kotle (ABSENT): atrapa symuluje starszy firmware; PID bez odpowiedzi -> 'absent' po 3 probach (docs/PARAMETRY_NIEOBECNE.md)
    { const P = '0x400C', KP = keyOf(P), LP = '0x3749', LK = keyOf(LP), OK1 = 'kociol.set_manual_temp'; ok(KP && LK, 'absent: klucze 0x400C/0x3749');
      r = await call('GET', '/api/params?pids=' + P + ',0x2003', undefined, svc.token); ok(r.j.ok && P in r.j.values && !('absent' in r.j), 'absent: kociol nowy -> wartosc jest, brak pola absent');
      r = await call('POST', '/api/_mock/fw', { old: true }, ro.token); ok(r.j.ok && r.j.old === true, 'absent: starszy firmware wlaczony');
      for (let i = 1; i <= 3; i++) { r = await call('GET', '/api/params?pids=' + P + ',0x2003', undefined, svc.token); ok(r.j.ok && !(P in r.j.values) && r.j.values['0x2003'] !== undefined, 'absent: params proba ' + i + ' - brak wartosci, reszta jest'); if (i < 3) ok(!('absent' in r.j), 'absent: params proba ' + i + ' - jeszcze PENDING (bez pola absent)'); else ok(Array.isArray(r.j.absent) && r.j.absent.length === 1 && r.j.absent[0] === P, 'absent: params po 3 probach -> absent:[0x400C] ' + r.t); }
      r = await call('GET', '/api/p?keys=' + KP + ',' + OK1, undefined, ro.token); ok(r.j.ok && !(KP in r.j.values) && OK1 in r.j.values && r.j.absent && r.j.absent.length === 1 && r.j.absent[0] === KP, 'absent: /api/p -> absent:[klucz] ' + r.t);
      r = await call('GET', '/api/p?group=' + KP.split('.')[0], undefined, ro.token); ok(r.j.ok && r.j.absent && r.j.absent.includes(KP) && !(KP in r.j.values), 'absent: /api/p?group= tez');
      for (let i = 1; i <= 3; i++) { r = await call('GET', '/api/state', undefined, svc.token); ok(r.j.ok && (i < 3 ? !('absent' in r.j) : (r.j.absent || []).join() === LP), 'absent: /api/state proba ' + i + ' ' + r.t); }
      r = await call('GET', '/api/v', undefined, ro.token); ok(r.j.ok && (r.j.absent || []).join() === LK && !(LK in r.j.v), 'absent: /api/v -> absent:[klucz live] ' + r.t);
      // WS (klient kluczowy): po autoryzacji pelna lista; po aktualizacji firmware kotla - pusta lista
      await new Promise(res => { const ws = new WebSocket(`ws://127.0.0.1:${PORT}/ws`), got = []; const to = setTimeout(() => { ok(false, 'absent ws timeout ' + JSON.stringify(got)); ws.close(); res(); }, 5000); let st = 0;
        ws.on('open', () => ws.send(JSON.stringify({ t: 'auth', token: ro.token, fmt: 'keys' })));
        ws.on('message', async d => { const m = JSON.parse(d); got.push(m); if (m.t !== 'absent') return;
          if (st === 0) { st = 1; ok(Array.isArray(m.keys) && m.keys.includes(KP) && m.keys.includes(LK) && !m.pids && !/0x[0-9a-f]{4}/i.test(JSON.stringify(m)), 'absent ws: ramka z kluczami po autoryzacji ' + JSON.stringify(m)); await call('POST', '/api/_mock/fw', { old: false }, ro.token); }
          else if (st === 1) { ok(Array.isArray(m.keys) && m.keys.length === 0, 'absent ws: po aktualizacji firmware lista pusta ' + JSON.stringify(m)); clearTimeout(to); ws.close(); res(); } }); });
      r = await call('GET', '/api/params?pids=' + P, undefined, svc.token); ok(P in r.j.values && !('absent' in r.j), 'absent: powrot - po aktualizacji firmware wartosc jest, absent znika');
      await call('POST', '/api/_mock/fw', { old: false }, ro.token); }
    // czas
    expect(await call('POST', '/api/time', { epoch: 1 }, rw.token), 422, 'range', 'time zakres'); expect(await call('POST', '/api/time', { epoch: 1800000000 }, ro.token), 403, 'read_only_client', 'time ro');
    r = await call('POST', '/api/time', { epoch: 1800000000 }, rw.token); ok(r.j.ok && r.j.synced === true && r.j.boiler_timestamp === 1800000000, 'time ok'); r = await call('GET', '/api/time', undefined, ro.token); ok(r.j.available === true && r.j.boiler_timestamp === 1800000000, 'time get');
    // serwis: odblokowanie wymagane, zmiana uprawnienia klienta
    expect(await call('POST', '/api/clients/0', { write: false }, rw.token), 403, 'service_locked', 'clients bez odblokowania');
    expect(await call('POST', '/api/service/unlock', { password: 'zle' }, rw.token), 403, 'bad_password', 'unlock zle haslo'); expect(await call('POST', '/api/service/unlock', { password: 'demo' }, rw.token), 200, undefined, 'unlock');
    r = await call('GET', '/api/clients', undefined, rw.token); const iw = r.j.clients.findIndex(c => c.name === 'Zapis'); ok(iw >= 0 && r.j.clients[iw].write === true, 'clients lista');
    expect(await call('POST', '/api/clients/' + iw, { write: false }, rw.token), 200, undefined, 'clients write=false'); expect(await call('PUT', '/api/p/kociol.set_manual_temp', { value: 65 }, rw.token), 403, 'read_only_client', 'PUT po odebraniu zapisu');
    expect(await call('POST', '/api/clients/99', { write: true }, rw.token), 404, 'unknown_client', 'clients nieznany');
    expect(await call('POST', '/api/ota/fw', 'x', rw.token, true), 400, 'bad_stream', 'OTA za maly plik');
    expect(await call('POST', '/api/dev/unlock', { password: 'x' }, rw.token), 403, 'bad_password', 'dev unlock bez hasla'); expect(await call('GET', '/api/dev/beta', undefined, rw.token), 403, 'dev_locked', 'beta zablokowane');
    r = await call('GET', '/api/antenna', undefined, ro.token); ok(r.j.ok && r.j.active === 'internal' && r.j.trial === false, 'antena: domyslnie wbudowana'); r = await call('POST', '/api/antenna', { antenna: 'external' }, ro.token); ok(r.s === 403, 'antena: token tylko do odczytu odrzucony');
    r = await call('GET', '/api/update', undefined, ro.token); ok(r.j.ok && 'current' in r.j && 'latest' in r.j && typeof r.j.available === 'boolean', 'update'); r = await call('GET', '/api/diag', undefined, ro.token); ok(r.j.ok && 'heap_min' in r.j && 'can_age_ms' in r.j && typeof r.j.can_int === 'number' && typeof r.j.can_poll_timeouts === 'number' && r.j.can_int_en === true, 'diag');
    // WebSocket
    const tok = ro.token; await new Promise((res) => { const ws = new WebSocket(`ws://127.0.0.1:${PORT}/ws`); const got = []; const to = setTimeout(() => { ok(false, 'ws timeout ' + JSON.stringify(got)); ws.close(); res(); }, 4000);
      ws.on('open', () => ws.send(JSON.stringify({ t: 'auth', token: 'zly' }))); let step = 0;
      ws.on('message', d => { const m = JSON.parse(d); got.push(m.t);
        if (step === 0) { ok(m.t === 'err', 'ws zly token -> err'); step = 0.5; ws.send(JSON.stringify({ t: 'auth', token: tok })); }
        else if (step === 0.5) { ok(m.t === 'err' && m.code === 'keys_only', 'ws bez fmt keys (stary klient) -> odmowa ' + d); step = 1; ws.send(JSON.stringify({ t: 'auth', token: tok, fmt: 'keys' })); }
        else if (step === 1 && m.t === 'hello') { step = 2; }
        else if (step === 2 && m.t === 'live') { ok(typeof m.v['kociol.temp'] === 'number', 'ws live'); ws.send(JSON.stringify({ t: 'sub', sets: ['kociol'] })); step = 3; call('PUT', '/api/p/kociol.set_manual_temp', { value: 64 }, rwsvc.token); }
        else if (step === 3 && m.t === 'param') { ok(m.key === 'kociol.set_manual_temp' && m.v === 64, 'ws param'); clearTimeout(to); ws.close(); res(); } });
      // klient zapisu po odebraniu zapisu: przywroc
      call('POST', '/api/clients/' + iw, { write: true }, rw.token); });
  } finally { srv.kill(); }
  console.log(`e2e: ${n} sprawdzen, bledow: ${fails}`); process.exit(fails ? 1 : 0);
})();
