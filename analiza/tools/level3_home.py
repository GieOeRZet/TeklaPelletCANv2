#!/usr/bin/env python3
"""POZIOM 3 vs 2 na EKRANIE GLOWNYM (HOME) z kontrola czasu: swiezy rozruch, pelna konfiguracja (0x2105=4, 0x2106..0x2108=1), poziom przez set_access,
zrzuty HOME w kolejnych tikach (klodka kafelka palnika znika sama po starcie pollera ~tik 3400 - PASS 53; test, czy PIN ma na to wplyw), odczyt PID 0x2006 ze storage,
widgety widoczne (ctor_trace + ui_extras). Opcjonalnie wymuszenie 0x2006 (set_local) po rozruchu: --perm0 / --perm1.
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/level3_home.py FW.bin OUTDIR LEVEL [perm0|perm1|free]
Wynik: OUTDIR/home_L<poziom>_<wariant>_t<tick>.png + home_L<poziom>_<wariant>.json"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_session as U, ctor_trace as C, ui_extras as X
fw, outd, level = sys.argv[1], sys.argv[2], int(sys.argv[3]); var = sys.argv[4] if len(sys.argv) > 4 else "free"
os.makedirs(outd, exist_ok=True)
s = U.UiSession(fw, None); t = C.Tracer(s); s.enable_trace(); s.boot(500)
for p, v in {0x2105: 4, 0x2106: 1, 0x2107: 1, 0x2108: 1}.items(): s.set_local(p, v)
s.set_access(level); rd = s.b.rd
def perm():
    st, ty = s._record(0x2006); return rd(st, 1)
snaps = {}; tick = 0
for target in (1000, 2000, 3000, 3400, 3600, 4000, 4500, 6000):
    s.wait(target - tick); tick = target
    if var == "perm0" and tick == 1000: s.set_local(0x2006, 0)
    if var == "perm1" and tick == 1000: s.set_local(0x2006, 1)
    im = s.shot(); im.save(os.path.join(outd, "home_L%d_%s_t%d.png" % (level, var, tick))); snaps[tick] = dict(pid2006=perm(), access=s.access())
ws = C.widget_table(s, t); ex = X.extract(s, ws); items = []
for w in ws:
    e = ex.get(w["this"], {})
    if e.get("hidden") or w["w"] <= 0 or w["h"] <= 0 or w["w"] > 479: continue
    items.append(dict(rect=[w["ax"], w["ay"], w["w"], w["h"]], cls=e.get("cls"), bmp=e.get("bmp") if e.get("bmp") is not None else w.get("bitmap_id"), text=e.get("text"), tid=e.get("tid"), role=w["role"]))
json.dump(dict(level=level, variant=var, snaps=snaps, visible=sorted(items, key=lambda i: (i["rect"], str(i["bmp"]), str(i["text"]))), trace=dict(bitmaps=sorted(s.trace["bitmaps"]), text=sorted(i for l, i in s.trace["text"] if l == 0), pids=sorted(s.trace["pids"]))),
          open(os.path.join(outd, "home_L%d_%s.json" % (level, var)), "w"), ensure_ascii=False, indent=1)
print("L", level, var, snaps, len(items), flush=True)
