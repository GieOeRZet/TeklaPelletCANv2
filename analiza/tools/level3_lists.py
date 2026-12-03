#!/usr/bin/env python3
"""POZIOM 3 vs 2: powtorne wykonanie budowniczego list NASTAW (FUN 0x0804E714, harness panel_lists.py) dla poziomow 2 i 3, klas 0..0x1F, instancji 1..4,
oraz kontrola 'pustego' modelu: poziom 4 i 255 (czy bramka jest '>=3' czy '==3'). Wynik: CSV (level,cls,inst,n,keys,pids) + porownanie z lista 39 'ukrytych' PID-ow.
python3 -I tools/level3_lists.py FW.bin OUT.csv [hidden.json]"""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panel_lists as P
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analiza_archiwum", "FW2213TK-2026-11-22", "data")
rt = {int(r["key"], 16): r for r in csv.DictReader(open(os.path.join(D, "runtime_param_table_655.csv")))}
t1 = {int(r["ui_key"], 16): int(r["value"], 16) for r in csv.DictReader(open(os.path.join(D, "resolver_t1.csv")))}
t2 = {int(r["ui_key"], 16): int(r["value"], 16) for r in csv.DictReader(open(os.path.join(D, "resolver_t2.csv")))}
hidden = {int(x, 16) for x in json.load(open(sys.argv[3]))} if len(sys.argv) > 3 else set()
res = P.lists(sys.argv[1], list(range(0, 0x20)), (2, 3, 4, 255), insts=(1, 2, 3, 4))
rows = []
for r in res:
    pids = []
    for k in r["ids"]:
        if k in t1: pids.append(t1[k] + r["inst"] - 1)
        elif k in t2: pids.append(t2[k])
        else: pids.append(None)
    rows.append([r["level"], "0x%02X" % r["cls"], r["inst"], r["n"], " ".join("0x%04X" % k for k in r["ids"]), " ".join(("0x%04X" % p) if p is not None else "?" for p in pids), r["err"][:30]])
with open(sys.argv[2], "w", newline="") as f:
    w = csv.writer(f); w.writerow(["level", "cls", "inst", "n", "panel_keys", "pids", "error"]); w.writerows(rows)
by = {(r[0], r[1], r[2]): r[5] for r in rows}
diff = [(k, by[k]) for k in by if k[0] == 3 and by[k] != by[(2, k[1], k[2])]]
print("kombinacji", len(rows), "roznic L3 vs L2:", len(diff))
for lv in (2, 3, 4, 255):
    allp = {int(p, 16) for r in rows if r[0] == lv for p in r[5].split() if p != "?"}
    print("poziom", lv, "PID-ow lacznie", len(allp), "ukrytych na listach:", sorted(hex(p) for p in allp & hidden))
