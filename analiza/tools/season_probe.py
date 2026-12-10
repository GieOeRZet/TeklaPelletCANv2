#!/usr/bin/env python3
"""OPEN: pora roku 0x3729 -> bm180 (1) / bm181 (inaczej). Pomiar na HOME z dluzszym czekaniem i RESTARTEM stanu (set_local przed bootem prezentera vs inject po).
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/season_probe.py OUT.json. Tylko emulator (nic nie idzie do kotla)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, ui_session as U, ctor_trace as C, ui_extras as X
out = sys.argv[1]; res = {}
def run(mode, val, wait):
    s = U.UiSession(str(paths.FIRMWARE), None); t = C.Tracer(s); s.boot(500)
    for p_, v_ in {0x2105: 4, 0x2106: 1, 0x2107: 1, 0x2108: 1, 0x3505: 1}.items(): s.set_local(p_, v_)
    if mode == "local": s.set_local(0x3729, val)
    s.set_access(0); s.wait(4500)
    ws = C.widget_table(s, t)
    if mode == "inject": s.inject_param(0x3729, val, 3, 60)
    s.wait(wait); ex = X.extract(s, ws)
    a = 0x20016638   # HOME[7] (360,7) 38x21: ikona pory roku; id bitmapy = [+0x26] (jak home_indicators_probe)
    return {hex(a): {"bmp": s.b.rd(a + 0x26, 2), "hidden": ex.get(hex(a), {}).get("hidden")}}
for mode in ("local", "inject"):
    for val in (0, 1, 2):
        for wait in (900, 2400):
            r = run(mode, val, wait); key = "%s_%d_wait%d" % (mode, val, wait); res[key] = r
            print(key, {k: (v.get("bmp"), v.get("hidden")) for k, v in r.items()}, flush=True)
            json.dump(res, open(out, "w"), indent=1)
