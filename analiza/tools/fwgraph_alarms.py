#!/usr/bin/env python3
"""G09: pelny katalog producentow alarmow: wszystkie wywolania alarm_raise/clear/active/unconfirmed (0x08025198/0x08025104/0x0802516C/0x08025134)
w calej binarce (kazda funkcja z katalogu jako korzen, analiza w dol do 2 poziomow; miejsce wywolania = adres instrukcji bl, funkcja = zawierajaca),
z kodem alarmu (r1 stala, gdy rozstrzygalna), funkcja, adresem instrukcji i podsystemem z functions.json.
Wyjscie: docs/graf_funkcjonalny/alarm_producers_v2.csv."""
import csv, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fwgraph as g
F = g.FW(); A = g.Analyzer(F)
fj = {int(f['addr'], 16): f for f in json.load(open(os.path.join(g.ARCH, 'binarka_pelna', 'functions.json')))['functions']}
API = {0x08025198: 'raise', 0x08025104: 'clear', 0x0802516C: 'active', 0x08025134: 'unconfirmed'}
rows = set()
for f in sorted(fj):
    A.memo.clear(); A.busy.clear()
    # tylko wywolania bezposrednie: ograniczamy glebokosc analizy do 0 (callee nie sa analizowane glebiej niz poziom 0)
    saved = g.MAXDEPTH; g.MAXDEPTH = 2
    ev = A.analyze(f, (None, None, None, None), 0)
    g.MAXDEPTH = saved
    for e in ev:
        if e[0] == 'C' and e[1] in API:
            code = e[2][1]
            rows.add((API[e[1]], '' if code is None else '0x%04X' % (code & 0xFFFF), hex(e[3]), hex(e[4]), fj.get(e[4], {}).get('subsystem', '')))
# scalenie z wczesniejszym skanem liniowym (analiza_archiwum/.../alarm_raise_clear_sites.csv, tool bin_alarm_sites.py): ten sam zbior wywolan, inne ograniczenia
old = {}
for r in csv.DictReader(open(os.path.join(g.ARCH, 'data', 'alarm_raise_clear_sites.csv'))):
    old.setdefault((r['kind'], int(r['site_runtime'], 16)), set()).add(r['alarm_code'])
new = {}
for api, code, site, fn, sub in sorted(rows):
    new.setdefault((api, int(site, 16)), []).append((code, fn, sub))
fsorted = sorted(fj)
import bisect
def fn_of(a): return fsorted[bisect.bisect_right(fsorted, a) - 1]
FORMULA = {  # kody liczone z indeksu/wezla (odczytane z kodu, doc 38)
    0x0801DEF4: '116+(node-0x78), node 0x78..0x7F -> 116..123', 0x0801E9D0: '100+(node-0x40) dla 0x40..0x47 -> 100..107; node 0x56 -> 110',
    0x0806E8EE: '24+idx obiegu CO (idx 0..3) -> 24..27', 0x0806E928: '20+idx -> 20..23', 0x0806E9A6: '251+idx -> 251..254', 0x0806E9F4: '80+idx -> 80..83'}
merged = []
for key in sorted(set(old) | set(new)):
    api, site = key
    cn = sorted({c for c, _, _ in new.get(key, [])} - {''}); co = sorted(old.get(key, set()) - {''}, key=lambda x: int(x))
    f = fn_of(site) if key not in new else min(int(x[1], 16) for x in new[key])
    src = 'oba' if key in new and key in old else ('fwgraph' if key in new else 'skan_liniowy')
    code_new = ','.join(str(int(x, 16)) for x in cn); code_old = ','.join(co)
    status = 'ZBIEG_SCIEZEK(kody=suma)' if code_new and code_old and code_new != code_old else 'zgodne' if code_new and code_old and code_new == code_old else ('dynamiczny_kod' if not code_new and not code_old else ('tylko_jedno_zrodlo' if (code_new == '') != (code_old == '') else '?'))
    merged.append([api, site and '0x%08X' % site, hex(f), fj.get(f, {}).get('subsystem', ''), code_new, code_old, src, status, FORMULA.get(site, '') if api == 'raise' else ''])
out = os.path.join(g.HERE, '..', '..', 'docs', 'graf_funkcjonalny', 'alarm_producers_v2.csv')
with open(out, 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow('api,call_site_runtime,function_runtime,function_subsystem,code_fwgraph,code_linear_scan,source,status,code_formula'.split(','))
    w.writerows(merged)
allraise = {c for r in merged if r[0] == 'raise' for c in (r[4].split(',') + r[5].split(',')) if c}
print('wywolania wg api:', dict(collections.Counter(r[0] for r in merged)), '| status:', dict(collections.Counter(r[7] for r in merged if r[0] == 'raise')), '| rozne kody raise (suma zrodel):', len(allraise), sorted(map(int, allraise)))
