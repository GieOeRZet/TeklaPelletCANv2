#!/usr/bin/env python3
"""Test porownawczy "numer czy nazwa": klient na PID-ach i klient na kluczach musza zobaczyc te sama wartosc (docs/KLUCZE_ZAMIAST_PID.md, sekcja 9).
Strona PID = skala modulu (gen/model_pids.inc, zestaw 'na zywo' z live.hpp) razem z poprawkami, ktore klienci robia dzis sami (Compat.kt, karta classic, portal WWW, katalog HA). Strona kluczy = `div` z data/keys.json.
Dekodowanie i ramki zapisu dla wszystkich kluczy sprawdza osobno test_core.cpp. Uzycie: python3 tools/test_klucze.py (kod wyjscia 1 = rozbieznosc)."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rd(p): return open(os.path.join(ROOT, p), encoding="utf-8").read()


# Modul oddaje po numerze wartosc surowa, a klucz ma skale; zaden dzisiejszy klient tych PID-ow nie pokazuje, wiec nikt ich nie przelicza (kazdy inny wpis bylby cicha zmiana wartosci przy przejsciu na klucze).
RAW_BY_PID = {0x371C: "sprawnosc [d%]", 0x371D: "cel tlenu [0.1%]", 0x371F: "tlen usredniony [0.1%]", 0x372E: "[m%]"}
CLIENT_DIV = {0x2120: 100}   # tlen: Android, portal WWW i karta modern dziela przez 100 (sprawdzane nizej)
errors = []
keys = {int(e["pid"], 16): (k, e) for k, e in json.loads(rd("data/keys.json"))["keys"].items()}
enc = {int(p, 16): float(s) if e == "WE_SCALED" else 1.0
       for p, e, s in re.findall(r"^  \{0x([0-9A-F]{4}), \w+, \w+, -?\d+LL, -?\d+LL, (\w+), ([0-9.e+-]+)f\}", rd("esp/components/tekla_core/gen/model_pids.inc"), re.M)}
live = {int(p, 16): 10 if k in ("LK_DC", "LK_D10") else 1 for p, k in re.findall(r"\{0x([0-9A-F]{4}), (LK_\w+),", rd("esp/components/tekla_core/include/tekla/live.hpp"))}
compat = rd("android/app/src/main/java/pl/tekla/pellet/Compat.kt")


def pids_in(text): return {int(p, 16) for p in re.findall(r'"0x([0-9A-Fa-f]{4})"', re.sub(r"//.*", "", text))}


dc = pids_in(re.search(r"val DC_PIDS = setOf\((.*?)\n?val ", compat, re.S).group(1))
factor = pids_in(re.search(r"val DISPLAY_FACTOR[^\n]*", compat).group(0))
card = pids_in(re.search(r"const DISPLAY_FACTOR = \{[^}]*\}", rd("custom_components/pelletcan/www/pelletcan-classic-card.js")).group(0))
portal = re.compile(re.search(r"const DC = /(.*?)/;", rd("ui/lite/src/app.js")).group(1))
portal = {p for p in keys if portal.match("0x%04X" % p)}
ha = {int(e["pid"], 16) for e in json.loads(rd("custom_components/pelletcan/catalog.json"))["pids"] if e.get("factor") == 0.1}
if not (len(enc) == len(keys) and live and dc and factor): errors.append("nie odczytano tabel zrodlowych (PID %d, klucze %d, na zywo %d, dC %d, czynniki %d)" % (len(enc), len(keys), len(live), len(dc), len(factor)))
if portal != dc: errors.append("portal WWW i Android dziela przez 10 inne PID-y: %s" % sorted(map(hex, portal ^ dc)))
if not (factor == card == ha): errors.append("czynnik 0.1 rozni sie miedzy Androidem, karta i katalogiem HA")

clients = {"Android": "".join(rd(os.path.relpath(os.path.join(d, f), ROOT)) for d, _, fs in os.walk(os.path.join(ROOT, "android/app/src/main/java")) for f in fs if f.endswith(".kt")),
           "portal WWW": rd("ui/lite/src/app.js"), "karta classic": rd("custom_components/pelletcan/www/pelletcan-classic-card.js"), "karta modern": rd("custom_components/pelletcan/www/pelletcan-modern-card.js"), "katalog HA": rd("custom_components/pelletcan/catalog.json")}
for name, text in clients.items():
    for pid in RAW_BY_PID:
        if re.search("0x%04X" % pid, text, re.I): errors.append("%s uzywa 0x%04X bez przeliczenia: ustal skale klienta" % (name, pid))
if not re.search(r'rn\("0x2120"\)\?\.let \{ f1\(it / 100\.0', compat): errors.append("Android nie dzieli juz tlenu 0x2120 przez 100")

checked = 0
for pid, (key, e) in sorted(keys.items()):
    if pid in live: div = live[pid]
    elif pid in CLIENT_DIV: div = CLIENT_DIV[pid]
    else: div = round(1 / enc[pid], 6) * (10 if pid in dc or pid in factor else 1)
    checked += 1
    if pid in RAW_BY_PID:
        if div == e["div"]: errors.append("%s: juz zgodne, usun z RAW_BY_PID" % key)
    elif div != e["div"]: errors.append("%s (0x%04X): klient na PID-ach dzieli przez %g, klucz przez %d" % (key, pid, div, e["div"]))
print("klucze: %d sprawdzonych, znane wartosci surowe po numerze: %d, bledow: %d" % (checked, len(RAW_BY_PID), len(errors)))
for x in errors: print("  BLAD " + x)
sys.exit(1 if errors else 0)
