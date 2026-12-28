#!/usr/bin/env python3
"""Generuje data/presety_modeli.json z tabeli 23 modeli kotlow (preset parametrow dla kodu z rejestru 0x0004), wyciagnietej z binarki FW2213TK:
analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/tabela23_presety_pid.csv (MEASURED, patrz analiza/NewEstyma/KODY_SPECJALNE_I_TABELA23_2026-12-03.md).
Kod modelu = numer zestawu (set_number). Wartosci presetu sa SUROWE (przed skala PID). Uzycie: python3 tools/gen_presety_modeli.py [--check]"""
import csv, json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(R, 'analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/tabela23_presety_pid.csv')
OUT = os.path.join(R, 'data/presety_modeli.json')
models = {}
for r in csv.DictReader(open(SRC, encoding='utf-8')):
    m = models.setdefault(r['set_number'], {'name': r['model'], 'p': {}})
    v = float(r['preset_value']); m['p'][r['pid']] = int(v) if v == int(v) else v
doc = {'schema_version': 1, 'evidence': 'MEASURED (tabela 23 z binarki FW2213TK; kod modelu z rejestru 0x0004 = numer zestawu)', 'models': models}
txt = json.dumps(doc, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + '\n'
if '--check' in sys.argv:
    cur = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    sys.exit(0 if cur == txt else 1)
open(OUT, 'w', encoding='utf-8').write(txt); print(OUT, len(models), 'modeli', len(txt), 'B')
