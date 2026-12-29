// Serwer-atrapa ESP v2: te same endpointy co firmware (docs/ESP_API_V2.md) + symulacja danych. Tylko do testow strony. Haslo demo: "demo"; PIN-y demo: 1111/2222/3333 (poziomy 1/2/3).
const http = require('http'), fs = require('fs'), path = require('path');
const { WebSocketServer } = require('ws');
const ROOT = path.join(__dirname, '..', '..');
const PORT = Number(process.env.PORT || 8099);
const model = JSON.parse(fs.readFileSync(path.join(ROOT, 'ui', 'gen', 'model.min.json'), 'utf8'));
const dm = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'device_model.json'), 'utf8'));
const BLOCK = new Set(((dm.firmware_row_table || {}).rows_not_in_any_panel_list || []).filter(h => h.pid).map(h => h.pid.toLowerCase()));
const PW = {}; for (const [p, v] of Object.entries(dm.pids.items)) PW[p.toLowerCase()] = v;
const LEVEL = {}; for (const rows of Object.values(model.lists)) for (const r of rows) if (r.pid && r.level_min != null) LEVEL[r.pid.toLowerCase()] = Math.min(LEVEL[r.pid.toLowerCase()] ?? 9, r.level_min);
// ---- klucze opisowe zamiast PID (data/keys.json = to samo zrodlo, z ktorego generowany jest model_keys.inc firmware); klienci widza TYLKO klucze i wartosci przeskalowane
const KEYS = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'keys.json'), 'utf8')).keys; const KCAT = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'keys.json'), 'utf8')).catalog; const KBYPID = {}; for (const [k, e] of Object.entries(KEYS)) KBYPID[e.pid.toLowerCase()] = k;
const KMETA = k => { const e = KEYS[k]; return { key: k, type: e.type, unit: e.unit, mode: e.mode, min: e.min, max: e.max, step: e.step, kind: e.kind, level_min: e.level_min, writable: e.writable, stream: e.stream, scale_unconfirmed: e.scale_unconfirmed }; };
const dirty = new Set();   // PID-y zapisane przez klienta: ich wartosc w 'settings' jest juz w jednostkach inzynierskich (reszta to surowe wartosci domyslne z modelu -> / div)
const kval = k => { const e = KEYS[k], pid = e.pid.toLowerCase(); if (dirty.has(pid)) return settings[pid]; const L = live()[e.pid]; if (L !== undefined) return L; let v = settings[pid]; if (v === undefined) { v = Number((PW[pid] || {}).default); if (!Number.isFinite(v)) v = 0; } return +(v / e.div).toPrecision(10); };   // surowa wartosc domyslna z modelu / div = jednostki inzynierskie
const toKeys = v => { const o = {}; for (const [pid, x] of Object.entries(v)) { const k = KBYPID[pid.toLowerCase()]; if (k) o[k] = x; } return o; };
// ---- symulacja kotla ze starszym firmware (parametry nieobecne, docs/PARAMETRY_NIEOBECNE.md): te PID-y nie maja odpowiedzi; modul uznaje je za nieobecne po 3 probach odczytu
// (tu: 3 zapytania obejmujace dany PID; w firmware: 3 proby SDO przy zywej magistrali). Wylaczenie: MOCK_ABSENT=0 albo POST /api/_mock/fw {"old":false} (kociol po aktualizacji).
const OLD_FW_ABSENT = new Set(['0x400C', '0x400D', '0x400E', '0x400F', '0x372A', '0x3747', '0x372F', '0x3502', '0x3749', '0x374B', '0x374C']);
const LIVE_PIDS = new Set(['0x3749']);   // z tej listy w zestawie 'na zywo' (live.hpp) jest tylko 0x3749
let oldFw = process.env.MOCK_ABSENT !== '0'; const tries = {};
const norm = pid => '0x' + pid.slice(2).toUpperCase().padStart(4, '0');
const isOld = pid => oldFw && OLD_FW_ABSENT.has(norm(pid));
const readable = pid => { if (!isOld(pid)) return true; const k = norm(pid); tries[k] = (tries[k] || 0) + 1; if (tries[k] === 3) setImmediate(checkAbsent); return false; };   // kazde zapytanie = 1 proba
const isAbsent = pid => isOld(pid) && (tries[norm(pid)] || 0) >= 3;
const absentPids = live => [...OLD_FW_ABSENT].filter(p => isAbsent(p) && (!live || LIVE_PIDS.has(p))).sort();
const absentOut = (pids, keys) => keys ? pids.map(p => KBYPID[p.toLowerCase()]).filter(Boolean) : pids;
const isKeyChars = s => /^[a-z0-9_.]+$/.test(s);
const sessions = new Map(); const fails = new Map();
const S = { mode: 'readonly' };
const settings = {}; for (const rows of Object.values(model.lists)) for (const r of rows) if (r.pid) settings[r.pid.toLowerCase()] = r.default ?? 0;
const APP = JSON.parse(fs.readFileSync(path.join(ROOT, 'ui', 'gen', 'app.json'), 'utf8'));
for (const [k, v] of Object.entries(APP.demo.config)) settings[k.toLowerCase()] = v;
for (const c of APP.schedules.circuits) for (const pid of Object.values(c.pids)) settings[pid.toLowerCase()] = APP.schedules.default_mask;
let tick = 0;
function live() {
  const cfg = {}; for (const k of Object.keys(APP.demo.config)) cfg[k] = settings[k.toLowerCase()];
  return Object.assign(live0(), cfg);
}
function live0() {                                  // symulacja: cykl pracy palnika co ~60 s
  tick++; const ph = Math.floor(tick / 8) % 8, bs = [0, 1, 2, 5, 5, 6, 7, 0][ph], run = bs >= 1 && bs <= 8;
  const w = (a, b) => a + Math.sin(tick / 6) * b;
  return { '0x2001': +w(62, 3).toFixed(1), '0x2004': 60, '0x2005': 1, '0x2002': 0, '0x2007': bs, '0x4000': +w(41, 1).toFixed(1), '0x350A': 1, '0x350D': 1, '0x3333': 1500, '0x3628': 12345,
    '0x215F': -3.5, '0x3721': -2.9, '0x3729': 0, '0x3600': 135, '0x3601': 21, '0x3603': 0, '0x2064': 1, '0x2065': 0, '0x2014': 1, '0x4005': run ? 30 : 0, '0x3706': run ? 5.2 : 0, '0x3710': run ? 1.4 : 0,
    '0x2250': run ? 100 : 0, '0x226C': run ? 31 : 0, '0x299C': run ? 52 : 0, '0x2277': 1, '0x2299': 1, '0x2278': 1, '0x22B9': ph === 2 ? 2 : ph === 5 ? 1 : 0,
    '0x2254': run ? 1 : 0, '0x2251': run && tick % 6 < 3 ? 1 : 0, '0x226D': 2.1, '0x2252': bs === 1 || bs === 5 ? 1 : 0, '0x2253': bs === 1 ? 1 : 0, '0x2276': bs === 7 ? 1 : 0, '0x3711': 180, '0x2216': 0,
    '0x4001': +w(48, 2).toFixed(1), '0x4002': +w(36, 2).toFixed(1), '0x22F6': 35, '0x229A': 0,  '0x22FE': 3, '0x2017': 20.5, '0x22F5': 45, '0x22FD': 1, '0x2016': 21.5, '0x2110': +w(53, 1).toFixed(1), '0x201A': 55, '0x2111': 50, '0x2112': 55, '0x2113': 41, '0x2280': 60, '0x2115': 50, '0x3171': 56, '0x3172': 48, '0x3173': 41, '0x3174': 63,
    '0x2109': 30, '0x2102': 28, '0x2103': 26, '0x2101': 0, '0x3120': 0, '0x311C': 0, '0x3522': 0, '0x3523': 0, '0x3524': 1, '0x352A': 0 };
}
const types = { html: 'text/html; charset=utf-8', js: 'text/javascript', css: 'text/css', png: 'image/png', json: 'application/json' };
function serve(res, f) { fs.readFile(f, (e, d) => { if (e) { res.writeHead(404); return res.end('404'); } res.writeHead(200, { 'Content-Type': types[path.extname(f).slice(1)] || 'application/octet-stream' }); res.end(d); }); }
const json = (res, code, o) => { res.writeHead(code, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(o)); };
function body(req) { return new Promise(r => { let b = ''; req.on('data', c => b += c); req.on('end', () => { try { r(JSON.parse(b || '{}')); } catch (e) { r({}); } }); }); }
// strazniki zapisu = lustro tekla_core/guard.hpp; tabela PID (typ, tryb, zakres, kodowanie, skala) wprost z esp/components/tekla_core/gen/model_pids.inc (to samo, co kompiluje firmware)
const FW = {}; for (const l of fs.readFileSync(path.join(ROOT, 'esp', 'components', 'tekla_core', 'gen', 'model_pids.inc'), 'utf8').split('\n')) { const m = l.match(/^\s*\{0x([0-9A-F]{4}), (\w+), (\w+), (-?\d+)LL, (-?\d+)LL, (\w+), ([\d.e+-]+)f\}/); if (m) FW['0x' + m[1]] = { type: m[2], mode: m[3], min: +m[4], max: +m[5], enc: m[6], scale: +m[7] }; }
const ST = { read_only_mode: 409, unknown_pid: 404, not_writable: 409, blocked: 403, no_encoding: 409, out_of_range: 400 };   // jak werr() w web.cpp
function plan(pidStr, v) {
  const e = FW[pidStr.toUpperCase().replace('0X', '0x')]; if (!e) return { code: 'unknown_pid' }; if (e.enc === 'WE_BLOCKED') return { code: 'blocked' };
  if (e.mode !== 'PM_SETTING' && e.mode !== 'PM_COMMAND') return { code: 'not_writable' }; if (e.enc === 'WE_NONE' || e.enc === 'WE_OTHER') return { code: 'no_encoding' };
  if (!Number.isFinite(v)) return { code: 'out_of_range' };
  const inv = e.enc === 'WE_SCALED' ? Math.round(1 / e.scale) : 1; const raw = Math.floor(v * inv + 0.5); if (!(raw >= e.min && raw <= e.max)) return { code: 'out_of_range' };
  return { ok: true, raw, v: raw / inv };
}
// pierscien alarmow (jak /api/alarms): rejestr 0x4010+n, bit 16 = aktywny, bit 17 = NIEPOTWIERDZONY, bit 18 = zadanie potwierdzenia (kociol zeruje 17 i 18)
const CAN_OK = () => process.env.MOCK_CAN !== '0';   // MOCK_CAN=0: modul dziala, kociol milczy
const ALARMS = { pos: 3, count: 3, reg: [0x00010069, 0x0000000C, 0x00020000 | 0x45, ...Array(17).fill(0)], ts: [1700000100, 1700000200, 1700000300, ...Array(17).fill(0)] };

// ---- tozsamosc / parowanie / serwis / IP / DEV (zgodnie z docs/API_ESP.md; stan w pamieci, bez trwalosci)
const DEV = { id: 'tp-aabbccddeeff', name: 'TeklaPellet (atrapa)', clients: [], devPw: null, ip: { dhcp: true, ip: '192.168.1.50', mask: '255.255.255.0', gw: '192.168.1.1', dns1: '192.168.1.1', dns2: '' }, ipPending: false, svc: new Map(), dev: new Map() };
const tokOf = req => (req.headers.authorization || '').replace('Bearer ', '');
const okSvc = t => (DEV.svc.get(t) || 0) > Date.now(); const okDev = t => (DEV.dev.get(t) || 0) > Date.now();
let SETUP = process.env.MOCK_SETUP === '1', TRY = { state: 'idle', reason: '' };
const srv = http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x'); const p = u.pathname;
  if (p === '/' || p === '/index.html') { res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Content-Encoding': 'gzip', 'Cache-Control': 'no-cache', 'Content-Security-Policy': "default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" }); return res.end(fs.readFileSync(path.join(ROOT, 'esp', 'main', 'portal.html.gz'))); }   // ten sam plik, ktory jest w firmware (tools/build_lite.py)
  if (!p.startsWith('/api/')) return json(res, 404, { ok: false, code: 'not_found' });
  const ip = req.socket.remoteAddress;
  if (p === '/api/login' && req.method === 'POST') {
    const b = await body(req), f = fails.get(ip) || { n: 0, t: 0 }; if (f.n >= 5 && Date.now() - f.t < 60000) return json(res, 429, { ok: false, code: 'locked' });
    if (b.password !== 'demo') { fails.set(ip, { n: f.n + 1, t: Date.now() }); return json(res, 401, { ok: false, code: 'bad_password' }); }
    fails.delete(ip); const t = Math.random().toString(36).slice(2) + Date.now().toString(36); sessions.set(t, { level: 0, write: false }); return json(res, 200, { ok: true, token: t, write: false });
  }
  if (p === '/api/setup' && req.method === 'GET') return json(res, 200, { ok: true, state: TRY.state, reason: TRY.reason, ip: TRY.state === 'ok' ? DEV.ip.ip : '' });
  if (p === '/api/setup' && req.method === 'POST') { if (!SETUP) return json(res, 409, { ok: false, code: 'already_configured' }); const b = await body(req); if (String(b.password || '').length < 8) return json(res, 400, { ok: false, code: 'bad_request' });
    if (b.try === true) { if (!b.ssid) return json(res, 400, { ok: false, code: 'bad_request' }); if (TRY.state === 'trying') return json(res, 409, { ok: false, code: 'busy' }); TRY = { state: 'trying', reason: '' }; setTimeout(() => { if (b.wifi_pass === 'zle') TRY = { state: 'failed', reason: 'password' }; else { TRY = { state: 'ok', reason: '' }; SETUP = false; } }, 2500); return json(res, 200, { ok: true, try_s: 40 }); }   // haslo Wi-Fi "zle" = nieudana proba
    SETUP = false; return json(res, 200, { ok: true, reboot: true }); }   // MOCK_SETUP=1 = modul przed pierwsza konfiguracja (potem haslo zostaje demo)
  if (p === '/api/wifi/scan' && SETUP) return json(res, 200, { ok: true, networks: [{ ssid: 'DomowaSiec', rssi: -52 }, { ssid: 'Goscinna', rssi: -70 }] });
  if (p === '/api/recover' && req.method === 'POST') { const b = await body(req); if (String(b.code || '') !== 'DEMO-DEMO-DEMO-DEMO-DEMO') return json(res, 403, { ok: false, code: 'bad_code' }); if (String(b.new || '').length < 8) return json(res, 400, { ok: false, code: 'bad_request' }); return json(res, 200, { ok: true }); }   // atrapa: haslo nie zmienia sie (zawsze demo)
  if (p === '/api/identity') return json(res, 200, { ok: true, id: DEV.id, name: DEV.name, model: 'TeklaPellet', fw: '0.3.0', api: 2, node: 95, setup_needed: SETUP, recovery: true, keys: KCAT.version });
  if (p === '/api/pair' && req.method === 'POST') {
    const b = await body(req), f = fails.get(ip) || { n: 0, t: 0 }; if (f.n >= 5 && Date.now() - f.t < 60000) return json(res, 429, { ok: false, code: 'locked' });
    if (!b.name || b.name.length > 23 || /["\\]/.test(b.name)) return json(res, 400, { ok: false, code: 'bad_name' });
    if (b.password !== 'demo') { fails.set(ip, { n: f.n + 1, t: Date.now() }); return json(res, 401, { ok: false, code: 'bad_password' }); }
    if (DEV.clients.length >= 8) return json(res, 409, { ok: false, code: 'too_many_clients' });
    const t = require('crypto').randomBytes(32).toString('base64url'); const wr = b.write === true; DEV.clients.push({ name: b.name, tok: t, write: wr }); sessions.set(t, { level: 0, client: true, write: wr }); return json(res, 200, { ok: true, token: t, id: DEV.id, write: wr });
  }
  const tok = tokOf(req); let ses = sessions.get(tok); const cl0 = DEV.clients.find(c => c.tok === tok); if (!ses && cl0) { ses = { level: 0, client: true, write: !!cl0.write }; sessions.set(tok, ses); }
  if (!ses) return json(res, 401, { ok: false, code: 'unauthorized' });

  if (p === '/api/_mock/fw' && req.method === 'POST') { const b = await body(req); oldFw = b.old !== false; for (const k of Object.keys(tries)) delete tries[k]; checkAbsent(); return json(res, 200, { ok: true, old: oldFw }); }   // tylko atrapa: 'kociol po aktualizacji firmware' (old:false) / znowu starszy
  if (p === '/api/service/unlock' && req.method === 'POST') { const b = await body(req); if (b.password !== 'demo') return json(res, 403, { ok: false, code: 'bad_password' }); DEV.svc.set(tok, Date.now() + 300000); return json(res, 200, { ok: true, valid_s: 300 }); }
  const SVC = () => okSvc(tok) ? false : (json(res, 403, { ok: false, code: 'service_locked' }), true);
  if (p === '/api/clients' && req.method === 'GET') return json(res, 200, { ok: true, clients: DEV.clients.map((c, i) => ({ i, name: c.name, write: !!c.write })) });
  { const mc = p.match(/^\/api\/clients\/(\d+)$/); if (mc && req.method === 'POST') { if (SVC()) return; const b = await body(req), c = DEV.clients[+mc[1]]; if (!c || typeof b.write !== 'boolean') return json(res, 404, { ok: false, code: 'unknown_client' }); c.write = b.write; for (const [k, v] of sessions) if (k === c.tok) v.write = b.write; return json(res, 200, { ok: true }); } }
  if (p === '/api/clients' && req.method === 'DELETE') { if (SVC()) return; DEV.clients = []; return json(res, 200, { ok: true }); }
  { const m2 = p.match(/^\/api\/clients\/(\d+)$/); if (m2 && req.method === 'DELETE') { if (SVC()) return; const i = Number(m2[1]); if (!DEV.clients[i]) return json(res, 404, { ok: false, code: 'unknown_client' }); DEV.clients.splice(i, 1); return json(res, 200, { ok: true }); } }
  if (p === '/api/device' && req.method === 'POST') { if (SVC()) return; const b = await body(req); if (!b.name || b.name.length > 23) return json(res, 400, { ok: false, code: 'bad_name' }); DEV.name = b.name; return json(res, 200, { ok: true }); }
  if (p === '/api/ip' && req.method === 'GET') return json(res, 200, { ok: true, saved: DEV.ip, current: DEV.ip, pending: DEV.ipPending });
  if (p === '/api/ip' && req.method === 'POST') { if (SVC()) return; const b = await body(req); DEV.ip = b.dhcp === false ? { dhcp: false, ip: b.ip, mask: b.mask, gw: b.gw, dns1: b.dns1 || '', dns2: b.dns2 || '' } : { ...DEV.ip, dhcp: true }; DEV.ipPending = true; return json(res, 200, { ok: true, confirm_within_s: 60, new_ip: DEV.ip.ip }); }
  if (p === '/api/net/confirm' && req.method === 'POST') { DEV.ipPending = false; return json(res, 200, { ok: true }); }
  if (p === '/api/dev' && req.method === 'GET') return json(res, 200, { ok: true, configured: !!DEV.devPw, unlocked: okDev(tok), beta_url: okDev(tok) ? 'https://github.com/GieOeRZet/TeklaPelletCANv2/releases/download/beta' : '' });
  if (p === '/api/dev/set' && req.method === 'POST') { if (SVC()) return; if (DEV.devPw && !okDev(tok)) return json(res, 403, { ok: false, code: 'dev_locked' }); const b = await body(req); if (!b.password || b.password.length < 8) return json(res, 400, { ok: false, code: 'bad_request' }); DEV.devPw = b.password; return json(res, 200, { ok: true }); }
  if (p === '/api/dev/unlock' && req.method === 'POST') { const b = await body(req); if (!DEV.devPw || b.password !== DEV.devPw) return json(res, 403, { ok: false, code: 'bad_password' }); DEV.dev.set(tok, Date.now() + 300000); return json(res, 200, { ok: true, valid_s: 300 }); }
  if (p === '/api/dev/beta' && req.method === 'GET') { if (!okDev(tok)) return json(res, 403, { ok: false, code: 'dev_locked' }); return json(res, 200, { ok: true, version: 'v0.3.0-beta.1', current: 'v0.2' }); }
  if (p === '/api/info') return json(res, 200, { ok: true, id: DEV.id, name: DEV.name, fw: '0.3.0', api: 2, node: 95, can: CAN_OK() ? 'ok' : 'timeout', uptime: Math.floor(process.uptime()), client: !!ses.client, write: !!ses.write });
  if ((p === '/api/state' || p === '/api/params') && SVC()) return;   // numery rejestrow: tylko po odblokowaniu serwisowym i tylko do odczytu
  if (p === '/api/state' || p === '/api/v') { for (const q of LIVE_PIDS) readable(q); const ab = absentPids(true), keys = p === '/api/v'; const o = { ok: true, v: keys ? toKeys(live()) : live() }; if (ab.length) o.absent = absentOut(ab, keys); return json(res, 200, o); }
  if (p === '/api/keys') { const g = u.searchParams.get('group'); if (g !== null && (!isKeyChars(g) || g.includes('.') || g.length > 23)) return json(res, 400, { ok: false, code: 'bad_request' }); const ks = Object.keys(KEYS).sort().filter(k => g === null || k.startsWith(g + '.')); return json(res, 200, { ok: true, schema: 1, version: KCAT.version, hash: KCAT.hash, count: ks.length, keys: ks.map(KMETA) }); }
  if (p === '/api/p' && req.method === 'GET') {
    const kq = u.searchParams.get('keys'), gq = u.searchParams.get('group'); let sel = []; const unknown = [];
    if (kq !== null) { for (const t of kq.split(',')) { if (!t) continue; if (KEYS[t]) { if (sel.length < 128) sel.push(t); } else if (unknown.length < 6 && t.length < 48 && isKeyChars(t) && !t.startsWith('0x')) unknown.push(t); } }   // adresy (0x...) nie sa kluczami: ignorowane bez echa
    else if (gq !== null) { if (!isKeyChars(gq) || gq.includes('.') || gq.length > 20) return json(res, 400, { ok: false, code: 'bad_request' }); sel = Object.keys(KEYS).sort().filter(k => k.startsWith(gq + '.')).slice(0, 128); }
    else return json(res, 400, { ok: false, code: 'bad_request' });
    const values = {}, ab = []; for (const k of sel) { if (readable(KEYS[k].pid)) values[k] = kval(k); else if (isAbsent(KEYS[k].pid)) ab.push(k); } return json(res, 200, Object.assign({ ok: true, values }, ab.length ? { absent: ab } : {}, unknown.length ? { unknown } : {}));
  }
  { const mk = p.match(/^\/api\/p\/([a-z0-9_.]{1,63})$/);
    if (mk && req.method === 'PUT') { if (!ses.write) return json(res, 403, { ok: false, code: 'read_only_client' }); const K = KEYS[mk[1]]; if (!K) return json(res, 404, { ok: false, code: 'unknown_key' });
      const b = await body(req); if (typeof b.value !== 'number') return json(res, 400, { ok: false, code: 'bad_request' }); const r = plan(K.pid, b.value); if (!r.ok) return json(res, ST[r.code] || 500, { ok: false, code: r.code });
      if (norm(K.pid) === '0x404E' && r.raw === 1) { ALARMS.reg.fill(0); ALARMS.ts.fill(0); ALARMS.pos = ALARMS.count = 0; r.v = 0; }   // "Wyczysc alarmy": kociol kasuje historie i sam zeruje rejestr
      settings[K.pid.toLowerCase()] = r.v; dirty.add(K.pid.toLowerCase()); bcast(K.pid, r.v); return json(res, 200, { ok: true, v: r.v }); } }
  if (p === '/api/params' && u.searchParams.get('pids')) { const values = {}, ab = []; for (const k of u.searchParams.get('pids').split(',')) { const mm = k.match(/^0x([0-9a-fA-F]{1,4})$/); if (!mm) continue; const K = '0x' + mm[1].toUpperCase().padStart(4, '0'); if (FW[K]) { if (readable(K)) values[K] = settings[K.toLowerCase()] ?? live()[K] ?? 0; else if (isAbsent(K)) ab.push(K); } } return json(res, 200, Object.assign({ ok: true, values }, ab.length ? { absent: ab } : {})); }
  if (p === '/api/network') return json(res, 200, { ok: true, nodes: [{ node: 4, name: 'Kocioł', state: 'pracuje', age_s: 1 }, { node: 95, name: 'TeklaPellet (ten moduł)', state: 'pracuje', age_s: 0 }] });
  if (p === '/api/wifi/scan') return json(res, 200, { ok: true, networks: [{ ssid: 'DomowaSiec', rssi: -52 }, { ssid: 'Goscinna', rssi: -70 }] });
  if (p === '/api/antenna' && req.method === 'GET') { const e = DEV.ant === 'external'; return json(res, 200, { ok: true, saved: DEV.ant || 'internal', active: DEV.ant || 'internal', trial: false, fallback: false, result: DEV.ant ? 'ok' : 'none', rssi: e ? -58 : -76, rssi_before: DEV.ant ? -76 : 0, rssi_after: DEV.ant ? (e ? -58 : -76) : 0 }); }
  if (p === '/api/antenna' && req.method === 'POST') { if (!ses.write) return json(res, 403, { ok: false, code: 'read_only_client' }); const b = await body(req); if (b.antenna !== 'internal' && b.antenna !== 'external') return json(res, 400, { ok: false, code: 'bad_request' }); DEV.ant = b.antenna; return json(res, 200, { ok: true, apply_s: 45 }); }
  if (p === '/api/wifi' && req.method === 'GET') return json(res, 200, { ok: true, ssid: 'DomowaSiec', connected: true });
  if (p === '/api/wifi' && req.method === 'POST') { if (!okSvc(tok)) return json(res, 403, { ok: false, code: 'service_locked' }); return json(res, 200, { ok: true, apply_s: 40 }); }
  if (p === '/api/log/export') { res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8', 'Content-Disposition': 'attachment; filename=teklapellet.log' }); return res.end('0s start modułu\n'); }
  if (p === '/api/ota/fw' && req.method === 'POST') { if (!okSvc(tok)) return json(res, 403, { ok: false, code: 'service_locked' }); const buf = await new Promise(r => { const c = []; req.on('data', d => c.push(d)); req.on('end', () => r(Buffer.concat(c))); }); return buf.length < 100000 ? json(res, 400, { ok: false, code: 'bad_stream' }) : buf[0] !== 0xE9 ? json(res, 422, { ok: false, code: 'bad_pack' }) : json(res, 200, { ok: true, reboot: true }); }
  if (p === '/api/dev/beta/update' && req.method === 'POST') { if (!okDev(tok)) return json(res, 403, { ok: false, code: 'dev_locked' }); return json(res, 200, { ok: true }); }
  if (p === '/api/dev/beta/status' && req.method === 'GET') { if (!okDev(tok)) return json(res, 403, { ok: false, code: 'dev_locked' }); return json(res, 200, { ok: true, state: 0, pct: 0, msg: '' }); }
  if (p === '/api/dev/beta/url' && req.method === 'POST') { if (!okDev(tok)) return json(res, 403, { ok: false, code: 'dev_locked' }); const b = await body(req); return /^https:\/\/[^\s"\\]{1,142}$/.test(String(b.url || '')) ? json(res, 200, { ok: true }) : json(res, 400, { ok: false, code: 'bad_url' }); }
  if (p === '/api/update' && req.method === 'GET') return json(res, 200, { ok: true, current: '0.3.0', latest: '0.3.1', available: true });
  if (p === '/api/update' && req.method === 'POST') { if (!ses.write) return json(res, 403, { ok: false, code: 'read_only_client' }); return json(res, 200, { ok: true }); }
  if (p === '/api/update/status') return json(res, 200, { ok: true, state: 0, pct: 0, msg: '' });
  if (p === '/api/diag') return json(res, 200, { ok: true, fw: '0.3.0', idf: 'v5.4.1', built: 'mock', slot: 'ota_0', reset: 1, uptime: Math.floor(process.uptime()), heap_free: 120000, heap_min: 90000, rssi: -58, ssid: 'mock', wifi_up_s: 1000, can: CAN_OK(), can_age_ms: CAN_OK() ? 200 : 600000, api: 2, can_eflg: 0, can_tec: 0, can_rec: 0, can_rx0ovr: 0, can_rx1ovr: 0, can_int: 1200, can_rx_frames: 1500, can_poll_timeouts: 40, can_tx_abort: 0, can_int_en: true, antenna: DEV.ant || 'internal' });
  if (p === '/api/log') return json(res, 200, { ok: true, lines: ['start modułu', 'CAN: kocioł odpowiada (węzeł 4)', 'Wi-Fi: połączono'] });
  if ((p === '/api/restart' || p === '/api/factory_reset' || p === '/api/password' || p === '/api/recovery') && req.method === 'POST') { if (!okSvc(tok)) return json(res, 403, { ok: false, code: 'service_locked' }); return json(res, 200, { ok: true }); }
  if (p === '/api/params') { if (!model.lists[u.searchParams.get('list')]) return json(res, u.searchParams.has('list') ? 404 : 400, { ok: false, code: u.searchParams.has('list') ? 'unknown_list' : 'bad_request' }); const rows = model.lists[u.searchParams.get('list')]; const values = {}, ab = []; for (const r of rows) if (r.pid) { if (readable(r.pid)) values[r.pid] = settings[r.pid.toLowerCase()]; else if (isAbsent(r.pid)) ab.push(norm(r.pid)); } return json(res, 200, Object.assign({ ok: true, values }, ab.length ? { absent: ab } : {})); }
  if (p === '/api/alarms/ack' && req.method === 'POST') {
    if (!ses.write) return json(res, 403, { ok: false, code: 'read_only_client' }); const b = await body(req); if (typeof b.n !== 'number') return json(res, 400, { ok: false, code: 'bad_request' });
    const n = Math.trunc(b.n); if (n < 0 || n > 19) return json(res, 422, { ok: false, code: 'range' }); if (!((ALARMS.reg[n] >>> 17) & 1)) return json(res, 200, { ok: true, n, already: true });
    ALARMS.reg[n] = (ALARMS.reg[n] & ~(1 << 17)) >>> 0; return json(res, 200, { ok: true, n, reg: ALARMS.reg[n] });
  }
  if (p === '/api/alarms' && req.method === 'GET') {
    let want = parseInt(u.searchParams.get('n') || '1', 10); if (!(want >= 1)) want = 1; if (want > 8) want = 8; want = Math.min(want, ALARMS.count); const list = [];
    for (let j = 0; j < want; j++) { const i = ((ALARMS.pos % 20) + 19 - j) % 20, reg = ALARMS.reg[i]; list.push({ n: i, code: reg & 0xFFFF, active: !!((reg >>> 16) & 1), acked: !((reg >>> 17) & 1), unconfirmed: !!((reg >>> 17) & 1), ts: ALARMS.ts[i] }); }
    return json(res, 200, { ok: true, pos: ALARMS.pos, count: ALARMS.count, alarms: list });
  }
  if (p === '/api/time') { if (req.method === 'POST') { if (!ses.write) return json(res, 403, { ok: false, code: 'read_only_client' }); const b = await body(req); if (typeof b.epoch !== 'number') return json(res, 400, { ok: false, code: 'bad_request' }); if (b.epoch < 1700000000 || b.epoch > 4102444800) return json(res, 422, { ok: false, code: 'range' }); S.boilerTs = Math.trunc(b.epoch); return json(res, 200, { ok: true, epoch: S.boilerTs, boiler_timestamp: S.boilerTs, synced: true }); } return json(res, 200, { ok: true, boiler_timestamp: S.boilerTs || 0, available: true }); }
  if (p.startsWith('/api/param/') && req.method === 'PUT') return json(res, 410, { ok: false, code: 'keys_only' });   // zapis po numerze usuniety
  json(res, 404, { ok: false, code: 'not_found' });
});
const wss = new WebSocketServer({ server: srv, path: '/ws' });
function bcast(pid, v) { const kk = KBYPID[pid.toLowerCase()]; wss.clients.forEach(c => { if (c.readyState === 1 && c.authed && kk) c.send(JSON.stringify({ t: 'param', key: kk, v })); }); }
const sendAbsent = (c, force) => { const ab = absentPids(false); if (!ab.length && !force) return; c.send(JSON.stringify({ t: 'absent', keys: absentOut(ab, true) })); };
let lastAbs = '';
function checkAbsent() { const sig = absentPids(false).join(','); if (sig !== lastAbs) { lastAbs = sig; wss.clients.forEach(c => c.readyState === 1 && c.authed && sendAbsent(c, true)); } }   // zmiana stanu ABSENT -> ramka WS (pelna lista)
wss.on('connection', ws => { let ok = false; ws.on('message', d => { const m = JSON.parse(d); /* 'sub': atrapa wysyla zawsze komplet */ if (m.t === 'auth') { const known = sessions.has(m.token); ok = known && m.fmt === 'keys'; ws.authed = ok; ws.send(JSON.stringify(ok ? { t: 'hello' } : known ? { t: 'err', code: 'keys_only' } : { t: 'err' })); if (ok) { ws.send(JSON.stringify({ t: 'live', v: toKeys(live()) })); sendAbsent(ws, true); } } }); });
setInterval(() => { for (const q of LIVE_PIDS) if (wss.clients.size) readable(q); checkAbsent(); const v = toKeys(live()); wss.clients.forEach(c => c.readyState === 1 && c.authed && c.send(JSON.stringify({ t: 'live', v }))); }, 1000);
srv.listen(PORT, () => console.log('mock http://localhost:' + PORT));
