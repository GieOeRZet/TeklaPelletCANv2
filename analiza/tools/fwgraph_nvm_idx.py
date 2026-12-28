#!/usr/bin/env python3
"""NVM: tablica PID -> indeks providera (idx) -> klucze flash (2*idx, 2*idx+1). Hook na provider GET 0x0801DB30 w emulatorze (boot): r1 = idx, r2 = wskaznik na storage parametru
(mapowany na PID przez runtime_param_table_655.csv). Tylko emulator. Wyjscie: docs/graf_funkcjonalny/nvm_pid_idx_v2.csv"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ui_session as U
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
ARCH = os.path.join(HERE, '..', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data')
pid = {}
for r in csv.DictReader(open(os.path.join(ARCH, 'runtime_param_table_655.csv'))):
    pid[int(r['key'], 16)] = r
s = U.UiSession(os.path.join(HERE, '..', 'FW2213TK_kopia.bin'))
calls = {}
def h(kind):
    def f(uc, a, sz, ud):
        k = (kind, uc.reg_read(UC_ARM_REG_R1)); calls[k] = calls.get(k, 0) + 1
    return f
s.b.mu.hook_add(UC_HOOK_CODE, h('GET'), begin=0x0801DB30, end=0x0801DB30)
s.b.mu.hook_add(UC_HOOK_CODE, h('SET'), begin=0x0801DB78, end=0x0801DB78)
s.boot(1500)
rows = []
for (k, idx), n in sorted(calls.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    r = pid.get(idx)
    rows.append([k, '0x%04X' % idx, r['name'] if r else '', 'tak' if r else 'nie', '0x%04X' % ((2 * idx) & 0xFFFF), '0x%04X' % ((2 * idx + 1) & 0xFFFF), n])
out = os.path.join(HERE, '..', '..', 'docs', 'graf_funkcjonalny', 'nvm_pid_idx_v2.csv')
with open(out, 'w', newline='') as f:
    w = csv.writer(f); w.writerow('call,r1_idx,pid_name,r1_is_runtime_key,flash_key_low,flash_key_high,count'.split(',')); w.writerows(rows)
g = {r[1] for r in rows if r[0] == 'GET'}; st_ = {r[1] for r in rows if r[0] == 'SET'}
print('wywolania:', len(rows), '| GET unikalnych idx:', len(g), '| SET:', len(st_), '| idx bedace kluczem runtime:', sum(1 for r in rows if r[3] == 'tak'), 'z', len(rows))
print([r[:4] for r in rows if r[3] == 'nie'][:8])
