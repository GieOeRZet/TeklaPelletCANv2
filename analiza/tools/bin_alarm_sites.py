#!/usr/bin/env python3
"""Miejsca wywolan raise/clear alarmow w binarce FW2213TK - z samego dezasemblera (capstone, Thumb-2), bez Ghidry.
FUN_08015198 = zglos alarm, FUN_08015104 = skasuj alarm (adresy kodu; w CSV 'site_runtime' = adres + 0x10000).
Dla kazdego `bl` na te funkcje szuka w poprzednich instrukcjach stalej wpisanej do r1 (kod alarmu: movs/mov.w r1,#k).
Uzycie: python3 analiza/tools/bin_alarm_sites.py [--json wynik.json]"""
import sys, json
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
BIN = __file__.rsplit('/analiza/tools/', 1)[0] + '/analiza/FW2213TK_kopia.bin'
RAISE, CLEAR = 0x8015198, 0x8015104
CODE_END = 0x80a6100
d = open(BIN, 'rb').read()
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS); md.skipdata = True
ins = list(md.disasm(d[:CODE_END - 0x8000000], 0x8000000))
res = []
for n, i in enumerate(ins):
    if i.mnemonic == 'bl' and i.op_str.startswith('#'):
        t = int(i.op_str[1:], 16)
        if t in (RAISE, CLEAR):
            code = None
            for j in range(n - 1, max(n - 12, 0), -1):
                p = ins[j]
                if p.mnemonic in ('movs', 'mov', 'mov.w', 'movw') and p.op_str.startswith('r1, #'):
                    code = int(p.op_str.split('#')[1], 0); break
                if p.mnemonic in ('bl', 'blx', 'b', 'pop'): break
            res.append({'site': hex(i.address), 'kind': 'raise' if t == RAISE else 'clear', 'code': code})
if '--json' in sys.argv:
    json.dump(res, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
by = {}
for r in res: by.setdefault(r['code'], []).append((r['kind'], r['site']))
print(len(res), 'wywolan raise/clear;', len(by), 'roznych kodow (None = kod nie jest stala w pobliskich instrukcjach)')
for c in sorted(by, key=lambda x: (x is None, x)): print(c, by[c][:6])
