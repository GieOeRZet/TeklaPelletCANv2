#!/usr/bin/env python3
"""Zbiera wyniki sond poziomu 3 (level3_probe/compare/home/pin/palnik2/debugscreen/lists/menu) z katalogu roboczego do data/ui_model/level3/ (male pliki, bez surowych tablic widgetow).
Uzycie: python3 -I tools/level3_collect.py SCRATCH OUTDIR"""
import csv, glob, json, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw
S, O = sys.argv[1].rstrip("/") + "/", sys.argv[2].rstrip("/") + "/"
os.makedirs(O, exist_ok=True); os.makedirs(O + "debug_screen", exist_ok=True)
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analiza_archiwum", "FW2213TK-2026-11-22", "data") + "/"
cmp_ = json.load(open(S + "compare.json"))
json.dump(cmp_, open(O + "compare_L2_L3.json", "w"), indent=1, ensure_ascii=False)
with open(O + "screens_summary.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["node", "view_L2", "view_L3", "ctx12A", "ctx12B", "wrappers_hit_L3", "widgets_only_L3", "widgets_only_L2", "text_changed", "body_diff_px", "header_diff_px", "header_bbox", "resource_diff"])
    for r in cmp_:
        rd_ = {k: v for k, v in r["trace"].items() if v["only_l3"] or v["only_l2"]}
        w.writerow([r["node"], r["view2"], r["view3"], r["ctx3"][0], r["ctx3"][1], " ".join(r["wrappers3"]), len(r["widgets_only_l3"]), len(r["widgets_only_l2"]), len(r["text_changed"]), r["body_diff_px"], r["head_diff_px"], r["head_bbox"], json.dumps(rd_, separators=(",", ":"))])
shutil.copy(S + "lists_L2_L3.csv", O + "lists_L2_L3_L4_L255.csv")
# pid trace (GUITask) - ukryte PID-y
hid = {int(x, 16) for x in json.load(open(S + "hidden37.json"))}
rt = {int(r["key"], 16): r["name"] for r in csv.DictReader(open(D + "runtime_param_table_655.csv"))}
tp = {}
for lv in ("L2", "L3"):
    u = set()
    for f in glob.glob(S + "out/%s_*.json" % lv) + glob.glob(S + "home/home_%s_*.json" % lv) + glob.glob(S + "menu/menu_%s.json" % lv):
        u |= set(json.load(open(f))["trace"]["pids"])
    tp[lv] = u
dbg = set(json.load(open(S + "p2/L3_palnik2_L_then_R.json"))["trace"]["pids"])
json.dump(dict(tabela_ukrytych=len(hid), pidy_ladowane_przez_GUITask_L2=len(tp["L2"]), pidy_ladowane_przez_GUITask_L3=len(tp["L3"]), tylko_L3=sorted(hex(p) for p in tp["L3"] - tp["L2"]), tylko_L2=sorted(hex(p) for p in tp["L2"] - tp["L3"]),
               ukryte_trafione_L3={hex(p): rt.get(p) for p in sorted(tp["L3"] & hid)}, ukryte_trafione_L2={hex(p): rt.get(p) for p in sorted(tp["L2"] & hid)}, ekran_pole_debug_pidy={hex(p): rt.get(p) for p in sorted(dbg)}, ukryte_na_ekranie_pole_debug=sorted(hex(p) for p in dbg & hid)),
          open(O + "hidden_pids_check.json", "w"), indent=1, ensure_ascii=False)
# HOME
for l in (0, 2, 3): shutil.copy(S + "home/home_L%d_free.json" % l, O + "home_L%d_free.json" % l)
W = Image.new("RGB", (960, 544))
for i, (l, t) in enumerate([("L0", 2000), ("L3", 2000), ("L3", 4500), ("L0", 4500)]): W.paste(Image.open(S + "home/home_%s_free_t%d.png" % (l, t)), ((i % 2) * 480, (i // 2) * 272))
ImageDraw.Draw(W).text((8, 262), "L0 t=2000", fill=(255, 255, 0)); ImageDraw.Draw(W).text((488, 262), "L3 t=2000", fill=(255, 255, 0)); ImageDraw.Draw(W).text((8, 534), "L3 t=4500", fill=(255, 255, 0)); ImageDraw.Draw(W).text((488, 534), "L0 t=4500", fill=(255, 255, 0))
W.resize((720, 408)).save(O + "home_lock_time_control.png", optimize=True)
json.dump({lv: json.load(open(S + "home/home_L%s_free.json" % lv))["snaps"] for lv in ("0", "2", "3")}, open(O + "home_pid2006_by_tick.json", "w"), indent=1)
# PIN
shutil.copy(S + "pin2/pin_runs.json", O + "pin_runs.json")
ims = [Image.open(S + "pin2/pin_%s_%s.png" % (c, n)) for c, n in (("7153", "dialog"), ("7153", "entered"), ("7153", "after_ok"), ("6154", "entered"), ("6154", "after_ok"))]
W = Image.new("RGB", (480 * 5, 272))
for i, im in enumerate(ims): W.paste(im, (480 * i, 0))
W.resize((1200, 136)).save(O + "pin_7153_vs_6154_sequence.png", optimize=True)
# Pole Debug
for f in ("A0_enter.json", "A2_enter.json", "A3_enter.json", "A3_bind.json"): shutil.copy(S + "dbg/" + f, O + "debug_screen/" + f)
for f in ("A0_debug.png", "A3_debug.png") + tuple(os.path.basename(x) for x in glob.glob(S + "dbg/A3_debug_37*.png")): shutil.copy(S + "dbg/" + f, O + "debug_screen/" + f)
shutil.copy(S + "p2/gesture_window.json", O + "debug_screen/gesture_window.json")
att = {}
for f in sorted(glob.glob(S + "p2/L3_palnik2_*.json")):
    d = json.load(open(f)); att[d["tag"]] = dict(view=d["view"], ctx12A=d["ctx12A"], ctx12B=d["ctx12B"], wrapper_hits=d["wrapper_hits"])
json.dump(att, open(O + "debug_screen/gesture_attempts_L3.json", "w"), indent=1)
d = json.load(open(S + "p2/L3_palnik2_L_then_R.json"))
json.dump(dict(view=d["view"], ctx12A=d["ctx12A"], ctx12B=d["ctx12B"], wrapper_hits=d["wrapper_hits"], pids=[hex(p) for p in d["trace"]["pids"]], bitmaps=d["trace"]["bitmaps"], text_ids=d["trace"]["text"],
               widgets_visible=[dict(view_off=hex(w["view_off"]), role=w["role"], rect=[w["ax"], w["ay"], w["w"], w["h"]], text_id=w["text_id"], text=w["extra"].get("text"), bitmap=w["bitmap_id"]) for w in d["widgets"] if not w["extra"].get("hidden") and w["w"] > 0]),
          open(O + "debug_screen/debug_view_0x808EE4C.json", "w"), indent=1, ensure_ascii=False)
# arkusz naglowkow L2 | L3
nodes = [r["node"] for r in cmp_ if r["node"].endswith("_screen") or r["node"].endswith("_settings")]
cols = 4; cw, ch = 2 * 100 + 6, 46 + 12; Wd = Image.new("RGB", (cols * cw, ((len(nodes) + cols - 1) // cols) * ch), (40, 40, 40)); dr = ImageDraw.Draw(Wd)
for i, n in enumerate(nodes):
    a, b = Image.open(S + "out/L2_%s.png" % n).crop((380, 0, 480, 46)), Image.open(S + "out/L3_%s.png" % n).crop((380, 0, 480, 46)); x, y = (i % cols) * cw, (i // cols) * ch
    Wd.paste(a, (x, y + 12)); Wd.paste(b, (x + 103, y + 12)); dr.text((x + 1, y), n[:34], fill=(255, 255, 0))
Wd.save(O + "header_L2_vs_L3_sheet.png", optimize=True)
# PNG roznic dla jednego przykladu + ekran Palnik L3 pelna lista
for n in ("kociol_screen", "palnik_settings"): 
    p = S + "diffpng/%s_L2_L3_diff.png" % n
    if os.path.exists(p): Image.open(p).resize((726, 136)).save(O + "diff_%s.png" % n, optimize=True)
shutil.copy(S + "menu/menu_L3.png", O + "menu_L3.png")
print("zapisano", len(os.listdir(O)), "plikow w", O)
