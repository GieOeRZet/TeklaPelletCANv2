#!/usr/bin/env python3
"""MENU na poziomie dostepu LEVEL: swiezy rozruch (pelna konfiguracja + Kaskada + Magazyn), set_access, hak na 18 wrapperow bramki, stuknij kafel MENU (34,235),
zapisz zrzut (naglowek + pierwsze wiersze), trafione wrappery, widgety. Pozwala przypisac wrapper 0x0805FE9C do widoku MENU (konstruktor listy 0x0805BDD4 wolany z MENU).
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/level3_menu.py FW.bin OUTDIR LEVEL"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_session as U, ctor_trace as C, ui_extras as X, gate_trace as G
fw, outd, level = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(outd, exist_ok=True)
G.WRAPPERS = G.WRAPPERS + [0x08054AB8, 0x0803C294, 0x08053DDC, 0x08055A8C]
s = U.UiSession(fw, None); hits = []; G.install(s, hits); t = C.Tracer(s); s.enable_trace(); s.boot(500)
for p, v in {0x2105: 4, 0x2106: 1, 0x2107: 1, 0x2108: 1, 0x350C: 1, 0x351A: 2, 0x3525: 1}.items(): s.set_local(p, v)
s.set_access(level); s.wait(300); [v.clear() for v in s.trace.values()]; hits.clear(); t.log.clear()
s.tap(34, 235, settle=700); s.wait(1500); im = s.shot(); im.save(os.path.join(outd, "menu_L%d.png" % level)); rd = s.b.rd
ws = C.widget_table(s, t); ex = X.extract(s, ws)
for w in ws: w["extra"] = ex.get(w["this"], {})
json.dump(dict(level=level, access=s.access(), view=hex(rd(rd(0x20024818))), wrapper_hits=sorted({h["wrapper"] for h in hits}), hits=hits, widgets=ws, trace=dict(bitmaps=sorted(s.trace["bitmaps"]), text=sorted(i for l, i in s.trace["text"] if l == 0), pids=sorted(s.trace["pids"]))),
          open(os.path.join(outd, "menu_L%d.json" % level), "w"), ensure_ascii=False)
print("L", level, hex(rd(rd(0x20024818))), sorted({h["wrapper"] for h in hits}), flush=True)
