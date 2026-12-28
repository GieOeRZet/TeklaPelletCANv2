#!/usr/bin/env python3
"""G05: macierz rozdzielajaca poziom i zapotrzebowanie (protokol z doc 21). Emulator UiSession. Wymuszenie wartosci jest wykonane haczykiem kodu
DOKLADNIE po kroku 0x08020530 (adres 0x080204CA, przed odczytem [bufor+0x6A] i 0x3519 w ticku kaskady 0x080204A4), wiec tick bufora nie moze go nadpisac.
Ograniczenie: to nie jest 'naturalne' zapotrzebowanie bufora, tylko bezposrednie wymuszenie wejsc porownania; potwierdza logike porownania i serializacje SDO.
Oczekiwanie: V(slave i) = demand gdy poziom >= prog_i (0x3512..0x3514), inaczej 7. Uzycie: python3 -I fwgraph_cascade_matrix.py"""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ui_session as U
from unicorn import UC_HOOK_CODE
s = U.UiSession(os.path.join(HERE, '..', 'FW2213TK_kopia.bin')); s.boot(700)
state = {'demand': 7, 'level': 1}
def hook(uc, a, sz, ud):
    uc.mem_write(0x200220FA, state['demand'].to_bytes(2, 'little'))      # PID 0x2211 = buffer+0x6A
    uc.mem_write(0x20024377, bytes([state['level']]))                    # PID 0x3519
s.b.mu.hook_add(UC_HOOK_CODE, hook, begin=0x080204CA, end=0x080204CA)
def run(n):
    for _ in range(n // 100):
        if _ % 5 == 0:
            for node in (0x56, 0x57): s.can(0x700 + node, b'\x05')
        s.wait(100)
run(2000)
s.set_local(0x350C, 1); s.set_local(0x3511, 1)
thr = {0x605: 2, 0x606: 3, 0x607: 4}
for pid, v in ((0x3512, 2), (0x3513, 3), (0x3514, 4)): s.set_local(pid, v)
bad = tot = 0
for demand in (85, 95):
    for level in (1, 2, 3, 4, 5):
        state.update(demand=demand, level=level); run(1500); s.can2.tx.clear(); run(2500)
        got = collections.defaultdict(set)
        for f in s.can2.tx:
            d = bytes(f['data'])[:8]
            if f['id'] in thr and d[:4] == bytes([0x20, 4, 0x30, 1]): got[f['id']].add(d[4])
        line = []
        for node, t in thr.items():
            exp = demand if level >= t else 7; ok = got[node] == {exp}; tot += 1; bad += not ok
            line.append('0x%X:V=%s(oczek.%d)%s' % (node, sorted(got[node]), exp, '' if ok else ' !!'))
        print('demand=%d poziom=%d |' % (demand, level), ' '.join(line), flush=True)
print('WYNIK:', 'OK (%d/%d)' % (tot - bad, tot) if not bad else 'ROZBIEZNOSC (%d z %d)' % (bad, tot))
