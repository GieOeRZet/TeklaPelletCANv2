#!/usr/bin/env python3
"""Test prawdy dla fwgraph.py: zbiory odczytow/zapisow PID odczytane RECZNIE z kodu (docs/RE_*_Z_KODU_*) musza
byc zawarte w wyniku analizatora (analizator jest nadzbiorem), plus progi pokrycia dokumentow jako ochrona przed regresja.
Uzycie: python3 -I test_fwgraph.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fwgraph as g

F, A, inst, res = g.run_all()
D = os.path.join(g.HERE, '..', '..', 'docs')

def acc(this_list, rw):
    out = set()
    for k, ev in res.items():
        if k[1] in this_list:
            out |= {e[1] for e in ev if e[0] in rw}
    return out

h = lambda *a: {'0x%04X' % x for x in a}
TRUTH = [  # (opis, instancje, 'R'/'W', oczekiwane PID) - zrodla: RE_PALNIK/RE_KOCIOL w docs (adresy instrukcji tamze)
    ('palnik czyta parametry stanow 1/2/6/7 i lambda', [0x20020C4C], 'R',
     h(0x2290, 0x226B, 0x3715, 0x3003, 0x214E, 0x2152, 0x2261, 0x2262, 0x2263, 0x2264, 0x2265, 0x2273, 0x3605, 0x370B)),
    ('kociol: mode i zadana', [0x20020ED4], 'R', h(0x2005, 0x2006, 0x2208, 0x2291, 0x3750, 0x2003)),
    ('kociol zapisuje zadana i stan palnika', [0x20020ED4], 'W', h(0x2004, 0x2007)),
]
bad = 0
for name, th, rw, exp in TRUTH:
    miss = sorted(exp - acc(th, rw))
    print(('OK   ' if not miss else 'BLAD ') + name, '' if not miss else 'brak: %s' % miss)
    bad += bool(miss)
COV = {'RE_PALNIK_Z_KODU_2026-12-16.md': ([0x20020C4C], .65), 'RE_CWU_Z_KODU_2026-12-16.md': ([0x20022148], .95),
       'RE_BUFOR_Z_KODU_2026-12-16.md': ([0x20022090], .95), 'RE_REGULATOR_MOCY_Z_KODU_2026-12-16.md': ([0x20020FEC], .9),
       'RE_SOLAR_Z_KODU_2026-12-16.md': ([0x200221E0], .9), 'RE_KASKADA_Z_KODU_2026-12-16.md': ([0x2002435C], .75)}
for d, (th, thr) in COV.items():
    doc = {'0x%04X' % int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{4})\b', open(os.path.join(D, d)).read())} & set(F.pidinfo)
    got = acc(th, 'RW')
    r = len(doc & got) / len(doc)
    print(('OK   ' if r >= thr else 'BLAD ') + 'pokrycie %s: %.0f%% (prog %.0f%%)' % (d[:22], 100 * r, 100 * thr))
    bad += r < thr
print('WYNIK:', 'OK' if not bad else 'BLEDY: %d' % bad)
sys.exit(1 if bad else 0)
