#!/usr/bin/env python3
"""G08: pelna relacja PID katalogu (260) <-> rekordy runtime managera (655) <-> semantyka klasy sidecar <-> uzycie w tickach.
Semantyka klasy (rekord+0x24; STATIC, rejestr set 0x08021812): zapis uzytkownika (arg5!=0) dozwolony tylko dla klas 1 i 3 (inaczej kod 9);
zapis systemowy (arg5=0, np. odzyskiwanie ustawien) pomija ten test. Kody zwrotne: 0 OK, 3 klucz 0, 4 brak klucza, 5 wartosc poza zakresem typu,
6 powyzej max, 7 ponizej min (gdy arg6=1), 8 nieznany typ, 9 klasa nie pozwala na zapis uzytkownika.
Wejscia: runtime_param_table_655.csv, catalog260_crosslayer_matrix_v1.csv, pid_readers_writers_v2.csv. Wyjscie: docs/graf_funkcjonalny/pid_catalog_runtime_v2.csv + podsumowanie."""
import csv, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.join(HERE, '..', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data')
G = os.path.join(HERE, '..', '..', 'docs', 'graf_funkcjonalny')
rt = list(csv.DictReader(open(os.path.join(ARCH, 'runtime_param_table_655.csv'))))
cat = {r['pid'].upper().replace('0X', '0x'): r for r in csv.DictReader(open(os.path.join(ARCH, 'catalog260_crosslayer_matrix_v1.csv')))}
use = {r['pid']: r for r in csv.DictReader(open(os.path.join(G, 'pid_readers_writers_v2.csv')))}
MEAN = {'0': 'live (odczyt; zapis uzytkownika zabroniony)', '1': 'command (zapis uzytkownika dozwolony)', '2': 'klasa 2 (zapis uzytkownika zabroniony)', '3': 'setting (zapis uzytkownika dozwolony; provider GET/SET)'}
rows, c = [], collections.Counter()
seen = set()
for r in rt:
    k = r['key']; seen.add(k)
    cc = cat.get(k)
    cls = r['cls']; u = use.get(k)
    rows.append([k, r['name'], r['storage'], r['type_name'], r['min'], r['max'], r['default'], cls, MEAN.get(cls, '?'),
                 'tak' if cls in ('1', '3') else 'nie', 'tak' if cc else 'nie', cc['catalog_idx'] if cc else '', cc['mode'] if cc else '',
                 u['status'] if u else 'NIE_WYSTEPUJE_W_TICKACH'])
    c[('katalog' if cc else 'poza_katalogiem', cls)] += 1
missing = [p for p in cat if p not in seen]
with open(os.path.join(G, 'pid_catalog_runtime_v2.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow('pid,name,storage,type,min,max,default,sidecar_class,class_meaning,user_writable,in_catalog260,catalog_idx,catalog_mode,tick_usage'.split(','))
    w.writerows(rows)
    for p in sorted(missing):
        w.writerow([p, '', '', '', '', '', '', '', 'brak rekordu runtime (tw. in_runtime=0)', '', 'tak', cat[p]['catalog_idx'], cat[p]['mode'], ''])
# spojnosc klasy z katalogiem
bad = [(k, cat[k]['sidecar_class'], r[7]) for r in rows for k in [r[0]] if k in cat and cat[k]['sidecar_class'] != r[7]]
gw = [k for k, x in cat.items() if x['guarded_write'] == 'yes']
pg = [k for k, x in cat.items() if x['provider_get_set'] == 'yes']
cls_of = {r[0]: r[7] for r in rows}
print('rekordy runtime:', len(rows), '| w katalogu:', sum(1 for r in rows if r[10] == 'tak'), '| poza katalogiem:', sum(1 for r in rows if r[10] == 'nie'), '| katalog bez rekordu runtime:', len(missing), sorted(missing))
print('klasa x katalog:', dict(sorted(c.items())))
print('niezgodnosc klasy katalog vs runtime:', len(bad), bad[:5])
print('guarded_write==klasa{1,3}:', all(cls_of.get(k) in ('1', '3') for k in gw), len(gw), '| provider_get_set==klasa3:', all(cls_of.get(k) == '3' for k in pg), len(pg))
