#!/usr/bin/env python3
"""Wpisanie PIN w REALNYM dialogu 'Wpisz PIN' emulatora (wiersz menu 14 'Poziom menu (PIN)'): cyfry stukane przyciskami '+' (y=100, kolumny x=90/170/250/330, hold 150), OK (415,230).
Mierzy: poziom dostepu (MODEL+0x158) przed/po, bramke pollera [0x2002466C+0x10], flage PID 0x0005 (reset fabryczny), zrzuty dialogu, menu po OK, naglowek.
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/level3_pin.py FW.bin DIR START_LEVEL OUTDIR PIN [PIN ...]       (DIR z ui_prepare_cfg.py dla poziomu START_LEVEL; kazdy PIN od swiezego punktu kontrolnego)
Nic nie trafia do prawdziwego kotla: wylacznie emulator. Kod 6666 NIE jest uzywany."""
import json, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_session as U
from PIL import Image
fw, d, lvl, outd = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; pins = sys.argv[5:]
os.makedirs(outd, exist_ok=True); rows = pickle.load(open(os.path.join(d, "rows.pkl"), "rb")); res = []
for pin in pins:
    s = U.UiSession.from_checkpoint(fw, os.path.join(d, "menu.state"), None); s.wait(120); rd = s.b.rd
    nav = U.ListNav(s); nav.tall = Image.open(os.path.join(d, "menu_tall.png")); nav.rows = rows
    flag = lambda: (rd(0x20021FA7, 1), rd(0x2002466C + 0x10, 1))
    a0, f0 = s.access(), flag()
    ok = nav.tap_row_from_top(14); s.wait(1500)
    def dlg_open(): px = s.shot().convert("L").load(); return px[30, 60] > 80 and px[450, 150] > 70      # szare tlo okna modalnego (lista ciemna ~40)
    for _ in range(3):
        if dlg_open(): break
        s.tap(240, 77, hold=200, settle=1500)         # wiersz 'Poziom menu (PIN)' jest po przewinieciu na gorze listy (y~77)
    ok = dlg_open(); s.shot().save(os.path.join(outd, "pin_%s_dialog.png" % pin))
    for col, dg in enumerate(pin):
        for _ in range(int(dg)): s.tap(90 + 80 * col, 100, hold=150, settle=300)
    s.wait(100); s.shot().save(os.path.join(outd, "pin_%s_entered.png" % pin))
    s.tap(415, 230, hold=150, settle=1500); s.wait(2000)
    im = s.shot(); im.save(os.path.join(outd, "pin_%s_after_ok.png" % pin)); a1, f1 = s.access(), flag()
    r = dict(pin=pin, start_level=lvl, dialog_opened=ok, access_before=a0, access_after=a1, flag0005_poller_gate_before=f0, flag0005_poller_gate_after=f1, view=hex(rd(rd(0x20024818))))
    res.append(r); print(r, flush=True)
json.dump(res, open(os.path.join(outd, "pin_runs.json"), "w"), indent=1)
