#!/usr/bin/env python3
"""POZIOM 3 (PIN 7153; 6154 nie zmienia poziomu) vs POZIOM 2: sonda ekranow. Dla wiersza MENU (z punktu kontrolnego ui_prepare_cfg.py) wchodzi w ekran, w nastawy (kafel 400,245)
i (Kocioł, CO1..4, CWU) w PROGRAM (pasek programu 414,130 wg program_screen.json); dla kazdego etapu zapisuje zrzut, zszyta liste, tablice widgetow (ctor_trace + ui_extras: efektywna widocznosc, tekst, bitmapa),
ctx (+0x12A/B/C), vtable widoku, wejscia w 17+ wrapperow bramki >=3, zasoby (bitmapy/teksty/PID-y) czytane przy rysowaniu. Nic nie jest wysylane na CAN poza tlem emulatora.
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/level3_probe.py FW.bin DIR LEVEL OUTDIR ROW [ROW ...]      DIR = katalog z ui_prepare_cfg.py (menu.state, rows.pkl, menu_tall.png)
        L3P_PROGRAM_ONLY=1 ... : tylko etap PROGRAM;  wznawialne (pomija wiersz, jesli jest plik ostatniego etapu)
Wynik: OUTDIR/L<poziom>_<nazwa>_<etap>.{png,json}. Etap 'settings_tall' = zszyta lista (stitch_body)."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_session as U, ctor_trace as C, ui_extras as X, gate_trace as G
from PIL import Image
NAMES = ["kociol", "palnik", "co1", "co2", "co3", "co4", "cwu", "solar", "bufor", "kaskada", "magazyn", "alarmy", "info", "konfiguracja", "pin", "jezyk", "alarm_dzw", "test_wyjsc", "statystyki", "siec", "internet"]
fw, d, level, outd = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; sel = sys.argv[5:]
os.makedirs(outd, exist_ok=True)
rows = pickle.load(open(os.path.join(d, "rows.pkl"), "rb"))
G.WRAPPERS = G.WRAPPERS + [0x08054AB8, 0x0803C294, 0x08053DDC, 0x08055A8C]       # bramki 'poziom != 0' tez sledzimy
def session():
    s = U.UiSession.from_checkpoint(fw, os.path.join(d, "menu.state"), None); hits = []; G.install(s, hits); s.enable_trace(); t = C.Tracer(s); s.wait(120)
    assert s.access() == level, (s.access(), level)
    return s, hits, t
def record(s, hits, t, name, stage, tall=False):
    s.wait(1500); im = s.shot(); rd = s.b.rd; ctx = rd(G.CTXPTR, 4)
    ws = C.widget_table(s, t); ex = X.extract(s, ws)
    for w in ws: w["extra"] = ex.get(w["this"], {})
    rec = dict(level=level, name=name, stage=stage, view=hex(rd(rd(0x20024818))), ctx12A=rd(ctx + 0x12A, 1), ctx12B=rd(ctx + 0x12B, 1), ctx12C=rd(ctx + 0x12C, 1), access=rd(ctx + 0x158, 1),
               wrapper_hits=sorted({h["wrapper"] for h in hits}), widgets=ws, trace=dict(bitmaps=sorted(s.trace["bitmaps"]), text=sorted(i for l, i in s.trace["text"] if l == 0), pids=sorted(s.trace["pids"])))
    base = os.path.join(outd, "L%d_%s_%s" % (level, name, stage)); im.save(base + ".png")
    if tall: U.stitch_body(s).save(base.replace(stage, "settings_tall") + ".png") if False else U.stitch_body(s).save(base + "_tall.png")
    json.dump(rec, open(base + ".json", "w"), ensure_ascii=False); print(level, name, stage, rec["view"], "ctx", rec["ctx12A"], rec["ctx12B"], "hits", rec["wrapper_hits"], "w", len(ws), flush=True)
    return rec
def enter_row(nav, idx, lo=70):
    """jak ListNav.tap_row_from_top, ale z dolnym progiem lo (inercja przewiniecia 60 px daje skoki 90-200 px: wiersz bywa ladowany tuz pod naglowkiem, y 56..69)"""
    s = nav.s; cy = nav.rows[idx]["cy"]
    for _ in range(16):
        err, o = nav.offset(s.shot()); y = nav.BODY0 + cy - o
        if lo <= y <= 250: s.tap(240, y, settle=800); return True
        if y < lo: return False
        if not s.drag_until_change(240, 235, 240, 235 - (60 if y > 420 else 22), attempts=4): return False       # blisko celu krotsze przeciagniecia (skok >180 px omija okno 70..250)
    return False
GEAR = (0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 13, 17, 18, 19, 20, 9, 10, 12)
for r in sel:
    idx = NAMES.index(r)
    PROG = (0, 2, 3, 4, 5, 6)         # ekrany z paskiem programu (414,130): Kociol, Ogrzewanie 1..4, CWU
    last = "program" if idx in PROG else "settings" if idx in GEAR else "screen"
    if os.environ.get("L3P_PROGRAM_ONLY") and idx not in PROG: continue
    if os.path.exists(os.path.join(outd, "L%d_%s_%s.json" % (level, r, last))): print("pomijam (jest)", level, r); continue      # wznawialne
    s, hits, t = session(); [v.clear() for v in s.trace.values()]; nav = U.ListNav(s); nav.tall = Image.open(os.path.join(d, "menu_tall.png")); nav.rows = rows
    t.log.clear(); hits.clear()
    if not enter_row(nav, idx, 56): print("NIE WESZLO", r); continue
    if not os.environ.get("L3P_PROGRAM_ONLY"): record(s, hits, t, r, "screen")
    if idx in GEAR and not os.environ.get("L3P_PROGRAM_ONLY"):
        hits.clear(); t.log.clear(); [v.clear() for v in s.trace.values()]; s.tap(400, 245, settle=800); record(s, hits, t, r, "settings", tall=(r in ("kociol", "palnik", "konfiguracja")))     # zszyta lista tylko dla probek (listy PID: budowniczy; widgety wszystkich wierszy listy i tak w tablicy)
    if idx in PROG:
        s2, hits2, t2 = session(); nav2 = U.ListNav(s2); nav2.tall = nav.tall; nav2.rows = rows
        if enter_row(nav2, idx, 56): s2.wait(800); t2.log.clear(); hits2.clear(); [v.clear() for v in s2.trace.values()]; s2.tap(414, 130, settle=800); record(s2, hits2, t2, r, "program")
