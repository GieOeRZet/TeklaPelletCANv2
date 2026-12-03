#!/usr/bin/env python3
"""Porownanie wynikow level3_probe.py: poziom 2 vs poziom 3 (ten sam punkt kontrolny, ta sama konfiguracja).
Uzycie: python3 -I tools/level3_compare.py DIR_OUT [OUT_JSON] [OUT_PNG_DIR]     (DIR_OUT zawiera L2_*.json/png oraz L3_*.json/png)
Dla kazdego (ekran, etap): roznica widgetow WIDOCZNYCH (klucz: rola, polozenie bezwzgledne, rozmiar, id tekstu/bitmapy; tekst z wildcardu osobno), roznica zasobow (bitmapy/teksty/PID z sledzenia),
roznica pikseli ciala (y>=46) i naglowka (y<46, z bbox), wrappery bramki trafione, ctx, vtable widoku."""
import glob, json, os, re, sys, collections
import numpy as np
from PIL import Image
d = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else None; pngd = sys.argv[3] if len(sys.argv) > 3 else None
def vis(w): return not w.get("extra", {}).get("hidden", False) and w["w"] > 0 and w["h"] > 0
def key(w):
    e = w.get("extra", {}); return (w["role"], w["ax"], w["ay"], w["w"], w["h"], w.get("text_id"), w.get("bitmap_id"), e.get("cls"), e.get("bmp"), e.get("bg"))
def disp(w):
    e = w.get("extra", {}); return dict(role=w["role"], cls=e.get("cls"), rect=[w["ax"], w["ay"], w["w"], w["h"]], text_id=w.get("text_id"), text=e.get("text"), bitmap=w.get("bitmap_id") or e.get("bmp") or e.get("bg"))
def bbox(m):
    ys, xs = np.nonzero(m)
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(ys) else None
res = []
for f3 in sorted(glob.glob(os.path.join(d, "L3_*.json"))):
    f2 = f3.replace("L3_", "L2_", 1)
    if not os.path.exists(f2): continue
    a, b = json.load(open(f2)), json.load(open(f3)); nm = os.path.basename(f3)[3:-5]
    A = collections.Counter(key(w) for w in a["widgets"] if vis(w)); B = collections.Counter(key(w) for w in b["widgets"] if vis(w))
    ma = {key(w): w for w in a["widgets"] if vis(w)}; mb = {key(w): w for w in b["widgets"] if vis(w)}
    only3 = [disp(mb[k]) for k in (B - A)]; only2 = [disp(ma[k]) for k in (A - B)]
    txt = []                                    # ten sam widget (klucz), inny tekst (np. wildcard, liczba)
    for k in set(ma) & set(mb):
        t2, t3 = ma[k].get("extra", {}).get("text"), mb[k].get("extra", {}).get("text")
        if t2 != t3: txt.append(dict(rect=list(k[1:5]), text_id=k[5], l2=t2, l3=t3))
    ta, tb = a["trace"], b["trace"]
    tr = {k: dict(only_l3=sorted(set(tb[k]) - set(ta[k])), only_l2=sorted(set(ta[k]) - set(tb[k]))) for k in ("bitmaps", "text", "pids")}
    i2, i3 = Image.open(f2.replace(".json", ".png")).convert("RGB"), Image.open(f3.replace(".json", ".png")).convert("RGB")
    dd = np.abs(np.asarray(i2).astype(int) - np.asarray(i3).astype(int)).sum(2) > 40
    body, head = dd[46:], dd[:46]
    r = dict(node=nm, view2=a["view"], view3=b["view"], ctx2=[a["ctx12A"], a["ctx12B"]], ctx3=[b["ctx12A"], b["ctx12B"]], access2=a["access"], access3=b["access"], wrappers2=a["wrapper_hits"], wrappers3=b["wrapper_hits"],
             widgets_only_l3=only3, widgets_only_l2=only2, text_changed=txt, trace=tr, body_diff_px=int(body.sum()), head_diff_px=int(head.sum()), head_bbox=bbox(head), body_bbox=bbox(np.vstack([np.zeros((46, 480), bool), body])))
    res.append(r)
    if pngd and (r["body_diff_px"] or r["head_diff_px"]):
        os.makedirs(pngd, exist_ok=True); m = Image.fromarray((dd * 255).astype("uint8")).convert("RGB")
        W = Image.new("RGB", (480 * 3 + 12, 272), (80, 80, 80)); W.paste(i2, (0, 0)); W.paste(i3, (486, 0)); W.paste(m, (972, 0)); W.save(os.path.join(pngd, nm + "_L2_L3_diff.png"))
    print("%-24s ctx %s/%s wr3=%s +w3=%d -w3=%d txt=%d body=%d head=%d %s" % (nm, r["ctx2"], r["ctx3"], [w[2:] for w in r["wrappers3"]], len(only3), len(only2), len(txt), r["body_diff_px"], r["head_diff_px"], r["head_bbox"]))
if out: json.dump(res, open(out, "w"), indent=1, ensure_ascii=False)
