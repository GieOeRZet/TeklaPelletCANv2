#!/usr/bin/env python3
"""Generator tablic dla ESP z data/device_model.json (zrodlo prawdy; NIE edytowac wynikow recznie).
Wyjscie: esp/components/tekla_core/gen/model_pids.inc, model_levels.inc (tablica PID: typ, tryb, zakres, kodowanie zapisu) oraz ui/gen/model.min.json (dane dla strony: PID-y, listy NASTAW, stany wyjsc).
Uzycie: python3 tools/gen_esp_tables.py   (z katalogu repo)"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_keys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
m = json.load(open(os.path.join(ROOT, "data", "device_model.json"), encoding="utf-8"))
TY = {"u8": "TT_U8", "u16": "TT_U16", "s16": "TT_S16", "u32": "TT_U32", "u32?": "TT_U32"}
MO = {"setting": "PM_SETTING", "live": "PM_LIVE", "command": "PM_COMMAND", "mirror": "PM_MIRROR"}
def enc(pw):
    if not pw: return "WE_NONE", 1.0
    e = pw["encoding"]
    if e == "plain": return "WE_PLAIN", 1.0
    if e.startswith("raw = wyswietlana"): return "WE_SCALED", float(re.search(r"scale=([0-9.]+)", e).group(1))
    if e.startswith("indeks opcji"): return "WE_OPTION_INDEX", 1.0
    if e.startswith("przelacznik"): return "WE_SWITCH", 1.0
    return "WE_OTHER", 1.0
items = m["pids"]["items"]
NO_WRITE = {"0x0004", "0x0005"}   # numer zestawu parametrow i zadanie ustawien domyslnych (reset fabryczny) - nie wystawiamy przez API bez osobnej decyzji wlasciciela
OPENED = {h["pid"].lower() for h in (m.get("firmware_row_table") or {}).get("rows_not_in_any_panel_list", []) if h.get("pid")}
BLOCK = set()   # decyzja wlasciciela 2026-12-02: wszystkie parametry odblokowane do zapisu (dotad 37 parametrow spoza list panelu mialo WE_BLOCKED); zapis nadal tylko tokenem z uprawnieniem zapisu, w zakresie z modelu i z odczytem zwrotnym
lines = ["// GENEROWANE przez tools/gen_esp_tables.py z data/device_model.json - nie edytowac recznie",
         "// {pid, typ, tryb, min, max, kodowanie zapisu, skala}",
         "// WE_BLOCKED = zapis zabroniony (parametry poza listami panelu)",
         "// Odczyt stanu wyjsc: stan = (wartosc SDO & 0xFF) (patrz docs/ESP_API_V2.md 13.4)"]
rows = []; SCALE_ERR = []
for p in sorted(items, key=lambda x: int(x, 16)):
    v = items[p]; e, sc = enc(v.get("panel_write"))
    if p.lower() in BLOCK: e = "WE_BLOCKED"
    elif p.lower() == "0x2321": e = "WE_PLAIN"   # nazwa obwodu CO (tekst 4 znaki w u32 big-endian): kodowanie "indeks opcji" z modelu jest bledne dla tekstu (pomiar w emulatorze 2026-12-03), pozostale czesci nazwy 0x2325/0x2329 sa plain
    elif e == "WE_NONE" and v["mode"] == "setting" and p.lower() not in NO_WRITE and (v.get("format") or {}).get("scale") not in (None, 1, 1.0): e, sc = "WE_SCALED", float(v["format"]["scale"])   # brak ramki panelu (np. CO3/CO4), ale RE ma skale wyswietlania (format.scale, np. 0.1 jak dla CO1/CO2) - bez tego odczyt i zapis bylyby 10x za duze
    elif e == "WE_NONE" and v["mode"] in ("setting", "command") and p.lower() not in NO_WRITE: e = "WE_PLAIN"   # 2026-12-03: kazdy zapisywalny PID bez kodowania panelu (testy wyjsc, tryb/zasilanie kotla 0x2002/0x2005, parametry spoza list...) -> wartosc surowa = wartosc API, zakres min/max z modelu (INFERENCE: kodowanie plain); wczesniej NoEncoding = zapis odrzucany
    if e == "WE_PLAIN" and v["mode"] in ("setting", "command") and p.lower() not in NO_WRITE and gen_keys.name_decimal_div(v): e, sc = "WE_SCALED", 0.1   # konwencja nazw producenta ([dC]/[d%]/[dm/s]/[0.1%] = dziesiate; STRONG, decyzja wlasciciela 2026-12-07): zapis i odczyt kodowane x10 jak reszta nastaw dC
    fs = (v.get("format") or {}).get("scale")   # audyt: skala wyswietlania z RE (format.scale) PID-u ZAPISYWALNEGO musi zgadzac sie z kodowaniem zapisu (jak naprawiony wczesniej przypadek CO3/CO4) - inaczej odczyt i zapis bylyby 10x za duze/male; PID tylko do odczytu (np. 0x3171-3, RE 2026-12-08) ma skale wylacznie dla kluczy (tools/gen_keys.py)
    if fs not in (None, 1, 1.0) and v["mode"] in ("setting", "command") and not (e == "WE_SCALED" and abs(sc - float(fs)) < 1e-9): SCALE_ERR.append("%s %s: format.scale=%s, kodowanie=%s skala=%s" % (p, v["name_en"], fs, e, sc))
    if e == "WE_SCALED" and v["mode"] not in ("setting", "command"): SCALE_ERR.append("%s: WE_SCALED dla PID-u niezapisywalnego" % p)
    rows.append("  {0x%04X, %s, %s, %dLL, %dLL, %s, %sf}, /* %s */" % (int(p, 16), TY.get(v["type"], "TT_U32"), MO.get(v["mode"], "PM_LIVE"), int(v["min"]), int(v["max"]), e, repr(sc), v["name_en"].replace("*/", "* /")))
if SCALE_ERR:
    print("BLAD SPOJNOSCI SKAL:\n  " + "\n  ".join(SCALE_ERR)); raise SystemExit(1)
GEN = os.path.join(ROOT, "esp", "components", "tekla_core", "gen")
os.makedirs(GEN, exist_ok=True)
open(os.path.join(GEN, "model_pids.inc"), "w", encoding="utf-8").write("\n".join(lines + rows) + "\n")
# poziomy PIN (level_min) per PID z list NASTAW
lv = {}
for k, rowsl in (m["lists"]["items"].items() if isinstance(m["lists"], dict) else []):
    for r in rowsl:
        if r.get("pid") and r.get("level_min") is not None: lv[int(r["pid"], 16)] = min(lv.get(int(r["pid"], 16), 9), int(r["level_min"]))
open(os.path.join(GEN, "model_levels.inc"), "w", encoding="utf-8").write("// GENEROWANE: {pid, level_min} z list NASTAW; PID bez wpisu = poziom 3\n" + "\n".join("  {0x%04X, %d}," % (p_, l) for p_, l in sorted(lv.items())) + "\n")
# listy NASTAW: klucz listy -> PIDy wierszy (odczyt wartosci listy przez ESP)
LA, LT = [], []
for i, (k, rowsl) in enumerate(m["lists"]["items"].items()):
    ps = [int(r["pid"], 16) for r in rowsl if r.get("pid")]
    LA.append("static const uint16_t kListPids%d[] = {%s};" % (i, ", ".join("0x%04X" % x for x in ps)))
    LT.append('  {"%s", kListPids%d, %d},' % (k, i, len(ps)))
open(os.path.join(GEN, "model_lists.inc"), "w", encoding="utf-8").write("// GENEROWANE: listy NASTAW (klucz listy -> PIDy wierszy); wymaga struct ListDef przed include\n" + "\n".join(LA) + "\nstatic const ListDef kLists[] = {\n" + "\n".join(LT) + "\n};\nstatic const size_t kListCount = sizeof(kLists) / sizeof(kLists[0]);\n")
# ---- dane dla strony
rs = m.get("real_panel_screens", {})
bb = rs.get("bottom_bar_static_2026_11_25", {})
ui = {"firmware_sha256": m.get("firmware_sha256"),
      "pids": {p: [v["name_en"], v["type"], v["mode"], v["min"], v["max"], (v.get("format") or {}).get("scale") or 1] for p, v in items.items()},
      "lists": m["lists"]["items"] if isinstance(m["lists"], dict) and "items" in m["lists"] else m["lists"],
      "outputs": bb.get("pary_test_stan", {}).get("pary", []),
      "status_tables": rs.get("status_tables_from_binary_2026_11_25", {}),
      "mixer": bb.get("KOCIOL", {}).get("cells", [])}
os.makedirs(os.path.join(ROOT, "ui", "gen"), exist_ok=True)
json.dump(ui, open(os.path.join(ROOT, "ui", "gen", "model.min.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("PID:", len(rows), "model.min.json:", os.path.getsize(os.path.join(ROOT, "ui", "gen", "model.min.json")), "B")
# klucze opisowe zamiast PID (data/keys.json + gen/model_keys.inc) - po zapisaniu model_pids.inc (stad kodowania i skale zapisu); szczegoly: tools/gen_keys.py, docs/KLUCZE_ZAMIAST_PID.md
gen_keys.generate()
