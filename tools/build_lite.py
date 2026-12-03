#!/usr/bin/env python3
"""Buduje JEDEN plik ui/lite/dist/index.html (+ index.html.gz) - lekki interfejs WWW.

Wejscie (nic nie jest wymyslane, wszystko z danych RE / modelu):
  ui/gen/model.min.json      listy NASTAW, skala PID (kolumna 5)
  ui/gen/app.json           ekrany (kv, tryby, paski), konfiguracja, warunki menu, tabele stanow, demo
  data/device_model.json    kody alarmow (tekst PL panelu), tabela TEST WYJSC
  data/access_levels.json   PIN-y poziomow (obsluguje strona, ESP ich nie zna)
  tools/card_dev/scen/full.json  wartosci scenariusza atrapy
  ui/lite/src/*             index.tpl.html, app.css, app.js

Uzycie: python3 tools/build_lite.py   (z korzenia repo)
"""
import gzip, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))

MM = J("ui", "gen", "model.min.json")
APP = J("ui", "gen", "app.json")
DM = J("data", "device_model.json")
LV = J("data", "access_levels.json")
FULL = J("tools", "card_dev", "scen", "full.json")
PID = MM["pids"]


def sc(pid):
    return (PID.get(pid) or [None] * 6)[5] or 1


def rnd(x):
    x = round(x, 3)
    return int(x) if x == int(x) else x


def split_unit(label):
    label = re.sub(r"\s+", " ", label).strip()
    m = re.search(r"\s*\[([^\]]*)\]\s*$", label)
    if m:
        return label[: m.start()].strip(), m.group(1).strip()
    return label, ""


def row(r, from_cfg=False):
    """[pid, etykieta, jednostka, rodzaj(0 liczba,1 przelacznik,2 wybor), poziom, min, max, krok, opcje|0, flagi(1=tylko odczyt), domyslna]"""
    pid = r["pid"]
    if not pid or r.get("kind") == "chart_or_special":
        return None
    s = sc(pid)
    lab, unit = split_unit(r.get("label_pl") or r.get("label") or "")
    opts = None
    o = r.get("options")
    if isinstance(o, list):                       # konfiguracja: [{v,label}]
        opts = [[x["v"], x["label"]] for x in o]
    elif isinstance(o, dict):                     # listy: {"0": etykieta|None}
        if any(v for v in o.values()):
            opts = [[int(k), v] for k, v in o.items()]
    elif isinstance(r.get("options_dialog"), list):   # radio: [tytul, opcja0, opcja1, ...]
        opts = [[i, v.strip()] for i, v in enumerate(r["options_dialog"][1:])]
    if opts and [x[1] for x in opts] == ["Wyłączone", "Włączone"]:
        opts = None
    kind = r.get("kind")
    ro = 0
    if lab == "Nazwa" and r.get("dialog") == "radio":   # edytor tekstu panelu: OPEN w RE
        ro = 1
        opts = None
    if kind == "switch":
        k = 2 if opts else 1
    elif kind == "enum" or opts:
        k = 2
        if not opts:
            k, opts = 0, None
    else:
        k = 0
    lo, hi = (r.get("min") or 0) * s, (r.get("max") or 0) * s
    st = r.get("step") if (r.get("step") or 0) > 0 else 1
    st = st * s
    dfl = r.get("default")
    return [pid, lab, unit, k, r.get("level_min") or 0, rnd(lo), rnd(hi), rnd(st), opts or 0, ro,
            rnd(dfl * s) if isinstance(dfl, (int, float)) else 0]


def rows(key):
    return [x for x in (row(r) for r in MM["lists"][key]) if x]


# ---- sekcje urzadzenia (kolejnosc wg wlasciciela) ----
ORDER = ["kociol", "palnik", "co1", "co2", "co3", "co4", "cwu", "bufor", "solary", "kaskada", "magazyn"]
MENU_ROW = {"co1": 2, "co2": 3, "co3": 4, "co4": 5, "cwu": 6, "solary": 7, "bufor": 8, "kaskada": 9, "magazyn": 10}
TITLE = {"magazyn": "Dodatkowy magazyn paliwa"}
secs, lists = [], {}
for sid in ORDER:
    d = APP["screens"][sid]
    cond = APP["menu"][MENU_ROW[sid]]["cond"] if sid in MENU_ROW else []
    s = {"id": sid, "t": TITLE.get(sid, d["t"]), "cond": [[c["pid"], c["op"], c["val"]] for c in cond]}
    for k in ("big", "pill", "status", "state", "stateP", "mode", "kv"):
        if k in d:
            s[k] = d[k]
    s["bar"] = [{k: b[k] for k in ("k", "p", "l", "c") if k in b} for b in d.get("bar", [])]
    secs.append(s)
    if not sid.startswith("co") or sid == "co1":
        lists[sid if sid != "co1" else "co"] = rows(d["list"])
cfg_rows = [x for x in (row(r, True) for r in APP["config"]) if x]
lists["cfg"] = cfg_rows
lists["stat"] = rows("0x11|STATYSTYKI|inst1")
for x in lists["stat"]:
    x[9] = 1

# ---- alarmy ----
alarm = {c: v["panel_text_pl"].strip() for c, v in DM["alarms"]["codes"].items()}

# ---- test wyjsc ----
PL = {"Pompa kotlowa": "Pompa kotłowa", "Wymiennik": "Wymiennik (czyszczenie)", "Dm. (dmuchawa)": "Dmuchawa",
      "WentWyc (wentylator wyciagowy)": "Wentylator wyciągowy", "Magazyn paliwa transport(1)": "Magazyn paliwa transport (1)",
      "Magazyn paliwa podajnik(2)": "Magazyn paliwa podajnik (2)", "Pompa cyrkulacyjna CWU": "Pompa cyrkulacyjna CWU"}
tests = []
for r in DM["outputs_test"]["rows"]:
    lab = r["label"]
    cond = None
    m = re.search(r"CO(\d)$", lab)
    if m:
        cond = ["0x2105", ">=", int(m.group(1))]
    elif "CWU" in lab:
        cond = ["0x2106", "!=", 0]
    elif "solarna" in lab:
        cond = ["0x2108", "!=", 0]
    elif lab.startswith("Magazyn"):
        cond = ["0x3525", "!=", 0]
    sl = r.get("slider")
    tests.append([PL.get(lab, lab), r["test_pid"], 1 if r["columns"][1] == "CLOSE" else 0,
                  sl["pid"] if sl else 0, cond or 0])

# ---- demo (atrapa przegladarkowa): wartosci scenariusza + konfiguracja z app.json ----
sched = {p for c in APP["schedules"]["circuits"] for p in c["pids"].values()}
demo = dict(APP["demo"]["values"])
demo.update({k: v for k, v in FULL.items() if k not in sched})
demo.update(APP["demo"]["config"])
demo["0x3664"] = 2213     # wersja sterownika (INFO), przyklad z RE: 2213 -> v2.213

cfgp = sorted({"0x2105", "0x2106", "0x2107", "0x2108", "0x350C", "0x3525", "0x3664"} |
              {k[4] for s in secs for k in s.get("kv", []) if len(k) > 4})
# warunki kv CO: pokojowa zalezy od 0x22A1+n-1
for n in range(1, 5):
    cfgp.append("0x%04X" % (0x22A1 + n - 1))
cfgp = sorted(set(cfgp))

D = {
    "secs": secs, "lists": lists, "alarm": alarm, "tests": tests,
    "status": APP["status"], "modes": [m["label"] for m in APP["program_modes"]],
    "levels": LV["levels"], "demo": demo, "cfgp": cfgp,
}
data_js = "const D=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ";"


def min_js(s):
    out = []
    for ln in s.splitlines():
        t = ln.strip()
        if not t or t.startswith("//"):
            continue
        out.append(t)
    return "\n".join(out)


def min_css(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([{};:,>])\s*", r"\1", s)
    return s.replace(";}", "}").strip()


src = os.path.join(ROOT, "ui", "lite", "src")
tpl = open(os.path.join(src, "index.tpl.html"), encoding="utf-8").read()
css = min_css(open(os.path.join(src, "app.css"), encoding="utf-8").read())
js = min_js(open(os.path.join(src, "app.js"), encoding="utf-8").read())
html = tpl.replace("/*CSS*/", css).replace("/*JS*/", data_js + "\n" + js)
dist = os.path.join(ROOT, "ui", "lite", "dist")
os.makedirs(dist, exist_ok=True)
raw = html.encode("utf-8")
open(os.path.join(dist, "index.html"), "wb").write(raw)
gz = gzip.compress(raw, 9, mtime=0)
open(os.path.join(dist, "index.html.gz"), "wb").write(gz)
print("index.html: %d B (%.1f KB), gzip: %d B (%.1f KB), budzet gz <= 90 KB: %s" % (
    len(raw), len(raw) / 1024, len(gz), len(gz) / 1024, "OK" if len(gz) <= 90 * 1024 else "PRZEKROCZONY"))
print("dane: %d B, js: %d B, css: %d B" % (len(data_js), len(js), len(css)))
