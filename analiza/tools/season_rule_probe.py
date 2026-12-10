"""Pomiar reguly pory roku 0x3729 w emulatorze (2026-12-10): panel LICZY flage z 0x3721 z histereza wokol 0x372A; zob. docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md. Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/season_rule_probe.py (cwd analiza/). Tylko emulator."""
import sys
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, ui_session as U
s = U.UiSession(str(paths.FIRMWARE), None); s.boot(500)
for p_, v_ in {0x2105: 4, 0x2106: 1, 0x3505: 1, 0x372A: 18, 0x2315: 1}.items(): s.set_local(p_, v_)
s.set_access(0); s.wait(3000)
rd = s.b.rd; r = s._record(0x3729); r2 = s._record(0x3721)
def at(t):
    s.set_local(0x3721, t); s.wait(1500); return rd(r[0], 1)
print("malejaco od 250 (granica spadku):", flush=True)
res = [(t, at(t)) for t in (250, 166, 165, 164, 163, 162, 161, 160)]; print(res, flush=True)
print("prog 372A=22: rosnaco od 0:", flush=True)
at(0); s.set_local(0x372A, 22)
res = [(t, at(t)) for t in (210, 219, 220, 221)]; print(res, flush=True)
res = [(t, at(t)) for t in (250, 205, 202, 201, 200, 199, 195, 190)]; print(res, flush=True)
