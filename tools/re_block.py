#!/usr/bin/env python3
"""Blok `re` dla klientow (app.json -> klucz "re"): postac konsumowalna ustalen RE z 2026-12-08, wyprowadzona z sekcji `uzupelnienia_re` modelu produktowego (data/device_model.json;
zrodlo: analiza/.../ui_model/model_uzupelnienia_re.json, builder analiza/tools/build_model_uzupelnienia_re.py) i z tabeli kluczy (data/keys.json).
Zasady: (1) obok kazdego pola z adresem rejestru dopisujemy klucz opisowy ("pid" -> "key", "pid2" -> "key2", "*_pid" -> "*_key", "pids"/"ps" -> "keys"/"ps_keys", "lo"/"hi" -> "lo_key"/"hi_key"),
zeby klienci mogli przejsc na klucze bez zmiany tresci (docs/KLUCZE_ZAMIAST_PID.md); (2) etykieta dowodu `ev` skrocona do etykiet (MEASURED/STRONG/...), dluzsze uzasadnienia zostaja w analiza/;
(3) pola wewnetrzne RE (adresy setterow) pomijane. Uzycie: from re_block import build; build() -> dict."""
import json, os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SKIP = {"setter", "was_ev", "was", "width_ev", "fmt_rule_internal"}
LABELS = re.compile(r"^((?:MEASURED|STRONG|INFERENCE|OPEN|REJECTED|FACT-STATIC)(?:\s*[+/]\s*(?:MEASURED|STRONG|INFERENCE|OPEN|REJECTED|FACT-STATIC))*)")
PIDRE = re.compile(r"^0x[0-9A-Fa-f]{4}$")
SECTIONS = ("tables", "info", "bufor", "kaskada", "magazyn", "home", "editors")


def short_ev(s):
    m = LABELS.match(s.strip())
    return m.group(1).replace(" ", "") if m else s


def build():
    m = json.load(open(os.path.join(ROOT, "data", "device_model.json"), encoding="utf-8"))["uzupelnienia_re"]
    keys = json.load(open(os.path.join(ROOT, "data", "keys.json"), encoding="utf-8"))["keys"]
    p2k = {e["pid"].upper().replace("0X", "0x"): k for k, e in keys.items()}
    kof = lambda p: p2k.get("0x" + p[2:].upper())

    def walk(o):
        if isinstance(o, list): return [walk(x) for x in o]
        if not isinstance(o, dict): return o
        out = {}
        for k, v in o.items():
            if k in SKIP: continue
            if k == "ev" and isinstance(v, str): out[k] = short_ev(v); continue
            out[k] = walk(v)
            if isinstance(v, str) and PIDRE.match(v):
                kk = kof(v)
                if kk:
                    if k == "pid": out["key"] = kk
                    elif k == "pid2": out["key2"] = kk
                    elif k.endswith("_pid"): out[k[:-4] + "_key"] = kk
                    elif k in ("lo", "hi"): out[k + "_key"] = kk
            elif isinstance(v, list) and len(v) == 3 and isinstance(v[0], str) and PIDRE.match(v[0]) and v[1] in ("==", "!=", ">=", "<=", ">", "<"):   # warunek [pid, op, wartosc]
                if kof(v[0]): out[k + "_key"] = kof(v[0])
            elif isinstance(v, list) and v and all(isinstance(x, str) and PIDRE.match(x) for x in v):
                ks = [kof(x) for x in v]
                if all(ks): out["keys" if k == "pids" else k + "_keys"] = ks
        return out

    blk = {k: walk(m[k]) for k in SECTIONS}
    # obwody CO: klucze trzech czesci nazwy dla instancji 1..4 (PID = baza + n - 1)
    parts = [int(x["base_pid"], 16) for x in m["editors"]["name_dialog"]["parts"]]
    blk["editors"]["name_dialog"]["keys_by_instance"] = {"co%d" % n: [kof("0x%04X" % (b + n - 1)) for b in parts] for n in range(1, 5)}
    blk["version"] = 1
    blk["date"] = m["date"]
    blk["doc"] = "docs/DANE_MODEL_ZMIANY_2026-12-08.md"
    blk["evidence"] = "MEASURED+STRONG; pola ev przy pozycjach (FACT-STATIC/INFERENCE/OPEN)"
    return blk


if __name__ == "__main__":
    b = build(); print(len(json.dumps(b, ensure_ascii=False, separators=(",", ":"))), "B", list(b))
