#!/usr/bin/env python3
"""Etapy 3-4: napisy i tablice z binarki vs model produktowy; elementy martwe/nieuzywane.
Wejscie: binarka, functions.json, coverage_map.json, data/*, data/device_model.json (tylko odczyt).
Wyjscie: binarka_pelna/diff_vs_model.json, martwe_nieuzywane.json. python3 -I analiza/tools/bin_diff.py"""
import csv, glob, json, os, re, struct, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bin_common import *

LANGS = ["CZ", "ES", "EST", "EN", "LT", "PL", "RO", "SK"]   # kolejnosc blokow w tablicy wskaznikow (ustalona pomiarem, 495 wpisow na jezyk)
PT0 = 0x597B8

def u16s(d, o):
    s = []
    while True:
        c = u16(d, o)
        if c == 0: break
        s.append(chr(c)); o += 2
    return "".join(s), o + 2

def jstrings(o, acc):
    if isinstance(o, dict):
        for v in o.values(): jstrings(v, acc)
    elif isinstance(o, list):
        for v in o: jstrings(v, acc)
    elif isinstance(o, str): acc.add(o)

def main():
    d = load(); n = len(d)
    rows = list(csv.DictReader(open(os.path.join(DATA, "texts_all_languages.csv"), encoding="utf-8")))
    csv_by = {int(r["id_relative"]): r for r in rows}
    # --- napisy: dekodowanie tablicy wskaznikow ---
    tbl = {l: {} for l in LANGS}; addr_of = {l: {} for l in LANGS}
    for li, l in enumerate(LANGS):
        for rel in range(495):
            v = u32(d, PT0 + 4 * (li * 495 + rel)); s, e = u16s(d, raw_of(v)); tbl[l][rel] = s; addr_of[l][rel] = (raw_of(v), e)
    mism = []; only_bin = []
    for rel in range(495):
        r = csv_by.get(rel)
        for l in LANGS:
            if r is None: only_bin.append((rel, l, tbl[l][rel])); continue
            if tbl[l][rel].strip() != r[l].replace("\\n", "\n").replace("<W>", "\x02").strip(): mism.append(dict(id=rel, lang=l, binary=tbl[l][rel], csv=r[l]))
    # --- korpus modelu produktowego ---
    corp = set()
    for p in glob.glob(os.path.join(ROOT, "data", "*.json")):
        try: jstrings(json.load(open(p, encoding="utf-8")), corp)
        except Exception: pass
    corp_txt = "\n".join(corp)
    in_model = {rel: (tbl["PL"][rel].strip() in corp or (len(tbl["PL"][rel].strip()) >= 4 and tbl["PL"][rel].strip() in corp_txt)) for rel in range(495)}
    # --- uzycie tekstow/bitmap w UI (emulator) ---
    seen_t = collections.defaultdict(set); seen_b = collections.defaultdict(set)
    for p in sorted(glob.glob(os.path.join(DATA, "widgets_inv*.json"))):
        try: j = json.load(open(p))
        except Exception: continue
        nodes = j if isinstance(j, list) else j.get("nodes", [])
        for nd in nodes:
            for w in (nd.get("widgets", []) if isinstance(nd, dict) else []):
                if w.get("text_id") is not None: seen_t[w["text_id"]].add(os.path.basename(p))
                if w.get("bitmap_id") is not None: seen_b[w["bitmap_id"]].add(os.path.basename(p))
    # inne odwolania do tekstow: tabela alarmow, wiersze list, menu, opcje radio, nazwy trybow
    ref_t = collections.defaultdict(set)
    for k in range(68):
        code, tid = u16(d, 0x4098C + 4 * k), u16(d, 0x4098C + 4 * k + 2); ref_t[tid].add("tablica alarmow 0x4098C")
    for k in range(186):
        o = 0x3F028 + 16 * k; tid = u16(d, o + 2); ref_t[tid].add("tablica wierszy NASTAW 0x3F028")
        nopt = u16(d, o + 14) if False else 0
    for r in csv.DictReader(open(os.path.join(DATA, "cg_menu_tree_complete.csv"))):
        ref_t[int(r["typed_text_id"])].add("MenuTree")
    ref_b = collections.defaultdict(set)
    for r in csv.DictReader(open(os.path.join(DATA, "cg_menu_tree_complete.csv"))): ref_b[int(r["bitmap_id"])].add("MenuTree")
    for r in csv.DictReader(open(os.path.join(DATA, "menu_rows_21.csv"))):
        for c in ("bitmap_A", "bitmap_B"): ref_b[int(r[c])].add("menu_rows_21")
    rp = open(os.path.join(DATA, "ui_model", "real_panel_screens.json"), encoding="utf-8").read()
    for m in re.finditer(r'"(\d{1,3})(?:/(\d{1,3}))?"\s*:', rp[rp.index("bitmap_roles_2026_11_25"):][:20000]):
        for g in m.groups():
            if g and int(g) < 188: ref_b[int(g)].add("real_panel_screens.bitmap_roles")
    # pozostale zrodla tekstowe: wszystkie id tekstow wymienione w dokumentacji ui_model (listy NASTAW)
    lj = json.load(open(os.path.join(DATA, "ui_model", "firmware_row_table.json"), encoding="utf-8"))
    for r in lj["rows"]:
        ref_t[r["tid"]].add("firmware_row_table.json")
        for op in r.get("options", []): ref_t[op["tid"]].add("opcje radio wiersza")
    unused_t = []
    for rel in range(495):
        if rel not in seen_t and rel not in ref_t:
            unused_t.append(dict(id=rel, absolute=rel + 57, PL=tbl["PL"][rel], EN=tbl["EN"][rel], in_model_corpus=in_model[rel]))
    # --- parametry ---
    model = json.load(open(os.path.join(ROOT, "data", "device_model.json"), encoding="utf-8"))
    mpids = {int(k, 16) for k in model["pids"]["items"]}
    pm = {int(r["pid"], 16): r for r in csv.DictReader(open(os.path.join(DATA, "pid_matrix_655.csv")))}
    poll = {int(r["pid"], 16) for r in csv.DictReader(open(os.path.join(DATA, "poll_sequence_655.csv")))}
    rows_pid = {}
    for r in lj["rows"]:
        if r.get("pid"): rows_pid[int(r["pid"], 16)] = r
    res_pid = set()
    for fn in ("resolver_t1.csv", "resolver_t2.csv"):
        for r in csv.DictReader(open(os.path.join(DATA, fn))):
            try: res_pid.add(int(r["value"], 16))
            except Exception: pass
    bin_only_rows = sorted(hex(p) for p in rows_pid if p not in mpids)
    pid_no_ui = sorted(hex(p) for p, r in pm.items() if not r["ui_keys"].strip() and p not in rows_pid)
    pid_no_ui_no_poll = [p for p in pid_no_ui if int(p, 16) not in poll]
    # --- alarmy ---
    mal = {int(k) for k in model["alarms"]["codes"]}
    bal = {u16(d, 0x4098C + 4 * k) for k in range(68)}
    # --- bitmapy ---
    bm_unused = [i for i in range(188) if i not in seen_b and i not in ref_b]
    bm_model = set()
    def walk(o, keyhint=False):
        if isinstance(o, dict):
            for k, v in o.items():
                kh = bool(re.search(r"bitmap|\bbm\b|icon", str(k), re.I)); 
                if kh and isinstance(v, int): bm_model.add(v)
                walk(v, kh)
        elif isinstance(o, list):
            for v in o: 
                if keyhint and isinstance(v, int): bm_model.add(v)
                walk(v, keyhint)
    walk(model)
    # --- napisy ASCII: inwentarz z mapy pokrycia ---
    cov = json.load(open(os.path.join(OUT, "coverage_map.json")))
    asc = [x for x in cov["intervals"] if x["cls"] == "napisy ASCII"]
    kinds = collections.Counter()
    for x in asc:
        l = x["label"]; kinds[l.split(":")[0] if ":" in l else l[:30]] += 1
    utf_free = [x for x in cov["intervals"] if x["label"].startswith("napis UTF-16 poza tablica")]
    unref_utf = [dict(raw=x["raw"], len=x["len"], text=x["label"].split(": ", 1)[-1]) for x in utf_free]
    # --- wynik diff ---
    diff = dict(sha256=SHA, evidence="MEASURED (dekodowanie binarki) / STRONG (porownanie z CSV i modelem)",
        texts=dict(layout="tablica wskaznikow 0x597B8: 8 blokow x 495 wpisow (kolejnosc blokow: %s); wpis = RAW + 0x08010000" % ",".join(LANGS),
            ids_binary=495, ids_csv=len(csv_by), mismatches_vs_csv=len(mism), mismatch_sample=mism[:10], only_in_binary=len(only_bin),
            unique_strings=len({s for l in LANGS for s in tbl[l].values()}), total_entries=3960,
            ids_pl_text_not_in_product_model=[dict(id=r, PL=tbl["PL"][r]) for r in range(495) if not in_model[r]],
            strings_utf16_outside_table=unref_utf),
        parameters=dict(binary_catalog_pids=len(pm), model_pids=len(mpids), in_binary_not_in_model=sorted(hex(p) for p in set(pm) - mpids),
            in_model_not_in_binary=sorted(hex(p) for p in mpids - set(pm)), row_table_pids_not_in_model=bin_only_rows,
            resolver_pids_not_in_catalog=sorted(hex(p) for p in res_pid if p not in pm)[:100], without_ui_key_and_row=len(pid_no_ui),
            without_ui_key_row_and_poll=pid_no_ui_no_poll),
        alarms=dict(binary_codes=sorted(bal), model_codes=sorted(mal), in_binary_not_in_model=sorted(bal - mal), in_model_not_in_binary=sorted(mal - bal)),
        bitmaps=dict(count=188, ids_in_model_json_bitmap_keys=len(bm_model), seen_in_emulator_widgets=len(seen_b), referenced_by_tables=len(ref_b), never_seen_nor_referenced=bm_unused),
        ascii_strings=dict(intervals=len(asc), by_kind=dict(kinds)))
    json.dump(diff, open(os.path.join(OUT, "diff_vs_model.json"), "w"), indent=1, ensure_ascii=False)
    # --- martwe ---
    F = json.load(open(os.path.join(OUT, "functions.json")))["functions"]
    def refs_to(lo, hi):
        return sorted(f["addr"] for f in F if any(lo <= r < hi for r in f["data_refs"]))
    tables_check = {nm: dict(raw=hex(lo), end=hex(hi), referenced_by_functions=refs_to(lo, hi)[:8], n_refs=len(refs_to(lo, hi))) for nm, lo, hi in
        (("tablica wierszy NASTAW 0x3F028", 0x3F028, 0x3FBC8), ("druga kopia tablicy wierszy 0x4868C", 0x4868C, 0x4868C + 0xBA0), ("9 krzywych 100x u16 0x15A50", 0x15A50, 0x1617C),
         ("MenuTree 0x42348", 0x42348, 0x423C6), ("tablica alarmow 0x4098C", 0x4098C, 0x40A9C), ("nazwy modeli kotla 0x14540", 0x14540, 0x14700), ("nazwy wezlow CAN 0xFB4C", 0xFB4C, 0xFD7C), ("tablica nazw wezlow 0x47104", 0x47104, 0x47120))}
    dead = [f for f in F if f["dead"] != "nie"]
    def hyp(f):
        s = f["subsystem"]; sz = f["size"]
        if f["dead"] == "scisle" and f["source"] == "orphan": return "kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostaloscia po wersji; przydatny jako wzorzec obslugi: " + s
        if sz < 60: return "maly stub/getter nieuzywany; pozostalosc po klasie bazowej TouchGFX/bibliotece (%s)" % s
        return "funkcja %s poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwisowy) lub kodem biblioteki bez uzycia" % s
    dd = dict(sha256=SHA, evidence="INFERENCE (brak odwolan w grafie statycznym; emulator nie wykonal)",
        method="martwy = nieosiagalny z wektorow, funkcji wykonanych w emulatorze i tablic wskaznikow z odwolaniem (bin_catalog.py); 'scisle' = zero odwolan w calej binarce",
        functions=[dict(addr=f["addr"], size=f["size"], dead=f["dead"], subsystem=f["subsystem"], source=f["source"], executed_in_emulator=f["executed_in_emulator"], hypothesis=hyp(f)) for f in dead],
        texts_not_seen_not_referenced=unused_t, strings_utf16_not_in_pointer_table=unref_utf, bitmaps_not_seen_not_referenced=bm_unused,
        params_in_catalog_without_ui_row_or_poll=pid_no_ui_no_poll,
        tables_reference_check=tables_check,
        counts=dict(functions_dead_strict=sum(1 for f in dead if f["dead"] == "scisle"), functions_dead_transitive=sum(1 for f in dead if f["dead"] == "przechodnio"),
                    texts=len(unused_t), bitmaps=len(bm_unused), utf16_free=len(unref_utf), params=len(pid_no_ui_no_poll)))
    json.dump(dd, open(os.path.join(OUT, "martwe_nieuzywane.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(dict(mism=len(mism), only_bin=len(only_bin), unique=diff["texts"]["unique_strings"], texts_not_in_model=len(diff["texts"]["ids_pl_text_not_in_product_model"]), unused_t=len(unused_t),
        bin_not_model_pids=len(diff["parameters"]["in_binary_not_in_model"]), model_not_bin=len(diff["parameters"]["in_model_not_in_binary"]), alarms=(len(bal), len(mal), diff["alarms"]["in_binary_not_in_model"], diff["alarms"]["in_model_not_in_binary"]),
        bm_unused=len(bm_unused), dead=dd["counts"]), ensure_ascii=False))
if __name__ == "__main__": main()
