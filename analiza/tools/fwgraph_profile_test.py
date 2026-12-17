#!/usr/bin/env python3
"""G11: tablica prawdy 'autokonfiguracji' 0x0802847C (config 0x20021FA0): (0x3500 typ modulu glownego, 0x3502 modul rozszerzen CH, 0x2105 konfiguracja ogrzewania,
0x350B profil) -> flagi 'wlaczony' (bajt +6) obiektow modulow CAN. Wykonanie funkcji w harnessie funkcyjnym emu_startup (jak publish_probe_trace); tylko emulator.
Wyjscie: docs/graf_funkcjonalny/profile_module_enable_v2.csv"""
import csv, itertools, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emu_startup as E
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP
HERE = os.path.dirname(os.path.abspath(__file__))
mu, raw = E.boot(os.path.join(HERE, '..', 'FW2213TK_kopia.bin'))
CFG, FN, SENT = 0x20021FA0, 0x0802847C, 0x08010002
mu.hook_add(UC_HOOK_CODE, lambda uc, a, s, u: uc.emu_stop(), begin=SENT & ~1, end=SENT & ~1)
rd32 = lambda a: struct.unpack('<I', bytes(mu.mem_read(a, 4)))[0]
offs = [0x00, 0x18, 0x20, 0x24, 0x28, 0x2C, 0x30]          # pola wskaznikow od config+0xA4
objs = [rd32(CFG + 0xA4 + o) for o in offs]
names = {}
rows = []
for main, ext, heat, prof in itertools.product((0, 1, 2), (0, 1), (0, 1, 2, 3, 4), (1, 2, 3)):
    for o in objs: mu.mem_write(o + 6, b'\xEE')               # znacznik: bajt nietkniety
    mu.mem_write(CFG + 0xB, bytes([main])); mu.mem_write(CFG + 0xC, bytes([ext])); mu.mem_write(CFG + 0xF, bytes([heat])); mu.mem_write(CFG + 0x18, bytes([prof]))
    mu.reg_write(UC_ARM_REG_R0, CFG); mu.reg_write(UC_ARM_REG_LR, SENT | 1); mu.reg_write(UC_ARM_REG_SP, 0x20011000)
    mu.emu_start(FN | 1, 0, count=2000)
    val = [bytes(mu.mem_read(o + 6, 1))[0] for o in objs]
    rows.append([main, ext, heat, prof] + ['-' if v == 0xEE else v for v in val])
out = os.path.join(HERE, '..', '..', 'docs', 'graf_funkcjonalny', 'profile_module_enable_v2.csv')
with open(out, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['pid_0x3500_main', 'pid_0x3502_ext', 'pid_0x2105_heating', 'pid_0x350B_profile'] + ['obj_%08X' % o for o in objs])
    w.writerows(rows)
print('wiersze:', len(rows), 'obiekty:', [hex(o) for o in objs])
for r in rows[:12]: print(r)
