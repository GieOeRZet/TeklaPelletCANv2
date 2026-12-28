#!/usr/bin/env python3
"""G13-G15: trace konstruktorow schedulera w emulatorze (boot): hook na bazowy konstruktor 0x08024824 (r0=this, r1=odliczanie startowe),
LR = miejsce wywolania w konstruktorze pochodnym. Wynik: docs/graf_funkcjonalny/scheduler_ctor_trace_v2.csv (this -> LR; vptr z migawki).
Tylko emulator."""
import csv, gzip, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ui_session as U
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR
BASE_CTOR = 0x08024824
s = U.UiSession(os.path.join(HERE, '..', 'FW2213TK_kopia.bin'))
rec = []
def hook(uc, a, sz, ud):
    rec.append((uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_LR) & ~1))
s.b.mu.hook_add(UC_HOOK_CODE, hook, begin=BASE_CTOR, end=BASE_CTOR)
s.boot(700)
G = os.path.join(HERE, '..', '..', 'docs', 'graf_funkcjonalny')
ram = gzip.open(os.path.join(HERE, '..', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data', 'ui_model', 'graf', 'ram_after_boot.bin.gz')).read()
vp = lambda a: struct.unpack_from('<I', ram, a - 0x20000000)[0]
inst = {int(r['this_runtime'], 16): r for r in csv.DictReader(open(os.path.join(G, 'scheduler_instances_v2.csv')))}
seen = {}
for this, cd, lr in rec: seen.setdefault(this, (cd, lr))
with open(os.path.join(G, 'scheduler_ctor_trace_v2.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow('this_runtime,initial_countdown,base_ctor_return_lr_runtime,in_scheduler_instances,tick_runtime,evidence'.split(','))
    for this in sorted(seen):
        cd, lr = seen[this]; i = inst.get(this)
        w.writerow(['0x%08X' % this, cd, '0x%08X' % lr, 'tak' if i else 'nie', i['tick_runtime'] if i else '', 'MEASURED_EMULATOR_BOOT_TRACE'])
print('wywolan bazowego konstruktora:', len(rec), 'unikalnych this:', len(seen), '| z listy schedulera:', sum(1 for t in seen if t in inst), 'z 228 | instancje bez sladu:', sum(1 for t in inst if t not in seen))
