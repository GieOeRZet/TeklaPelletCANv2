#!/usr/bin/env python3
"""Test regresji bin_arm_dump.py na przypadkach ustalonych recznie z binarki FW2213TK (adresy runtime).
Uzycie: python3 -I analiza/tools/test_bin_arm_dump.py  (kod wyjscia 0 = OK)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'bin_arm_dump.py')
BO = 'r0=0x20020C4C'   # obiekt palnika


def run(*a):
    return subprocess.run([sys.executable, '-I', TOOL, *a], capture_output=True, text=True, check=True).stdout


CASES = [
    # (opis, argumenty, oczekiwany fragment linii)
    ('korekta dmuchawy 0x2273 (BO+0x148 przez r5=BO+0xF0)', ('0x08063F24', '0x08063F6A', '--this', BO), '08063f42  ldrh.w   r1, [r5, #0x58]   ; ~0x2273'),
    ('wynik dmuchawy 0x4007 (BO+0x4E)', ('0x08063F24', '0x08063F6A', '--this', BO), '08063f66  strb.w   r0, [r4, #0x4e]   ; ~0x4007'),
    ('Burning type 0x299F (BO+0x1C4 przez mov.w r0,#0x1c4 + add.w)', ('0x08062B0C', '0x08062BA2', '--this', BO), '08062b7e  ldrb     r0, [r5]   ; ~0x299F'),
    ('Burning type active 0x4008 (BO+0x1C5)', ('0x08062B0C', '0x08062BA2', '--this', BO), '08062b9c  strb     r0, [r5, #1]   ; ~0x4008'),
    ('warunek z bloku IT zachowany', ('0x08062B0C', '0x08062BA2', '--this', BO), '08062b8c  ldrbeq   r2, [r7, #0x1a]'),
    ('alarm_raise nazwany', ('0x08062B0C', '0x08062BA2'), '08062b56  bl       #0x8025198   ; <alarm_raise(kod)>'),
    ('tabela tbb selektora stanow: stan 7', ('0x08063240', '0x08063280', '--this', BO), 'tbb[7] -> 0806327c'),
    ('tabela tbb selektora stanow: stan 5', ('0x08063240', '0x08063280', '--this', BO), 'tbb[5] -> 08063314'),
    ('po tabeli dalej kod z warunkiem IT', ('0x08063240', '0x08063280', '--this', BO), '08063270  ldrbeq.w r0, [r4, #0x1c6]'),
    ('cel tabeli po skoku ogonowym: this odtworzony', ('0x08063240', '0x080633C6', '--this', BO), '0806331a  ldrb     r2, [r1]   ; ~this+0x1c6'),
    ('--project = runtime - 0x10000', ('0x08053F24', '0x08053F2C', '--project'), '08053f28  add.w    r5, r4, #0xf0'),
]


def main():
    bad = 0
    cache = {}
    for desc, args, want in CASES:
        out = cache.setdefault(args, run(*args))
        ok = want in out
        bad += not ok
        print('%s  %s' % ('OK  ' if ok else 'BLAD', desc))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
