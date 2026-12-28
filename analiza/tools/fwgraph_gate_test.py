#!/usr/bin/env python3
"""Test bramki adaptera TX (G06, doc 22): lokalna zmiana parametru => ramka 0x584/0x42 na CAN tylko gdy brak RPDO 0x240..0x257 w ostatnich ~10 s.
Tylko emulator. Uzycie: python3 -I fwgraph_gate_test.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ui_session as U
BIN = os.path.join(HERE, '..', 'FW2213TK_kopia.bin')
LANG = 0x20021FAA
def scenario(rpdo):
    s = U.UiSession(BIN); s.boot(700)
    def run(n):
        for _ in range(n // 100):
            if _ % 5 == 0:
                for node in (0x56, 0x57): s.can(0x700 + node, b'\x05')
            if rpdo and _ % 5 == 0: s.can(0x256, bytes([0x22, 0x08, 0x20, 0x00]))
            s.wait(100)
    run(3000); s.can2.tx.clear()
    s.b.wr(LANG, 3, 1); run(2500)
    pub = [f for f in s.can2.tx if f['id'] == 0x584 and bytes(f['data'])[:1] == b'\x42']
    return len(pub), [bytes(f['data'])[:8].hex() for f in pub][:3]
a = scenario(False); b = scenario(True)
print('bez RPDO: ramek 0x584/0x42 =', a); print('z RPDO 0x256: ramek 0x584/0x42 =', b)
print('WYNIK:', 'OK (bramka dziala: bez RPDO publikuje, z RPDO nie)' if a[0] > 0 and b[0] == 0 else 'ROZBIEZNOSC')
