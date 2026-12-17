#!/usr/bin/env python3
"""Niezalezny weryfikator PRAWDZIWOSCI grafu funkcjonalnego wzgledem binarki (uzupelnia validate_functional_graph.py, ktory sprawdza tylko spojnosc).

Sprawdza (stdlib; granice instrukcji tylko gdy jest capstone):
  1. scheduler_objects_v1.csv: dla kazdego wiersza wskaznik slot0 w tablicy vtable (pod vptr, odczyt z binarki) == slot0(PROJECT)+0x10000+1;
     konstruktor i slot0 (PROJECT +0x10000) sa poczatkami funkcji z functions.json; baza adresow w wierszu jest jednolita (PROJECT).
  2. functional_graph_v2.json: pola *_project musza byc poczatkami funkcji po dodaniu 0x10000 (a nie runtime); pola *_runtime bez dodawania.
  3. PID w krawedziach istnieja w tablicy 655 PID; gdy podano jedno PID i jedno RAM - RAM == storage z tablicy.
  4. (capstone) kazdy firmware_address jest granica instrukcji w przynajmniej jednej bazie; liczba adresow jednoznacznych jest raportowana
     (adres wazny w obu bazach nie pozwala odtworzyc bazy - ostrzezenie, nie blad).
Kod wyjscia 1 przy bledzie. Uzycie: python3 -I analiza/tools/verify_functional_graph.py"""
import bisect
import csv
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
G = ROOT / 'docs' / 'graf_funkcjonalny'
ARCH = ROOT / 'analiza' / 'analiza_archiwum' / 'FW2213TK-2026-11-22'
BIN = ROOT / 'analiza' / 'FW2213TK_kopia.bin'
BASE = 0x08010000
CODE_END = BASE + 0xA6000
errors, warnings = [], []


def err(m): errors.append(m)
def warn(m): warnings.append(m)


def main():
    data = BIN.read_bytes()
    funcs = json.loads((ARCH / 'binarka_pelna' / 'functions.json').read_text(encoding='utf-8'))['functions']
    starts = sorted(int(x['addr'], 16) for x in funcs)
    start_set = set(starts)
    table = {}
    for row in csv.DictReader((ARCH / 'data' / 'runtime_param_table_655.csv').open(encoding='utf-8')):
        table[row['key'].upper()] = row['storage'].upper()

    def u32(addr):
        return struct.unpack_from('<I', data, addr - BASE)[0]

    # 1. inwentarz schedulera
    rows = list(csv.DictReader((G / 'scheduler_objects_v1.csv').open(encoding='utf-8-sig')))
    for r in rows:
        oid = r['object_id']
        ctor, vptr, slot0 = (int(r[k], 16) for k in ('constructor', 'vptr', 'slot0'))
        for name, a in (('constructor', ctor), ('slot0', slot0)):
            if (a + 0x10000) not in start_set:
                err(f'{oid}: {name} {a:#010x} (PROJECT) +0x10000 nie jest poczatkiem funkcji (zla baza?)')
        if not (BASE <= vptr < BASE + len(data) - 3):
            err(f'{oid}: vptr {vptr:#010x} poza obrazem'); continue
        raw = u32(vptr)
        if raw != slot0 + 0x10000 + 1:
            err(f'{oid}: slot0 z binarki pod vptr {vptr:#010x} = {raw:#010x}, a wiersz daje {slot0 + 0x10001:#010x}')

    # 2/3. wezly i krawedzie
    g = json.loads((G / 'functional_graph_v2.json').read_text(encoding='utf-8'))
    for n in g['nodes']:
        for k, v in n.items():
            if not isinstance(v, str) or not re.fullmatch(r'0x08[0-9A-Fa-f]{6}', v):
                continue
            a = int(v, 16) & ~1
            if k.endswith('_project') and (a + 0x10000) not in start_set and k not in ('constructor_cluster_project',):
                if a in start_set:
                    err(f'wezel {n["id"]}.{k}={v}: to adres RUNTIME oznaczony jako project')
            if k.endswith('_runtime') and a not in start_set and (a + 0x10000) in start_set:
                err(f'wezel {n["id"]}.{k}={v}: to adres PROJECT oznaczony jako runtime')
    pidre = re.compile(r'0x[0-9A-Fa-f]{4}')
    for e in g['edges']:
        pids = pidre.findall(e.get('pid') or '')
        for p in pids:
            if ('0X' + p[2:].upper()) not in table:
                err(f'krawedz {e["from"]}->{e["to"]}: PID {p} nie istnieje w tablicy 655')
        if len(pids) == 1 and e.get('ram') and ',' not in e['ram']:
            st = table.get('0X' + pids[0][2:].upper())
            if st and st != e['ram'].upper().replace('0X', '0X'):
                err(f'krawedz {e["from"]}->{e["to"]}: RAM {e["ram"]} != storage {st} PID {pids[0]}')

    # 4. granice instrukcji (opcjonalnie)
    try:
        from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
        md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        md.skipdata = True
        cache = {}

        def is_insn(a):
            a &= ~1
            if not (BASE <= a < CODE_END):
                return False
            i = bisect.bisect_right(starts, a) - 1
            if i < 0:
                return False
            fs = starts[i]
            if fs not in cache:
                end = min(starts[i + 1] if i + 1 < len(starts) else fs + 0x800, fs + 0x1200)
                cache[fs] = {x.address for x in md.disasm(data[fs - BASE:end - BASE], fs)}
            return a in cache[fs]
        amb = unique = 0
        for e in g['edges']:
            for m in re.findall(r'0x08[0-9A-Fa-f]{6}', e.get('firmware_address') or ''):
                a = int(m, 16)
                r, p = is_insn(a), is_insn(a + 0x10000)
                if not (r or p):
                    err(f'krawedz {e["from"]}->{e["to"]}: firmware_address {m} nie jest granica instrukcji w zadnej bazie')
                elif r and p:
                    amb += 1
                else:
                    unique += 1
        if amb:
            warn(f'{amb} adresow firmware_address jest poprawna instrukcja w OBU bazach (jednoznacznych: {unique}) — pole nie niesie informacji o bazie; zalecane `address_base` albo ujednolicenie do runtime')
    except ImportError:
        warn('brak capstone: pominieto sprawdzanie granic instrukcji')

    for w in warnings:
        print('OSTRZEZENIE:', w)
    if errors:
        for e in errors:
            print('BLAD:', e, file=sys.stderr)
        sys.exit(1)
    print(f'OK: {len(rows)} obiektow schedulera zgodnych z vtable w binarce; wezly/krawedzie zweryfikowane wzgledem tablicy PID i funkcji')


if __name__ == '__main__':
    main()
