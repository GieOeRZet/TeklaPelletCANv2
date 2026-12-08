#!/usr/bin/env python3
"""Buduje JEDEN pakiet 'model urzadzenia' dla ESP / integracji HA / karty / Androida / WWW z calej wiedzy ui_model (bez nowych pomiarow):
PID-y (655) z nazwami, typami, zakresami, trybem; menu i reguly widocznosci (konfiguracja, poziom PIN); listy nastaw (etykiety PL, rodzaj dialogu, krok, opcje enum);
rejestry KONFIGURACJI kotla (z nich ESP wykrywa, jakie widoki udostepnic); alarmy (kody, teksty z binarki w 8 jezykach, rejestry); statusy; moduly sieci; zrodla live; PROGRAM.
Kazda sekcja ma `evidence` ze zrodla. Wyjscie: ui_model/device_model.json. Uzycie: python3 tools/build_device_model.py"""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
U = paths.UI_MODEL
J = lambda n: json.load(open(U / (n + ".json"), encoding="utf-8")) if (U / (n + ".json")).exists() else None
N = lambda v: "0x%04X" % int(str(v), 16)
mt, lists, scales, labels, enums, dialogs = J("menu_tree"), J("lists"), J("list_scales"), J("list_labels_pl"), J("enum_labels"), J("list_dialogs")
vendor, live, prog, outs, home, rules = J("vendor_sdo_scada"), J("live_sources"), J("program_screen"), J("outputs_test"), J("home_config"), J("menu_rules_check")
alv = J("alarm_codes_verified")
pm = {N(r["pid"]): r for r in csv.DictReader(open(paths.DATA / "pid_matrix_655.csv", encoding="utf-8-sig"))}
tt = {r["id_relative"]: r for r in csv.DictReader(open(paths.DATA / "texts_all_languages.csv", encoding="utf-8"))}
sc_by_pid = {}
for key, lst in scales["lists"].items():
    for r in lst["rows"]:
        if r.get("pid"): sc_by_pid[N(r["pid"])] = {k: r.get(k) for k in ("scale", "decimals", "display", "leading_space")}
pids = {}
for p, r in pm.items():
    pids[p] = dict(name_en=r["name"], type=r["type"], min=int(r["min"] or 0) if r["min"].lstrip("-").isdigit() else None, max=int(r["max"]) if r["max"].lstrip("-").isdigit() else None,
                   default=r["default"], mode=r["mode"], checked_write=r["checked_write"] == "1", synced=r["synced"] == "1", format=sc_by_pid.get(p))
wf = J("write_frames")
if wf:
    for p_, w in wf["pids"].items():
        if p_ in pids and w.get("status") == "ok":
            pids[p_]["panel_write"] = {k: w[k] for k in ("encoding", "cmd", "raw", "frame_hex", "evidence")}
cfg_regs = {}
for row in mt["menu_rows"]:
    for c in row.get("config_cond", []): cfg_regs.setdefault(N(c["pid"]), set()).add(row["title_pl"])
list_out = {}; rows_total = 0
for key, rows in lists["lists"].items():
    k = key.split("|")[0]; lab = labels["lists"].get(k, {}).get("rows", {}); dl = (dialogs["lists"].get(k) or {}); out = []
    for r in rows:
        i = str(r["idx"]); d = dl.get(i, {}); e = (enums["lists"].get(k) or {}).get(i)
        entry = dict(idx=r["idx"], pid=r.get("pid") and N(r["pid"]), label_pl=(lab.get(i) or {}).get("label_pl"), label_en=r.get("name_en"), level_min=r.get("level_min"), kind=r.get("kind"), min=r.get("raw_min"), max=r.get("raw_max"), default=r.get("raw_default"),
                     dialog=d.get("kind"), step=1 if d.get("kind") == "slider" else None, step_evidence=("MEASURED" if d.get("kind") == "slider" and "note" not in d else "INFERENCE" if d.get("kind") == "slider" else None))
        if e: entry["options"] = {v: o["text"] for v, o in e["options"].items()}
        if d.get("kind") == "radio" and "options" not in entry: entry["options_dialog"] = d.get("texts")
        out.append(entry); rows_total += 1
    list_out[key] = out
kon = [r for r in list_out.get("0x10|KONFIGURACJA|inst1", [])]
for r in kon:
    if r["pid"]: cfg_regs.setdefault(r["pid"], set()).add("Konfiguracja: " + str(r["label_pl"]))
model = {"schema_version": "1.0", "firmware_sha256": mt["meta"].get("firmware_sha256"), "evidence": "STRONG (zbior z ui_model; kazda sekcja ma wlasny evidence i zrodlo)",
         "pids": {"evidence": "FACT-STATIC (tablica parametrow panelu: runtime_param_table/pid_matrix_655)", "count": len(pids), "items": pids},
         "configuration": {"evidence": "MEASURED (menu_rules_check 36/36, home_config 40 kombinacji, screens_config 11)", "note": "Konfiguracje ESP wykrywa czytajac te rejestry ze sterownika; od nich zaleza widoki (wiersze menu, kafle HOME, schematy ekranow).",
                           "registers": {p: sorted(v) for p, v in sorted(cfg_regs.items())}, "home_rules": home["rules"], "menu_rows": [{k: r.get(k) for k in ("row", "title_pl", "target", "level_min", "config_cond", "embedded_control")} for r in mt["menu_rows"]], "menu_rules_check": rules["summary"]},
         "screens": {"evidence": mt["evidence"], "nodes": mt["nodes"], "edges": [{k: e.get(k) for k in ("from", "to", "level_min", "effect")} for e in mt["edges"]]},
         "lists": {"evidence": "MEASURED (etykiety PL z RAM, dialogi z emulatora; krok 1 raw zmierzony dla 76 suwakow, reszta INFERENCE)", "rows": rows_total, "items": list_out},
         "statuses": vendor and {"evidence": vendor["evidence"], "burner_state_codes": vendor["burner_state_codes"], "boiler_work_mode_codes": vendor["boiler_work_mode_codes"]},
         "alarms": {"evidence": (alv or {}).get("evidence", "STRONG (vendor_sdo_scada)"), "ring": vendor and vendor["alarms"]["registers"], "register_bits": vendor and vendor["alarms"]["alarm_register_bits"], "codes": (alv or {}).get("codes") or (vendor and vendor["alarms"]["codes"])},
         "modules": {"evidence": live["evidence"] if isinstance(live.get("evidence"), str) else "MEASURED", "transport": live["transport"], "items": live["modules"], "network_table": J("siec_modules")},
         "program": {"evidence": prog["evidence"], "encoding": prog["encoding"], "pids_by_circuit": (J("program_pids") or {}).get("pids") or prog["pids_read_on_open"], "day_dialog": prog["day_dialog"], "opens_from": prog["opens_from"]}, "outputs_test": {"evidence": outs["evidence"], "rows": outs["rows"]}, "info_screen": J("info_screen"), "internet_screen": J("internet_screen"), "home_indicators": J("home_indicators"), "real_panel_screens": J("real_panel_screens"), "presenter_widget_map": J("presenter_widget_map"), "firmware_row_table": J("firmware_row_table"), "uzupelnienia_re": J("model_uzupelnienia_re")}
# Ustalenia RE z 2026-12-08 (model_uzupelnienia_re.json, budowany przez build_model_uzupelnienia_re.py): formaty (skala/jednostka) PID-ow poza listami panelu
# i wskazanie, ze info_screen.json (stan 2026-11-25) jest uzupelniony - patrz sekcja `uzupelnienia_re`.
_ure = model.get("uzupelnienia_re")
if _ure:
    for _p, _f in _ure["pid_formats"].items():
        if _p in pids and not pids[_p].get("format"): pids[_p]["format"] = {"scale": _f["scale"], "decimals": _f["decimals"], "display": "number", "leading_space": False, "unit": _f["unit"], "evidence": _f["ev"]}
    if model.get("info_screen"):
        model["info_screen"] = dict(model["info_screen"], updated_2026_12_08="linia 2 = nazwa modelu z tabeli model_names wg PID 0x0004, liczba w rogu = flaga CRC (na sprawnym panelu 1), 'Nastepny serwis' z PID 0x3718, 'videRoom PIN' pomijany (egzemplarz panelu); szczegoly w sekcji uzupelnienia_re.info")
# Kodowanie zapisu dla PID-ow bez zmierzonej ramki (ta sama ramka 42 idx 01 u32LE; roznica tylko w przeliczeniu wartosci): evidence zawsze jawne
def _add_pw(pid, enc, ev):
    if pid in pids and "panel_write" not in pids[pid]: pids[pid]["panel_write"] = {"encoding": enc, "cmd": "0x42", "raw": None, "frame_hex": None, "evidence": ev}
for circ, days in ((J("program_pids") or {}).get("pids") or {}).items():
    for day, pid in days.items(): _add_pw(N(pid), "plain", "MEASURED (program_write_probe: ramka zapisu przy OK w dialogu dnia, maska 24 bit)")
for pid in ("0x2064", "0x2065", "0x2066", "0x2067", "0x2014"): _add_pw(pid, "indeks opcji", "INFERENCE (tryb programu 0..3 jak zmierzone listy wyboru)")
for key, rows in list_out.items():
    for e in rows:
        pid = e.get("pid")
        if not pid: continue
        sc = (pids.get(pid, {}).get("format") or {}).get("scale") or 1
        if e.get("dialog") == "slider": _add_pw(pid, "plain" if sc == 1 else "raw = wyswietlana / scale (scale=%s)" % sc, "INFERENCE (suwak: kodowanie jak dla zmierzonych suwakow; krok dialogu 1 raw MEASURED)")
        elif e.get("dialog") == "radio": _add_pw(pid, "indeks opcji", "INFERENCE (lista wyboru: indeks opcji jak dla zmierzonych)")
        elif e.get("kind") == "switch": _add_pw(pid, "przelacznik 0/1 (stuk w wartosc, bez dialogu)", "INFERENCE (przelacznik 0/1 jak dla zmierzonych)")
# 0x3601 (licznik paliwa): kodowanie zapisu dopisane recznie w device_model.json 2026-12-01 (commit bf7856dc, zgoda wlasciciela); odtworzone tu, zeby budowa modelu byla powtarzalna (2026-12-08)
if "0x3601" in pids and "panel_write" not in pids["0x3601"]: pids["0x3601"]["panel_write"] = {'encoding': 'plain', 'cmd': '0x42', 'raw': 181, 'frame_hex': '42013601b5000000', 'evidence': 'INFERENCE (kodowanie jak sasiednie 0x3600/0x3603: u16, zwykle, komenda 0x42; poprzedni projekt ustawial ten licznik na prawdziwym kotle i odczytywal zwrotnie 2026-11-25; zgoda wlasciciela 2026-12-01; zapis zawsze z odczytem zwrotnym)'}
out = paths.UI_MODEL / "device_model.json"; out.write_text(json.dumps(model, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); print("OK", out.stat().st_size // 1024, "KB; PID:", len(pids), "wierszy list:", rows_total, "rejestry konfiguracji:", len(cfg_regs))
