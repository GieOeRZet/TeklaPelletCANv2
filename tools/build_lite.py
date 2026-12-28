#!/usr/bin/env python3
"""Buduje portal WWW modulu (jedna strona, bez zasobow zewnetrznych) w dwoch wariantach:
  ui/lite/dist/index.html       demo: strona z atrapa w przegladarce (?mock=1, *.github.io, file://)
  esp/main/portal.html.gz       produkcja: bez atrapy i danych demo; wkompilowana w firmware (EMBED_FILES), serwowana pod /
CI sprawdza, ze oba pliki sa aktualne (--check).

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

import gen_client_data

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))

KEY = gen_client_data.key_map()   # portal zna tylko nazwy parametrow (docs/KLUCZE_ZAMIAST_PID.md, etap 4)
MM = gen_client_data.model_min()
APP = gen_client_data.translate(J("ui", "gen", "app.json"), KEY)
DM = J("data", "device_model.json")
DM["outputs_test"] = gen_client_data.translate(DM["outputs_test"], KEY)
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
        return label[: m.start()].strip(), {"C": "°C"}.get(m.group(1).strip(), m.group(1).strip())
    return label, ""


def row(r, from_cfg=False):
    """[pid, etykieta, jednostka, rodzaj(0 liczba,1 przelacznik,2 wybor,3 nazwa CO,4 wykres), poziom, min, max, krok, opcje|0 (4: lista PID), flagi(1=tylko odczyt), domyslna]"""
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
    if (r.get("label_en") or "").startswith("CH circuit name part1"):   # nazwa obwodu: 3 x u32 big-endian (Compat.kt CoName, MEASURED)
        return [pid, lab, "", 3, r.get("level_min") or 0, 0, 0, 1, 0, 0, 0]
    if r.get("dialog") == "slider":   # panel: okno z suwakiem, nie lista (np. liczba obwodow, stopnie mocy; list_dialogs.json MEASURED)
        opts, kind = None, "number"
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


# wiersze-wykresy (5 punktow 20..100 %), jak CHART_ROWS w Androidzie i kartach: {lista: {idx: (etykieta, poziom, pidy)}}
CHARTS = {"0x00|KOCIOL|inst1": {3: ("Wentylator wspomagający", 1, ["palnik.exh_fan_char_1", "palnik.exh_fan_char_2", "palnik.exh_fan_char_3", "palnik.exh_fan_char_4", "palnik.exh_fan_char_5"])},
          "0x0A|PALNIK|inst1": {5: ("Moc dmuchawy modulacja", 1, ["palnik.blower_char_1", "palnik.blower_char_2", "palnik.blower_char_3", "palnik.blower_char_4", "palnik.blower_char_5"])}}


def rows(key):
    out, ch = [], CHARTS.get(key, {})
    for i, r in enumerate(MM["lists"][key]):
        if i in ch:
            lab, lv, ps = ch[i]
            out.append([ps[0], lab, "%", 4, lv, 0, 100, 1, ps, 0, 0])
            continue
        x = row(r)
        if x:
            out.append(x)
    return out


# ---- sekcje urzadzenia (kolejnosc wg wlasciciela) ----
ORDER = ["kociol", "palnik", "co1", "co2", "co3", "co4", "cwu", "bufor", "solary", "kaskada", "magazyn"]
MENU_ROW = {"co1": 2, "co2": 3, "co3": 4, "co4": 5, "cwu": 6, "solary": 7, "bufor": 8, "kaskada": 9, "magazyn": 10}
TITLE = {"magazyn": "Dodatkowy magazyn paliwa"}
secs, lists = [], {}
for sid in ORDER:
    d = APP["screens"][sid]
    cond = APP["menu"][MENU_ROW[sid]]["cond"] if sid in MENU_ROW else []
    s = {"id": sid, "t": TITLE.get(sid, d["t"]), "cond": [[c["pid"], c["op"], c["val"]] for c in cond]}
    for k in ("big", "pill", "status", "state", "stateP", "mode", "kv", "sched"):
        if k in d:
            s[k] = d[k]
    if sid == "cwu":   # cwu.needed_temp: panel pokazuje je tylko na ekranie WODA (bez podpisu, od poziomu 1), nie w nastawach; decyzja wlasciciela 2026-12-22: nie pokazujemy
        s["kv"] = [k for k in s["kv"] if k[1] != "cwu.needed_temp"]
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
        cond = ["konfiguracja.heating_configuration", ">=", int(m.group(1))]
    elif "CWU" in lab:
        cond = ["konfiguracja.hot_water_configuration", "!=", 0]
    elif "solarna" in lab:
        cond = ["konfiguracja.solar_configuration", "!=", 0]
    elif lab.startswith("Magazyn"):
        cond = ["konfiguracja.additional_fuel_storage", "!=", 0]
    sl = r.get("slider")
    tests.append([PL.get(lab, lab), r["test_pid"], 1 if r["columns"][1] == "CLOSE" else 0,
                  sl["pid"] if sl else 0, cond or 0])

# ---- demo (atrapa przegladarkowa): wartosci scenariusza + konfiguracja z app.json ----
sched = {p for c in APP["schedules"]["circuits"] for p in c["pids"].values()}
demo = dict(APP["demo"]["values"])
demo.update({k: v for k, v in FULL.items() if k not in sched})
demo.update(APP["demo"]["config"])
demo["system.soft_version"] = 2213     # wersja sterownika (INFO), przyklad z RE: 2213 -> v2.213

cfgp = sorted({"konfiguracja.heating_configuration", "konfiguracja.hot_water_configuration", "konfiguracja.buffer_configuration", "konfiguracja.solar_configuration", "konfiguracja.is_this_device_cascade_master", "konfiguracja.additional_fuel_storage", "system.soft_version"} |
              {k[4] for s in secs for k in s.get("kv", []) if len(k) > 4})
# warunki kv CO: pokojowa zalezy od rodzaju czujnika
for n in range(1, 5):
    cfgp.append("co%d.room_temp_sensor_type" % n)
cfgp = sorted(set(cfgp))

D = {
    "secs": secs, "lists": lists, "alarm": alarm, "tests": tests,
    "status": APP["status"], "modes": [m["label"] for m in APP["program_modes"]],
    "levels": LV["levels"], "dev": LV["dev"]["pin"], "cfgp": cfgp,
    "models": APP["re"]["tables"]["model_names"]["items"],
    "sched": {c["id"]: [c["pids"][d] for d in APP["schedules"]["days"]] for c in APP["schedules"]["circuits"]},
    "days": APP["schedules"]["day_names"],
}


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


def build(with_mock):
    src = os.path.join(ROOT, "ui", "lite", "src")
    rd = lambda n: open(os.path.join(src, n), encoding="utf-8").read()
    js = rd("app.js")
    d = dict(D)
    if with_mock:
        d["demo"] = demo
        js = rd("mock.js") + "\n" + js
    data_js = "const D=" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";"
    html = rd("index.tpl.html").replace("/*CSS*/", min_css(rd("app.css"))).replace("/*JS*/", data_js + "\n" + min_js(js))
    return html.encode("utf-8")


demo_html = build(True)
prod = build(False)
gz = bytearray(gzip.compress(prod, 9, mtime=0))
gz[9] = 255   # pole OS naglowka gzip zalezy od wersji Pythona - stala wartosc = plik identyczny w CI i lokalnie
OUT = {os.path.join(ROOT, "ui", "lite", "dist", "index.html"): demo_html, os.path.join(ROOT, "esp", "main", "portal.html.gz"): bytes(gz)}
LIMIT = 40 * 1024
if "--check" in sys.argv:   # gz porownywany po rozpakowaniu (zlib moze dac inny strumien w innej wersji)
    bad = []
    for f, b in OUT.items():
        cur = open(f, "rb").read() if os.path.exists(f) else b""
        if (gzip.decompress(cur) != prod) if f.endswith(".gz") and cur else cur != b:
            bad.append(os.path.relpath(f, ROOT))
    if bad:
        sys.exit("nieaktualne: %s - uruchom python3 tools/build_lite.py" % ", ".join(bad))
    print("portal WWW aktualny")
else:
    for f, b in OUT.items():
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, "wb").write(b)
if len(gz) > LIMIT:
    sys.exit("portal gz %d B > limit %d B" % (len(gz), LIMIT))
print("demo: %.1f KB, produkcja: %.1f KB, gzip w firmware: %.1f KB (limit %d KB)" % (len(demo_html) / 1024, len(prod) / 1024, len(gz) / 1024, LIMIT // 1024))
