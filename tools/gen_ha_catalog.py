#!/usr/bin/env python3
"""Generuje katalog PID-ow dla integracji Home Assistant (custom_components/pelletcan/catalog.json) z ui/gen/model.min.json i listy 'na zywo' z firmware.
Uzycie: python3 tools/gen_ha_catalog.py   (po zmianie modelu danych)"""
import json, re, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
mm = json.load(open(R / 'ui/gen/model.min.json'))
live_src = (R / 'esp/components/tekla_core/include/tekla/live.hpp').read_text()
live = sorted({int(x, 16) for x in re.findall(r'\{(0x[0-9A-Fa-f]{4}), LK_', live_src)})
out = {}; lists_of = {}
def unit_of(label):
    m = re.search(r'\[([^\]]+)\]\s*$', label.strip()); return m.group(1) if m else None
def clean(label): return re.sub(r'\s*\[[^\]]+\]\s*$', '', label).strip()
for key, rows in mm['lists'].items():
    cls = key.split('|')[1] if '|' in key else key
    inst = int(key.split('|')[0], 16) if cls == 'OGRZEWANIE' else 0   # obwody CO1..CO4: rejestry instancji sa kolejne (baza + n - 1); model ma te same PID-y list dla wszystkich obwodow
    for r in rows:
        pid = r.get('pid')
        if not pid: continue
        if (r.get('label_en') or '').startswith('CH circuit name part'): continue   # nazwa obwodu = tekst w 3 x u32 (edytor w kartach), nie liczba: encja number pokazywalaby bzdure i pozwalala ja zapisac
        pid = '0x%04X' % (int(pid, 16) + (inst - 1 if inst > 1 else 0)); lab = r.get('label_pl') or ''
        # wiersz bez etykiety PL (np. 0x299D): nazwa z tabeli panelu, nie numer rejestru
        if pid not in out or r.get('level_min', 0) < out[pid]['level_min']:
            out[pid] = {'pid': pid, 'name': (('Ogrzewanie %d: ' % inst) if inst else '') + (clean(lab) or (mm['pids'].get(pid) or [''])[0].strip() or pid), 'unit': unit_of(lab), 'level_min': r.get('level_min', 0), 'live': False, 'list': key.split('|')[1] if '|' in key else key}
        lists_of.setdefault(pid, set()).add(key)
        scale = float((mm['pids'].get(pid) or [0] * 6)[5] or 1); k = r.get('kind')
        if k in ('number', 'enum', 'switch') and r.get('min') is not None and r.get('max') is not None:
            e = out[pid]; e['kind'] = k; e['scale'] = scale
            e['min'] = round(r['min'] * scale, 3); e['max'] = round(r['max'] * scale, 3); e['step'] = round((r.get('step') or 1) * scale, 3)
            if r.get('options'): e['options'] = r['options']
            elif k == 'switch' and r.get('options_dialog') and len(r['options_dialog']) >= 3: e['options'] = {'0': r['options_dialog'][1].strip(), '1': r['options_dialog'][2].strip()}
KNOWN = {0x2001: ('Temperatura kotła', '°C'), 0x2110: ('Temperatura CWU', '°C'), 0x2112: ('Bufor góra', '°C'), 0x2113: ('Bufor dół', '°C'), 0x215F: ('Temperatura zewnętrzna', '°C'), 0x2007: ('Stan palnika', None), 0x3601: ('Paliwo w zasobniku', 'kg')}   # tylko pewne nazwy; reszta wg tabeli panelu (EN)
for p in live:
    pid = '0x%04X' % p; e = out.setdefault(pid, {'pid': pid, 'name': (mm['pids'].get(pid) or [pid])[0], 'unit': None, 'level_min': 0, 'live': True, 'list': None}); e['live'] = True
    if p in KNOWN: e['name'], e['unit'] = KNOWN[p][0], KNOWN[p][1] or e.get('unit')
for pid, ks in lists_of.items():   # PID wystepujacy w kilku listach (instancje obwodow) jest dwuznaczny -> bez encji zapisu
    if len(ks) > 1 and 'kind' in out[pid]:
        out[pid]['write'] = False
for e in out.values():
    # zapis tylko dla PID-ow zapisywalnych wg modelu (setting/command); liczniki statystyk i inne PID-y 'live' z kind=number na listach panelu daja czujnik, nie encje number (zapis i tak odrzucilby modul: not_writable)
    if (mm['pids'].get(e['pid']) or [0, 0, 'live'])[2] not in ('setting', 'command'): e['write'] = False
    e.setdefault('write', 'kind' in e)
for pid in ('0x3613', '0x3614', '0x3615', '0x3616'):   # sredni tlen: modul oddaje surowa liczbe, panel pokazuje /10 (list_scales.json 0x11, MEASURED; to samo co DISPLAY_FACTOR w kartach i Androidzie)
    out[pid]['factor'] = 0.1
cat = sorted(out.values(), key=lambda e: e['pid'])
dst = R / 'custom_components/pelletcan/catalog.json'; dst.parent.mkdir(parents=True, exist_ok=True)
json.dump({'note': 'Generowane przez tools/gen_ha_catalog.py; nazwy wg list panelu (PL).', 'pids': cat}, open(dst, 'w'), ensure_ascii=False, indent=0, separators=(',', ':'))
print(len(cat), 'PID-ow ->', dst)
# kody alarmow -> tekst panelu (PL) dla encji alarmu w integracji HA
am = json.load(open(R / 'data/device_model.json', encoding='utf-8'))['alarms']['codes']
json.dump({k: v['panel_text_pl'] for k, v in am.items()}, open(R / 'custom_components/pelletcan/alarm_codes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
