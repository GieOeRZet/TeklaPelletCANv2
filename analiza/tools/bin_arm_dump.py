#!/usr/bin/env python3
"""Dezasembler Thumb-2 (capstone) z rozwiazaniem literalow pc-relative.

Uzycie:
  python3 -I bin_arm_dump.py <od> <do> [sciezka_do_FW2213TK_kopia.bin]

Adresy: baza wyswietlania 0x08000000, czyli adres = offset w pliku + 0x08000000
(adres w pamieci urzadzenia = offset w pliku + 0x08010000, czyli adres tutaj + 0x10000).
Domyslny plik: ../FW2213TK_kopia.bin obok katalogu tools. NIE nazywac pliku dis.py (koliduje z modulem standardowym).
Wymaga: pip install capstone"""
import os
import struct
import sys

from capstone import CS_ARCH_ARM, CS_MODE_MCLASS, CS_MODE_THUMB, Cs

BASE = 0x08000000


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    lo, hi = int(sys.argv[1], 0), int(sys.argv[2], 0)
    path = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'FW2213TK_kopia.bin')
    data = open(path, 'rb').read()
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
    md.detail = True
    for i in md.disasm(data[lo - BASE:hi - BASE], lo):
        extra = ''
        if i.mnemonic.startswith('ldr') and 'pc' in i.op_str and '#' in i.op_str:
            imm = int(i.op_str.split('#')[1].rstrip(']'), 0)
            addr = ((i.address + 4) & ~3) + imm - BASE
            extra = '   ; =0x%x' % struct.unpack('<I', data[addr:addr + 4])[0]
        print('%08x  %-7s %s%s' % (i.address, i.mnemonic, i.op_str, extra))


if __name__ == '__main__':
    main()
