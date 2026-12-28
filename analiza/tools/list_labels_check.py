#!/usr/bin/env python3
"""Sprawdza etykiety wierszy list nastaw wobec tablicy wierszy z binarki (firmware_row_table.json: PID -> tekst) i poprawia te, ktore list_labels.py tylko
EKSTRAPOLOWAL albo pominal (separatory listy przesuwaja slot o jeden). Etykiet zmierzonych nie rusza: roznica przy zmierzonej = blad (kod wyjscia 1).
Poprawia: list_labels_pl.json, list_dialogs.json, enum_labels.json, write_frames.json. Uruchomic po list_labels.py, przed build_device_model.py.
Uzycie: python3 -I analiza/tools/list_labels_check.py [--popraw]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
U = paths.UI_MODEL
fix = "--popraw" in sys.argv[1:]
load = lambda n: json.load(open(U / n, encoding="utf-8"))
def save(n, d):
    raw = (U / n).read_text(encoding="utf-8")
    (U / n).write_text(json.dumps(d, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")
labels, lists, dialogs, enums, frames = load("list_labels_pl.json"), load("lists.json"), load("list_dialogs.json"), load("enum_labels.json"), load("write_frames.json")
table = {}
for r in load("firmware_row_table.json")["rows"]:
    if r.get("pid") and r.get("label"): table.setdefault(r["pid"], []).append(r["label"])
bad = todo = 0
for key, rows in lists["lists"].items():
    k = key.split("|")[0]; have = labels["lists"].get(k, {}).get("rows")
    if have is None: continue
    for r in rows:
        i, pid = str(r["idx"]), r.get("pid"); want = table.get(pid); cur = have.get(i, {})
        if not want or cur.get("label_pl") in want: continue
        how = cur.get("how", "brak etykiety"); measured = how == "zmierzony"
        print(key, i, pid, repr(cur.get("label_pl")), "->", want, "[%s]" % how)
        if measured or len(set(want)) != 1: bad += 1; continue
        todo += 1
        if not fix: continue
        have[i] = dict(cur, label_pl=want[0], pid=pid, how="firmware_row_table.json (tekst wiersza z binarki wg PID)"); have[i].pop("slot", None)
        if i in dialogs["lists"].get(k, {}): dialogs["lists"][k][i]["label"] = want[0]
        if i in enums["lists"].get(k, {}): enums["lists"][k][i]["name"] = want[0]
        if frames["pids"].get(pid, {}).get("list") == k: frames["pids"][pid]["label_pl"] = want[0]
if fix and todo:
    for k in labels["lists"]: labels["lists"][k]["rows"] = dict(sorted(labels["lists"][k]["rows"].items(), key=lambda kv: int(kv[0]))) if any("firmware_row_table" in v.get("how", "") for v in labels["lists"][k]["rows"].values()) else labels["lists"][k]["rows"]
    for n, d in (("list_labels_pl.json", labels), ("list_dialogs.json", dialogs), ("enum_labels.json", enums), ("write_frames.json", frames)): save(n, d)
print("OK" if not (bad or (todo and not fix)) else "NIEZGODNE", "poprawione:" if fix else "do poprawy:", todo, "sporne:", bad)
sys.exit(1 if bad or (todo and not fix) else 0)
