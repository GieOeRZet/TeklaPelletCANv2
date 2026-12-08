#!/usr/bin/env python3
"""Skrypt kontrolny pelnej analizy binarki: SHA, inwarianty mapy pokrycia i spojnosc liczb JSON. Kod wyjscia != 0 przy bledzie.
python3 -I analiza/tools/bin_check.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bin_common import *
err = []
def chk(c, m):
    if not c: err.append(m)
d = load(); n = len(d)
cov = json.load(open(os.path.join(OUT, "coverage_map.json")))
chk(cov["sha256"] == SHA and cov["size"] == n, "coverage_map: SHA/rozmiar")
iv = cov["intervals"]; pos = 0
for i in iv:
    a, b = int(i["raw"], 16), int(i["end"], 16)
    chk(a == pos, "luka/nakladanie w %s" % i["raw"]); pos = b
    chk(i["state"] in ("WYJASNIONY", "SKATALOGOWANY", "NIEWYJASNIONY"), "stan " + i["raw"])
chk(pos == n, "mapa nie pokrywa calego pliku")
tot = {}
for i in iv: tot[i["state"]] = tot.get(i["state"], 0) + i["len"]
chk(tot == cov["totals"], "sumy stanow != totals")
chk(sum(tot.values()) == n, "suma bajtow")
chk(sum(u["len"] for u in cov["unexplained"]) == tot.get("NIEWYJASNIONY", 0), "lista niewyjasnionych != suma")
f = json.load(open(os.path.join(OUT, "functions.json")))
chk(f["sha256"] == SHA and f["count"] == len(f["functions"]), "functions.json")
addrs = [x["addr"] for x in f["functions"]]; chk(len(set(addrs)) == len(addrs), "duplikaty adresow funkcji")
for x in f["functions"]: chk(x["state"] in ("WYJASNIONA", "TYLKO_SKATALOGOWANA") and x["dead"] in ("nie", "scisle", "przechodnio"), "pola " + x["addr"])
m = json.load(open(os.path.join(OUT, "martwe_nieuzywane.json")))
chk(m["counts"]["functions_dead_strict"] + m["counts"]["functions_dead_transitive"] == sum(1 for x in f["functions"] if x["dead"] != "nie"), "martwe != katalog")
dm = json.load(open(os.path.join(OUT, "diff_vs_model.json")))
chk(dm["texts"]["mismatches_vs_csv"] == 0, "napisy binarka vs CSV: rozbieznosci")
chk(dm["parameters"]["in_binary_not_in_model"] == [] and dm["parameters"]["in_model_not_in_binary"] == [], "PID binarka vs model")
print("bin_check: %s (%d bledow); WYJASNIONY %.2f%% SKATALOGOWANY %.2f%% NIEWYJASNIONY %.2f%%" % ("OK" if not err else "BLAD", len(err), *[100.0 * tot.get(k, 0) / n for k in ("WYJASNIONY", "SKATALOGOWANY", "NIEWYJASNIONY")]))
for e in err[:20]: print(" -", e)
sys.exit(1 if err else 0)
