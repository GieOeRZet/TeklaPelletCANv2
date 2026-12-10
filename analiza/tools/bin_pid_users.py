#!/usr/bin/env python3
"""Uzycie: python3 -I tools/bin_pid_users.py 0x3D60 [0x2002464C ...] - szuka w binarce FW2213TK miejsc uzywajacych offsetu rekordu PID (baza 0x200208EC + offset) albo adresu RAM:
(a) instrukcja z natychmiastowym operandem == offset (movw/mov.w/add/ldr/str z #offset), (b) slowo w puli literalow == adres RAM, wraz z ldr pc-relative, ktore je laduje.
Wypisuje okolice (disasm +-8 instrukcji). Tylko odczyt pliku. Wynik do analizy recznej (funkcje: binarka_pelna/functions.json)."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bin_common import *
from bin_common import _md
d = load(); targets_imm = set(); targets_word = set()
for a in sys.argv[1:]:
    v = int(a, 0); (targets_word if v >= 0x20000000 else targets_imm).add(v)
code = d[:0x1F0000]; hits = []
# (b) slowa literalowe
for o in range(0, len(code) - 3, 2):
    if u32(code, o) in targets_word: hits.append(("word", o, u32(code, o)))
# (a) przemiatanie liniowe
insns = []; o = 0
while o < len(code) - 4:
    ok = False
    for i in _md.disasm(code[o:o + 4], o + BASE, 1):
        insns.append(i); o += i.size; ok = True
    if not ok: o += 2
idx = {i.address: n for n, i in enumerate(insns)}
for n, i in enumerate(insns):
    m = re.findall(r"#(0x[0-9a-fA-F]+|\d+)", i.op_str)
    if any(int(x, 0) in targets_imm for x in m): hits.append(("imm", i.address - BASE, i))
    if i.mnemonic.startswith("ldr") and "[pc" in i.op_str:   # adres puli = (PC aligned) + imm
        mm = re.search(r"\[pc, #(0x[0-9a-fA-F]+|\d+)\]", i.op_str)
        if mm:
            pool = ((i.address + 4) & ~3) + int(mm.group(1), 0) - BASE
            if 0 <= pool < len(code) - 3 and u32(code, pool) in targets_word: hits.append(("ldrpool", i.address - BASE, i))
print("trafien:", len(hits))
for kind, off, x in hits:
    if kind == "word": print("\n[slowo w puli] RAW %#x RT %#x = %#x" % (off, off + BASE, x)); continue
    n = idx.get(x.address)
    print("\n[%s] RT %#x: %s %s" % (kind, x.address, x.mnemonic, x.op_str))
    for j in range(max(0, n - 6), min(len(insns), n + 9)): print("   %s%#x: %s %s" % ("=>" if j == n else "  ", insns[j].address, insns[j].mnemonic, insns[j].op_str))
