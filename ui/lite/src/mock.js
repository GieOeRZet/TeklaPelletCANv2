// Atrapa modulu w przegladarce (tylko strona demo, nie trafia do firmware): te same sciezki i odpowiedzi co API modulu.
// ?mock=1 | *.github.io | file://; parametry: &co=1..4&cwu=&buf=&sol=&kas=&mag= (konfiguracja), &ro=1 (tylko odczyt), &fail=1 (verify_failed), &absent=co1.temp_for_m10c,... &setup=1 (pierwsza konfiguracja)
const MQ = new URLSearchParams(location.search);
const MOCK = MQ.get('mock') === '1' || (MQ.get('mock') !== '0' && (/github\.io$|claude/.test(location.hostname) || location.protocol === 'file:' || location.protocol === 'about:' || !location.hostname));
const mv = Object.assign({}, D.demo), mreg = {}, mt0 = Date.now(), mlive = new Set(Object.keys(D.demo)), mab = new Set((MQ.get('absent') || '').split(',').filter(Boolean));
Object.entries({ co: 'konfiguracja.heating_configuration', cwu: 'konfiguracja.hot_water_configuration', buf: 'konfiguracja.buffer_configuration', sol: 'konfiguracja.solar_configuration', kas: 'konfiguracja.is_this_device_cascade_master', mag: 'konfiguracja.additional_fuel_storage' }).forEach(([k, p]) => { if (MQ.get(k) !== null) mv[p] = +MQ.get(k); });
Object.entries(D.lists).forEach(([k, L]) => L.forEach(r => { for (let n = 0; n < (k === 'co' ? 4 : 1); n++) if (r[3] === 4) r[8].forEach((p, i) => { mv[p] = 40 + 12 * i; }); else { const p = r[0].replace(/^co1\./, 'co' + (n + 1) + '.'); mreg[p] = r; if (mv[p] === undefined) mv[p] = r[10]; } }));
Object.values(D.sched).forEach(L => L.forEach(p => { mv[p] = 4194240; }));
['bufor.t1_measured_temperature', 'bufor.t2_measured_temperature', 'bufor.t3_measured_temperature', 'co1.room_measured_temp', 'co2.room_measured_temp', 'solary.temperature_2', 'solary.temperature_3'].forEach(p => { mlive.delete(p); });
Object.assign(mv, { 'system.parameters_set_number': 180, 'system.soft_version': 2213, 'system.language': 0, 'system.sound_alarm_activation': 1, 'konfiguracja.outside_temperature_sensor_configuration': 1, 'konfiguracja.fuel_reserve': 20, 'kociol.set_manual_temp': 65, 'co1.circuit_name_part1': 0x50617274, 'co1.circuit_name_part2': 0x65720000, 'co1.circuit_name_part3': 0, 'co1.room_temp_sensor_type': 1, 'co1.sensor_use': 1, 'co2.room_temp_sensor_type': 1, 'co2.sensor_use': 1, 'system.ssid_part_1': 0x446F6D00, 'system.ssid_part_2': 0, 'konfiguracja.summer_time_threshold_temp': 18 });
let mant = 'internal', mwrite = MQ.get('ro') !== '1', msvc = 0, mset = MQ.get('setup') === '1', mname = 'PelletCAN', mal = [{ n: 2, code: 140, active: true, unconfirmed: true }, { n: 1, code: 50 }, { n: 0, code: 139 }];
const mcl = [{ name: 'Home Assistant', write: true }, { name: 'Telefon', write: true }];
const mnow = () => { const d = new Date(); return Math.floor(d / 1000) - d.getTimezoneOffset() * 60; };
async function mockNet(m, path, b) {
  await new Promise(r => setTimeout(r, 90)); b = b || {}; const u = new URL(path, 'http://m'), p = u.pathname, ok = (j, s) => ({ status: s || 200, j: Object.assign({ ok: true }, j) }), no = (c, s) => ({ status: s || 400, j: { ok: false, code: c } });
  const adm = f => Date.now() < msvc ? f() : no('service_locked', 403), G = m === 'GET';
  if (p === '/api/identity') return ok({ id: 'tp-00000000demo', name: mname, fw: '0.5.53', api: 2, setup_needed: !!mset, recovery: true, keys: 2 });
  if (p === '/api/setup') { if (G) return ok(mset === 2 ? { state: 'ok', reason: '', ip: '192.168.1.50' } : { state: 'idle', reason: '', ip: '' }); mset = b.try ? 2 : false; return ok({}); }
  if (p === '/api/login' || p === '/api/pair') { mwrite = p === '/api/pair' && b.write; return ok({ token: 'demo', write: mwrite }); }
  if (p === '/api/recover') return ok({});
  if (p === '/api/info') return ok({ id: 'tp-00000000demo', name: mname, fw: '0.5.53', api: 2, node: 95, can: 'ok', uptime: 263000 + Math.floor((Date.now() - mt0) / 1000), client: true, write: mwrite });
  if (p === '/api/v') { const v = {}, w = Math.sin((Date.now() - mt0) / 9000); mlive.forEach(q => { if (!mab.has(q)) v[q] = mv[q]; }); ['kociol.temp', 'cwu.measured_temperature', 'co1.temp_measured', 'co2.temp_measured', 'bufor.top_measured_temperature', 'solary.temperature_1'].forEach(q => { v[q] = Math.round((v[q] + w * .6) * 10) / 10; }); return ok({ v, absent: [...mab] }); }
  if (p === '/api/p') { const v = {}, a = []; u.searchParams.get('keys').split(',').forEach(q => { if (mab.has(q)) a.push(q); else v[q] = mv[q] === undefined ? 0 : mv[q]; }); return ok({ values: v, absent: a }); }
  if (p.startsWith('/api/p/')) { const q = p.slice(7), r = mreg[q]; if (!mwrite) return no('read_only_client', 403); if (MQ.get('fail') === '1') return no('verify_failed', 502); if (r && r[3] === 0 && (b.value < r[5] - 1e-9 || b.value > r[6] + 1e-9)) return no('out_of_range'); mv[q] = q === 'konfiguracja.request_reset_alarm_memory' ? 0 : b.value; return ok({ v: b.value }); }
  if (p === '/api/alarms') return ok({ pos: 3, count: 3, alarms: mal.map((a, i) => Object.assign({ active: false, unconfirmed: false, acked: !a.unconfirmed, ts: mnow() - 5400 - i * 412000 }, a)) });
  if (p === '/api/alarms/ack') { if (!mwrite) return no('read_only_client', 403); mal.forEach(a => { if (a.n === b.n) { a.unconfirmed = a.active = false; } }); return ok({ n: b.n }); }
  if (p === '/api/time') { if (G) return ok({ boiler_timestamp: mnow() - 240, available: true }); return mwrite ? ok({ epoch: b.epoch, boiler_timestamp: b.epoch, synced: true }) : no('read_only_client', 403); }
  if (p === '/api/network') return ok({ nodes: [{ node: 4, name: 'Kocioł', state: 'pracuje', age_s: 0 }, { node: 95, name: 'PelletCAN (ten moduł)', state: 'pracuje' }, { node: 86, name: 'CAN IO BIG', state: 'widziany', age_s: 1 }] });
  if (p === '/api/service/unlock') { msvc = Date.now() + 300000; return ok({ valid_s: 300 }); }
  if (p === '/api/wifi/scan') return ok({ networks: [{ ssid: 'DomowaSiec', rssi: -52 }, { ssid: 'Goscinna', rssi: -70 }] });
  if (p === '/api/wifi') return G ? ok({ ssid: 'DomowaSiec', connected: true }) : adm(() => ok({ apply_s: 40 }));
  if (p === '/api/antenna') { if (G) return ok({ saved: mant, active: mant, trial: false, fallback: false, result: mant === 'external' ? 'ok' : 'none', rssi: mant === 'external' ? -58 : -76, rssi_before: mant === 'external' ? -76 : 0, rssi_after: mant === 'external' ? -58 : 0 }); if (!mwrite) return no('read_only_client', 403); mant = b.antenna; return ok({ apply_s: 45 }); }
  if (p === '/api/ip') { const c = { dhcp: true, ip: '192.168.1.50', mask: '255.255.255.0', gw: '192.168.1.1', dns1: '192.168.1.1', dns2: '0.0.0.0' }; return G ? ok({ saved: c, current: c, pending: false }) : adm(() => ok({ confirm_within_s: 60, new_ip: b.ip || '0.0.0.0' })); }
  if (p === '/api/clients') return ok({ clients: mcl.map((c, i) => Object.assign({ i }, c)) });
  if (p.startsWith('/api/clients/')) return adm(() => { const i = +p.slice(13); if (m === 'DELETE') mcl.splice(i, 1); else mcl[i].write = b.write; return ok({}); });
  if (p === '/api/device') return adm(() => { mname = b.name; return ok({}); });
  if (p === '/api/update') return G ? ok({ current: '0.5.53', latest: '0.5.53', available: false }) : ok({});
  if (p === '/api/diag') return ok({ fw: '0.5.53', idf: 'v5.4.1', built: 'demo', slot: 'ota_0', reset: 1, heap_free: 122880, heap_min: 92160, rssi: -58, can: true, can_age_ms: 210, can_tec: 0, can_rec: 0, can_rx0ovr: 0, can_rx1ovr: 0, node_conflict: 0 });
  if (p === '/api/log') return ok({ lines: ['0s start modułu', '3s Wi-Fi: połączono', '4s CAN: kocioł odpowiada'] });
  if (p === '/api/dev') return ok({ configured: true, unlocked: false, beta_url: '' });
  return adm(() => ok({}));
}
