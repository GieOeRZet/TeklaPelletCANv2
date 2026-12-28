#!/usr/bin/env python3
"""Generator kluczy opisowych ("klucze zamiast PID"): data/device_model.json -> data/keys.json + esp/components/tekla_core/gen/model_keys.inc.

Zrodlo prawdy o urzadzeniu = data/device_model.json (655 PID). Klucz ma postac 'grupa.nazwa' (jedna kropka, male litery, cyfry, '_'), np. 'kociol.set_manual_temp',
'co2.comf_temp_set', 'cwu.comfort_temperature'. Grupa = ekran/obszar panelu (po polsku); nazwa = slug z name_en modelu (po angielsku, bez jednostek).
Klucze sa STABILNE: jesli data/keys.json juz istnieje, PID-y, ktore maja w nim klucz, ZACHOWUJA go (zmiana algorytmu nie przemianowuje kluczy uzywanych przez klientow);
nowe PID-y dostaja klucz wg regul; '--rebuild' generuje wszystko od nowa (tylko swiadomie, przy zmianie schematu).

Uruchamianie: normalnie przez 'python3 tools/gen_esp_tables.py' (ten wywoluje generate() po zapisaniu model_pids.inc, z ktorego bierze kodowania i skale zapisu).
Samodzielnie: 'python3 tools/gen_keys.py [--rebuild]' (wymaga aktualnego model_pids.inc).

Skala (div): wartosc API = surowa / div. Zrodla w kolejnosci: kodowanie zapisu WE_SCALED z modelu (RE MEASURED/STRONG) -> format.scale modelu -> rodzaj odczytu 'na zywo'
(LK_DC/LK_D10 z live.hpp = /10, stosowany przez /api/state od poczatku) -> konwencja nazw producenta ([dC], [d%], [dm/s], [0.1%] = /10; STRONG) -> 1. PID z jednostka dziesietna w nazwie (dC, dS, dkW, d%, 0.1...), a bez skali w modelu - NIE zgadujemy:
div=1 i flaga scale_unconfirmed (lista w docs/KLUCZE_ZAMIAST_PID.md).

RE 2026-12-08 (model: sekcja `uzupelnienia_re`): `key_names` (PID -> nowy klucz, nadpisuje zapisany, tylko PRZED zamrozeniem katalogu), `key_notes` (uwagi do kluczy -> `re_notes` w data/keys.json),
`pids[*].format` ze skala/jednostka dla PID-ow tylko do odczytu (np. 0x3171-3). ZAMROZENIE katalogu: `python3 tools/gen_keys.py --freeze` zapisuje data/keys_freeze.json (klucz -> PID);
od tej chwili generator PRZERYWA, gdy zamrozony klucz zniknie albo zmieni PID (nowe klucze sa dozwolone). Szczegoly: docs/KLUCZE_ZAMIAST_PID.md, sekcja 7."""
import datetime, hashlib, json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GEN = os.path.join(ROOT, "esp", "components", "tekla_core", "gen")
KEYS_JSON = os.path.join(ROOT, "data", "keys.json")
FREEZE_JSON = os.path.join(ROOT, "data", "keys_freeze.json")
KEY_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
PID_RE = re.compile(r"0x[0-9A-Fa-f]{4}")

# Skale z RE 2026-12-08 (model: uzupelnienia_re.pid_formats), ktorych aktywacja wymaga aktualizacji testu rdzenia (esp/components/tekla_core/test/test_core.cpp, wiersz z lista
# 'dalej niepotwierdzone': na liscie jest jeszcze 0x3171 jako div==1 + KF_SCALE_UNCONFIRMED). Plik testu nie nalezy do wlasciciela tego generatora, wiec do czasu poprawki testu
# skale (i jednostka) PID-ow z `pid_formats` o skali != 1 NIE sa stosowane (klucze zostaja jak dotad: div 1, scale_unconfirmed); lista oczekujacych jest w data/keys.json -> re_pending.
# Po usunieciu 0x3171 z listy w ttescie ustawic True i uruchomic 'python3 tools/gen_esp_tables.py' (klucze maja wtedy div 10, jednostke degC, bez flagi niepotwierdzonej).
RE_SCALES_ACTIVE = True

GROUPS = ["kociol", "palnik", "co1", "co2", "co3", "co4", "cwu", "bufor", "solary", "kaskada", "magazyn", "statystyki", "konfiguracja", "alarmy", "test_wyjsc", "system"]
LIST_GROUP = {"KOCIOL": "kociol", "OGRZEWANIE": "co", "CWU": "cwu", "SOLARY": "solary", "BUFOR": "bufor", "KASKADA": "kaskada", "MAGAZYN": "magazyn", "PALNIK": "palnik", "KONFIGURACJA": "konfiguracja", "STATYSTYKI": "statystyki"}
# PID spoza list panelu: grupa wg nazwy (pierwsza pasujaca regula); brak dopasowania = system
NAME_RULES = [
    (r"^(language|parameters set|default settings|compatibility|weather|device type|soft\. version|igne|ssid |key part|sound alarm|settings recovered|is reset|is summer|.*service date|videroom|can io|lambda module|vide room|radiogateway|airflowmeter . sw|inside temp)", "system"),
    (r"^(ch |room )", "co"),
    (r"^remote boiler|^cascade", "kaskada"),
    (r"^(external fuel|ext\. fuel)", "magazyn"),
    (r"^(hot water|hw1)", "cwu"),
    (r"^buffer", "bufor"),
    (r"^solar", "solary"),
    (r"^(statistics|total fuel|user fuel|how much fuel|total grate)", "statystyki"),
    (r"^(is fuel reserve|reserve sensor)", "magazyn"),
    (r"^(outside temp|out temp)", "konfiguracja"),
    (r"^boiler", "kociol"),
    (r"^(burner|current burner|power regulator|blower|exh\. fan|exhaust|egt|lambda|oxygen|airflow|min airflow|grate|exchanger|igniter|pellet|burning|fuel consumption|nominal|sec\. air|modulation|fireup|incandescing|pause|pwr reg|virt\.|sweep|refueling|clean |time to grate|is grate|state on closing|min egt|max exh|min fire|blower|start burning|stop burning|boiler image|storage feeder|settings)", "palnik"),
]
STRIP = {"kociol": r"^boiler_", "palnik": r"^burner_", "cwu": r"^(hot_water_1_|hot_water_|hw1_)", "co": r"^ch_", "bufor": r"^buffer_", "solary": r"^solar_", "magazyn": r"^(external_fuel_storage_|ext_fuel_stor_|ext_fuel_storage_)", "kaskada": r"^cascade_",
         "statystyki": r"^statistics_", "alarmy": r"^alarm_", "test_wyjsc": r"^burner_"}
DECIMAL_UNIT = re.compile(r"^(d[A-Za-z%/]|D[a-z]|0\.1|m%)")   # jednostka dziesietna w nazwie (dC, dS, dkW, d%, dm/s, Dkg/h, 0.1bar...)
UNIT_DEC = {"dC": "°C", "dS": "s", "dkW": "kW", "d%": "%", "dm/s": "m/s", "Dkg/h": "kg/h", "dkg/h": "kg/h", "0.1%": "%", "0.1bar": "bar", "0.1s": "s"}
UNIT_FIX = {"C": "°C"}
# Skala z konwencji nazw producenta (decyzja wlasciciela 2026-12-07: 'producent nie robi jednego parametru inaczej'; STRONG, nie MEASURED): jednostka dziesietna w nawiasie nazwy FW panelu, a model nie ma format.scale -> wartosc API = surowa / 10.
# Dowody posrednie: archiwum v1 (REJESTRY.md) potwierdza raw/10 dla 0x2001 i 0x4000 ([dC]); 0x2166 (domyslnie 300, zakres 0..500 -> 30,0 z 50,0). 0x2120 i 0x371F ([%]) NIE sa objete (jednostka nie jest dziesietna).
NAME_DECIMAL = {"dC", "d%", "dm/s", "0.1%"}


def name_decimal_div(v):   # 10, gdy PID ma w nazwie jednostke dziesietna z NAME_DECIMAL i model nie podaje skali; inaczej None
    fs = (v.get("format") or {}).get("scale")
    return 10 if fs in (None, 1, 1.0) and bracket_unit(v.get("name_en")) in NAME_DECIMAL else None
# PID-y, dla ktorych klienci stosuja skale spoza modelu (Android Compat.kt: tlen = 0x2120 / 100, MEASURED emu_probe 2026-12-03) albo skala jest podejrzana (0x371F, rodzina Lambda); div=1 + flaga, do potwierdzenia RE
EXTRA_UNCONFIRMED = {0x2120, 0x371F}
# Literowki producenta w name_en, poprawiane w kluczach od katalogu v2 (2026-12-28). Nazwy w modelu (name_en) zostaja jak w firmware.
SPELL = [("histeresis", "hysteresis"), ("permament", "permanent"), ("lasr", "last"), ("refuling", "refueling"), ("corretion", "correction"), ("lvel", "level"), ("incandenscing", "incandescing"),
         ("absolut_", "absolute_"), ("ignetouch", "igneotouch"), ("tch_lowering_for_energ_consumption", "tch_lowering_for_energy_consumption")]


def spell(key):
    for a, b in SPELL: key = key.replace(a, b)
    return key


def bracket_unit(s):
    m = re.search(r"\[([^\]]*)\]", (s or "").strip()); return m.group(1) if m else None


def slugify(name, group):
    n = re.sub(r"\s*\[[^\]]*\]\s*", " ", name or "").strip().lower()
    n = re.sub(r"\(([0-9]+)\)", r" \1", n)
    n = re.sub(r"-(\d)", r"m\1", n).replace("%", "pct")   # 'temp for -20C' -> temp_for_m20c (minus), '30%' -> 30pct
    n = re.sub(r"[^a-z0-9]+", "_", n).strip("_")
    if group in STRIP and re.sub(STRIP[group], "", n) not in ("", n): n = re.sub(STRIP[group], "", n)
    return spell(n)


def read_enc(path):   # model_pids.inc (wygenerowany przez gen_esp_tables.py): pid -> (kodowanie, skala)
    enc = {}
    for l in open(path, encoding="utf-8"):
        m = re.match(r"\s*\{0x([0-9A-F]{4}), (\w+), (\w+), (-?\d+)LL, (-?\d+)LL, (\w+), ([\d.e+-]+)f\}", l)
        if m: enc[int(m.group(1), 16)] = (m.group(6), float(m.group(7)))
    return enc


def read_live(path):   # live.hpp: pid -> rodzaj odczytu (LK_*)
    return {int(a, 16): k for a, k in re.findall(r"\{(0x[0-9A-Fa-f]{4}), (LK_\w+)", open(path, encoding="utf-8").read())}


def generate(rebuild=False, quiet=False, freeze=False):
    m = json.load(open(os.path.join(ROOT, "data", "device_model.json"), encoding="utf-8"))
    items = {int(p, 16): v for p, v in m["pids"]["items"].items()}
    enc = read_enc(os.path.join(GEN, "model_pids.inc"))
    live = read_live(os.path.join(ROOT, "esp", "components", "tekla_core", "include", "tekla", "live.hpp"))
    assert set(enc) == set(items), "model_pids.inc nieaktualny wzgledem modelu (uruchom tools/gen_esp_tables.py)"
    for p in live: assert p in items, "PID z live.hpp (0x%04X) nie istnieje w modelu" % p
    # ---- informacje z list NASTAW (grupa, rodzaj, krok, poziom, instancja obwodu CO = baza + n - 1)
    linfo = {}
    for lk, rows in m["lists"]["items"].items():
        cls = lk.split("|")[1]; inst = int(lk.split("|")[0], 16) if cls == "OGRZEWANIE" else 0
        for r in rows:
            if not r.get("pid"): continue
            pid = int(r["pid"], 16) + (inst - 1 if inst > 1 else 0)
            lv = r.get("level_min", 3) if r.get("level_min") is not None else 3
            d = {"cls": cls, "inst": inst, "kind": r.get("kind") or "number", "step": r.get("step"), "level": lv, "unit": bracket_unit(r.get("label_pl"))}
            if pid not in linfo or lv < linfo[pid]["level"]: linfo[pid] = d
    tests = {int(r["test_pid"], 16) for r in m["outputs_test"]["rows"]}
    # ---- biegi kolejnych PID-ow o tej samej nazwie (rodziny obwodow CO po 4; wpisy alarmow po 20)
    pids = sorted(items); run_pos = {}; i = 0
    while i < len(pids):
        j = i
        while j + 1 < len(pids) and pids[j + 1] == pids[j] + 1 and items[pids[j + 1]]["name_en"] == items[pids[i]]["name_en"] and items[pids[i]]["name_en"].strip(): j += 1
        for k in range(i, j + 1): run_pos[pids[k]] = (k - i, j - i + 1)
        i = j + 1

    def classify(pid):   # -> (grupa, instancja 0|1..4)
        v = items[pid]; nm = v["name_en"].strip(); low = nm.lower(); pos, ln = run_pos[pid]
        if 0x4010 <= pid <= 0x404D: return "alarmy", 0
        inst = 0
        if pid in linfo and linfo[pid]["inst"]: inst = linfo[pid]["inst"]
        elif ln == 4 and re.match(r"^(ch |room )", low): inst = pos + 1
        if pid in tests or (v["mode"] == "command" and re.search(r"\btest\b", low)): return "test_wyjsc", inst
        if pid in linfo:
            g = LIST_GROUP[linfo[pid]["cls"]]
            return ("co%d" % inst if g == "co" else g), (inst if g == "co" else 0)
        for rx, g in NAME_RULES:
            if re.match(rx, low):
                if g == "co" and not inst: return "kociol", 0   # pojedynczy 'CH mixer state' (0x216F, zestaw 'na zywo' ekranu Kociol) - nie nalezy do rodziny obwodow
                return ("co%d" % inst if g == "co" else g), (inst if g == "co" else 0)
        return "system", 0

    old = {}
    if os.path.exists(KEYS_JSON) and not rebuild:
        for k, e in json.load(open(KEYS_JSON, encoding="utf-8"))["keys"].items(): old[int(e["pid"], 16)] = k
    ure = m.get("uzupelnienia_re") or {}
    gated = {int(p_, 16) for p_, f_ in (ure.get("pid_formats") or {}).items() if f_.get("scale") not in (None, 1, 1.0)} if not RE_SCALES_ACTIVE else set()
    frozen = json.load(open(FREEZE_JSON, encoding="utf-8"))["keys"] if os.path.exists(FREEZE_JSON) else {}
    for p_, kn in (ure.get("key_names") or {}).items():   # RE 2026-12-08: nazwy ustalone w modelu (INFERENCE/STRONG) nadpisuja zapisane - tylko dla kluczy poza zamrozonym katalogiem
        pid = int(p_, 16)
        if pid in items and old.get(pid) != kn["key"]:
            assert freeze or not any(fk == old.get(pid) for fk in frozen), "klucz %s jest zamrozony - nie mozna go przemianowac na %s" % (old.get(pid), kn["key"])
            old[pid] = kn["key"]
    if freeze: old = {p: spell(k) for p, k in old.items()}   # poprawki pisowni tylko przy swiadomym zamrozeniu nowej wersji
    assert len(set(old.values())) == len(old), "dwa PID-y dostaly ten sam klucz"
    used = {}
    for pid in sorted(old):
        if pid in items: used[old[pid]] = pid
    unnamed = 0; assigned = dict((p, k) for k, p in used.items()); cls_of = {}
    for pid in pids:
        g, inst = classify(pid); cls_of[pid] = (g, inst)
        if pid in assigned: continue
        v = items[pid]; nm = v["name_en"].strip(); bare = re.sub(r"\s*\[[^\]]*\]\s*", " ", nm).strip()
        gb = re.sub(r"\d+$", "", g)   # co1..co4 -> 'co' (reguly skracania po grupie bazowej)
        pos, ln = run_pos[pid]
        if not bare:
            unnamed += 1; slug = "unnamed_%02d" % unnamed
        else:
            slug = slugify(nm, "test_wyjsc" if g == "test_wyjsc" else gb)
            if g == "test_wyjsc": slug = re.sub(r"(_test)$", "", slug) or slug
            if ln > 1 and not (inst and ln == 4): slug += "_%d" % pos   # alarmy: rejestr_0.._19 (numer wpisu = n z /api/alarms)
            if g == "test_wyjsc" and inst: slug = "co%d_%s" % (inst, re.sub(r"^ch_", "", slug))
        if not re.match(r"^[a-z]", slug): slug = "p_" + slug
        key = g + "." + slug; base = key; n = 1
        if key in used:   # kolizja nazw: najpierw sufiks jednostki (np. _min), potem _alt, _alt2...
            us = re.sub(r"[^a-z0-9]+", "", (bracket_unit(nm) or "").lower()); uo = re.sub(r"[^a-z0-9]+", "", (bracket_unit(items[used[key]]["name_en"]) or "").lower())
            if us and us != uo and base + "_" + us not in used: key = base + "_" + us
        while key in used:
            n += 1; key = base + ("_alt" if n == 2 else "_alt%d" % (n - 1))
        used[key] = pid; assigned[pid] = key
    # ---- metadane
    out = {}; unconfirmed = []; by_conv = []
    for pid in pids:
        v = items[pid]; key = assigned[pid]; g, inst = cls_of[pid]; e, sc = enc[pid]; fs = None if pid in gated else (v.get("format") or {}).get("scale"); lk = live.get(pid); li = linfo.get(pid); fu = None if pid in gated else (v.get("format") or {}).get("unit")
        def inv(s): r = round(1.0 / s); assert r >= 1 and abs(1.0 / s - r) < 1e-3, "skala %s nie jest odwrotnoscia calkowita (%s)" % (s, key); return int(r)
        kf = (ure.get("key_formats") or {}).get("0x%04X" % pid)   # skala i jednostka tylko dla API kluczy (nie ruszaja model.min.json, z ktorego korzystaja klienci na PID-ach)
        if kf and kf["scale"] != 1.0: fs = kf["scale"]
        d_enc = inv(sc) if e == "WE_SCALED" else None
        d_fmt = inv(float(fs)) if fs not in (None, 1, 1.0) else None
        d_live = 10 if lk in ("LK_DC", "LK_D10") else None
        d_name = name_decimal_div(v)
        cand = {x for x in (d_enc, d_fmt, d_live, d_name) if x}
        assert len(cand) <= 1, "%s (%s): sprzeczne skale enc=%s fmt=%s live=%s" % (key, hex(pid), d_enc, d_fmt, d_live)
        div = cand.pop() if cand else 1
        writable = v["mode"] in ("setting", "command") and e not in ("WE_NONE", "WE_OTHER", "WE_BLOCKED")
        if writable: assert div == (d_enc or 1), "%s: zapisywalny, a skala odczytu (%d) != skala zapisu (%d)" % (key, div, d_enc or 1)
        nm = v["name_en"].strip(); bu = bracket_unit(nm); unit = (li or {}).get("unit") or fu or bu or ""
        if not (li or {}).get("unit") and not fu:
            if div > 1: unit = UNIT_DEC.get(unit, unit)
            unit = UNIT_FIX.get(unit, unit)
        if kf: unit = kf["unit"]
        unconf = False
        by_name = bool(d_name) and not d_fmt and not d_live and not v.get("panel_write")
        if by_name: by_conv.append(key)
        if div == 1 and bu and DECIMAL_UNIT.match(bu) and not (li or {}).get("unit"): unconf = True
        elif div == 1 and v["type"] == "s16" and v["max"] == 1500 and re.search(r"temp", nm.lower()) and lk is None and (bu in (None, "C")): unconf = True   # zakres 0..1500 jak dC (RE nie potwierdzil skali)
        if pid in EXTRA_UNCONFIRMED and div == 1: unconf = True
        if unconf: unconfirmed.append(key)
        step = (li or {}).get("step")
        out[key] = {"pid": "0x%04X" % pid, "instance": inst, "type": v["type"] if v["type"] != "u32?" else "u32", "mode": v["mode"], "unit": unit or None, "div": div,
                    "min": round(v["min"] / div, 6), "max": round(v["max"] / div, 6), "step": round((step if step else 1) / div, 6), "dec": "state" if lk == "LK_STATE" else "typed",
                    "kind": (li or {}).get("kind") or "number", "level_min": (li or {})["level"] if li else 3, "writable": writable, "stream": lk is not None, "scale_unconfirmed": unconf}
    # ---- kontrole
    assert len(out) == len(items) == len(set(assigned.values())), "klucze nie pokrywaja 1:1 PID-ow modelu"
    for k, e in out.items():
        assert KEY_RE.match(k) and len(k) <= 63, "zly format klucza: " + k
        assert not PID_RE.search(k), "klucz zawiera adres: " + k
    if not quiet and old:
        gone = sorted(set(old) - set(items)); print("keys: PID-y z keys.json nieobecne w modelu (pominiete): %s" % [hex(x) for x in gone]) if gone else None
    notes = {assigned[int(p_, 16)]: n for p_, n in (ure.get("key_notes") or {}).items() if int(p_, 16) in assigned}
    renames = {kn["key"]: kn["was"] for kn in (ure.get("key_names") or {}).values() if kn["key"] in out}
    if freeze:
        write_freeze(out, frozen); frozen = {k: e["pid"] for k, e in out.items()}
    for fk, fp in frozen.items():
        assert fk in out and out[fk]["pid"] == fp, "zamrozony katalog kluczy naruszony: %s (%s) %s" % (fk, fp, "znikl" if fk not in out else "ma teraz PID " + out[fk]["pid"])
    pending = {assigned[p_]: {"div": int(round(1 / ure["pid_formats"]["0x%04X" % p_]["scale"])), "unit": ure["pid_formats"]["0x%04X" % p_]["unit"], "ev": ure["pid_formats"]["0x%04X" % p_]["ev"],
                              "blocked_by": "esp/components/tekla_core/test/test_core.cpp (lista 'dalej niepotwierdzone' zawiera 0x3171) + RE_SCALES_ACTIVE w tools/gen_keys.py"} for p_ in sorted(gated) if p_ in assigned}
    cat = catalog_info(out, frozen)
    doc = {"schema": 1, "evidence": "STRONG: klucze generowane z data/device_model.json (655 PID) przez tools/gen_keys.py; skala wg RE tam, gdzie model ja ma (MEASURED/STRONG), reszta div=1 (scale_unconfirmed)",
           "note": "Zrodlo kluczy w repo. Tabela klucz <-> PID istnieje TYLKO tu i w firmware ESP (esp/components/tekla_core/gen/model_keys.inc); klienci znaja wylacznie klucze. Nie edytowac recznie (generator zachowuje istniejace klucze).",
           "groups": GROUPS, "count": len(out), "catalog": cat, "re_renames": renames, "re_pending": pending, "re_notes": notes, "scale_unconfirmed": unconfirmed, "scale_by_name_convention": by_conv, "keys": out}
    os.makedirs(os.path.dirname(KEYS_JSON), exist_ok=True)
    head = json.dumps({k: v for k, v in doc.items() if k != "keys"}, ensure_ascii=False, indent=1)[:-2]   # nagłówek; klucze: jedna linia na klucz (czytelny diff)
    body = ",\n".join("  %s: %s" % (json.dumps(k), json.dumps(e, ensure_ascii=False)) for k, e in out.items())
    open(KEYS_JSON, "w", encoding="utf-8").write(head + ',\n "keys": {\n' + body + "\n }\n}\n")
    write_inc(out, cat)
    if not quiet:
        from collections import Counter
        print("keys: %d kluczy, grup: %s, scale_unconfirmed: %d -> data/keys.json, gen/model_keys.inc" % (len(out), dict(Counter(k.split(".")[0] for k in out)), len(unconfirmed)))
    return out


def catalog_hash(pairs):   # SHA-256 (pierwsze 16 znakow) listy 'klucz=PID' posortowanej po kluczu
    return hashlib.sha256("\n".join("%s=%s" % (k, p) for k, p in sorted(pairs.items())).encode("utf-8")).hexdigest()[:16]


def catalog_info(out, frozen):   # blok `catalog` w data/keys.json: wersja katalogu, hash, ile kluczy zamrozonych i dodanych po zamrozeniu
    meta = json.load(open(FREEZE_JSON, encoding="utf-8")) if os.path.exists(FREEZE_JSON) else None
    pairs = {k: e["pid"] for k, e in out.items()}
    return {"version": (meta or {}).get("version"), "frozen_on": (meta or {}).get("frozen_on"), "hash": catalog_hash(pairs), "frozen_hash": (meta or {}).get("hash"),
            "keys": len(out), "keys_frozen": len(frozen), "keys_added_since_freeze": len([k for k in out if k not in frozen]) if meta else None,
            "note": "hash = SHA-256(klucz=PID, posortowane po kluczu), 16 znakow; frozen_hash i version z data/keys_freeze.json (zamrozony katalog, patrz docs/KLUCZE_ZAMIAST_PID.md sekcja 7)"}


def write_freeze(out, prev):   # prev = klucze poprzedniej zamrozonej wersji (klucz -> PID); nowa wersja = poprzednia + 1, w `renamed` slad stary -> nowy (dla dokumentacji i migracji)
    meta = json.load(open(FREEZE_JSON, encoding="utf-8")) if os.path.exists(FREEZE_JSON) else {}
    pairs = {k: e["pid"] for k, e in sorted(out.items())}
    if pairs == prev: print("keys: katalog bez zmian, wersja %s zostaje" % meta.get("version")); return
    now = {p: k for k, p in pairs.items()}
    head = {"version": (meta.get("version") or 0) + 1, "frozen_on": datetime.date.today().isoformat(), "hash": catalog_hash(pairs), "count": len(pairs),
            "note": "ZAMROZONY katalog kluczy. Generator (tools/gen_keys.py) przerywa, gdy klucz stad zniknie albo zmieni PID; nowe klucze sa dozwolone. Zmiana tylko swiadomie: 'python3 tools/gen_keys.py --freeze' (nowa wersja).",
            "previous": {"version": meta.get("version"), "hash": meta.get("hash"), "renamed": {k: now[p] for k, p in sorted(prev.items()) if now.get(p) != k}}}
    body = ",\n".join("  %s: %s" % (json.dumps(k), json.dumps(p)) for k, p in pairs.items())
    open(FREEZE_JSON, "w", encoding="utf-8").write(json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "keys": {\n' + body + "\n }\n}\n")


def write_inc(out, cat):
    units = [""]; kinds = []
    for e in out.values():
        if (e["unit"] or "") not in units: units.append(e["unit"] or "")
        if e["kind"] not in kinds: kinds.append(e["kind"])
    ents = sorted(out.items(), key=lambda kv: int(kv[1]["pid"], 16))   # tablica posortowana po PID (jak kPids)
    order = sorted(range(len(ents)), key=lambda i: ents[i][0])           # indeksy posortowane po kluczu (wyszukiwanie binarne strcmp)
    L = ["// GENEROWANE przez tools/gen_keys.py (wywolywane z tools/gen_esp_tables.py) z data/keys.json - nie edytowac recznie",
         "// {klucz, pid, div (wartosc API = surowa / div), krok (surowy), odczyt (0 = wg typu, 1 = mlodszy bajt), rodzaj, jednostka, level_min, flagi (1 = skala niepotwierdzona w RE, 2 = w zestawie 'na zywo')}",
         "// Wymaga: enum KeyKind/KeyDec i kUnitNames/kKindNames zdefiniowanych w keys.hpp przed include."]
    uni = "static const char* const kUnitNames[] = {" + ", ".join('"%s"' % u for u in units) + "};"
    kin = "static const char* const kKindNames[] = {" + ", ".join('"%s"' % k for k in kinds) + "};"
    ver = 'static const int kKeyCatalogVersion = %d; static const char* const kKeyCatalogHash = "%s";   // wersja i odcisk katalogu kluczy (identity.keys, /api/keys)' % (cat["version"], cat["hash"])
    rows = []
    for k, e in ents:
        assert e["step"] * e["div"] <= 65535 and e["step"] * e["div"] >= 0
        rows.append('  {"%s", %s, %d, %d, %d, %d, %d, %d, %d},' % (k, e["pid"], e["div"], round(e["step"] * e["div"]), 1 if e["dec"] == "state" else 0, kinds.index(e["kind"]), units.index(e["unit"] or ""), e["level_min"], (1 if e["scale_unconfirmed"] else 0) | (2 if e["stream"] else 0)))
    ordl = "static const uint16_t kKeyOrder[] = {" + ", ".join(str(i) for i in order) + "};"
    open(os.path.join(GEN, "model_keys.inc"), "w", encoding="utf-8").write("\n".join(L) + "\n" + ver + "\n" + uni + "\n" + kin + "\nstatic const KeyEntry kKeys[] = {\n" + "\n".join(rows) + "\n};\n" + ordl + "\n")


if __name__ == "__main__":
    generate(rebuild="--rebuild" in sys.argv, freeze="--freeze" in sys.argv)
