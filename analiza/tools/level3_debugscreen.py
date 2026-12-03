#!/usr/bin/env python3
"""Ukryty ekran 'Pole Debug' (widok 0x0808EE4C, ctx12A=5; wrapper bramki 0x0805F400): wejscie gestem na ekranie PALNIK (stuknij lewa strefe krawedzi (30,136), potem w <300 tikow prawa (450,136)).
Tryby:
  enter  FW DIR ACCESS OUTDIR         wejscie po wczytaniu punktu kontrolnego menu (DIR z ui_prepare_cfg.py) i ustawieniu poziomu ACCESS (0..3), zrzut, zapis punktu 'dbg.state'
  bind   FW DIR ACCESS OUTDIR         dla kazdego z 4 PID-ow: przebieg KONTROLNY (bez wstrzykniecia) i przebieg z wstrzykna wartoscia (inject_param - TYLKO emulator), dwie rozne wartosci;
                                      pasmo wiersza (y 100..200, 25 px) ktore sie zmienilo = wiazanie PID -> wiersz. Zalicz: roznica(akcja) > 0 tylko w jednym pasmie, roznica(kontrola) = 0.
Nic nie trafia do prawdziwego kotla."""
import json, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_session as U
import numpy as np
from PIL import Image
mode, fw, d, acc, outd = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]; os.makedirs(outd, exist_ok=True)
rows = pickle.load(open(os.path.join(d, "rows.pkl"), "rb"))
def start():
    s = U.UiSession.from_checkpoint(fw, os.path.join(d, "menu.state"), None); s.wait(120); s.set_access(acc); s.wait(60)
    nav = U.ListNav(s); nav.tall = Image.open(os.path.join(d, "menu_tall.png")); nav.rows = rows
    assert nav.tap_row_from_top(1); s.wait(800); return s
def gesture(s):
    s.tap(30, 136, hold=150, settle=60); s.tap(450, 136, hold=150, settle=800); s.wait(1500); return hex(s.b.rd(s.b.rd(0x20024818)))
BANDS = {"Oxygen target": (100, 125), "Current oxygen averaged": (125, 150), "Fuel correction": (150, 175), "Flowmeter 2": (175, 200)}
def bands(a, b):
    A, B = np.asarray(a.convert("L")).astype(int), np.asarray(b.convert("L")).astype(int); return {k: int((np.abs(A[y0:y1, 40:460] - B[y0:y1, 40:460]) > 40).sum()) for k, (y0, y1) in BANDS.items()}
s = start(); v = gesture(s); print("access", s.access(), "view", v, flush=True)
if mode == "enter":
    s.shot().save(os.path.join(outd, "A%d_debug.png" % acc)); s.checkpoint(os.path.join(outd, "A%d_dbg.state" % acc)); json.dump(dict(access=acc, view=v, entered=(v == "0x808ee4c")), open(os.path.join(outd, "A%d_enter.json" % acc), "w")); sys.exit()
assert v == "0x808ee4c"; st = os.path.join(outd, "A%d_dbg.state" % acc); s.checkpoint(st); res = {}
for pid, vals in ((0x371D, (77, 33)), (0x371F, (55, 21)), (0x372E, (90000, 110000)), (0x371E, (1234, 777))):
    runs = []
    for val in vals:
        s.b.load_state(st); s.wait(1500); base = s.shot(); s.wait(600); ctl = s.shot()
        got = s.inject_param(pid, val, repeats=4, ticks=120); s.wait(1500); act = s.shot()
        runs.append(dict(value=val, stored=got, control=bands(base, ctl), action=bands(ctl, act)))
        act.crop((0, 46, 480, 215)).save(os.path.join(outd, "A%d_debug_%x_%d.png" % (acc, pid, val)))
    res[hex(pid)] = runs; print(hex(pid), runs, flush=True)
json.dump(res, open(os.path.join(outd, "A%d_bind.json" % acc), "w"), indent=1)
