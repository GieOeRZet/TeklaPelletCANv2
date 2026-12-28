#!/usr/bin/env python3
"""Dane klientow (karty HA i Android) pod nazwami parametrow (docs/KLUCZE_ZAMIAST_PID.md, etapy 3 i 4): zamienia numery rejestrow na klucze ze slownika data/keys.json.
Zrodla z numerami to ui/gen/app.json i ui/gen/model.min.json; stad powstaja kopie w www/ kart i w assets/ Androida (portal WWW sklada tools/build_lite.py). www/rules.json i www/model.json sa tlumaczone w miejscu (gen_card_rules.py zapisuje reguly po numerach i na koncu wola ten skrypt; ponowne uruchomienie niczego nie zmienia).
Wartosci pod nazwami sa juz w jednostkach z ekranu, wiec z regul znika przelicznik surowego odczytu (`k`), a statystyki tlenu dostaja skale 0.1 (jedno miejsce po przecinku).
Uzycie: python3 tools/gen_client_data.py [--check]   (--check: kod wyjscia 1, gdy pliki sa nieaktualne)"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WWW = os.path.join(ROOT, "custom_components", "pelletcan", "www")
ANDROID = os.path.join(ROOT, "android", "app", "src", "main", "assets")
PID = re.compile(r"\b0x[0-9A-Fa-f]{4}\b")


def key_map():
    keys = json.load(open(os.path.join(ROOT, "data", "keys.json"), encoding="utf-8"))["keys"]
    return {e["pid"].upper(): k for k, e in keys.items()}


def translate(o, key):
    if isinstance(o, dict): return {translate(k, key): translate(v, key) for k, v in o.items()}
    if isinstance(o, list): return [translate(v, key) for v in o]
    if isinstance(o, str): return PID.sub(lambda m: key.get(m.group(0).upper(), m.group(0)), o)
    return o


def drop_raw_scale(o):
    """Reguly: `k` = przelicznik surowej liczby z odczytu po numerze; po nazwie wartosc jest juz przeliczona."""
    if isinstance(o, list): return [drop_raw_scale(v) for v in o]
    if not isinstance(o, dict): return o
    return {k: drop_raw_scale(v) for k, v in o.items() if not (k == "k" and ("p" in o or "op" in o))}


def load(*p): return json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))


def model_min():
    mm = translate(load("ui", "gen", "model.min.json"), key_map())
    for r in mm["lists"]["0x11|STATYSTYKI|inst1"]:
        if r["pid"] and "average_oxygen" in r["pid"]: mm["pids"][r["pid"]][5] = 0.1
    return mm


def main():
    key, app, mm = key_map(), translate(load("ui", "gen", "app.json"), key_map()), model_min()
    out = {(WWW, "app.json"): app, (WWW, "model.min.json"): mm, (ANDROID, "app.json"): app, (ANDROID, "model.min.json"): mm,
           (WWW, "model.json"): translate(load(WWW, "model.json"), key),
           (WWW, "rules.json"): drop_raw_scale(translate(load(WWW, "rules.json"), key))}
    out = {k: json.dumps(v, ensure_ascii=False, separators=(",", ":")) for k, v in out.items()}
    for name, text in out.items():
        left = PID.search(text)
        if left: sys.exit("%s: numer %s nie ma nazwy w data/keys.json" % (name[1], left.group(0)))
    out[(ANDROID, "keymap.json")] = open(os.path.join(ROOT, "custom_components", "pelletcan", "keymap.json"), encoding="utf-8").read()   # numery dla modulow ze starszym slownikiem (do etapu 5)
    stale = []
    for (folder, name), text in out.items():
        path = os.path.join(folder, name)
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
            stale.append(os.path.relpath(path, ROOT))
            if "--check" not in sys.argv: open(path, "w", encoding="utf-8").write(text)
    print("dane klientow:", ("nieaktualne: " if "--check" in sys.argv else "zapisane: ") + ", ".join(stale) if stale else "aktualne")
    if stale and "--check" in sys.argv: sys.exit(1)


if __name__ == "__main__": main()
