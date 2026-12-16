#!/usr/bin/env python3
"""Maszyna stanow palnika FW2213TK z dezasemblera (capstone, bez Ghidry): funkcje wejscia do stanow (zapis bajtu stanu +0x11c obiektu sterownika),
stale czasowe/progi i wywolania alarmow w kazdej funkcji. Uzycie: python3 -I analiza/tools/bin_burner_states.py [od] [do]  (domyslnie 0x8052b00 0x8054200).
UWAGA: adresy w bazie PROJEKTU 0x08000000 (= runtime - 0x10000); do nowych analiz uzywac bin_arm_dump.py (runtime)."""
import re, struct, sys, os
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
d = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'FW2213TK_kopia.bin'), 'rb').read()
a0 = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x8052b00; a1 = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x8054200
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS); md.skipdata = True
ins = list(md.disasm(d[a0 - 0x8000000:a1 - 0x8000000], a0))
ent = [i for i, x in enumerate(ins) if x.mnemonic.startswith('push') and 'lr' in x.op_str] + [len(ins)]
RAISE, CLEAR = 0x8015198, 0x8015104
for s, e in zip(ent, ent[1:]):
    blk = ins[s:e]; txt = [f'{x.mnemonic} {x.op_str}' for x in blk]
    if not any('#0x11c' in t for t in txt): continue
    states = []; alarms = []; consts = []
    for j, x in enumerate(blk):
        if x.mnemonic in ('movs', 'mov', 'mov.w') and re.fullmatch(r'r\d, #(0x[0-9a-f]+|\d+)', x.op_str):
            n = int(x.op_str.split('#')[1], 0)
            if any(y.mnemonic.startswith('strb') and y.op_str.startswith(x.op_str.split(',')[0]) and '[r0]' in y.op_str for y in blk[j + 1:j + 3]): states.append(n)
        if x.mnemonic == 'bl' and x.op_str.startswith('#'):
            t = int(x.op_str[1:], 16)
            if t in (RAISE, CLEAR):
                c = next((int(y.op_str.split('#')[1], 0) for y in reversed(blk[max(0, j - 8):j]) if y.mnemonic in ('movs', 'mov', 'mov.w') and y.op_str.startswith('r1, #')), None)
                alarms.append(('raise' if t == RAISE else 'clear', c))
        if x.mnemonic in ('cmp', 'cmp.w') and '#' in x.op_str:
            v = int(x.op_str.split('#')[1], 0)
            if v >= 100: consts.append(v)
        if x.mnemonic in ('movw', 'mov.w') and re.fullmatch(r'r\d, #(0x[0-9a-f]+)', x.op_str):
            v = int(x.op_str.split('#')[1], 0)
            if v >= 0x200: pass
    print(f'{blk[0].address:08x} dl={len(blk):4d} stan<-{states} alarmy={alarms} progi/czasy(cmp>=100)={sorted(set(consts))}')
