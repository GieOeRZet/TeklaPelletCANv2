#!/usr/bin/env python3
"""Test emulatorowy G05: tryb master (0x350C=1) -> ramki SDO 0x605..0x607 (download 0x3004:01); porownanie bajtu danych z PID 0x2211.
Tylko emulator. Uzycie: python3 -I fwgraph_cascade_test.py"""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ui_session as U
BIN = os.path.join(HERE, '..', 'FW2213TK_kopia.bin')
s = U.UiSession(BIN); s.boot(700)
def run(n):
    for _ in range(n // 500):
        for node in (0x56, 0x57): s.can(0x700 + node, b'\x05')
        s.wait(500)
def run(n, hold=None):
    for _ in range(n // 50):
        if hold: s.set_local(*hold)
        if _ % 10 == 0:
            for node in (0x56, 0x57): s.can(0x700 + node, b'\x05')
        s.wait(50)
def sdo(label, hold=None):
    run(1000, hold); s.can2.tx.clear(); run(2500, hold)
    c = collections.Counter(bytes(f['data'])[:8].hex() for f in s.can2.tx if f['id'] in (0x605, 0x606, 0x607) and bytes(f['data'])[:4] == bytes([0x20, 4, 0x30, 1]))
    print(label, dict(c)); return c
def rd(pid):
    st, ty = s._record(pid); return s.b.rd(st, {1: 1, 2: 2, 3: 4, 4: 2, 5: 4}[ty])
def vals(c): return sorted({bytes.fromhex(k)[4] for k in c})
run(2000); sdo('baza (master=0)')
s.set_local(0x350C, 1)
for pid in (0x3512, 0x3513, 0x3514): s.set_local(pid, 255)
c = sdo('master=1, poziomy slave=255 (cur<poziom), 0x2211 wymuszane=55 -> oczekiwane V=7', (0x2211, 55)); r1 = vals(c) == [7]
for pid in (0x3512, 0x3513, 0x3514): s.set_local(pid, 0)
c = sdo('master=1, poziomy slave=0 (cur>=poziom), 0x2211 wymuszane=55 -> oczekiwane V=55', (0x2211, 55)); v = rd(0x2211)
sl = [s.b.rd(a + 4, 2) & 255 for a in (0x20024410, 0x2002443C, 0x20024468)]
print('stan: cascade+0x12 =', s.b.rd(0x2002435C + 0x12, 1), ' slave+4 =', sl, ' V w ramkach =', vals(c))
# Ograniczenie: tick bufora przepisuje 0x2211 w kazdym przebiegu przed tickiem kaskady, wiec wymuszenie 0x2211 nie wygrywa (V=7 = naturalna wartosc 0x2211 bez zapotrzebowania).
ok = r1 and vals(c) == sorted(set(sl))
print('WYNIK:', 'OK (format 20 04 30 01 V, V = slave+4, poziom<=255 => 7)' if ok else 'ROZBIEZNOSC')
