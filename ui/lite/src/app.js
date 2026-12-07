'use strict';
// TeklaPellet WWW lite: jedna strona, czysty JS, zwijane sekcje. Dane modelu (D) wstawia tools/build_lite.py.
// Warstwa danych: api = realApi (REST wg docs/API_ESP.md) albo mockApi (atrapa w przegladarce).
const Q = new URLSearchParams(location.search);
const MOCK = Q.get('mock') === '1' || (Q.get('mock') !== '0' && (/github\.io$/.test(location.hostname) || location.protocol === 'file:'));
const $ = (s, r) => (r || document).querySelector(s);
const ls = (k, v) => { try { if (v === undefined) return localStorage.getItem(k) || ''; if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { } return ''; };
function h(t, a, k) {
  const e = document.createElement(t);
  if (a) for (const n in a) {
    const v = a[n];
    if (v == null || (v === false && n.slice(0, 5) !== 'aria-')) continue;
    if (n === 'c') e.className = v;
    else if (n === 't') e.textContent = v;
    else if (n.slice(0, 2) === 'on') e.addEventListener(n.slice(2), v);
    else if (n.indexOf('-') < 0 && n in e) e[n] = v;
    else e.setAttribute(n, v === true ? 'true' : v === false ? 'false' : v);
  }
  if (k != null) for (const c of [].concat(k)) { if (c == null || c === false) continue; e.append(c.nodeType ? c : document.createTextNode(c)); }
  return e;
}
const nf = (v, d) => (v == null || isNaN(v)) ? '–' : (+v).toFixed(d || 0);
const decOf = s => s < 1 ? ((String(s).split('.')[1] || '').length || 1) : 0;
const hex = n => '0x' + n.toString(16).toUpperCase().padStart(4, '0');
const offPid = (p, n) => hex(parseInt(p, 16) + n - 1);   // instancja CH n: PID = baza + n - 1 (HARD wg audytu binarki)
const OPS = { '>=': (a, b) => a >= b, '!=': (a, b) => a != b, '==': (a, b) => a == b, '<=': (a, b) => a <= b, '>': (a, b) => a > b, '<': (a, b) => a < b };
const CFG_DEF = { '0x2105': 2, '0x2106': 1, '0x2107': 0, '0x2108': 0, '0x350C': 0, '0x3525': 0 };   // jak w karcie, gdy konfiguracja jeszcze nieznana
const EM = {
  read_only_client: 'token tylko do odczytu (brak uprawnienia zapisu)', verify_failed: 'odczyt zwrotny nie zgadza się z zapisem',
  out_of_range: 'wartość poza zakresem', blocked: 'parametr zablokowany', not_writable: 'parametr niezapisywalny',
  no_encoding: 'brak kodowania zapisu', unknown_pid: 'nieznany parametr', can_timeout: 'kocioł nie odpowiada (CAN)',
  no_can: 'brak połączenia CAN', unauthorized: 'brak autoryzacji', bad_password: 'złe hasło', locked: 'zbyt wiele prób, spróbuj później',
  busy: 'moduł zajęty', bad_request: 'błędne żądanie', network: 'brak połączenia z modułem'
};
const errText = e => (EM[e.code] || 'błąd') + ' [' + (e.code || '?') + ', HTTP ' + (e.status || 0) + ']';

// ===== stan =====
const S = { live: {}, read: {}, abs: new Set(), absL: new Set(), wr: {}, lvl: 0, lvlAt: 0, open: new Set(), conn: null, err: '', auth: false, info: null, alarms: null, net: null, test: {}, tick: 0 };
const val = p => { const w = S.wr[p]; if (w && Date.now() - w[1] < 8000) return w[0]; return S.live[p] !== undefined ? S.live[p] : S.read[p]; };
// parametr nieobecny w kotle (modul: 'absent' w odpowiedzi /api/params i /api/state): ukrywany calkowicie; wartosc ma pierwszenstwo
const isAbs = p => (S.abs.has(p) || S.absL.has(p)) && val(p) === undefined;
const absList = a => (Array.isArray(a) ? a : []).map(x => hex(parseInt(x, 16)));
const cfg = p => { const v = val(p); return v === undefined ? CFG_DEF[p] : v; };
const level = () => { if (S.lvl > 0 && Date.now() - S.lvlAt > 300000) S.lvl = 0; return S.lvl; };
addEventListener('pointerdown', () => { if (S.lvl > 0) S.lvlAt = Date.now(); }, true);
function toast(m, bad) { const t = $('#toast'); t.textContent = m; t.className = 'on' + (bad ? ' bad' : ''); clearTimeout(toast.t); toast.t = setTimeout(() => { t.className = ''; }, bad ? 5000 : 2200); }

// ===== warstwa danych: prawdziwy modul =====
function realApi() {
  const base = (Q.get('api') || '').replace(/\/$/, '');
  let tok = ls('tpl_token');
  async function call(m, path, body) {
    let r, j = {};
    try {
      r = await fetch(base + path, { method: m, cache: 'no-store', headers: Object.assign({}, tok ? { Authorization: 'Bearer ' + tok } : {}, body !== undefined ? { 'Content-Type': 'application/json' } : {}), body: body !== undefined ? JSON.stringify(body) : undefined });
    } catch (x) { const e = new Error('network'); e.code = 'network'; e.status = 0; throw e; }
    try { j = await r.json(); } catch (x) { }
    if (!r.ok || j.ok === false) { const e = new Error(j.code || 'http_' + r.status); e.code = j.code || 'http_' + r.status; e.status = r.status; throw e; }
    return j;
  }
  return {
    real: 1, hasTok: () => !!tok, setTok(t) { tok = t; ls('tpl_token', t || null); },
    state: () => call('GET', '/api/state').then(j => ({ v: j.v || {}, absent: j.absent })),
    params: p => call('GET', '/api/params?pids=' + p.join(',')).then(j => ({ values: j.values || {}, absent: j.absent })),
    write: (p, v) => call('PUT', '/api/param/' + p, { value: v }).then(j => j.v),
    alarms: n => call('GET', '/api/alarms?n=' + n), network: () => call('GET', '/api/network'), info: () => call('GET', '/api/info'),
    pair: (password, name, write) => call('POST', '/api/pair', { password, name, write }),
    login: password => call('POST', '/api/login', { password })
  };
}

// ===== warstwa danych: atrapa w przegladarce (wartosci ze scenariusza; zapisy tylko w pamieci strony) =====
function mockApi() {
  const vals = Object.assign({}, D.demo), ab = new Set(absList((Q.get('absent') || '').split(',').filter(Boolean))), abL = new Set(absList((Q.get('abslive') || '').split(',').filter(Boolean))), RO = Q.get('ro') === '1', reg = {}, wait = ms => new Promise(r => setTimeout(r, ms));
  const q = (k, p) => { if (Q.get(k) !== null) vals[p] = +Q.get(k); };
  q('co', '0x2105'); q('cwu', '0x2106'); q('buf', '0x2107'); q('sol', '0x2108'); q('kas', '0x350C'); q('mag', '0x3525');
  const addRows = (rows, n) => rows.forEach(r => { reg[n ? offPid(r[0], n) : r[0]] = r; });
  Object.keys(D.lists).forEach(k => { if (k === 'co') for (let n = 1; n <= 4; n++) addRows(D.lists.co, n); else addRows(D.lists[k]); });
  const dflt = p => { const r = reg[p]; return r ? r[10] : 0; };
  const t0 = Date.now();
  return {
    mock: 1, hasTok: () => true, absent: ab, absLive: abL,   // zbiory 'nieobecnych' (?absent=0x400C,..; ?abslive= dla /api/state); test moze je czyscic

    async state() {
      await wait(120); const v = Object.assign({}, vals), w = Math.sin((Date.now() - t0) / 9000);
      ['0x2001', '0x2110', '0x4001', '0x4002', '0x2112', '0x2109'].forEach(p => { if (v[p] !== undefined) v[p] = Math.round((v[p] + w * 0.6) * 10) / 10; });
      abL.forEach(p => { delete v[p]; });
      return { v, absent: [...abL] };
    },
    async params(ps) { await wait(150); const o = {}; ps.forEach(p => { if (!ab.has(p)) o[p] = vals[p] !== undefined ? vals[p] : dflt(p); }); return { values: o, absent: ps.filter(p => ab.has(p)) }; },
    async write(p, v) {
      await wait(250);
      const fail = c => { const e = new Error(c); e.code = c; e.status = c === 'read_only_client' ? 403 : c === 'verify_failed' ? 502 : 400; throw e; };
      if (RO) fail('read_only_client');
      if (Q.get('fail') === '1') fail('verify_failed');
      const r = reg[p];
      if (r && r[3] === 0 && (v < r[5] - 1e-9 || v > r[6] + 1e-9)) fail('out_of_range');
      vals[p] = v; return v;
    },
    async alarms(n) {
      await wait(120); const now = Math.floor(Date.now() / 1000), L = [{ n: 1, code: 3, active: true, acked: false, ts: now - 600 }, { n: 2, code: 1, active: false, acked: true, ts: now - 86400 * 2 }, { n: 3, code: 2, active: false, acked: true, ts: now - 86400 * 9 }];
      return { ok: true, pos: 3, count: L.length, alarms: L.slice(0, n) };
    },
    async network() { await wait(100); return { ok: true, nodes: [{ node: 1, name: 'Kocioł (igneoTouch)', state: 'ok', age_s: 1 }, { node: 95, name: 'Moduł TeklaPellet', state: 'ok', age_s: 0 }] }; },
    async info() { await wait(100); return { ok: true, id: 'tp-demo', name: 'TeklaPellet (demo)', fw: 'demo', api: 2, node: 95, can: true, uptime: Math.floor((Date.now() - t0) / 1000) + 86400, client: true, write: !RO }; },
    async pair() { return { token: 'demo' }; }, async login() { return { token: 'demo' }; }
  };
}
const api = MOCK ? mockApi() : realApi();
S.auth = !api.hasTok();

// ===== odczyty =====
async function readPids(ps) {
  ps = ps.filter((p, i) => p && ps.indexOf(p) === i);
  for (let i = 0; i < ps.length; i += 30) {
    const q = ps.slice(i, i + 30);
    try {
      const r = await api.params(q); Object.assign(S.read, r.values);
      if (Array.isArray(r.absent)) { q.forEach(p => S.abs.delete(p)); absList(r.absent).forEach(p => { S.abs.add(p); delete S.read[p]; }); }   // starszy modul (bez pola): bez zmian
    } catch (e) { if (e.status === 401) { S.auth = true; } }
  }
  render();
}
const loadCfg = () => readPids(D.cfgp);
async function poll() {
  if (S.auth && !MOCK) return;
  try { const j = await api.state(); S.live = j.v; if (Array.isArray(j.absent)) S.absL = new Set(absList(j.absent)); S.conn = true; S.err = ''; } catch (e) { S.conn = false; S.err = errText(e); if (e.status === 401) { S.auth = true; } }
  S.tick++;
  if (S.tick % 2 === 0) refreshOpen();
  if (S.tick % 6 === 1) loadCfg();
  render();
}
function refreshOpen() {   // groupsOf(s, 1): takze nieobecne (sprawdzamy, czy juz odpowiadaja)
  const ps = [];
  allSecs().forEach(s => { if (!S.open.has(s.id)) return; groupsOf(s, 1).forEach(g => { if (S.open.has(g.key)) g.rows.forEach(r => ps.push(r[0])); }); });
  if (S.open.has('alarm')) loadAlarms();
  if (S.open.has('info')) loadInfo();
  if (S.open.has('net')) loadNet();
  if (ps.length) readPids(ps);
}
async function loadAlarms() { try { S.alarms = await api.alarms(S.open.has('alarm') ? 8 : 1); } catch (e) { S.alarms = { err: errText(e) }; } render(); }
async function loadInfo() { try { S.info = await api.info(); } catch (e) { S.info = { err: errText(e) }; } render(); }
async function loadNet() { try { S.net = await api.network(); } catch (e) { S.net = { err: errText(e) }; } render(); }

// ===== sekcje =====
function vis(s) { return (s.cond || []).every(c => (OPS[c[1]] || (() => true))(cfg(c[0]) ?? 0, c[2])); }
const coN = s => s.id.slice(0, 2) === 'co' ? +s.id.slice(2) : 0;
function rowsFor(s) {
  if (s.rows) return s.rows;
  const n = coN(s), L = D.lists[n ? 'co' : s.id] || [];
  return n ? L.map(r => { const c = r.slice(); c[0] = offPid(r[0], n); return c; }) : L;
}
function groupsOf(s, raw) {   // raw: bez ukrywania nieobecnych (do odczytu cyklicznego)
  const rows = rowsFor(s).filter(r => raw || !isAbs(r[0])), g = [], lv = level();
  const r0 = rows.filter(r => r[4] === 0);
  if (r0.length) g.push({ key: s.id + ':0', t: s.id === 'stat' ? 'Wartości' : 'Nastawy', rows: r0 });
  for (let l = 1; l <= 3; l++) { const r = rows.filter(x => x[4] === l); if (r.length && lv >= l) g.push({ key: s.id + ':' + l, t: 'Nastawy poziom ' + l, rows: r }); }
  return g;
}
const EXTRA = [{ id: 'alarm', t: 'Alarmy', x: 1 }, { id: 'info', t: 'Info', x: 1 }, { id: 'cfg', t: 'Konfiguracja', rows: D.lists.cfg }];
const L1 = [{ id: 'test', t: 'Test wyjść', x: 1 }, { id: 'stat', t: 'Statystyki', rows: D.lists.stat, ro: 1 }, { id: 'net', t: 'Sieć', x: 1 }];
const allSecs = () => D.secs.filter(vis).concat(EXTRA, level() >= 1 ? L1 : []);

// ===== zapis =====
async function doWrite(pid, v) {
  try {
    const r = await api.write(pid, v); const nv = r === undefined || r === null ? v : r;
    S.read[pid] = nv; S.wr[pid] = [nv, Date.now()]; return null;
  } catch (e) { if (e.status === 401) S.auth = true; return errText(e); }
}
async function act(pid, v, ask) {
  if (ask && !confirm(ask)) return;
  const e = await doWrite(pid, v);
  if (e) toast('Zapis nieudany: ' + e, 1); else toast('Zapisano'); render();
}

// ===== formatowanie =====
function fmtRow(r, v) {
  if (r[9] && r[1] === 'Nazwa') return '—';
  if (v === undefined) return '…';
  if (r[3] === 2 && r[8]) { const o = r[8].find(x => x[0] === Math.round(v)); return o ? o[1] : String(v); }
  if (r[3] === 1) return v ? 'Włączone' : 'Wyłączone';
  return nf(v, decOf(r[7])) + (r[2] ? ' ' + r[2] : '');
}
const st = (T, v) => (T && T[Math.round(v)]) || '';
function setv() { const a = val('0x2004'); return a !== undefined && a >= 60 ? a : val('0x2003'); }
function summary(s) {
  if (s.id === 'alarm') { const a = S.alarms && S.alarms.alarms; if (!a) return ''; const n = a.filter(x => x.active).length; return n ? 'aktywne: ' + n : (S.alarms.count ? 'brak aktywnych' : 'brak wpisów'); }
  if (s.id === 'info') return 'v' + ver();
  if ((!s.big && !s.kv) || s.id === 'magazyn') return '';
  const p = [], v = p0 => val(p0), stT = s.id === 'palnik' ? st(D.status.burner, v('0x2007')) : s.status ? st(D.status.ch, v(s.status)) : s.state === 'solar' ? st(D.status.solar, v(s.stateP)) : '';
  if (s.id === 'palnik') { if (stT) p.push(stT); p.push(nf(v('0x4005')) + ' %'); return p.join(' · '); }
  if (s.big) p.push(nf(v(s.big[0]), 1) + ' ' + s.big[1]);
  if (s.id === 'kociol') { const z = setv(); if (z !== undefined) p.push('zad. ' + nf(z) + ' °C'); }
  else if (s.pill && v(s.pill) !== undefined) p.push('zad. ' + nf(v(s.pill)) + ' °C');
  if (stT) p.push(stT);
  if (!s.big && s.kv && s.kv[0]) p.push(s.kv[0][0] + ' ' + nf(v(s.kv[0][1]), s.kv[0][3]));
  return p.join(' · ');
}
function ver() { const v = val('0x3664'); if (v === undefined) return '–'; return v >= 2100 ? Math.floor(v / 1000) + '.' + String(v % 1000).padStart(3, '0') : Math.floor(v / 100) + '.' + String(v % 100).padStart(2, '0'); }

// ===== okno (arkusz) =====
function sheet(title, body, btns) {
  const ov = $('#ov'), err = h('div', { c: 'er' });
  const close = () => { ov.className = ''; ov.replaceChildren(); };
  const bs = btns.map(b => { const e = h('button', { c: 'btn ' + (b.c || ''), t: b.t, type: 'button' }); e.onclick = async () => { if (!b.fn) { close(); return; } e.disabled = true; const t0 = e.textContent; e.textContent = 'Zapisywanie…'; err.textContent = ''; let ok = false; try { ok = await b.fn(err); } catch (x) { err.textContent = String(x.message || x); } e.disabled = false; e.textContent = t0; if (ok) close(); }; return e; });
  ov.replaceChildren(h('div', { c: 'sh', role: 'dialog', 'aria-modal': 'true', 'aria-label': title }, [title ? h('h2', { t: title }) : null, body, err, h('div', { c: 'ft' }, bs)]));
  ov.className = 'on'; ov.onclick = e => { if (e.target === ov) close(); };
  return { close, err };
}
function edit(r, pid) {
  let cur = val(pid), get;
  const body = h('div'), dec = decOf(r[7]);
  const unit = r[2];
  if (r[3] === 0) {
    const inp = h('input', { type: 'number', min: r[5], max: r[6], step: r[7], inputMode: 'decimal' }), rng = h('input', { type: 'range', min: r[5], max: r[6], step: r[7] });
    const clamp = x => Math.min(r[6], Math.max(r[5], x)), fx = x => (+x).toFixed(dec);
    const set = x => { x = clamp(Math.round(x / r[7]) * r[7]); inp.value = fx(x); rng.value = x; };
    set(cur === undefined ? r[5] : cur);
    inp.oninput = () => { if (inp.value !== '' && !isNaN(inp.value)) rng.value = inp.value; };
    rng.oninput = () => { inp.value = fx(rng.value); };
    const adj = d => h('button', { c: '', type: 'button', t: d < 0 ? '−' : '+', 'aria-label': d < 0 ? 'mniej' : 'więcej', onclick: () => set((parseFloat(inp.value) || 0) + d * r[7]) });
    body.append(h('div', { c: 'big' }, [inp, unit ? h('span', { t: unit }) : null]), h('div', { c: 'adj' }, [adj(-1), rng, adj(1)]), h('div', { c: 'mm' }, [h('span', { t: nf(r[5], dec) }), h('span', { t: nf(r[6], dec) })]));
    if (cur === undefined) { body.append(h('div', { c: 'note', t: 'Aktualna wartość jeszcze nie odczytana z kotła.' })); readPids([pid]).then(() => { if (val(pid) !== undefined && !inp.dataset.t) set(val(pid)); }); inp.addEventListener('input', () => { inp.dataset.t = 1; }); }
    get = () => { const x = parseFloat(inp.value); if (isNaN(x) || x < r[5] - 1e-9 || x > r[6] + 1e-9) throw new Error('Wartość poza zakresem ' + nf(r[5], dec) + '…' + nf(r[6], dec)); return +(Math.round(x / r[7]) * r[7]).toFixed(dec); };
  } else if (r[3] === 2 || (r[3] === 1 && r[8])) {
    const opts = r[8] || [[0, 'Wyłączone'], [1, 'Włączone']], name = 'o' + Date.now();
    opts.forEach(o => body.append(h('label', { c: 'opt' }, [h('input', { type: 'radio', name, value: o[0], checked: cur !== undefined && Math.round(cur) === o[0] }), h('span', { t: o[1] })])));
    get = () => { const c = body.querySelector('input:checked'); if (!c) throw new Error('Wybierz wartość'); return +c.value; };
  } else {
    const cb = h('input', { type: 'checkbox', checked: !!cur, role: 'switch' });
    body.append(h('label', { c: 'sw' }, [h('span', { t: 'Włączone' }), cb]));
    get = () => cb.checked ? 1 : 0;
  }
  sheet(r[1], body, [{ t: 'Anuluj' }, { t: 'Zapisz', c: 'pri', fn: async err => {
    let v; try { v = get(); } catch (x) { err.textContent = x.message; return false; }
    const e = await doWrite(pid, v);
    if (e) { err.textContent = 'Zapis nieudany: ' + e; return false; }
    toast('Zapisano'); render(); return true;
  } }]);
}
function pinDlg() {
  const inp = h('input', { type: 'password', c: 'pin', inputMode: 'numeric', autocomplete: 'off', maxLength: 8, 'aria-label': 'PIN' });
  const tryPin = err => { const t = inp.value.replace(/^0+/, ''), l = D.levels.find(x => String(+x.pin) === t); if (!l) { err.textContent = 'Nieprawidłowy PIN'; return false; } S.lvl = l.level; S.lvlAt = Date.now(); toast('Poziom ' + l.level); render(); return true; };
  inp.onkeydown = e => { if (e.key === 'Enter') $('.ft .pri').click(); };
  const b = [{ t: 'Anuluj' }, { t: 'OK', c: 'pri', fn: async err => tryPin(err) }];
  if (level() > 0) b.unshift({ t: 'Zablokuj', c: 'warn', fn: async () => { S.lvl = 0; render(); return true; } });
  sheet('PIN poziomu dostępu', h('div', null, [h('p', { c: 'mut', t: 'Aktualny poziom: ' + level() + '. PIN sprawdza strona, moduł ESP go nie zna.' }), inp]), b);
  setTimeout(() => inp.focus(), 50);
}

// ===== widoki =====
const PEN = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="currentColor" d="M3 17.25V21h3.75L17.8 9.94l-3.75-3.75L3 17.25zM20.7 7.04a1 1 0 000-1.41l-2.34-2.34a1 1 0 00-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/></svg>';
function rowEl(r, pid, ro) {
  const v = fmtRow(r, val(pid)), kids = [h('span', { c: 'lb', t: r[1] }), h('span', { c: 'vl', t: v })];
  if (ro || r[9]) return h('div', { c: 'row' }, kids);
  const ic = h('span', { c: 'ic' }); ic.innerHTML = PEN; kids.push(ic);
  return h('button', { c: 'row', type: 'button', onclick: () => edit(r, pid) }, kids);
}
function groupEl(g, ro) {
  const open = S.open.has(g.key);
  return h('div', { c: open ? 'open' : '' }, [
    h('button', { c: 'gh', type: 'button', 'aria-expanded': open, onclick: () => { toggle(g.key); if (!open) readPids(g.rows.map(r => r[0])); } }, [h('i', { c: 'tri' }), h('span', { t: g.t }), h('em', { t: g.rows.length })]),
    open ? h('div', null, g.rows.map(r => rowEl(r, r[0], ro))) : null]);
}
function toggle(k) { if (S.open.has(k)) S.open.delete(k); else S.open.add(k); render(); }
function strip(s) {
  const n = coN(s), el = [];
  if (s.id === 'kociol') {
    const on = val('0x2005') === 1;
    el.push(h('div', { c: 'pw' }, [h('span', { t: 'Zasilanie kotła' }), h('button', { type: 'button', c: on ? 'on' : '', t: on ? 'Włączone' : 'Wyłączone', 'aria-pressed': on, onclick: () => act('0x2005', on ? 0 : 1, on ? 'Wyłączyć zasilanie kotła?' : '') })]));
    const m = val('0x2002');
    el.push(h('div', { c: 'seg sm', role: 'group', 'aria-label': 'Tryb kotła' }, ['Harm. auto', 'Harm. ręczny', 'AUTO', 'MAN'].map((t, i) => h('button', { type: 'button', c: m === i ? 'on' : '', t, onclick: () => act('0x2002', i) }))));
  } else if (s.mode) {
    const m = val(s.mode);
    el.push(h('div', { c: 'seg', role: 'group', 'aria-label': 'Tryb pracy ' + s.t }, D.modes.map((t, i) => h('button', { type: 'button', c: m === i ? 'on' : '', t: i === 0 ? 'Wył.' : t === 'Harmonogram' ? 'Harmon.' : t, onclick: () => act(s.mode, i) }))));
  }
  return el.length ? h('div', { c: 'strip' }, el) : null;
}
function liveBody(s) {
  const out = [], rows = [];
  const stT = s.id === 'palnik' ? st(D.status.burner, val('0x2007')) : s.status ? st(D.status.ch, val(s.status)) : s.state === 'solar' ? st(D.status.solar, val(s.stateP)) : '';
  if (s.big && !(s.id === 'palnik')) rows.push([s.id === 'kociol' ? 'Temperatura kotła' : 'Temperatura', nf(val(s.big[0]), 1) + ' ' + s.big[1]]);
  if (s.id === 'kociol') { const z = setv(); if (z !== undefined) rows.push(['Temperatura zadana', nf(z) + ' °C']); }
  else if (s.pill && val(s.pill) !== undefined) rows.push(['Zadana', nf(val(s.pill)) + ' °C']);
  if (stT || s.id === 'palnik') rows.push(['Stan', stT || '–']);
  (s.kv || []).forEach(k => { if ((k[4] && !cfg(k[4])) || isAbs(k[1])) return; rows.push([k[0], nf(val(k[1]), k[3]) + (k[2] ? ' ' + k[2] : '')]); });
  rows.forEach(r => out.push(h('div', { c: 'row' }, [h('span', { c: 'lb', t: r[0] }), h('span', { c: 'vl', t: r[1] })])));
  const chips = (s.bar || []).filter(b => (!b.c || val(b.c) !== 0) && val(b.p) !== undefined).map(b => {
    const v = val(b.p), mix = b.k === 'mixer' || b.k === 'grate', on = v !== undefined && v > 0;
    return h('span', { c: 'cp' + (on ? ' on' : ''), t: b.l + ': ' + (v === undefined ? '–' : mix ? ['stop', 'zamyka', 'otwiera'][Math.round(v)] || v : on ? 'wł.' : 'wył.') });
  });
  if (chips.length) out.push(h('div', { c: 'chips' }, chips));
  return out;
}
function lockNote(s) {
  const rows = rowsFor(s), lv = level();
  if (!rows.some(r => r[4] > lv && !isAbs(r[0]))) return null;
  return h('div', { c: 'note' }, [lv === 0 ? 'Nastawy wyższych poziomów są ukryte.' : 'Dostępne są jeszcze nastawy wyższych poziomów.', h('br'), h('button', { c: 'btn', type: 'button', t: 'Odblokuj PIN-em', onclick: pinDlg })]);
}
function alarmBody() {
  const a = S.alarms;
  if (!a) return [h('div', { c: 'note', t: 'Ładowanie…' })];
  if (a.err) return [h('div', { c: 'note', t: 'Nie udało się odczytać alarmów: ' + a.err })];
  if (!a.alarms.length) return [h('div', { c: 'note', t: 'Historia alarmów jest pusta.' })];
  return a.alarms.map(x => h('div', { c: 'al' + (x.active ? ' act' : '') }, [h('b', { t: '#' + x.n + '  ' + (D.alarm[x.code] || 'Kod alarmu ' + x.code) }), h('small', { t: 'kod ' + x.code + (x.active ? ' · aktywny' : '') + (x.acked ? '' : ' · niepotwierdzony') + ' · ' + (x.ts > 1e9 ? new Date(x.ts * 1000).toLocaleString('pl-PL') : 't=' + x.ts) })]));
}
function infoBody() {
  const i = S.info, rows = [['Sterownik', 'igneoTouch v' + ver()], ['Producent', 'Controller by Estyma (www.estyma.pl)']];
  if (i && !i.err) rows.push(['Moduł', i.name + ' (' + i.id + ')'], ['Firmware modułu', i.fw + ' (API ' + i.api + ')'], ['CAN', i.can ? 'połączono' : 'brak'], ['Czas pracy modułu', Math.floor(i.uptime / 3600) + ' h ' + Math.floor(i.uptime % 3600 / 60) + ' min'], ['Uprawnienie zapisu', i.write ? 'tak' : 'nie (token tylko do odczytu)']);
  else if (i) rows.push(['Moduł', 'błąd: ' + i.err]);
  return rows.map(r => h('div', { c: 'row' }, [h('span', { c: 'lb', t: r[0] }), h('span', { c: 'vl', t: r[1] })]));
}
function netBody() {
  const n = S.net;
  if (!n) return [h('div', { c: 'note', t: 'Ładowanie…' })];
  if (n.err) return [h('div', { c: 'note', t: 'Błąd: ' + n.err })];
  return n.nodes.map(x => h('div', { c: 'row' }, [h('span', { c: 'lb', t: x.name + ' (węzeł ' + x.node + ')' }), h('span', { c: 'vl', t: x.state + ' · ' + x.age_s + ' s' })]));
}
function testBody() {
  const out = [h('div', { c: 'note', t: 'Uwaga: test steruje prawdziwymi wyjściami kotła. Wybór ON/OPEN/CLOSE wymaga potwierdzenia; A = sterowanie automatyczne.' })];
  D.tests.forEach(t => {
    if (t[4] && !(OPS[t[4][1]] || (() => true))(cfg(t[4][0]) ?? 0, t[4][2])) return;
    const pid = t[1], cur = S.test[pid], caps = ['A'].concat(t[2] ? ['CLOSE', 'OPEN'] : ['OFF', 'ON']);
    const seg = h('div', { c: 'seg sm', role: 'group', 'aria-label': t[0] }, caps.map((c, i) => h('button', { type: 'button', c: cur === i ? 'on' : '', t: c, onclick: async () => {
      if (i > 0 && !confirm('Włączyć wyjście testowe: ' + t[0] + ' (' + c + ')?')) return;
      const e = await doWrite(pid, i); if (e) toast('Zapis nieudany: ' + e, 1); else { S.test[pid] = i; toast('Zapisano'); } render();
    } })));
    const kids = [h('div', { c: 'nm', t: t[0] }), seg];
    if (t[3]) {
      const rng = h('input', { type: 'range', min: 0, max: 100, step: 1, value: S.test[t[3]] ?? 0, 'aria-label': 'Moc testu ' + t[0] }), o = h('span', { t: rng.value + '%' });
      rng.oninput = () => { o.textContent = rng.value + '%'; };
      kids.push(h('div', { c: 'sl' }, [rng, o, h('button', { c: 'btn', type: 'button', t: 'Ustaw moc', onclick: async () => { const e = await doWrite(t[3], +rng.value); if (e) toast('Zapis nieudany: ' + e, 1); else { S.test[t[3]] = +rng.value; toast('Zapisano'); } } })]));
    }
    out.push(h('div', { c: 'tst' }, kids));
  });
  return out;
}
function secEl(s) {
  const open = S.open.has(s.id), kids = [];
  const bar = h('button', { c: 'bar', type: 'button', 'aria-expanded': open, onclick: () => { toggle(s.id); if (!open) { if (s.id === 'alarm') loadAlarms(); if (s.id === 'info') loadInfo(); if (s.id === 'net') loadNet(); } } }, [h('i', { c: 'tri' }), h('b', { t: s.t }), h('span', { c: 'sum', t: summary(s) })]);
  kids.push(bar);
  if (!s.x) kids.push(strip(s));
  if (open) {
    if (s.id === 'alarm') kids.push(...alarmBody());
    else if (s.id === 'info') kids.push(...infoBody());
    else if (s.id === 'net') kids.push(...netBody());
    else if (s.id === 'test') kids.push(...testBody());
    else {
      if (s.big || s.kv) kids.push(...liveBody(s));
      groupsOf(s).forEach(g => kids.push(groupEl(g, s.ro)));
      kids.push(lockNote(s));
    }
  }
  return h('section', { c: 'sec' + (open ? ' open' : '') }, kids);
}
function authEl() {
  const pw = h('input', { type: 'password', autocomplete: 'current-password' }), nm = h('input', { type: 'text', value: 'WWW lite', maxLength: 23 }), wr = h('input', { type: 'checkbox' }), tk = h('input', { type: 'password' }), msg = h('div', { c: 'er' });
  const fin = (t, w) => { api.setTok(t); S.auth = false; toast('Zapisano token' + (w ? ' (zapis)' : ' (tylko odczyt)')); poll(); loadCfg(); };
  const go = async fn => { msg.textContent = ''; try { await fn(); } catch (e) { msg.textContent = 'Błąd: ' + errText(e); } };
  return h('div', { c: 'auth' }, [h('h2', { t: 'Logowanie do modułu' }), h('p', { t: 'Sparuj tę przeglądarkę hasłem modułu (token zostanie zapamiętany tylko tutaj) albo wklej token klienta.' }),
    h('label', { c: 'fld' }, ['Hasło modułu', pw]), h('label', { c: 'fld' }, ['Nazwa klienta', nm]),
    h('label', { c: 'fld' }, [wr, ' z uprawnieniem zapisu do kotła', h('br'), h('small', { t: 'Domyślnie token tylko do odczytu.' })]),
    h('button', { c: 'btn pri', type: 'button', t: 'Sparuj', onclick: () => go(async () => { const j = await api.pair(pw.value, nm.value, wr.checked); fin(j.token, j.write); }) }),
    h('p', { t: ' ' }), h('label', { c: 'fld' }, ['Token klienta', tk]),
    h('button', { c: 'btn', type: 'button', t: 'Użyj tokenu', onclick: () => go(async () => { if (!tk.value) throw Object.assign(new Error('x'), { code: 'bad_request' }); fin(tk.value.trim(), 0); }) }), msg]);
}
function render() {
  const app = $('#app'), lv = level(), kids = [];
  const chip = MOCK ? h('span', { c: 'chip', t: 'demo' }) : h('span', { c: 'chip ' + (S.conn ? 'ok' : S.conn === false ? 'bad' : ''), t: S.conn ? 'połączono' : S.conn === false ? 'brak połączenia' : '…' });
  kids.push(h('div', { c: 'top' }, [h('h1', { t: 'TeklaPellet' }), chip, h('button', { c: 'btn', type: 'button', t: lv ? 'Poziom ' + lv : 'PIN', onclick: pinDlg })]));
  if (MOCK) kids.push(h('div', { c: 'ban', t: 'Tryb demonstracyjny: dane i zapisy dotyczą atrapy w przeglądarce, nie prawdziwego kotła.' }));
  if (S.conn === false && !S.auth) kids.push(h('div', { c: 'ban bad', t: 'Brak połączenia z modułem: ' + S.err + '. Wyświetlane są ostatnie znane wartości.' }));
  if (S.info && S.info.write === false) kids.push(h('div', { c: 'ban', t: 'Ten klient ma uprawnienie tylko do odczytu: zapis do kotła zostanie odrzucony (403).' }));
  if (S.auth && !MOCK) kids.push(authEl());
  else allSecs().forEach(s => kids.push(secEl(s)));
  app.replaceChildren(...kids.filter(Boolean));
}
render();
if (!S.auth) { loadCfg(); loadAlarms(); loadInfo(); }
poll(); setInterval(() => { if (!document.hidden) poll(); }, 5000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) poll(); });
