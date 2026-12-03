#!/usr/bin/env python3
"""Widok klasy 0x0808EE4C (ctx12A=5, ctor 0x0805B33C, wrapper bramki 0x0805F400): osiagalny z PALNIK stuknieciem w prawa strefe krawedzi (widget view+0xF40, rect 420,100 60x72).
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/level3_palnik2.py FW.bin DIR LEVEL OUTDIR     (DIR z ui_prepare_cfg.py)
Zapisuje: palnik (strona 1), po prawej strefie (strona 2), po lewej strefie (z strony 2 i ze strony 1), widgety (ctor_trace + ui_extras), ctx, vtable, wrappery, zasoby."""
import json, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_session as U, ctor_trace as C, ui_extras as X, gate_trace as G
from PIL import Image
fw, d, level, outd = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; os.makedirs(outd, exist_ok=True)
rows = pickle.load(open(os.path.join(d, "rows.pkl"), "rb")); G.WRAPPERS = G.WRAPPERS + [0x08054AB8]
s = U.UiSession.from_checkpoint(fw, os.path.join(d, "menu.state"), None); hits = []; G.install(s, hits); s.enable_trace(); t = C.Tracer(s); s.wait(120)
nav = U.ListNav(s); nav.tall = Image.open(os.path.join(d, "menu_tall.png")); nav.rows = rows; rd = s.b.rd
def rec(tag):
    s.wait(1500); ctx = rd(G.CTXPTR, 4); im = s.shot(); im.save(os.path.join(outd, "L%d_palnik2_%s.png" % (level, tag))); ws = C.widget_table(s, t); ex = X.extract(s, ws)
    for w in ws: w["extra"] = ex.get(w["this"], {})
    r = dict(level=level, tag=tag, view=hex(rd(rd(0x20024818))), ctx12A=rd(ctx + 0x12A, 1), ctx12B=rd(ctx + 0x12B, 1), wrapper_hits=sorted({h["wrapper"] for h in hits}), widgets=ws,
             trace=dict(bitmaps=sorted(s.trace["bitmaps"]), text=sorted(i for l, i in s.trace["text"] if l == 0), pids=sorted(s.trace["pids"])))
    json.dump(r, open(os.path.join(outd, "L%d_palnik2_%s.json" % (level, tag)), "w"), ensure_ascii=False); print(level, tag, r["view"], r["ctx12A"], r["ctx12B"], r["wrapper_hits"], len(ws), flush=True); return r
def reset():
    hits.clear(); t.log.clear(); [v.clear() for v in s.trace.values()]
reset(); assert nav.tap_row_from_top(1); rec("p1"); st = os.path.join(outd, "L%d_palnik_p1.state" % level); s.checkpoint(st)
ATT = [("L_then_R", lambda: (s.tap(30, 136, hold=150, settle=60), s.tap(450, 136, hold=150, settle=800))), ("R_then_L_then_R", lambda: (s.tap(450, 136, hold=150, settle=60), s.tap(30, 136, hold=150, settle=60), s.tap(450, 136, hold=150, settle=800))), ("tap_right_h60", lambda: s.tap(450, 136, hold=60, settle=800)), ("tap_right_h400", lambda: s.tap(450, 136, hold=400, settle=800)), ("tap_right_h900", lambda: s.tap(450, 136, hold=900, settle=800)),
       ("swipe_left", lambda: s.swipe(440, 136, 40, 136, ticks=300, steps=15, pause_end=0)), ("swipe_right", lambda: s.swipe(40, 136, 440, 136, ticks=300, steps=15, pause_end=0)),
       ("tap_left_h150", lambda: s.tap(30, 136, hold=150, settle=800)), ("swipe_left_slow", lambda: s.swipe(470, 136, 250, 136, ticks=800, steps=20, pause_end=100))]
for nm, act in ATT:
    s.b.load_state(st); s.wait(60); reset(); act(); r = rec(nm)
