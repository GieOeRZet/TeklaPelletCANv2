#!/usr/bin/env python3
"""Inwentarz obiektow schedulera z migawki RAM (MEASURED, emulator) -> CSV w docs/graf_funkcjonalny/.
Wejscie: ram_after_boot.bin.gz (fwgraph_snapshot.py) + FW2213TK_kopia.bin. Bazy: RUNTIME=0x08010000, PROJECT=RUNTIME-0x10000."""
import gzip, struct, csv, collections, os
R = os.path.dirname(os.path.abspath(__file__)) + '/..'
SNAP = R + '/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/graf/ram_after_boot.bin.gz'
BIN = R + '/FW2213TK_kopia.bin'
OUT = R + '/../docs/graf_funkcjonalny/'
RAM0 = 0x20000000; FB = 0x08010000
ram = gzip.open(SNAP).read(); fw = open(BIN, 'rb').read()
rd = lambda a: struct.unpack_from('<I', ram, a - RAM0)[0]
fr = lambda a: struct.unpack_from('<I', fw, a - FB)[0]
sched = rd(0x200246E8); vec = sched + 8 if False else 0x200246F0
beg, end = rd(0x200246F4), rd(0x200246F8)
KNOWN = {0x20020C4C:'palnik', 0x20020ED4:'kociol', 0x20020FEC:'regulator_mocy', 0x20022148:'CWU', 0x20022090:'bufor',
 0x200221E0:'solar', 0x2002435C:'kaskada', 0x20024630:'temp_zewn', 0x20022300:'paliwo', 0x20008D84:'menedzer_parametrow',
 0x20008D1C:'RTC', 0x2002466C:'poller_CAN', 0x20021E90:'menedzer_alarmow', 0x20021FA0:'konfiguracja'}
for i, a in enumerate((0x200208EC,)): KNOWN[a] = 'CO1'
objs = []
for i in range((end - beg) // 4):
    o = rd(beg + 4 * i); vp = rd(o); objs.append((i, o, vp, fr(vp), rd(o + 4) & 0xFF if False else struct.unpack_from('<B', ram, o + 4 - RAM0)[0], struct.unpack_from('<B', ram, o + 5 - RAM0)[0]))
cls = collections.defaultdict(list)
for x in objs: cls[x[2]].append(x)
names = {}
for vp, l in cls.items():
    k = [KNOWN[x[1]] for x in l if x[1] in KNOWN]
    names[vp] = k[0] if k else ''
with open(OUT + 'scheduler_instances_v2.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow('idx,this_runtime,vptr_runtime,tick_runtime,tick_project,reload,countdown_snapshot,class_instances,known_role,evidence'.split(','))
    for i, o, vp, t, rl, cd in objs:
        w.writerow([i, '0x%08X' % o, '0x%08X' % vp, '0x%08X' % (t & ~1), '0x%08X' % ((t & ~1) - 0x10000), rl, cd, len(cls[vp]), KNOWN.get(o, ''), 'MEASURED_EMULATOR_RAM_SNAPSHOT'])
with open(OUT + 'scheduler_classes_v2.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow('vptr_runtime,tick_runtime,tick_project,instances,first_this,role_hint,evidence'.split(','))
    for vp, l in sorted(cls.items(), key=lambda kv: fr(kv[0])):
        t = fr(vp) & ~1
        w.writerow(['0x%08X' % vp, '0x%08X' % t, '0x%08X' % (t - 0x10000), len(l), '0x%08X' % l[0][1], names[vp], 'MEASURED_EMULATOR_RAM_SNAPSHOT'])
print(len(objs), 'obiektow', len(cls), 'klas', 'reload!=1:', sum(1 for x in objs if x[4] != 1))
