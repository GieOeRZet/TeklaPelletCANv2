#!/usr/bin/env python3
"""DEV (audyt classic): porownuje wiersze list NASTAW/KONFIGURACJI/STATYSTYK rysowane przez karte (audit_dump.js -> JSON) z danymi RE (analiza/.../ui_model):
liczba wierszy na poziom PIN 0-3 (menu_tree.lists_by_level), etykieta (list_labels_pl / list_dialogs), rodzaj edytora (list_dialogs: slider/radio/nie_otwarto), zakres min/max (okno liczby), skala i miejsca dziesietne (list_scales), opcje wyboru (list_dialogs radio),
kolejnosc (idx) i instancje CO1-4 (PID = baza + n - 1). Uzycie: python3 audit_lists.py card_lists.json   (wypisuje rozbieznosci)"""
import json, os, sys, re
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data', 'ui_model')
J = lambda f: json.load(open(os.path.join(D, f), encoding='utf-8'))
card = json.load(open(sys.argv[1])); LS, LD, SC, LB, MT, EN = J('lists.json')['lists'], J('list_dialogs.json')['lists'], J('list_scales.json')['lists'], J('list_labels_pl.json')['lists'], J('menu_tree.json')['lists_by_level'], J('enum_labels.json')['lists']
problems = []
LABEL_MEAS = {'0x404E': 'Wyczyść alarmy'}   # MEASURED w emulatorze L2 (zrzuty listy Konfiguracja): model ma tu bledna etykiete 'Dmuchawa z HALL' (nalezy do 0x299D)
CHART = {('0x00', 3), ('0x0A', 5)}        # wiersze-wykresy (ikona bm 55, bez edytora): karta rysuje je jako chart (bez PID)
def P(*a): problems.append(' '.join(str(x) for x in a))
num = lambda s: float(str(s).replace(',', '.').strip())
for key in LS:
    h = key.split('|')[0]; rows = LS[key]; inst = int(h, 16) - 1 if 'OGRZEWANIE' in key else 0
    # 1. liczba wierszy wg poziomu
    for lv in '0123':
        want = MT[h]['counts_by_level'][lv] if h in MT else None; c = card[lv].get(key) or card[lv].get('0x01|OGRZEWANIE|inst1'); got = len(c['cap']['rows']) if c and c['cap'] and 'rows' in c['cap'] else None
        if want is not None and got != want: P('LICZBA', key, 'L' + lv, 'RE', want, 'karta', got)
    c3 = card['3'][key]['cap']
    if not c3 or 'rows' not in c3: P('BRAK danych karty', key); continue
    byp = {r['pid']: r for r in c3['rows']}
    for i, r in enumerate(rows):
        if (h, i) in CHART:
            if not any(x.get('chart') for x in c3['rows']): P('BRAK wiersza-wykresu', key, i)
            continue
        if not r.get('pid'): P('OPEN wiersz bez PID (nie rysowany)', key, i, r.get('panel_key'), r.get('kind')); continue
        pid = '0x%04X' % (int(r['pid'], 16) + inst); cr = byp.get(pid)
        if cr is None: P('BRAK WIERSZA', key, i, r['pid'], r['name_en']); continue
        d = LD.get(h, {}).get(str(i)) or {}; s = next((x for x in SC.get(h, {}).get('rows', []) if x['idx'] == i), {}); lb = (LB.get(h, {}).get('rows', {}).get(str(i)) or {})
        if r['level_min'] != cr['level']: P('POZIOM', key, i, pid, 'RE', r['level_min'], 'karta', cr['level'])
        if d.get('kind') == 'slider' and d.get('texts') and len(d['texts']) >= 4:
            try:
                lo, hi = num(d['texts'][2]), num(d['texts'][3])
                if abs(lo - cr['min']) > 1e-6 or abs(hi - cr['max']) > 1e-6: P('ZAKRES', key, i, pid, cr['label'], 'okno panelu', lo, hi, 'karta', cr['min'], cr['max'])
            except ValueError: pass
        if d.get('kind') == 'radio' and (cr['opts'] is None): P('RADIO bez opcji', key, i, pid, cr['label'])
        if d.get('kind') == 'slider' and cr['opts']: P('SLIDER ale karta ma opcje', key, i, pid)
        if d.get('kind') == 'radio' and d.get('texts') and cr['opts']:
            want = d['texts'][1:]; got = [cr['opts'][k] for k in sorted(cr['opts'], key=int)]
            if want != got: P('OPCJE', key, i, pid, cr['label'], 'panel', want, 'karta', got)
        if d.get('kind') == 'nie_otwarto' and r['kind'] == 'switch' and cr['kind'] != 'switch': P('PRZELACZNIK?', key, i, pid, cr['label'], cr['kind'])
        if s.get('scale') and abs(s['scale'] - cr['sc']) > 1e-9 and r['kind'] == 'number': P('SKALA', key, i, pid, cr['label'], 'RE', s['scale'], 'karta', cr['sc'])
        lab = LABEL_MEAS.get(r['pid']) or d.get('label') or lb.get('label_pl')
        if lab and lab.strip() != cr['label'].strip(): P('ETYKIETA', key, i, pid, 'RE', repr(lab), 'karta', repr(cr['label']))
        if cr['pid'] != pid: P('PID', key, i)
print('\n'.join(problems)); print('rozbieznosci:', len(problems))
