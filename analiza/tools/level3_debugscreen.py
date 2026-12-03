#!/usr/bin/env python3
"""Ukryty ekran 'Pole Debug' (widok 0x0808EE4C): wejscie gestem na ekranie PALNIK (stuknij lewa strefe krawedzi (30,136), potem w <300 tikow prawa (450,136)),
wiazanie czterech wierszy z PID-ami przez wstrzykniecie wartosci w EMULATORZE (inject_param, wartosc rozna od tla) i odczyt bufora tekstu wiersza (wildcard). Kontrola: ten sam czas bez wstrzykniecia.
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/level3_debugscreen.py FW.bin DIR ACCESS OUTDIR    (DIR: menu.state z ui_prepare_cfg.py; ACCESS: poziom ustawiony po wczytaniu 0..3)
Nic nie trafia do prawdziwego kotla."""
import json, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_session as U, ctor_trace as C
from PIL import Image
fw, d, acc, outd = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; os.makedirs(outd, exist_ok=True)
rows = pickle.load(open(os.path.join(d, "rows.pkl"), "rb"))
s = U.UiSession.from_checkpoint(fw, os.path.join(d, "menu.state"), None); t = C.Tracer(s); s.wait(120); s.set_access(acc); s.wait(60)
nav = U.ListNav(s); nav.tall = Image.open(os.path.join(d, "menu_tall.png")); nav.rows = rows; rd = s.b.rd
assert nav.tap_row_from_top(1); s.wait(800); t.log.clear()
s.tap(30, 136, hold=150, settle=60); s.tap(450, 136, hold=150, settle=800); s.wait(1500)
view = hex(rd(rd(0x20024818))); s.shot().save(os.path.join(outd, "A%d_debug_base.png" % acc)); print("access", s.access(), "view", view, flush=True)
if view != "0x808ee4c": json.dump(dict(access=acc, view=view, entered=False), open(os.path.join(outd, "A%d_debug.json" % acc, ), "w")); sys.exit()
def lines():
    ws = C.widget_table(s, t); return {hex(w["view_off"]): w["wildcard"] for w in ws if w["text_id"] in (475, 476) and w["view_off"] in (0x3b4, 0x3f0, 0x42c, 0x468, 0x1cb4)}
base = lines(); ctl = (s.wait(600), lines())[1]; res = dict(access=acc, view=view, entered=True, base=base, control_same_time=ctl, inject={})
snap = s.state()
for pid, val in ((0x371D, 77), (0x371F, 55), (0x372E, 90000), (0x371E, 1234)):
    got = s.inject_param(pid, val, repeats=4, ticks=120); s.wait(600); now = lines(); res["inject"][hex(pid)] = dict(value=val, stored=got, lines=now, changed={k: (base[k], now[k]) for k in now if now[k] != base.get(k)})
    s.shot().save(os.path.join(outd, "A%d_debug_after_%x.png" % (acc, pid))); print(hex(pid), val, got, res["inject"][hex(pid)]["changed"], flush=True)
json.dump(res, open(os.path.join(outd, "A%d_debug.json" % acc), "w"), indent=1, ensure_ascii=False)
