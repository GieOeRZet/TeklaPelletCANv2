#!/usr/bin/env python3
"""Regula flagi rezerwy paliwa 0x3602 ("Is fuel reserve"): panel ja LICZY (nadpisuje wartosc wpisana wprost). Zaleznosc od 0x3601 (paliwo [kg]), 0x3603 (rezerwa [kg]), 0x3600 (pojemnosc), 0x3604 ("Rezerwa paliwa stop").
Uzycie (cwd analiza/): ESTYMA_IDLE_FAST=1 python3 -I tools/reserve_rule_probe.py. Tylko emulator."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, ui_session as U
s = U.UiSession(str(paths.FIRMWARE), None); s.boot(500)
for p_, v_ in {0x2105: 4, 0x2106: 1, 0x2107: 1, 0x2108: 1, 0x3505: 1, 0x3600: 135}.items(): s.set_local(p_, v_)
s.set_access(0); s.wait(3000); rd = s.b.rd; r = s._record(0x3602); print("rekord 0x3602", r, flush=True)
def flag(fuel, res, cap=135, stop=None):
    s.set_local(0x3600, cap); s.set_local(0x3603, res); s.set_local(0x3601, fuel)
    if stop is not None: s.set_local(0x3604, stop)
    s.wait(1500); return rd(r[0], 2)
print("rezerwa 40 kg, paliwo malejaco:", [(f, flag(f, 40)) for f in (135, 100, 60, 45, 41, 40, 39, 30, 10, 0)], flush=True)
print("rezerwa 40 kg, paliwo rosnaco:", [(f, flag(f, 40)) for f in (0, 20, 39, 40, 41, 45, 60)], flush=True)
print("rezerwa 0 kg:", [(f, flag(f, 0)) for f in (50, 10, 1, 0)], flush=True)
print("rezerwa 20 kg:", [(f, flag(f, 20)) for f in (100, 25, 21, 20, 19, 5)], flush=True)
print("stop=10 (0x3604), rezerwa 40:", [(f, flag(f, 40, stop=10)) for f in (50, 30, 12, 9, 5)], flush=True)
