#!/usr/bin/env python3
"""Role klas schedulera z odcisku PID (pid_rw_by_class_v2.csv). Odcisk = MEASURED/STATIC (wynik fwgraph.py);
nazwa roli = INFERENCE z nazw PID (reczna tabela ROLE ponizej, tylko dla klas bez etykiety z RE)."""
import csv, collections, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'graf_funkcjonalny')
ROLE = {  # tick_runtime -> rola (INFERENCE z nazw PID)
 '0x0801DBD2': 'wirtualny_odbiornik_energii(0x3004/0x400A)', '0x0801F3DC': 'rejestr_alarmow(0x4010/0x4011/0x404C)',
 '0x08020924': 'czujnik_plomienia(0x2250/0x226A)', '0x080209BE': 'czujnik_temp_kotla(0x2001)',
 '0x08020B10': 'czujnik_spalin(0x2119)', '0x08020BFC': 'czujnik_temp_kotla_2(0x2001)',
 '0x080258D8': 'dmuchawa/wentylator_spalin(0x2254/0x2283/0x228C)', '0x080280FC': 'test/zamykanie_rusztu(0x2279/0x360A)',
 '0x08064010': 'podajniki(0x2251/0x2252/0x2259/0x226D)', '0x0806426C': 'ruch_rusztu(0x2276/0x228B)',
 '0x08069428': 'mieszacz(0x214A..0x216F)', '0x0806967C': 'pompa(0x2277/0x2278/0x2299)',
 '0x08073590': 'zdalny_kociol_kaskady(0x200A..0x200D)', '0x08073D38': 'modul_lambda(0x2123/0x371F)',
 '0x08073ECC': 'przeplywomierz_powietrza(0x371A/0x371E)', '0x0807423C': 'magazyn_paliwa_zewn_monitor(0x3524..0x352A)',
 '0x08075630': 'silnik_magazynu_paliwa(0x3520/0x3521/0x3526)', '0x080756EE': 'magazyn_paliwa_zewn(0x351E/0x3522)',
 '0x08075D50': 'czyszczenie_wymiennika(0x216A/0x2285)', '0x0807DE58': 'zbiornik_paliwa_i_cisza(0x3600/0x3601/0x3508/0x3509)'}
CODE = {  # role odczytane z kodu klasy (STATIC), bez PID w tickach
 '0x0801ECB8': 'czytnik_wejscia_modulu_CAN(prog>=0x7FF -> flaga +6; +7 = brak odczytu)',
 '0x0801ED10': 'wejscie_cyfrowe_z_debounce_modulu_CAN(prog 0x7D0, liczniki +0x12/+0x13)'}
cl = list(csv.DictReader(open(D + '/scheduler_classes_v2.csv')))
by = collections.defaultdict(list)
for r in csv.DictReader(open(D + '/pid_rw_by_class_v2.csv')):
    by[r['vptr_runtime']].append(r)
with open(D + '/scheduler_class_roles_v2.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow('tick_runtime,instances,role,role_evidence,pid_count,pids_first12'.split(','))
    for c in cl:
        rs = by.get(c['vptr_runtime'], [])
        pids = sorted({r['pid'] for r in rs})
        role, ev = c['role_hint'], 'RE_DOC'
        if not role:
            k = c['tick_runtime'].upper().replace('0X', '0x')
            role, ev = (CODE[k], 'STATIC_CODE_READ') if k in CODE else (ROLE.get(k, ''), 'INFERENCE_PID_NAMES')
        if not role:
            role, ev = 'brak_PID_w_tickach(nieokreslona)', 'OPEN'
        w.writerow([c['tick_runtime'], c['instances'], role, ev, len(pids), ' '.join(pids[:12])])
