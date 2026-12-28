#!/usr/bin/env python3
"""Test nazw parametrow u klientow (docs/KLUCZE_ZAMIAST_PID.md, sekcje 9 i 11):
1. klienci (karty HA, portal WWW, Android) i ich dane nie zawieraja numerow rejestrow, a kazda uzyta nazwa jest w slowniku data/keys.json;
2. dla modulow ze starszym slownikiem (keymap.json: numer i dzielnik) wartosc po numerze i po nazwie jest ta sama: /api/params (gen/model_pids.inc) i zestaw 'na zywo' (live.hpp).
Dekodowanie i ramki zapisu dla wszystkich kluczy sprawdza osobno test_core.cpp. Uzycie: python3 tools/test_klucze.py (kod wyjscia 1 = blad)."""
import glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rd(p): return open(os.path.join(ROOT, p), encoding="utf-8").read()


errors = []
keys = json.loads(rd("data/keys.json"))["keys"]
WWW, ANDROID = "custom_components/pelletcan/www/", "android/app/src/main/"
files = ["ui/lite/src/app.js", "custom_components/pelletcan/catalog.json"] + [os.path.relpath(p, ROOT) for g in (WWW + "pelletcan-*-card.js", WWW + "*.json", ANDROID + "java/**/*.kt", ANDROID + "assets/*.json") for p in glob.glob(os.path.join(ROOT, g), recursive=True)]
files = [f for f in files if os.path.basename(f) != "keymap.json"]   # jedyny plik z numerami (przejsciowo, do etapu 5)
numbers = {e["pid"].lower() for e in keys.values()}
groups = "|".join(sorted({k.split(".")[0] for k in keys}))
used = set()
for f in files:
    text = rd(f)
    left = sorted({m for m in re.findall(r"\b0x[0-9A-Fa-f]{4}\b", text) if m.lower() in numbers})
    if left: errors.append("%s: numery rejestrow zamiast nazw: %s" % (f, ", ".join(left[:5])))
    for name in re.findall(r"""["'`]((?:%s|co\$n|co\$i|co\$it|co\$\{\w+\})\.[a-z][a-z0-9_]*(?:\$\{?\w+\}?[a-z0-9_]*)?)["'`]""" % groups, text):
        name = re.sub(r"\$\{\w+\}|\$(?:it|n|i)\b", "1", name)
        used.add(name)
        if name not in keys and not any(k.startswith(name) for k in keys): errors.append("%s: nazwy %s nie ma w slowniku" % (f, name))
if len(files) < 20 or len(used) < 200: errors.append("za malo danych do sprawdzenia (pliki %d, nazwy %d)" % (len(files), len(used)))

keymap = json.loads(rd("custom_components/pelletcan/keymap.json"))["keys"]
scale = {int(p, 16): float(s) if e == "WE_SCALED" else 1.0
         for p, e, s in re.findall(r"^  \{0x([0-9A-F]{4}), \w+, \w+, -?\d+LL, -?\d+LL, (\w+), ([0-9.e+-]+)f\}", rd("esp/components/tekla_core/gen/model_pids.inc"), re.M)}
live = {int(p, 16): 10 if k in ("LK_DC", "LK_D10") else 1 for p, k in re.findall(r"\{0x([0-9A-F]{4}), (LK_\w+),", rd("esp/components/tekla_core/include/tekla/live.hpp"))}
if not (len(scale) == len(keys) == len(keymap) and live): errors.append("nie odczytano tabel (modul %d, slownik %d, keymap %d, na zywo %d)" % (len(scale), len(keys), len(keymap), len(live)))
for key, e in sorted(keys.items()):
    pid, (num, div) = int(e["pid"], 16), keymap.get(key, ("", 0))
    if num.lower() != e["pid"].lower(): errors.append("%s: inny numer w keymap.json" % key); continue
    by_number = round(1 / scale.get(pid, 1.0), 6) * div
    if by_number != e["div"]: errors.append("%s: po numerze wartosc jest dzielona przez %g, po nazwie przez %d" % (key, by_number, e["div"]))
    if live.get(pid, e["div"]) != e["div"]: errors.append("%s: zestaw 'na zywo' dzieli przez %d, nazwa przez %d" % (key, live[pid], e["div"]))
print("klucze: %d w slowniku, %d nazw w %d plikach klientow, bledow: %d" % (len(keys), len(used), len(files), len(errors)))
for x in errors: print("  BLAD " + x)
sys.exit(1 if errors else 0)
