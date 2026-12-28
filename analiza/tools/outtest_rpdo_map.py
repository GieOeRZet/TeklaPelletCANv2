#!/usr/bin/env python3
"""Pomiar mapy wyjsc testowych (22 PID „... test”) -> bity ramek RPDO, na naszym emulatorze UiSession (FW2213TK).
Metoda: rozruch, heartbeat modulow 0x56/0x57 co 500 tikow, baza ramek TX (ostatnia ramka kazdego ID po 6500 tikach), potem dla kazdego
PID testu wartosc 2 (wymus ZAL) przez RX 0x584 (inject_param), 6500 tikow, roznica ramek wzgledem bazy; na koncu test := 0.
Uzycie: python3 -I analiza/tools/outtest_rpdo_map.py [wyjscie.json]   (ok. 11 min; tylko emulator, nic nie idzie do kotla)."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ui_session as U
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BIN = os.path.join(ROOT, 'analiza', 'FW2213TK_kopia.bin')
ROWS = json.load(open(os.path.join(ROOT, 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data', 'ui_model', 'outputs_test.json')))['rows']
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data', 'ui_model', 'outputs_rpdo_map.json')
TICKS = 6500   # najwolniejsze okresowe ramki panelu maja okres 5 s

s = U.UiSession(BIN); s.boot(700)
def run(n):
    for _ in range(n // 500):
        for node in (0x56, 0x57): s.can(0x700 + node, b'\x05')
        s.wait(500)
def snap(n=TICKS):
    s.can2.tx.clear(); run(n); d = {}
    for f in s.can2.tx: d[f['id']] = bytes(f['data'])[:8].hex()
    return d
run(3000); base = snap()
res = {'schema_version': '1.0', 'evidence': 'MEASURED (emulator UiSession, 2026-12-17); wartosc testu = 2 (wymus ZAL); ramki 0x584/0x6xx pominiete (publikacje parametrow i zapytania SDO)', 'base': {hex(k): v for k, v in base.items()}, 'outputs': {}}
for r in ROWS:
    pid = int(r['test_pid'], 16); s.inject_param(pid, 2); d = snap()
    diff = {hex(k): [base.get(k), v] for k, v in d.items() if base.get(k) != v and not (k == 0x584 or 0x600 <= k <= 0x6FF)}
    s.inject_param(pid, 0)
    res['outputs'][r['label']] = {'test_pid': r['test_pid'], 'frames_changed': diff}
    print(r['label'], r['test_pid'], diff, flush=True)
json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
