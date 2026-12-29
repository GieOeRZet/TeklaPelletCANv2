'use strict';
// PelletCAN portal WWW: jedna strona w firmware modulu, czysty JS. Dane modelu (D) wstawia tools/build_lite.py; opis: docs/WWW_LITE.md, kontrakt: docs/API_ESP.md.
// Zasady: zadnych zapisow automatycznych; kazdy zapis = dotkniecie uzytkownika + "Zapisz"; tekst z sieci tylko przez textContent.
const Q = new URLSearchParams(location.search), $ = s => document.querySelector(s);
const st = (k, v, ses) => { try { const o = ses ? sessionStorage : localStorage; if (v === undefined) return o.getItem(k) || ''; if (v === null) o.removeItem(k); else o.setItem(k, v); } catch (e) { } return ''; };
function h(t, a, k) {
  const e = document.createElement(t);
  if (a) for (const n in a) {
    const v = a[n];
    if (v == null || (v === false && n.slice(0, 5) !== 'aria-')) continue;
    if (n === 'c') e.className = v; else if (n === 't') e.textContent = v;
    else if (n.slice(0, 2) === 'on') e.addEventListener(n.slice(2), v);
    else if (n.indexOf('-') < 0 && n !== 'list' && n in e) e[n] = v; else e.setAttribute(n, v);
  }
  if (k != null) for (const c of [].concat(k)) if (c != null && c !== false) e.append(c);
  return e;
}
const nf = (v, d) => v == null || isNaN(v) ? '–' : (+v).toFixed(d || 0).replace('.', ',');
const decOf = s => s < 1 ? (String(s).split('.')[1] || '').length || 1 : 0;
const inst = (key, n) => key.replace(/^co1\./, 'co' + n + '.');   // parametr obwodu CO1 -> ten sam parametr obwodu n
const wait = ms => new Promise(r => setTimeout(r, ms));
const two = n => String(n).padStart(2, '0');
// zegar kotla nie zna strefy: znacznik = czas lokalny zapisany jak UTC
const when = t => { const d = new Date(t * 1000); return two(d.getUTCDate()) + '.' + two(d.getUTCMonth() + 1) + '.' + d.getUTCFullYear() + ' ' + two(d.getUTCHours()) + ':' + two(d.getUTCMinutes()); };
const EM = {
  read_only_client: 'Ta przeglądarka ma tylko odczyt. Zmień to w Moduł › Dostęp.', verify_failed: 'Kocioł nie potwierdził zapisu.',
  out_of_range: 'Wartość poza zakresem.', blocked: 'Parametr zablokowany.', not_writable: 'Parametr tylko do odczytu.', no_encoding: 'Zapis tego parametru nie jest obsługiwany.',
  unknown_pid: 'Moduł nie zna tego parametru.', can_timeout: 'Kocioł nie odpowiada.', no_can: 'Brak połączenia z kotłem.', unauthorized: 'Zaloguj się ponownie.',
  bad_password: 'Błędne hasło.', bad_code: 'Błędny kod odzyskiwania.', no_recovery: 'Moduł nie ma ustawionego kodu odzyskiwania.', locked: 'Zbyt wiele prób. Odczekaj minutę.', busy: 'Moduł jest zajęty, spróbuj za chwilę.',
  bad_request: 'Błędne dane. Hasło musi mieć co najmniej 8 znaków.', bad_name: 'Nieprawidłowa nazwa (1–23 znaki, bez cudzysłowu).', bad_ip: 'Nieprawidłowy adres: sprawdź maskę i czy brama jest w tej samej podsieci.', bad_pack: 'To nie jest firmware tego modułu.',
  bad_url: 'Nieprawidłowy adres (wymagany https).', too_many_clients: 'Moduł ma już 8 sparowanych klientów. Usuń któregoś w Moduł › Sparowani klienci.', already_configured: 'Moduł jest już skonfigurowany.', service_locked: 'Podaj hasło modułu.',
  dev_locked: 'Podaj hasło konta DEV.', checking: 'Moduł jeszcze sprawdza wydania, spróbuj za pół minuty.', network: 'Brak połączenia z modułem.', cancel: ''
};
const errT = e => e.code in EM ? EM[e.code] : /^http_|bad_manifest/.test(e.code || '') ? 'Moduł nie ma dostępu do internetu (' + e.code + ').' : 'Błąd: ' + (e.code || e.message);
const fail = c => Object.assign(new Error(c), { code: c });

// ===== stan =====
const S = { id: null, live: {}, read: {}, abs: new Set(), absL: new Set(), lvl: 0, lvlAt: 0, dev: false, conn: null, info: null, al: null, route: 'home', ver: 0, hold: 0, mod: {}, sc: null, sj: null };
let tok = st('tpc_tok') || st('tpc_tok', undefined, 1);
const raw = p => S.live[p] !== undefined ? S.live[p] : S.read[p];
// 2002,2 °C = brak czujnika (surowe 20022, MEASURED)
const val = p => { const v = raw(p); return v === 2002.2 && /temp/.test(p) ? null : v; };
const gone = p => (S.abs.has(p) || S.absL.has(p)) && raw(p) === undefined;
const level = () => { if (S.lvl && Date.now() - S.lvlAt > 300000) { S.lvl = 0; S.dev = false; } return S.lvl; };
addEventListener('pointerdown', () => { if (S.lvl) S.lvlAt = Date.now(); }, true);
const OPS = { '>=': (a, b) => a >= b, '!=': (a, b) => a != b, '==': (a, b) => a == b };
const SEC = {}; D.secs.forEach(s => { SEC[s.id] = s; });
const vis = s => s.cond.every(c => raw(c[0]) !== undefined && OPS[c[1]](raw(c[0]), c[2]));
const coN = s => /^co\d$/.test(s.id) ? +s.id[2] : 0;
function toast(m, bad) { if (!m) return; const t = $('#toast'); t.textContent = m; t.className = 'on' + (bad ? ' bad' : ''); clearTimeout(toast.t); toast.t = setTimeout(() => { t.className = ''; }, bad ? 5000 : 2400); }

// ===== siec: zapytania kolejno (serwer modulu jest jednowatkowy, jedno gniazdo na przegladarke) =====
let chain = Promise.resolve();
function call(m, path, body, ms) { const r = chain.then(() => call1(m, path, body, ms || 12000)); chain = r.catch(() => { }); return r; }
async function call1(m, path, body, ms) {
  let r, j = {};
  if (typeof mockNet === 'function' && MOCK) { r = await mockNet(m, path, body); j = r.j; }
  else {
    const c = new AbortController(), t = setTimeout(() => c.abort(), ms), hd = {};
    if (tok) hd.Authorization = 'Bearer ' + tok; if (body !== undefined) hd['Content-Type'] = 'application/json';
    try { r = await fetch(path, { method: m, cache: 'no-store', headers: hd, signal: c.signal, body: body === undefined ? undefined : JSON.stringify(body) }); j = await r.json(); }
    catch (x) { if (!r) throw fail('network'); } finally { clearTimeout(t); }
  }
  if (j.ok) return j;
  if (r.status === 401 && path !== '/api/login' && path !== '/api/pair' && tok) { setTok(null); go('login'); }
  throw Object.assign(fail(j.code || 'http_' + r.status), j);
}
function setTok(t, keep) { tok = t || ''; st('tpc_tok', t && keep ? t : null); st('tpc_tok', t && !keep ? t : null, 1); }
// operacje serwisowe: haslo modulu na zadanie (wazne 5 min po stronie modulu), nie jest nigdzie zapamietywane
async function svc(m, path, body, ms) {
  try { return await call(m, path, body, ms); } catch (e) { if (e.code !== 'service_locked') throw e; }
  await askPw('Hasło modułu', 'Zmiana ustawień modułu wymaga hasła. Odblokowanie działa 5 minut.', p => call('POST', '/api/service/unlock', { password: p }));
  return call(m, path, body, ms);
}
function askPw(title, txt, fn) {
  return new Promise((ok, no) => {
    const i = h('input', { type: 'password', autocomplete: 'current-password' }); let done = 0;
    sheet(title, [h('p', { t: txt }), h('label', { c: 'fld' }, ['Hasło', i])], [{ t: 'Anuluj' }, { t: 'Odblokuj', c: 'pri', fn: async () => { await fn(i.value); done = 1; ok(); } }], () => { if (!done) no(fail('cancel')); });
    setTimeout(() => i.focus(), 30);
  });
}
async function boiler(pid, v) { const j = await call('PUT', '/api/p/' + pid, { value: v }); const nv = j.v == null ? v : j.v; S.read[pid] = nv; if (S.live[pid] !== undefined) S.live[pid] = nv; return nv; }

// ===== odczyty =====
async function readPids(ps) {
  ps = [...new Set(ps)];
  while (ps.length) {   // zapytanie do 900 znakow (limit adresu w module: 1024)
    let n = 1, len = ps[0].length; while (n < ps.length && n < 30 && (len += ps[n].length + 1) <= 900) n++;
    const q = ps.splice(0, n), j = await call('GET', '/api/p?keys=' + q.join(','));
    q.forEach(p => S.abs.delete(p)); (j.absent || []).forEach(p => { S.abs.add(p); delete S.read[p]; });
    Object.assign(S.read, j.values);
  }
}
const CFGP = D.cfgp.concat(['system.parameters_set_number', 'kociol.set_manual_temp', 'magazyn.is_fuel_reserve', 'konfiguracja.fuel_reserve']);
let infoAt = 0, noCan = 0;
const silent = () => S.conn && noCan > 1;   // modul dziala, kociol milczy: wartosci sa nieaktualne
async function poll() {
  try {
    const j = await call('GET', '/api/v'); S.live = j.v; S.absL = new Set(j.absent || []); S.conn = true;
    if (!S.info || Date.now() - infoAt > (noCan === 1 ? 5000 : 15000)) { S.info = await call('GET', '/api/info'); infoAt = Date.now(); noCan = S.info.can && S.info.can !== 'ok' ? noCan + 1 : 0; }   // stan magistrali CAN: dwa kolejne odczyty bez kotla = komunikat
  } catch (e) { S.conn = false; }
}
let tries = 0, lastRead = 0, lastAl = 0, looping = 0;
async function loop() {   // jeden cykl co 3 s; brakujace wartosci widoku co cykl (do 10 razy), potem co 12 s
  if (looping) return; looping = 1;
  try {
    if (!document.hidden && !S.hold && tok && S.route !== 'login') {
      await poll();
      if (S.conn) {
        const ps = CFGP.concat(viewPids()).filter(p => S.live[p] === undefined), miss = ps.filter(p => raw(p) === undefined && !gone(p));
        if (miss.length && tries < 10) { tries++; await readPids(miss); }
        else if (Date.now() - lastRead > 12000) { lastRead = Date.now(); await readPids(ps); }
        if (Date.now() - lastAl > 20000) { lastAl = Date.now(); await loadAl(); }
      }
      render();
    }
  } catch (e) { render(); }
  looping = 0;
}
async function loadAl() { try { S.al = await call('GET', '/api/alarms?n=8'); } catch (e) { S.al = { err: errT(e) }; } }

// ===== wiersze nastaw =====
function rowsFor(s) { const n = coN(s), L = D.lists[n ? 'co' : s.id] || []; return n > 1 ? L.map(r => { const c = r.slice(); c[0] = inst(r[0], n); return c; }) : L; }
const pidsOf = r => r[3] === 3 ? [1, 2, 3].map(k => r[0].replace(/1$/, k)) : r[3] === 4 ? r[8] : [r[0]];
const dec32 = ps => { let s = ''; for (const p of ps) { const v = raw(p); if (v === undefined) return null; for (const b of [24, 16, 8, 0]) { const c = Math.floor(v / 2 ** b) % 256; if (!c) return s; s += c > 31 && c < 127 ? String.fromCharCode(c) : '?'; } } return s; };
const enc32 = (t, n) => Array.from({ length: n }, (_, i) => [0, 1, 2, 3].reduce((u, j) => u * 256 + (t.charCodeAt(i * 4 + j) || 0), 0));
function fmt(r) {
  if (r[3] === 3) { const t = dec32(pidsOf(r)); return t === null ? '…' : t || '(brak)'; }
  if (r[3] === 4) { const v = r[8].map(raw); return v.includes(undefined) ? '…' : v.map(x => nf(x)).join(' / ') + ' %'; }
  const v = val(r[0]); if (v === undefined) return '…'; if (v === null) return '–';
  if (r[8]) { const o = r[8].find(x => x[0] === Math.round(v)); return o ? o[1] : String(v); }
  return nf(v, decOf(r[7])) + (r[2] ? ' ' + r[2] : '');
}
const line = (l, v, c, sub) => h('div', { c: 'row' }, [h('span', { c: 'lb' }, [l, sub && h('small', { t: sub })]), h('span', { c: 'vl ' + (c || ''), t: v })]);
const link = (l, v, fn, sub) => h('button', { c: 'row', type: 'button', onclick: fn }, [h('span', { c: 'lb' }, [l, sub && h('small', { t: sub })]), h('span', { c: 'vl', t: v })]);
const toggle = (l, v, fn) => h('button', { c: 'row', type: 'button', role: 'switch', 'aria-checked': String(!!v), disabled: v === undefined, onclick: fn }, [h('span', { c: 'lb', t: l }), v === undefined ? h('span', { c: 'vl', t: '…' }) : h('span', { c: 'tg' + (v ? ' on' : '') })]);
const card = (t, k) => h('section', { c: 'card' }, [t && h('h2', { t }), ...k]);
const btn = (t, fn, c) => { const b = h('button', { c: 'btn ' + (c || ''), type: 'button', t }); b.onclick = async () => { b.disabled = true; try { await fn(b); } catch (e) { toast(errT(e), 1); } b.disabled = false; }; return b; };
function rowEl(r, ro) {
  if (pidsOf(r).slice(0, 1).some(gone)) return null;
  if (ro || r[9]) return line(r[1], fmt(r));
  if (r[0] === 'konfiguracja.request_reset_alarm_memory') return link(r[1], '›', () => ask('Wyczyścić alarmy?', 'Skasuje całą pamięć alarmów kotła. Znikną też alarmy aktywne i ich blokady.', 'Wyczyść', async () => { await boiler(r[0], 1); lastAl = 0; toast('Alarmy wyczyszczone'); }));   // rozkaz, nie ustawienie
  if (r[3] === 1) return toggle(r[1], raw(r[0]), async () => { try { await boiler(r[0], raw(r[0]) ? 0 : 1); toast('Zapisano'); } catch (e) { toast(errT(e), 1); } render(); });
  return link(r[1], fmt(r), () => edit(r));
}
function groups(rows, ro, first) {   // poziom 0 zawsze; po PIN-ie dochodza grupy poziomow 1..N (jak w aplikacji i panelu)
  const out = first || [], lv = level();
  for (let l = 0; l <= 3; l++) {
    const g = l <= lv ? rows.filter(r => r[4] === l).map(r => rowEl(r, ro)).filter(Boolean) : [];
    if (g.length) out.push(...(l ? [h('div', { c: 'lvl', t: 'Poziom ' + l })] : []), ...g);
  }
  return out;
}
const hidden = rows => rows.some(r => r[4] > level());
const pinHint = () => h('p', { c: 'note' }, ['Pozostałe nastawy odblokujesz PIN-em panelu. ', h('br'), btn('Wpisz PIN', pinDlg)]);

// ===== okna =====
function sheet(title, body, btns, onclose) {
  const ov = $('#ov'), err = h('div', { c: 'er', role: 'alert' }), back = document.activeElement;
  const close = () => { ov.className = ''; ov.replaceChildren(); document.removeEventListener('keydown', key); if (onclose) onclose(); if (back && back.isConnected) back.focus(); };
  const bs = btns.map(b => { const e = h('button', { c: 'btn ' + (b.c || ''), t: b.t, type: 'button' }); e.onclick = async () => { if (!b.fn) return close(); e.disabled = true; err.textContent = ''; try { if (await b.fn(e) !== false) close(); } catch (x) { if (err.isConnected) err.textContent = errT(x); else toast(errT(x), 1); } e.disabled = false; render(); }; return e; });
  const key = e => { if (e.key === 'Escape') close(); else if (e.key === 'Enter' && e.target.tagName === 'INPUT') { e.preventDefault(); const p = ov.querySelector('.pri'); if (p && !p.disabled) p.click(); } };
  ov.replaceChildren(h('div', { c: 'sh', role: 'dialog', 'aria-modal': 'true', 'aria-label': title }, [h('h2', { t: title }), ...[].concat(body), err, h('div', { c: 'ft' }, bs)]));
  ov.className = 'on'; ov.onclick = e => { if (e.target === ov) close(); }; document.addEventListener('keydown', key);
  const f = ov.querySelector('input,.btn'); if (f) f.focus();
  return close;
}
const ask = (t, txt, yes, fn, c) => sheet(t, h('p', { t: txt }), [{ t: 'Anuluj' }, { t: yes, c: c || 'pri', fn }]);
function numBox(lo, hi, step, cur, unit, big) {
  const d = decOf(step), inp = h('input', { type: 'number', min: lo, max: hi, step, inputMode: 'decimal', 'aria-label': 'Wartość' }), rng = h('input', { type: 'range', min: lo, max: hi, step, 'aria-label': 'Suwak' });
  const set = x => { x = Math.min(hi, Math.max(lo, Math.round(x / step) * step)); inp.value = x.toFixed(d); rng.value = x; };
  set(cur === undefined || cur === null ? lo : cur); inp.oninput = () => { if (inp.value !== '') rng.value = inp.value; }; rng.oninput = () => { inp.value = (+rng.value).toFixed(d); };
  const a = (n, t) => h('button', { type: 'button', t, onclick: () => set((parseFloat(inp.value) || 0) + n * step) });
  return {
    el: [h('div', { c: 'big' }, [inp, unit && h('span', { t: unit })]), h('div', { c: 'adj' }, [big && a(-big, '−' + big), a(-1, '−'), rng, a(1, '+'), big && a(big, '+' + big)]), h('div', { c: 'mm' }, [h('span', { t: nf(lo, d) }), h('span', { t: nf(hi, d) })])],
    get() { const x = parseFloat(inp.value); if (isNaN(x) || x < lo - 1e-9 || x > hi + 1e-9) throw fail('out_of_range'); return +(Math.round(x / step) * step).toFixed(d); }
  };
}
function choose(title, opts, cur, fn) {
  const box = h('div', null, opts.map(o => h('label', { c: 'opt' }, [h('input', { type: 'radio', name: 'o', value: o[0], checked: cur !== undefined && Math.round(cur) === o[0] }), h('span', { t: o[1] })])));
  sheet(title, box, [{ t: 'Anuluj' }, { t: 'Zapisz', c: 'pri', fn: async () => { const c = box.querySelector('input:checked'); if (!c || +c.value === cur) return; await fn(+c.value); toast('Zapisano'); } }]);
}
function textDlg(title, ps, max) {   // tekst w u32 big-endian; zapis tylko zmienionych czesci
  const old = dec32(ps); if (old === null) return toast('Wartość jeszcze nie odczytana z kotła.', 1);
  const i = h('input', { type: 'text', value: old, maxLength: max, autocomplete: 'off' }); i.oninput = () => { i.value = i.value.replace(/[^ -~]/g, ''); };
  sheet(title, [h('label', { c: 'fld' }, ['Do ' + max + ' znaków, bez polskich liter', i])], [{ t: 'Anuluj' }, { t: 'Zapisz', c: 'pri', fn: async () => { const w = enc32(i.value, ps.length); for (let k = 0; k < ps.length; k++) if (raw(ps[k]) !== w[k]) await boiler(ps[k], w[k]); toast('Zapisano'); } }]);
}
function edit(r) {
  const p = r[0], cur = val(p);
  if (r[3] === 3) return textDlg('Nazwa obwodu', pidsOf(r), 12);
  if (pidsOf(r).some(x => raw(x) === undefined)) return toast('Wartość jeszcze nie odczytana z kotła.', 1);
  if (r[3] === 4) {
    const f = r[8].map((x, i) => h('input', { type: 'number', min: 0, max: 100, step: 1, inputMode: 'numeric', value: raw(x) }));
    return sheet(r[1], [h('p', { t: 'Moc wentylatora [%] dla kolejnych mocy palnika.' }), ...f.map((x, i) => h('label', { c: 'fld' }, ['Moc palnika ' + 20 * (i + 1) + ' %', x]))], [{ t: 'Anuluj' }, { t: 'Zapisz', c: 'pri', fn: async () => {
      const v = f.map(x => Math.round(+x.value)); if (f.some((x, i) => x.value === '' || v[i] < 0 || v[i] > 100)) throw fail('out_of_range');
      for (let i = 0; i < v.length; i++) if (v[i] !== raw(r[8][i])) await boiler(r[8][i], v[i]); toast('Zapisano');
    } }]);
  }
  if (r[8]) return choose(r[1], r[8], cur, v => boiler(p, v));
  const n = numBox(r[5], r[6], r[7], cur, r[2]);
  sheet(r[1], n.el, [{ t: 'Anuluj' }, { t: 'Zapisz', c: 'pri', fn: async () => { const v = n.get(); if (v !== cur) { await boiler(p, v); toast('Zapisano'); } } }]);
}
let pinN = 0, pinT = 0;
function pinDlg() {
  const i = h('input', { type: 'password', inputMode: 'numeric', autocomplete: 'off', maxLength: 8 }), b = [{ t: 'Anuluj' }, { t: 'OK', c: 'pri', fn: async e => {
    if (pinN >= 5 && Date.now() - pinT < 60000) throw fail('locked'); const t = i.value.trim(), l = D.levels.find(x => x.pin === t);
    if (t === D.dev) { S.dev = true; S.lvl = S.lvl || 1; S.lvlAt = Date.now(); toast('Opcje deweloperskie włączone'); return; }
    if (!l) { pinN = pinN >= 5 ? 1 : pinN + 1; pinT = Date.now(); i.value = ''; throw Object.assign(new Error(), { message: 'nieprawidłowy PIN' }); }
    pinN = 0; S.lvl = l.level; S.lvlAt = Date.now(); tries = 0; toast('Poziom ' + l.level);
  } }];
  if (level()) b.unshift({ t: 'Zablokuj', c: 'warn', fn: async () => { S.lvl = 0; S.dev = false; } });
  sheet('PIN poziomu dostępu', [h('p', { t: 'Ten sam PIN co w panelu kotła. Aktualny poziom: ' + level() + '. Wygasa po 5 minutach bezczynności.' }), h('label', { c: 'fld' }, ['PIN', i])], b);
}
function powerDlg() {
  const on = !!raw('kociol.on_off');
  ask(on ? 'Wyłączyć kocioł?' : 'Włączyć kocioł?', on ? 'Kocioł przejdzie w wygaszanie i przestanie grzać.' : 'Kocioł wróci do pracy według ustawionego trybu.', on ? 'Wyłącz' : 'Włącz', async () => { await boiler('kociol.on_off', on ? 0 : 1); toast(on ? 'Kocioł wyłączony' : 'Kocioł włączony'); }, on ? 'warn' : 'pri');
}
function fuelDlg() {
  const cap = raw('konfiguracja.tank_capacity') || 135, n = numBox(0, cap, 1, raw('statystyki.how_much_fuel_left_in_tank'), 'kg', 15);
  sheet('Paliwo w zasobniku', [...n.el, h('p', { c: 'mut', t: 'Po zasypaniu ustaw ilość paliwa. Rezerwa: ' + nf(raw('konfiguracja.fuel_reserve')) + ' kg.' }), btn('Podaj paliwo do palnika', async b => {
    await boiler('test_wyjsc.storage_feeder', 2); toast('Podajnik pracuje'); const t0 = Date.now(); let seen = 0;
    while (Date.now() - t0 < 90000 && b.isConnected) { await readPids(['palnik.storage_feeder_left_time_during_refueling']); const v = raw('palnik.storage_feeder_left_time_during_refueling') || 0; seen = Math.max(seen, v); b.textContent = 'Podawanie: ' + nf(v) + ' s'; if (seen && !v) break; if (!seen && Date.now() - t0 > 15000) break; await wait(1000); }
    b.textContent = 'Podaj paliwo do palnika';
  }, 'wide')], [{ t: 'Anuluj' }, { t: 'Zapisz', c: 'pri', fn: async () => { const v = n.get(); if (v !== raw('statystyki.how_much_fuel_left_in_tank')) { await boiler('statystyki.how_much_fuel_left_in_tank', v); toast('Zapisano'); } } }]);
}

// ===== dane ekranow (reguly widocznosci = Compat.kt / rules.json) =====
const KM = ['Harmonogram auto', 'Harmonogram ręczny', 'Auto', 'Ręczny'];
const modePid = s => s.id === 'kociol' ? 'kociol.program' : s.mode, modeNames = s => s.id === 'kociol' ? KM : D.modes;
const setT = s => { if (s.id !== 'kociol') return s.pill ? val(s.pill) : undefined; const a = raw('kociol.set_result_temp'); return a >= 60 ? a : raw('kociol.set_manual_temp'); };   // kociol.set_result_temp < 60 (postoj) -> zadana reczna
const statT = s => { const T = s.id === 'palnik' ? [D.status.burner, 'palnik.state'] : s.status ? [D.status.ch, s.status] : s.state === 'solar' ? [D.status.solar, s.stateP] : null; return T ? T[0][raw(T[1])] || '' : ''; };
const roomOk = n => [1, 2, 3, 5].includes(raw(`co${n}.room_temp_sensor_type`));
const model = () => D.models[raw('system.parameters_set_number')] || '';
const verT = () => { const v = raw('system.soft_version'); return v === undefined ? '…' : v < 2100 ? Math.floor(v / 100) + '.' + two(v % 100) : Math.floor(v / 1000) + '.' + String(v % 1000).padStart(3, '0'); };
const bigT = s => { const n = coN(s); return n && raw(`co${n}.sensor_use`) !== 1 ? undefined : s.big && val(s.big[0]); };   // CO: pomiar tylko z czujnikiem CO
function kv(s) {
  const n = coN(s), o = [], lv = level(), add = (l, p, u, d) => { if (!gone(p)) { const v = val(p); o.push([l, v === undefined ? '…' : v === null ? '–' : nf(v, d) + (u ? ' ' + u : '')]); } };
  (s.kv || []).forEach(k => {
    const p = k[1];
    if (/^bufor\.t[123]_/.test(p) && val(p) == null) return;
    if (p === 'bufor.internal_energy') { if (lv && bufE() != null) o.push([k[0], bufE() + ' %']); return; }
    if (p === 'magazyn.level_sens_state' || p === 'magazyn.reserve_sens_state') { if ((p === 'magazyn.level_sens_state' || raw('magazyn.reserve_sensor')) && !gone(p)) o.push([k[0], raw(p) === undefined ? '…' : raw(p) ? 'aktywny' : 'nieaktywny']); return; }
    if (p === 'statystyki.total_energy_produced' && !raw('konfiguracja.energy_meter_type')) return;
    if (p === 'palnik.blower_rpm' && !raw('konfiguracja.hall_activated')) return;
    if (n && !roomOk(n)) return;
    if (k[4] && !raw(k[4])) return;
    add(k[0], p, k[2], k[3]);
  });
  if (s.id === 'palnik') { if (raw('konfiguracja.lambda_module_presence')) { const v = raw('palnik.lambda_oxygen'); o.push(['Tlen', v === undefined ? '…' : nf(v, 1) + ' %']); } if (raw('konfiguracja.input_in17_config') === 2) add('Temperatura spalin', 'palnik.exhaust_gas_temperature_2', '°C', 0); }
  if (n) { add('Temperatura maksymalna', `co${n}.max_temp`, '°C', 0); if (raw(`co${n}.room_temp_sensor_type`) === 4) { const v = raw(`co${n}.thermostat_state`); o.push(['Termostat', v === undefined ? '…' : v === 1 ? 'zwarty' : 'rozwarty']); } }
  if (s.id === 'bufor' && lv) add('Wymagana temp. źródła', 'bufor.required_source_temperature', '°C', 0);
  if (s.id === 'kaskada') for (let i = 1; i <= 3 && i <= (raw('kaskada.slaves_number') || 0); i++) add('Slave ' + i + ' temperatura', `kaskada.remote_boiler_${i}_temp`, '°C', 1);
  return o;
}
function bufE() {   // energia bufora wg panelu (MEASURED): srednia z 5 czujnikow miedzy bufor.minimal_pump_temperature a bufor.bottom_set_temperature
  const f = raw('bufor.internal_energy'), T = ['bufor.top_measured_temperature', 'bufor.bottom_measured_temperature', 'bufor.t1_measured_temperature', 'bufor.t2_measured_temperature', 'bufor.t3_measured_temperature'].map(val), lo = raw('bufor.minimal_pump_temperature'), hi = raw('bufor.bottom_set_temperature');
  if (T.some(x => x == null) || !(hi > lo)) return f == null ? null : Math.round(f);
  return Math.floor(Math.min(100, Math.max(0, 100 * T.reduce((a, x) => a + (x - lo) / (hi - lo), 0) / 5)));
}
function extraPids(s) {
  const n = coN(s), p = (s.kv || []).map(k => k[1]).concat(s.bar.map(b => b.p), [modePid(s), s.pill, s.status].filter(Boolean));   // takze wyjscia i tryby CO2..4, ktorych /api/state nie niesie
  if (n) p.push(...['room_temp_sensor_type', 'sensor_use', 'max_temp', 'thermostat_state'].map(k => `co${n}.${k}`));
  return p.concat({ kociol: ['konfiguracja.energy_meter_type'], palnik: ['konfiguracja.hall_activated', 'konfiguracja.lambda_module_presence', 'palnik.lambda_oxygen', 'konfiguracja.input_in17_config', 'palnik.exhaust_gas_temperature_2'], bufor: ['bufor.required_source_temperature', 'bufor.minimal_pump_temperature', 'bufor.bottom_set_temperature'], kaskada: ['kaskada.slaves_number', 'kaskada.remote_boiler_1_temp', 'kaskada.remote_boiler_2_temp', 'kaskada.remote_boiler_3_temp'], magazyn: ['magazyn.reserve_sensor'] }[s.id] || []);
}
function chips(s) {
  const mix = ['stop', 'zamyka', 'otwiera'];
  const c = s.bar.filter(b => raw(b.p) !== undefined).map(b => { const v = raw(b.p); return h('span', { c: 'cp' + (v > 0 ? ' on' : ''), t: b.l + ': ' + (b.k === 'mixer' || b.k === 'grate' ? mix[v] || v : v > 0 ? 'praca' : 'stop') }); });
  return c.length ? h('div', { c: 'chips' }, c) : null;
}

// ===== widoki =====
const boilerRows = () => { const s = S.route.split('/'), L = D.lists; return s[0] === 's' && SEC[s[1]] ? rowsFor(SEC[s[1]]) : s[0] === 'cfg' ? L.cfg : s[0] === 'stat' ? L.stat : []; };
const NETP = ['ssid', 'key'].flatMap(k => [1, 2, 3, 4, 5, 6].map(i => `system.${k}_part_${i}`));
function viewPids() {
  const r = S.route.split('/');
  if (r[0] === 'home') return D.secs.filter(vis).flatMap(s => coN(s) ? [...['sensor_use', 'room_temp_sensor_type', 'room_measured_temp'].map(k => `${s.id}.${k}`), s.mode, ...s.bar.map(b => b.p)] : []);
  if (r[0] === 's') return extraPids(SEC[r[1]]).concat(boilerRows().filter(x => x[4] <= level()).flatMap(pidsOf));
  if (r[0] === 'cfg' || r[0] === 'stat') return boilerRows().filter(x => x[4] <= level()).flatMap(pidsOf);
  if (r[0] === 'sch') return D.sched[r[1]];
  return { menu: ['system.language', 'system.sound_alarm_activation'], info: ['system.soft_version', 'system.parameters_set_number', 'system.default_settings_request', 'system.next_service_date_timestamp'], inet: NETP, test: D.tests.flatMap(t => t[3] ? [t[1], t[3]] : [t[1]]) }[r[0]] || [];
}
const V = {
  home() {
    const k = SEC.kociol, b = raw('palnik.state'), on = raw('kociol.on_off'), out = [], act = ((S.al || {}).alarms || []).filter(a => a.active || a.unconfirmed);
    if (act.length) out.push(h('div', { c: 'ban bad' }, [h('span', { t: 'Alarm: ' + alT(act[0]) }), h('button', { c: 'btn', type: 'button', t: 'Pokaż', onclick: () => go('alarm') })]));
    out.push(h('section', { c: 'card' }, [h('div', { c: 'hero' }, [
      h('div', { c: 'md', t: model() || 'Kocioł igneoTouch' }),
      h('div', { c: 'st' + (b === 10 ? ' al' : b >= 1 && b <= 8 ? '' : ' off') }, ['Palnik: ', h('b', { t: D.status.burner[b] || '…' }), b >= 1 && b <= 8 ? ' · ' + nf(raw('palnik.power')) + ' % · ' + nf(raw('palnik.current_burner_power'), 1) + ' kW' : '', on === 0 ? ' · zasilanie wyłączone' : '']),
      h('div', { c: 'num' }, [nf(raw('kociol.temp'), 1), h('sup', { t: '°C' })]), h('div', { c: 'set' }, ['zadana', h('b', { t: nf(setT(k)) + '°' }), KM[raw('kociol.program')] || ''])]),
      h('div', { c: 'chips' }, [...(chips(k) ? chips(k).childNodes : [])]),
      raw('konfiguracja.outside_temperature_sensor_configuration') !== 0 && raw('konfiguracja.outside_temperature') !== undefined && line('Na zewnątrz', nf(raw('konfiguracja.outside_temperature'), 1) + ' °C', '', raw('konfiguracja.outside_temperature_averaged') !== undefined ? 'średnia ' + nf(raw('konfiguracja.outside_temperature_averaged'), 1) + ' °C · ' + (raw('system.is_summer_time') ? 'lato' : 'zima') : ''),
      toggle('Zasilanie kotła', on === undefined ? on : !!on, powerDlg)]));
    const tl = D.secs.filter(s => s.id !== 'kociol' && vis(s)).map(tile), cap = raw('konfiguracja.tank_capacity') || 135, f = raw('statystyki.how_much_fuel_left_in_tank'), low = raw('magazyn.is_fuel_reserve') !== undefined ? raw('magazyn.is_fuel_reserve') : f < raw('konfiguracja.fuel_reserve');
    if (f !== undefined) tl.push(h('button', { c: 'tile', type: 'button', onclick: fuelDlg }, [h('i', { t: 'Paliwo' }), h('b', null, [nf(f), h('small', { t: ' kg' })]), h('div', { c: 'fuel' + (low ? ' low' : '') }, [h('s', { style: 'width:' + Math.min(100, Math.round(100 * f / cap)) + '%' })]), h('u', { t: low ? 'rezerwa' : Math.round(100 * f / cap) + ' % z ' + cap + ' kg' })]));
    out.push(h('div', { c: 'tiles' }, tl)); return out;
  },
  s(id) {
    const s = SEC[id], rows = rowsFor(s), b = bigT(s), z = setT(s), t = statT(s), m = modePid(s), mv = raw(m), top = [], out = [];
    if (id === 'palnik') top.push(line('Stan', t || '…'));
    if (b !== undefined && id !== 'palnik') top.push(h('div', { c: 'hero' }, [t && h('div', { c: 'st' }, [h('b', { t })]), h('div', { c: 'num' }, [nf(b, 1), h('sup', { t: s.big[1] })]), z !== undefined && h('div', { c: 'set' }, ['zadana', h('b', { t: nf(z) + '°' })])]));
    else if (id !== 'palnik') { if (t) top.push(line('Stan', t)); if (z !== undefined) top.push(line('Temperatura zadana', nf(z) + ' °C')); }
    top.push(chips(s)); kv(s).forEach(x => top.push(line(x[0], x[1])));
    if (m && !gone(m)) top.push(link('Program', mv === undefined ? '…' : modeNames(s)[mv] || String(mv), () => mv !== undefined && choose('Program', modeNames(s).map((x, i) => [i, x]), mv, v => boiler(m, v))));
    if (s.sched) top.push(link('Harmonogram tygodniowy', '›', () => go('sch/' + s.sched)));
    out.push(card('', top)); const g = groups(rows); if (g.length || hidden(rows)) out.push(card('Nastawy', [...g, hidden(rows) && pinHint()])); return out;
  },
  menu() {
    const L = (t, r, v) => link(t, v || '›', () => go(r)), lv = level(), k = D.secs.filter(vis).map(s => L(s.t, 's/' + s.id));
    k.push(L('Historia alarmów', 'alarm'), L('Informacje o programie', 'info'), L('Konfiguracja', 'cfg'), link('Poziom menu (PIN)', 'poziom ' + lv, pinDlg));
    if (lv) {
      k.push(h('div', { c: 'lvl', t: 'Poziom 1' })); const g = raw('system.language');
      if (!gone('system.language')) k.push(link('Język panelu', g === undefined ? '…' : LANG[g] || String(g), () => g !== undefined && choose('Język panelu', LANG.map((x, i) => [i, x]), g, v => boiler('system.language', v))));
      if (!gone('system.sound_alarm_activation')) k.push(rowEl(['system.sound_alarm_activation', 'Alarm dźwiękowy', '', 1, 1, 0, 1, 1, 0, 0]));
      k.push(L('Test wyjść', 'test'), L('Statystyki', 'stat'), L('Sieć CAN', 'net'), L('Internet kotła', 'inet'));
    }
    return [card('Menu kotła', k), card('', [link('Ustawienia modułu', '›', () => go('mod'), 'Wi‑Fi, adres IP, hasła, aktualizacja, zegar')])];
  },
  cfg() { return [card('', [...groups(D.lists.cfg), hidden(D.lists.cfg) && pinHint()])]; },
  stat() { return level() ? [card('', groups(D.lists.stat, 1))] : V.menu(); },
  info() {
    const i = S.info || {}, red = raw('system.default_settings_request') === 1, d = raw('system.next_service_date_timestamp');
    return [card('Kocioł', [model() && line('Model', model(), red ? 'bad' : ''), line('Sterownik', 'igneoTouch v' + verT() + ' TE'), d && line('Następny serwis', when(d).slice(0, 10)), line('Producent sterownika', 'Estyma (www.estyma.pl)')].filter(Boolean)),
      card('Moduł PelletCAN', [line('Nazwa', i.name || '…'), line('Firmware', (i.fw || '…') + ' · API ' + (i.api || '')), line('Połączenie z kotłem', i.can || '…'), line('Czas pracy', i.uptime ? Math.floor(i.uptime / 86400) + ' d ' + Math.floor(i.uptime % 86400 / 3600) + ' h ' + Math.floor(i.uptime % 3600 / 60) + ' min' : '…'), line('Uprawnienie tej przeglądarki', i.write ? 'odczyt i zapis' : 'tylko odczyt')])];
  },
  alarm() {
    const a = S.al; if (!a) { loadAl().then(render); return [card('', [h('p', { c: 'note', t: 'Odczyt z kotła…' })])]; }
    if (a.err) return [h('div', { c: 'ban bad' }, [h('span', { t: 'Nie udało się odczytać alarmów. ' + a.err }), btn('Ponów', async () => { await loadAl(); render(); })])];
    if (!a.alarms.length) return [card('', [h('p', { c: 'note', t: 'Brak zapisanych alarmów.' })])];
    return [card('', a.alarms.map(x => h('div', { c: 'row' }, [h('span', { c: 'lb' + (x.active || x.unconfirmed ? ' bad-t' : '') }, [alT(x), h('small', { t: when(x.ts) + ' · kod ' + x.code + ' · ' + (x.active ? 'aktywny' : 'nieaktywny') + (x.unconfirmed ? ' · niepotwierdzony' : '') })]),
      x.unconfirmed && btn('Potwierdź', async () => { await call('POST', '/api/alarms/ack', { n: x.n }); await loadAl(); toast('Alarm potwierdzony'); render(); })])))];
  },
  test() {
    if (!level()) return V.menu();
    return [h('div', { c: 'ban' }, [h('span', { t: 'Test steruje prawdziwymi wyjściami kotła. Po zakończeniu wróć na A (sterowanie automatyczne).' })]), card('', D.tests.filter(t => !gone(t[1]) && (!t[4] || raw(t[4][0]) !== undefined && OPS[t[4][1]](raw(t[4][0]), t[4][2]))).flatMap(t => {
      const cur = (raw(t[1]) || 0) & 255, w = async (p, v) => { try { await boiler(p, v); } catch (e) { toast(errT(e), 1); } render(); };
      const o = [h('div', { c: 'row' }, [h('span', { c: 'lb', t: t[0] }), h('div', { c: 'seg', role: 'group', 'aria-label': t[0] }, ['A'].concat(t[2] ? ['CLOSE', 'OPEN'] : ['OFF', 'ON']).map((c, i) => h('button', { type: 'button', c: cur === i ? 'on' : '', 'aria-pressed': String(cur === i), t: c, onclick: () => i ? ask(t[0], 'Wymusić stan ' + c + ' na wyjściu kotła?', 'Wymuś ' + c, () => boiler(t[1], i)) : w(t[1], 0) })))])];
      if (t[3] && !gone(t[3])) { const v = raw(t[3]) || 0, l = h('b', { t: v + ' %' }), r = h('input', { type: 'range', min: 0, max: 100, value: v, 'aria-label': 'Moc: ' + t[0] }); r.oninput = () => { l.textContent = r.value + ' %'; }; r.onchange = () => { r.blur(); w(t[3], +r.value); }; o.push(h('div', { c: 'sl' }, ['Moc', r, l])); }
      return o;
    }))];
  },
  net() {
    if (!level()) return V.menu(); const n = S.mod.net;
    if (!n) { call('GET', '/api/network').then(j => { S.mod.net = j.nodes; render(); }).catch(e => toast(errT(e), 1)); return [card('', [h('p', { c: 'note', t: 'Odczyt…' })])]; }
    return [card('', n.map(x => line(x.name, x.state, '', 'węzeł ' + x.node + (x.age_s == null ? '' : ' · ostatnio ' + x.age_s + ' s temu')))), btn('Odśwież', async () => { S.mod.net = null; render(); })];
  },
  inet() {
    if (!level()) return V.menu(); const a = NETP.slice(0, 6), b = NETP.slice(6), t = p => { const v = dec32(p); return v === null ? '…' : v || '(brak)'; };
    return [card('', [link('Sieć (SSID)', t(a), () => textDlg('SSID', a, 24)), link('Hasło', dec32(b) === null ? '…' : dec32(b) ? '••••••••' : '(brak)', () => textDlg('Hasło sieci', b, 24)), h('p', { c: 'note', t: 'To Wi‑Fi panelu kotła. Sieć modułu PelletCAN zmienisz w Ustawieniach modułu.' })])];
  },
  sch(id) {
    const ps = D.sched[id], c = S.sc && S.sc.id === id ? S.sc : S.sc = { id, d: (new Date().getDay() + 6) % 7, m: {} }, p = ps[c.d], get = q => c.m[q] !== undefined ? c.m[q] : raw(q), m = get(p), chg = ps.filter(q => c.m[q] !== undefined && c.m[q] !== raw(q));
    if (m === undefined) return [card('', [h('p', { c: 'note', t: 'Odczyt harmonogramu z kotła…' })])];
    const copy = L => { L.forEach(i => { c.m[ps[i]] = m; }); render(); toast('Skopiowano. Zatwierdź przyciskiem Zapisz.'); };
    return [card('', [h('div', { c: 'days', style: 'padding-top:14px' }, D.days.map((d, i) => h('button', { type: 'button', c: (i === c.d ? 'on' : '') + (chg.includes(ps[i]) ? ' ch' : ''), 'aria-label': d, t: ['Pn', 'Wt', 'Śr', 'Cz', 'Pt', 'Sb', 'Nd'][i], onclick: () => { c.d = i; render(); } }))),
      h('p', { c: 'note', t: D.days[c.d] + ': podświetlone godziny = komfort, pozostałe = eko' }),
      h('div', { c: 'hrs' }, Array.from({ length: 24 }, (_, i) => h('button', { type: 'button', c: m >> i & 1 ? 'on' : '', 'aria-pressed': String(!!(m >> i & 1)), 'aria-label': 'godzina ' + i, t: i, onclick: () => { c.m[p] = m ^ 1 << i; render(); } }))),
      h('div', { c: 'pad' }, [h('div', { c: 'two' }, [btn('Kopiuj na Pn–Pt', async () => copy([0, 1, 2, 3, 4])), btn('Kopiuj na cały tydzień', async () => copy([0, 1, 2, 3, 4, 5, 6]))]),
        h('div', { c: 'two' }, [btn('Cofnij zmiany', async () => { c.m = {}; render(); }), chg.length ? btn('Zapisz (' + chg.length + ')', async () => { for (const q of chg) { await boiler(q, c.m[q] & 0xFFFFFF); delete c.m[q]; } toast('Zapisano'); render(); }, 'pri') : h('button', { c: 'btn', disabled: true, t: 'Brak zmian' })])])]),
    card('Cały tydzień', ps.map((q, i) => h('div', { c: 'row' }, [h('span', { c: 'lb', t: D.days[i] }), get(q) === undefined ? '…' : h('span', { c: 'bars', 'aria-hidden': 'true' }, Array.from({ length: 24 }, (_, k) => h('i', { c: get(q) >> k & 1 ? 'on' : '' })))])))];
  }
};
const LANG = ['Polski', 'English', 'Lietuvių', 'Slovenčina', 'Čeština', 'Español', 'Română', 'Eesti'];
const alT = x => D.alarm[x.code] || 'Alarm, kod ' + x.code;
function tile(s) {
  const n = coN(s), b = bigT(s), z = setT(s), m = modePid(s), sub = [], t = statT(s); let big = nf(b, 1), u = '°C', lab = s.t;
  if (n && b === undefined) { const r = roomOk(n) ? val(`co${n}.room_measured_temp`) : undefined; if (r != null) { big = nf(r, 1); sub.push('pokojowa'); } else big = nf(z); }
  if (s.id === 'palnik') { big = nf(raw('palnik.power')); u = '%'; } if (s.id === 'kaskada' || s.id === 'magazyn') { big = s.id === 'kaskada' ? nf(raw('kaskada.slaves_number')) : raw('magazyn.motor_1_state') || raw('magazyn.motor_2_state') ? 'praca' : 'stop'; u = s.id === 'kaskada' ? 'slave' : ''; }
  if (s.id === 'bufor') sub.push('dół ' + nf(raw('bufor.bottom_measured_temperature'), 1) + ' °C');
  if (t) sub.push(t); if (m && raw(m) !== undefined) sub.push(modeNames(s)[raw(m)]); if (z !== undefined && b !== undefined) sub.push('zad. ' + nf(z) + '°');
  return h('button', { c: 'tile' + (s.bar.some(x => raw(x.p) > 0) ? ' on' : ''), type: 'button', onclick: () => go('s/' + s.id) }, [h('i', { t: lab }), h('b', null, [big, u && h('small', { t: ' ' + u })]), h('u', { t: sub.join(' · ') })]);
}

// ===== modul: formularze budowane raz na wejscie (odswiezanie danych ich nie kasuje) =====
const inp = (l, a) => { const i = h('input', Object.assign({ type: 'text', autocomplete: 'off' }, a)); return { i, el: h('label', { c: 'fld' }, [l, i]) }; };
const pw = (l, a) => inp(l, Object.assign({ type: 'password', autocomplete: 'new-password' }, a));
const code20 = () => { const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; return [...crypto.getRandomValues(new Uint8Array(20))].map((x, i) => A[x % 32] + (i % 4 === 3 && i < 19 ? '-' : '')).join(''); };
function wifiForm(scan) {
  const s = inp('Nazwa sieci (SSID)', { maxLength: 32 }), p = pw('Hasło Wi‑Fi', { maxLength: 64 }), box = h('div');
  const b = btn('Szukaj sieci', async () => { const j = await scan(); const L = [...new Set(j.networks.map(n => n.ssid).filter(Boolean))]; if (!L.length) return toast('Nie znaleziono sieci. Wpisz nazwę ręcznie.', 1); const e = h('select', { 'aria-label': 'Znalezione sieci', onchange: () => { s.i.value = e.value; } }, L.map(x => h('option', { t: x }))); box.replaceChildren(h('label', { c: 'fld' }, ['Znalezione sieci', e])); s.i.value = e.value; });
  return { s: s.i, p: p.i, el: [b, box, s.el, p.el] };
}
const sect = (t, sub, k, onopen) => { const d = h('details', { c: 'card' }, [h('summary', null, [t, h('span', { t: sub || '' })]), h('div', { c: 'pad' }, k)]); if (onopen) d.addEventListener('toggle', () => { if (d.open) onopen(d); }); return d; };
const host = () => 'teklapellet-' + (S.id.id || '').slice(-6) + '.local';
async function back(ms) { const t0 = Date.now(); await wait(4000); while (Date.now() - t0 < (ms || 120000)) { try { const j = await call('GET', '/api/identity', undefined, 3000); if (j.ok) return j; } catch (e) { } await wait(2000); } throw fail('network'); }
function busyUI(t) { const m = h('p', { t }), p = h('progress', { max: 100 }); S.hold = 1; $('#ov').onclick = null; const sh = h('div', { c: 'sh', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Aktualizacja' }, [h('h2', { t: 'Aktualizacja modułu' }), m, p]); $('#ov').replaceChildren(sh); $('#ov').className = 'on'; return { set(x, n) { m.textContent = x; if (n == null) p.removeAttribute('value'); else p.value = n; }, end(x, bad) { S.hold = 0; $('#ov').className = ''; $('#ov').replaceChildren(); toast(x, bad); } }; }
async function rebooted(ui, was) {
  ui.set('Moduł uruchamia się ponownie i sprawdza nowe firmware. Nie odłączaj zasilania.', null);
  try { const j = await back(); if (j.fw === was) return ui.end('Moduł działa na tej samej wersji (' + j.fw + '). Jeśli wgrywana była inna, nastąpił powrót do poprzedniej.', 1); ui.end('Moduł działa na wersji ' + j.fw); setTimeout(() => location.reload(), 1500); }
  catch (e) { ui.end('Moduł nie odpowiedział w ciągu 2 minut. Sprawdź jego adres w routerze.', 1); }
}
async function otaNet(start, stat) {   // modul sam pobiera obraz (wydanie albo BETA)
  await call('POST', start); const was = S.id.fw, ui = busyUI('Moduł pobiera firmware…');
  for (let miss = 0; miss < 4;) { await wait(1500); try { const s = await call('GET', stat, undefined, 5000); miss = 0; if (s.state === 5) return ui.end('Aktualizacja nieudana: ' + s.msg, 1); if (s.state === 4) break; ui.set(s.msg || 'Pobieranie…', s.state === 2 ? s.pct : null); } catch (e) { miss++; } }
  return rebooted(ui, was);
}
async function otaFile(f) {
  if (!f) throw Object.assign(new Error(), { message: 'wybierz plik .bin' });
  const hd = new Uint8Array(await f.slice(0, 1).arrayBuffer()); if (hd[0] !== 0xE9 || f.size < 100000 || f.size > 0x1D0000) throw fail('bad_pack');
  await askPw('Hasło modułu', 'Wgranie firmware wymaga hasła modułu.', p => call('POST', '/api/service/unlock', { password: p }));
  const was = S.id.fw, ui = busyUI('Wgrywanie pliku…');
  await chain; const r = await new Promise(ok => { const x = new XMLHttpRequest(); x.open('POST', '/api/ota/fw'); x.setRequestHeader('Authorization', 'Bearer ' + tok); x.upload.onprogress = e => ui.set('Wgrywanie pliku: ' + Math.round(100 * e.loaded / e.total) + ' %', 100 * e.loaded / e.total); x.onload = () => { let j = {}; try { j = JSON.parse(x.responseText); } catch (e) { } ok(x.status === 200 ? null : j.code || 'http_' + x.status); }; x.onerror = () => ok(null); x.send(f); });
  if (r) return ui.end(errT(fail(r)), 1);
  return rebooted(ui, was);
}
function modView() {
  const i = S.info || {}, id = S.id, out = [];
  // dostep
  const p1 = pw('Hasło modułu', { autocomplete: 'current-password' });
  out.push(sect('Dostęp', i.write ? 'odczyt i zapis' : 'tylko odczyt', [h('p', { c: 'mut', t: i.write ? 'Ta przeglądarka może zmieniać nastawy kotła. Uprawnienie odbierzesz w Sparowanych klientach.' : 'Ta przeglądarka tylko podgląda kocioł. Aby zmieniać nastawy, sparuj ją z uprawnieniem zapisu.' }),
    ...(i.write ? [] : [p1.el, btn('Zezwól na zmiany w kotle', async () => { await pair(p1.i.value, true); toast('Ta przeglądarka może zmieniać nastawy'); await start(); go('mod'); }, 'pri')]),
    btn('Wyloguj', async () => { setTok(null); S.info = null; go('login'); }), h('label', { c: 'fld' }, ['Wygląd', themeSel()])]));
  // aktualizacja
  const up = h('div', { c: 'pad', style: 'padding:0' }), file = h('input', { type: 'file', accept: '.bin' });
  const chk = async () => { up.replaceChildren(h('p', { c: 'mut', t: 'Sprawdzam…' })); try { const j = await call('GET', '/api/update'); up.replaceChildren(h('p', { t: j.available ? 'Dostępna wersja ' + j.latest + ' (masz ' + j.current + ').' : 'Masz najnowszą wersję (' + j.current + ').' }), j.available ? btn('Zainstaluj ' + j.latest, async () => otaNet('/api/update', '/api/update/status'), 'pri') : ''); } catch (e) { up.replaceChildren(h('p', { t: errT(e) + (e.code === 'checking' ? '' : ' Wgraj plik z komputera lub telefonu.') }), btn('Sprawdź ponownie', chk)); } };
  out.push(sect('Aktualizacja', 'firmware ' + id.fw, [up, h('p', { c: 'mut' }, ['Plik tekla_pellet.bin pobierzesz z ', h('a', { href: 'https://github.com/GieOeRZet/TeklaPelletCANv2_flash/releases/latest', target: '_blank', rel: 'noopener', style: 'color:var(--acc)', t: 'strony wydań' }), '. Nieudany start przywraca poprzednią wersję.']), h('label', { c: 'fld' }, ['Plik firmware (.bin)', file]), btn('Wgraj plik', () => otaFile(file.files[0]))], chk));
  // zegar
  const ck = h('p', { t: '…' }), rd = async () => { const j = await call('GET', '/api/time'); ck.textContent = j.available ? 'Zegar kotła: ' + when(j.boiler_timestamp) : 'Kocioł nie podał czasu.'; };
  out.push(sect('Zegar kotła', '', [ck, btn('Ustaw czas z tej przeglądarki', async () => { const n = new Date(), e = Math.floor(n / 1000) - n.getTimezoneOffset() * 60, j = await call('POST', '/api/time', { epoch: e }); toast(j.synced ? 'Zegar kotła ustawiony' : 'Kocioł przyjął czas, ale odczyt go nie potwierdził', !j.synced); await rd(); })], () => rd().catch(e => { ck.textContent = errT(e); })));
  // Wi-Fi
  const wi = h('p', { t: '…' }), wf = wifiForm(() => svc('GET', '/api/wifi/scan', undefined, 30000));
  out.push(sect('Wi‑Fi', '', [wi, ...wf.el, btn('Połącz z siecią', async () => { if (!wf.s.value) throw Object.assign(new Error(), { message: 'podaj nazwę sieci' }); await svc('POST', '/api/wifi', { ssid: wf.s.value, pass: wf.p.value }); wi.textContent = 'Łączę z ' + wf.s.value + '. Moduł może dostać nowy adres; szukaj go pod http://' + host() + '/. Bez połączenia w 40 s wróci do poprzedniej sieci.'; }, 'pri')], () => call('GET', '/api/wifi').then(j => { wi.textContent = 'Sieć: ' + (j.ssid || '–') + (j.connected ? ' (połączono)' : ' (brak połączenia)'); }, e => toast(errT(e), 1))));
  // antena
  const AN = { internal: 'wbudowana', external: 'zewnętrzna' }, AR = { no_link: 'Na wybranej antenie nie było połączenia, moduł wrócił do poprzedniej.', weaker: 'Antena zewnętrzna dawała słabszy sygnał, moduł wrócił do wbudowanej. Sprawdź, czy jest podpięta.' }, at = h('p', { t: '…' }), ab = h('div', { c: 'two' });
  const la = async () => { const j = await call('GET', '/api/antenna'), o = j.active === 'external' ? 'internal' : 'external';
    at.textContent = 'Antena: ' + AN[j.active] + (j.rssi ? ', sygnał ' + j.rssi + ' dBm' : '') + (j.trial ? '. Trwa próba…' : '.') + (AR[j.result] ? ' ' + AR[j.result] : '') + (j.result === 'ok' && j.rssi_before && j.rssi_after && j.rssi_before !== j.rssi_after ? ' Przed zmianą ' + j.rssi_before + ' dBm, po zmianie ' + j.rssi_after + ' dBm.' : '') + (j.fallback ? ' Wybrana jest zewnętrzna, ale zabrakło na niej sieci.' : '');
    ab.replaceChildren(...(i.write && !j.trial ? [btn('Przełącz na antenę ' + (o === 'external' ? 'zewnętrzną' : 'wbudowaną'), async () => { await call('POST', '/api/antenna', { antenna: o }); at.textContent = 'Sprawdzam antenę, to potrwa do 45 s…'; ab.replaceChildren(); await wA(); })] : [])); return j; };
  const wA = async () => { for (let n = 0; n < 40; n++) { await new Promise(r => setTimeout(r, 2000)); try { if (!(await la()).trial) return; } catch (e) { } } };
  out.push(sect('Antena Wi‑Fi', '', [at, h('p', { c: 'mut', t: 'Zewnętrzna wymaga anteny wpiętej w gniazdo U.FL na płytce ESP. Gdy nie ma na niej sieci albo sygnał jest wyraźnie słabszy, moduł sam wraca do wbudowanej.' }), ab], () => la().catch(e => { at.textContent = e.code === 'http_404' ? 'Ten moduł nie obsługuje wyboru anteny.' : errT(e); })));
  // IP
  const F = [['ip', 'Adres IP'], ['mask', 'Maska'], ['gw', 'Brama'], ['dns1', 'DNS 1'], ['dns2', 'DNS 2 (opcjonalnie)']].map(x => [x[0], inp(x[1], { inputMode: 'decimal', maxLength: 15 })]), dh = h('input', { type: 'checkbox', checked: true }), ipb = h('div'), stat = h('div', { c: 'pad', style: 'padding:0' }, F.map(x => x[1].el)), sw = () => { stat.hidden = dh.checked; }; dh.onchange = sw; sw();
  out.push(sect('Adres IP', '', [ipb, h('label', { c: 'chk' }, [dh, 'Automatycznie (DHCP)']), stat, btn('Zastosuj', async () => {
    const b = { dhcp: dh.checked }; F.forEach(x => { if (!dh.checked) b[x[0]] = x[1].i.value.trim(); }); const j = await svc('POST', '/api/ip', b), a = 'http://' + (dh.checked ? host() : j.new_ip) + '/#ip=' + encodeURIComponent(tok);
    ipb.replaceChildren(h('div', { c: 'ban' }, [h('span', { t: 'Adres zmienia się teraz. Otwórz nowy adres w ciągu 60 s, żeby go potwierdzić; inaczej moduł wróci do poprzedniego.' })]), h('p', null, h('a', { c: 'btn pri', href: a, t: 'Otwórz nowy adres' })));
  }, 'pri')], () => call('GET', '/api/ip').then(j => { dh.checked = j.saved.dhcp; F.forEach(x => { x[1].i.value = j.current[x[0]] === '0.0.0.0' ? '' : j.current[x[0]]; }); sw(); }, e => toast(errT(e), 1))));
  // nazwa, hasla
  const nm = inp('Nazwa', { value: id.name, maxLength: 23 }); out.push(sect('Nazwa modułu', id.name, [nm.el, btn('Zapisz nazwę', async () => { await svc('POST', '/api/device', { name: nm.i.value.trim() }); S.id = await call('GET', '/api/identity'); S.info = null; toast('Zapisano'); go('mod'); }, 'pri')]));
  const n1 = pw('Nowe hasło (co najmniej 8 znaków)'), n2 = pw('Powtórz nowe hasło'), rc = h('div');
  out.push(sect('Hasło i kod odzyskiwania', id.recovery ? '' : 'brak kodu', [n1.el, n2.el, btn('Zmień hasło', async () => { if (n1.i.value !== n2.i.value) throw Object.assign(new Error(), { message: 'hasła się różnią' }); await svc('POST', '/api/password', { new: n1.i.value }); n1.i.value = n2.i.value = ''; toast('Hasło zmienione'); }, 'pri'),
    h('p', { c: 'mut', t: (id.recovery ? 'Kod odzyskiwania jest ustawiony. Nowy kod unieważni poprzedni.' : 'Bez kodu odzyskiwania nie odzyskasz zapomnianego hasła.') }), rc, btn('Wygeneruj nowy kod', async () => { const c = code20(); await svc('POST', '/api/recovery', { code: c }); S.id.recovery = true; rc.replaceChildren(h('div', { c: 'code', t: c }), h('p', { c: 'mut', t: 'Zapisz kod teraz. Nie zobaczysz go ponownie.' })); })]));
  // klienci
  const cl = h('div'), lc = async () => { const j = await call('GET', '/api/clients'); cl.replaceChildren(...(j.clients.length ? j.clients.map(c => h('div', { c: 'row', style: 'padding-left:0;padding-right:0' }, [h('span', { c: 'lb' }, [c.name, h('small', { t: c.write ? 'odczyt i zapis' : 'tylko odczyt' })]), btn(c.write ? 'Odbierz zapis' : 'Zezwól na zapis', async () => { await svc('POST', '/api/clients/' + c.i, { write: !c.write }); await lc(); }), btn('Usuń', async () => ask('Usunąć klienta?', c.name + ' straci dostęp do modułu od razu.', 'Usuń', async () => { await svc('DELETE', '/api/clients/' + c.i); await lc(); }, 'warn'), 'warn')])) : [h('p', { c: 'mut', t: 'Brak sparowanych klientów.' })])); };
  out.push(sect('Sparowani klienci', '', [h('p', { c: 'mut', t: 'Aplikacje, Home Assistant i przeglądarki z trwałym dostępem (najwyżej 8).' }), cl], () => lc().catch(e => toast(errT(e), 1))));
  // diagnostyka
  const dg = h('div'), lg = h('pre', { c: 'log' }), RST = { 1: 'włączenie zasilania', 3: 'restart programowy', 4: 'awaria programu', 5: 'watchdog', 6: 'watchdog', 7: 'watchdog', 9: 'spadek napięcia' };
  const ld = async () => { const d = await call('GET', '/api/diag'), l = await call('GET', '/api/log'), kb = x => Math.round(x / 1024) + ' KB'; dg.replaceChildren(...[['Kocioł (CAN)', d.can ? 'odpowiada, ostatnio ' + nf(d.can_age_ms / 1000, 1) + ' s temu' : 'brak odpowiedzi'], ['Błędy CAN (nad./odb.)', d.can_tec === undefined ? '–' : d.can_tec + ' / ' + d.can_rec], ['Utracone ramki', d.can_rx0ovr === undefined ? '–' : d.can_rx0ovr + d.can_rx1ovr], ['Konflikt numeru węzła', d.node_conflict === undefined ? '–' : d.node_conflict ? 'TAK (' + d.node_conflict + ')' : 'nie'], ['Sygnał Wi‑Fi', d.rssi + ' dBm'], ['Wolna pamięć (najmniej)', kb(d.heap_free) + ' (' + kb(d.heap_min) + ')'], ['Ostatni restart', RST[d.reset] || 'kod ' + d.reset], ['Kompilacja', d.built + ', ' + d.idf], ['Partycja', d.slot]].map(x => { const e = line(x[0], x[1]); e.style.padding = '9px 0'; return e; })); lg.textContent = l.lines.join('\n'); };
  out.push(sect('Diagnostyka i dziennik', '', [dg, lg, h('div', { c: 'two' }, [btn('Odśwież', ld), btn('Pobierz dziennik', async () => { const a = h('a', { href: URL.createObjectURL(new Blob([lg.textContent], { type: 'text/plain' })), download: 'pelletcan.log' }); a.click(); URL.revokeObjectURL(a.href); })])], () => ld().catch(e => toast(errT(e), 1))));
  if (S.dev) out.push(devSect());
  out.push(sect('Restart i reset', '', [btn('Uruchom moduł ponownie', async () => { await svc('POST', '/api/restart', {}); S.hold = 1; toast('Moduł uruchamia się ponownie'); try { await back(60000); toast('Moduł znowu działa'); } finally { S.hold = 0; } }),
    btn('Przywróć ustawienia fabryczne modułu', async () => ask('Reset fabryczny modułu?', 'Skasuje hasło, Wi‑Fi, adres IP, nazwę i sparowanych klientów. Nastawy kotła zostają. Potem skonfigurujesz moduł od nowa przez jego sieć Wi‑Fi.', 'Skasuj ustawienia', async () => { await svc('POST', '/api/factory_reset', { confirm: 'RESET' }); setTok(null); S.hold = 1; $('#app').replaceChildren(card('Reset wykonany', [h('p', { c: 'note', t: 'Połącz się z siecią Wi‑Fi TeklaPellet-' + S.id.id.slice(-6) + ' i otwórz http://192.168.4.1/.' })])); }, 'warn'), 'warn')]));
  return out;
}
function devSect() {
  const box = h('div', { c: 'pad', style: 'padding:0' }), p = pw('Hasło konta DEV', { autocomplete: 'off' });
  const ld = async () => {
    const d = await call('GET', '/api/dev'), T = 'Osobne hasło (co najmniej 8 znaków) odblokowuje kanał BETA.';
    if (!d.configured) return box.replaceChildren(h('p', { c: 'mut', t: T }), p.el, btn('Ustaw hasło DEV', async () => { await svc('POST', '/api/dev/set', { password: p.i.value }); await ld(); }));
    if (!d.unlocked) return box.replaceChildren(p.el, btn('Odblokuj', async () => { await call('POST', '/api/dev/unlock', { password: p.i.value }); await ld(); }));
    const u = inp('Adres kanału BETA', { value: d.beta_url }), v = h('p', { t: '' });
    box.replaceChildren(u.el, btn('Zapisz adres', async () => { await call('POST', '/api/dev/beta/url', { url: u.i.value.trim() }); toast('Zapisano'); }), btn('Sprawdź wersję BETA', async () => { const j = await call('GET', '/api/dev/beta', undefined, 25000); v.replaceChildren('BETA: ' + j.version + ' (masz ' + j.current + ') ', btn('Zainstaluj BETA', async () => otaNet('/api/dev/beta/update', '/api/dev/beta/status'), 'pri')); }), v);
  };
  return sect('Konto DEV i kanał BETA', '', [box], () => ld().catch(e => toast(errT(e), 1)));
}
const theme = t => { if (t) document.documentElement.dataset.theme = t; else delete document.documentElement.dataset.theme; };
const themeSel = () => { const s = h('select', { onchange: () => { st('tpc_theme', s.value || null); theme(s.value); } }, [['', 'Jak w systemie'], ['dark', 'Ciemny'], ['light', 'Jasny']].map(x => h('option', { value: x[0], t: x[1], selected: st('tpc_theme') === x[0] }))); return s; };
theme(st('tpc_theme'));

// ===== logowanie i pierwsza konfiguracja =====
async function pair(p, write) {
  const u = navigator.userAgent, n = 'WWW ' + (/Android/.test(u) ? 'Android' : /iPhone|iPad/.test(u) ? 'iOS' : /Windows/.test(u) ? 'Windows' : /Mac/.test(u) ? 'Mac' : 'Linux') + ' ' + (/Firefox/.test(u) ? 'Firefox' : /Edg/.test(u) ? 'Edge' : /Chrome/.test(u) ? 'Chrome' : 'Safari');
  const j = await call('POST', '/api/pair', { password: p, name: n, write }); setTok(j.token, 1);
}
function loginView() {
  const p = pw('Hasło modułu', { autocomplete: 'current-password' }), w = h('input', { type: 'checkbox' }), e = h('div', { c: 'er', role: 'alert' });
  const b = btn('Zaloguj', async () => { e.textContent = ''; try { if (w.checked) await pair(p.i.value, true); else setTok((await call('POST', '/api/login', { password: p.i.value })).token); await start(); go('home'); } catch (x) { e.textContent = errT(x); } }, 'pri wide');
  p.i.onkeydown = x => { if (x.key === 'Enter') b.click(); };
  return [h('section', { c: 'card' }, [h('h2', { t: 'Logowanie' }), h('div', { c: 'pad' }, [p.el, h('label', { c: 'chk' }, [w, h('span', null, ['Zapamiętaj tę przeglądarkę i pozwól zmieniać nastawy kotła', h('small', { c: 'mut', style: 'display:block', t: 'Bez zaznaczenia: tylko podgląd, do zamknięcia karty.' })])]), e, b, btn('Nie pamiętam hasła', async () => go('recover'), 'wide')])])];
}
function recoverView() {
  const c = inp('Kod odzyskiwania', { placeholder: 'XXXX-XXXX-XXXX-XXXX-XXXX', maxLength: 24 }), n = pw('Nowe hasło (co najmniej 8 znaków)');
  return [card('Nowe hasło', [h('div', { c: 'pad' }, [h('p', { c: 'mut', t: S.id.recovery ? 'Podaj kod zapisany przy pierwszej konfiguracji.' : 'Ten moduł nie ma ustawionego kodu odzyskiwania. Hasło można wtedy zmienić tylko przez ponowne wgranie firmware kablem.' }), c.el, n.el, btn('Ustaw nowe hasło', async () => { await call('POST', '/api/recover', { code: c.i.value.trim().toUpperCase(), new: n.i.value }); toast('Hasło ustawione. Zaloguj się.'); go('login'); }, 'pri'), btn('Wróć', async () => go('login'))])])];
}
// proba polaczenia: AP modulu dziala dalej, wiec strona sama pokazuje adres z domowej sieci (GET /api/setup)
const SF = { password: 'Sieć odrzuciła hasło Wi‑Fi. Sprawdź je i spróbuj ponownie.', no_network: 'Moduł nie widzi tej sieci. Sprawdź nazwę, zasięg i czy sieć działa w paśmie 2,4 GHz.', no_ip: 'Moduł połączył się z siecią, ale router nie przydzielił adresu IP.', no_link: 'Nie udało się połączyć z tą siecią w 40 s.', save: 'Moduł nie zapisał ustawień. Uruchom go ponownie i spróbuj jeszcze raz.' };
const codeBox = c => c ? [h('p', { t: 'Kod odzyskiwania. Zapisz go teraz, nie zobaczysz go ponownie. Pozwala ustawić nowe hasło, gdy zapomnisz obecnego.' }), h('div', { c: 'code rec', t: c })] : [];
const ipCard = (ip, ssid, c) => card('Moduł jest w Twojej sieci', [h('div', { c: 'pad' }, [h('p', { t: 'Adres IP modułu:' }), h('div', { c: 'code ip', t: ip }), h('p', { t: 'Zapisz ten adres. Połącz telefon lub komputer z siecią ' + (ssid || 'domową') + ' i otwórz:' }), h('p', null, h('a', { style: 'color:var(--acc)', href: 'http://' + ip + '/', t: 'http://' + ip + '/' })), h('p', { c: 'mut', t: 'Działa też http://' + host() + '/. Sieć konfiguracyjna modułu wyłączy się sama po 5 minutach.' }), ...codeBox(c)])]);
async function trySetup(ssid, c, failed) {
  const m = h('p', { role: 'status', t: 'To potrwa do 40 s. Nie zamykaj tej strony, za chwilę pokaże adres IP modułu.' }), app = $('#app');
  app.replaceChildren(card('Łączę z siecią ' + (ssid || 'domową') + '…', [h('div', { c: 'pad' }, [h('progress', { max: 100 }), m, ...codeBox(c)])]));
  for (let t0 = Date.now(), miss = 0; Date.now() - t0 < 330000;) {
    await wait(2000); let j; try { j = await call('GET', '/api/setup', undefined, 4000); } catch (e) { j = null; }
    if (!j) { if (++miss > 2) m.textContent = 'Strona straciła kontakt z modułem. Połącz się ponownie z siecią TeklaPellet-' + S.id.id.slice(-6) + ', a adres pokaże się sam.'; continue; }
    miss = 0; if (j.state === 'ok' && j.ip) return app.replaceChildren(ipCard(j.ip, ssid, c));
    if (j.state === 'failed') return failed(j.reason);
    if (j.state === 'idle') break;
  }
  app.replaceChildren(card('Nie znam adresu modułu', [h('div', { c: 'pad' }, [h('p', { t: 'Strona nie zdążyła odczytać adresu. Połącz się z siecią ' + (ssid || 'domową') + ' i otwórz http://' + host() + '/ albo sprawdź adres w routerze. Jeśli moduł nadal nadaje własną sieć, skonfiguruj go ponownie.' }), ...codeBox(c)])]));
}
function setupView() {
  if (S.sj) { const j = S.sj; S.sj = null; if (j.state === 'ok') return [ipCard(j.ip)]; setTimeout(() => trySetup('', '', () => { shown = ''; render(); }), 0); return []; }   // strona otwarta ponownie w trakcie lub po konfiguracji
  const c = code20(), er = h('div'), p = pw('Hasło modułu (co najmniej 8 znaków)'), p2 = pw('Powtórz hasło'), wf = wifiForm(() => call('GET', '/api/wifi/scan', undefined, 30000));
  return [card('Pierwsza konfiguracja', [h('div', { c: 'pad' }, [h('p', { c: 'mut', t: 'Ustal hasło modułu i wybierz domową sieć Wi‑Fi (2,4 GHz). Po połączeniu zobaczysz tu adres IP modułu.' }), er, ...wf.el, p.el, p2.el, btn('Połącz i zapisz', async () => {
    if (p.i.value.length < 8) throw fail('bad_request'); if (p.i.value !== p2.i.value) throw Object.assign(new Error(), { message: 'hasła się różnią' }); if (!wf.s.value) throw Object.assign(new Error(), { message: 'podaj nazwę sieci' });
    const b = { password: p.i.value, ssid: wf.s.value, wifi_pass: wf.p.value, recovery: c }, form = [...$('#app').childNodes]; await call('POST', '/api/setup', Object.assign({ try: true }, b));
    trySetup(b.ssid, c, r => { er.replaceChildren(h('div', { c: 'ban bad' }, [h('span', { t: SF[r] || SF.no_link })]), h('p', null, btn('Zapisz bez sprawdzania', () => blind(b)))); $('#app').replaceChildren(...form); scrollTo(0, 0); });
  }, 'pri')])])];
}
// siec chwilowo niedostepna (np. konfiguracja przed montazem): zapis i restart bez proby
async function blind(b) {
  await call('POST', '/api/setup', b);
  $('#app').replaceChildren(card('Zapisane', [h('div', { c: 'pad' }, [h('p', { t: 'Moduł uruchamia się ponownie i spróbuje połączyć się z siecią ' + b.ssid + '. Połącz się z nią i otwórz http://' + host() + '/ albo adres z routera. Bez połączenia przez 3 minuty moduł znowu włączy własną sieć.' }), ...codeBox(b.recovery)])]));
}

// ===== szkielet =====
const TT = { menu: 'Menu', alarm: 'Historia alarmów', info: 'Informacje', cfg: 'Konfiguracja', test: 'Test wyjść', stat: 'Statystyki', net: 'Sieć CAN', inet: 'Internet kotła', mod: 'Ustawienia modułu', login: 'PelletCAN', setup: 'PelletCAN', recover: 'PelletCAN', home: '' };
const STATIC = { mod: modView, login: loginView, recover: recoverView, setup: setupView };   // widoki z formularzami
let shown = '';
function go(r) {
  if (!S.id) return; if (S.id.setup_needed || S.sj) r = 'setup'; else if (!tok && r !== 'recover') r = 'login';
  S.route = r; tries = 0; lastRead = 0; shown = ''; $('#app')._s = null; S.sc = null; S.mod.net = null; if (location.hash.slice(1) !== r) history.pushState(null, '', '#' + r); render(); scrollTo(0, 0); loop();
}
addEventListener('popstate', () => go(valid(location.hash.slice(1))));
const valid = r => { const a = r.split('/'); return a[0] === 's' ? SEC[a[1]] ? r : 'home' : a[0] === 'sch' ? D.sched[a[1]] ? r : 'home' : r in TT && !/^(login|setup|recover)$/.test(r) ? r : 'home'; };
function swap(el, kids) { const n = h('div', null, kids), s = n.innerHTML; if (el._s === s) return; const f = [...el.querySelectorAll('button,input,a')].indexOf(document.activeElement); el._s = s; el.replaceChildren(...n.childNodes); if (f >= 0) { const e = el.querySelectorAll('button,input,a')[f]; if (e) e.focus({ preventScroll: true }); } }
function render() {
  if (!S.id) return; const r = S.route.split('/'), lg = /^(login|setup|recover)$/.test(r[0]), lv = level();
  const title = r[0] === 's' ? SEC[r[1]].t : r[0] === 'sch' ? 'Harmonogram' : TT[r[0]] || S.id.name, sub = r[0] === 'sch' ? SEC[r[1]].t : lg ? S.id.name + ' · ' + S.id.fw : S.conn === false ? 'brak połączenia z modułem' : silent() ? 'kocioł nie odpowiada' : r[0] === 'home' ? 'moduł ' + S.id.fw : model();
  swap($('#hd'), [r[0] !== 'home' && !lg && h('button', { c: 'btn back', type: 'button', 'aria-label': 'Wstecz', t: '‹', onclick: () => go(r[0] === 'sch' ? 's/' + r[1] : /^(s|menu|mod)$/.test(r[0]) ? 'home' : 'menu') }), h('h1', null, [title, h('small', { t: sub })]), !lg && h('span', { c: 'dot ' + (S.conn === false || silent() ? 'bad' : S.conn ? 'ok' : ''), title: silent() ? 'kocioł nie odpowiada' : S.conn ? 'połączono' : 'brak połączenia' }), !lg && h('button', { c: 'btn', type: 'button', t: lv ? 'Poziom ' + lv : 'PIN', onclick: pinDlg })]);
  const T = [['home', 'Pulpit'], ['s/kociol', 'Kocioł'], raw('konfiguracja.heating_configuration') >= 1 && ['s/co1', 'CO'], raw('konfiguracja.hot_water_configuration') && ['s/cwu', 'CWU'], ['menu', 'Menu'], ['mod', 'Moduł']].filter(Boolean);
  swap($('#nav'), lg ? [] : T.map(t => h('button', { type: 'button', c: S.route === t[0] ? 'on' : '', 'aria-current': S.route === t[0] ? 'page' : null, t: t[1], onclick: () => go(t[0]) })));
  const app = $('#app');
  if (STATIC[r[0]]) { const k = r[0] + (r[0] === 'mod' ? S.dev + '|' + !!S.info + (S.info || {}).write : ''); if (shown !== k) { shown = k; app._s = null; app.replaceChildren(...STATIC[r[0]]()); } return; }
  shown = '';
  if (app.contains(document.activeElement) && document.activeElement.type === 'range') return;   // trwa przesuwanie suwaka
  const b = []; if (S.conn === false) b.push(h('div', { c: 'ban bad' }, [h('span', { t: 'Brak połączenia z modułem. Widzisz ostatnie znane wartości.' })])); else if (silent()) b.push(h('div', { c: 'ban bad' }, [h('span', { t: 'Kocioł nie odpowiada na magistrali CAN. Widzisz ostatnie znane wartości.' })])); else if (S.conn === null) b.push(h('p', { c: 'mut', t: 'Łączę z modułem…' }));
  swapLive(app, b.concat(V[r[0]](r[1])));
}
function swapLive(app, kids) { kids = kids.filter(Boolean); if (kids.length) swap(app, kids); }
async function start() { S.info = null; S.conn = null; noCan = 0; S.id = await call('GET', '/api/identity'); if (!S.id.setup_needed && tok) S.info = await call('GET', '/api/info'); }
async function boot() {
  const m = location.hash.match(/^#ip=(.+)$/); if (m) { setTok(decodeURIComponent(m[1]), 1); history.replaceState(null, '', location.pathname + location.search); }   // wejscie z nowego adresu IP: token w kotwicy (nie trafia do serwera), od razu usuwany z paska
  try { await start(); } catch (e) { if (!S.id) { $('#app').replaceChildren(h('div', { c: 'ban bad', style: 'margin-top:16px' }, [h('span', { t: errT(e) }), btn('Ponów', boot)])); return; } }
  if (m && tok) try { await call('POST', '/api/net/confirm'); toast('Nowy adres potwierdzony'); } catch (e) { toast('Adres niepotwierdzony. ' + errT(e), 1); }
  if (!tok) try { const j = await call('GET', '/api/setup'); if (j.state === 'trying' || (j.state === 'ok' && j.ip && ![j.ip, host()].includes(location.hostname))) S.sj = j; } catch (e) { }   // tylko w sieci konfiguracyjnej, tuz po konfiguracji
  if (S.id.api !== 2) toast('Nieznana wersja API modułu: ' + S.id.api, 1);
  go(valid(location.hash.slice(1)));
}
boot(); setInterval(loop, 3000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) loop(); });
