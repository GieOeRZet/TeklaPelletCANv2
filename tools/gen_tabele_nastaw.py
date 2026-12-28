#!/usr/bin/env python3
"""Generuje data/tabele_nastaw.json z tabel nastaw Tekla (instrukcja 'Tabele nastaw kotlow serii BIO', 02/2025, str. 6-14).
Dane przepisane z PDF-a (zrodlo: teklakotly.pl/media/transfer/doc/tabele_nastaw_kotlow_serii_bio_02_2025_min.pdf; sam PDF NIE jest w repo).
Sprawdzenia: iloczyn czas*kg/h w wierszu ma byc w przyblizeniu stala (K); odstepstwa > 8% sa wypisywane i zapisywane w polu 'uwagi' (nie poprawiamy danych producenta po cichu).
Uzycie: python3 tools/gen_tabele_nastaw.py [--check]"""
import json, sys, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
KG14 = [14, 16, 18, 20, 22, 24, 26]; KG14_28 = KG14 + [28]; KG10 = [10, 12, 14, 16, 18, 20, 22]; KG6 = [6, 8, 10, 12, 14, 16]; KG6_20 = [6, 8, 10, 12, 14, 16, 18, 20]
def M(name, page, kg, t, air, fab, moc, dawka, foto=30, alt=None):
    return dict(model=name, alt_models=alt or [], strona=page, test_kgh=kg, czas_s=t, powietrze_min=air[0], powietrze_max=air[1], podawanie_fabryczne_s=fab, moc_min=moc[0], moc_max=moc[1], prog_foto=foto, dawka_startowa=dawka)
G = [
 ("KOMFORT", [
  M("Komfort 12", 7, KG14_28, [4,3.6,3.1,2.9,2.6,2.4,2,1.6], ("40-50","70-80"), 3, (50,100), 15),
  M("Komfort 18", 7, KG14_28, [5.9,5.1,4.5,4.1,3.7,3.3,3,2.6], ("45-55","70-85"), 4.5, (50,100), 20),
  M("Komfort 23", 7, KG14_28, [7.2,6.4,5.6,5.1,4.7,4.3,4,3.6], ("45-55","75-85"), 5.6, (50,100), 20)]),
 ("CLASSICO BIO", [
  M("Classico Bio 12", 8, KG14, [3.4,3,2.8,2.5,2.3,2.1,1.8], ("30-35","50-65"), 3, (30,100), 22),
  M("Classico Bio 18", 8, KG14, [4.8,4.2,3.7,3.4,3.1,2.8,2.5], ("35-45","60-70"), 3.8, (30,100), 22),
  M("Classico Bio 24", 8, KG14, [5.1,4.5,4,3.6,3.3,3,2.8], ("40-45","60-70"), 4.2, (30,100), 25)]),
 ("DRACO BIO COMPACT FII GP", [
  M("Compact FII GP 12", 9, KG10, [5.3,4.5,4,3.4,2.9,2.6,2.5], ("30-40","55-65"), 4, (30,100), 20),
  M("Compact FII GP 18", 9, KG10, [7.8,6.5,5.9,5,4.5,3.9,3.5], ("30-40","60-65"), 4.5, (30,100), 20),
  M("Compact FII GP 23", 9, KG10, [8.6,8.2,7.3,6.3,5.6,5,4.5], ("30-40","65-70"), 5.6, (30,100), 20)]),
 ("TYTAN BIO", [
  M("Tytan Bio 20", 10, KG14, [5.1,4.5,4,3.6,3.3,3,2.8], ("50","75-85"), 4.5, (30,80), 15),
  M("Tytan Bio 25", 10, KG14, [5.1,4.5,4,3.6,3.3,3,2.8], ("50","75-85"), 4.5, (30,80), 15),
  M("Tytan Bio 30", 10, KG14, [6.3,5.5,4.9,4.4,4,3.7,3.4], ("50","75-85"), 4.5, (30,80), 15)]),
 ("DRACO BIO COMPACT", [
  M("Draco Bio Compact 12", 11, KG6, [13,4.9,3.9,3.3,2.8,2.4], ("30-35","45-55"), 3, (50,100), 18),
  M("Draco Bio Compact 18", 11, KG6, [13,9.8,7.8,6.5,5.6,4.9], ("45-55","75-90"), 4.5, (50,100), 18),
  M("Draco Bio Compact FII 12", 11, KG6, [7.2,5.2,4.2,3.6,3.1,2.7], ("30-40","55-70"), 3, (30,100), 20),
  M("Draco Bio Compact FII 18", 12, KG6, [10,8.1,7.2,6.8,5.9,5.2], ("30-40","60-70"), 3, (30,100), 20),
  M("Draco Bio Compact FII 23", 12, KG6_20, [13,9.8,7.8,6.5,5.6,4.9,4.2,3.5], ("15-30","55-65"), 3, (30,100), 20)]),
 ("DRACO D BIO i DRACO D BIO LUX", [
  M("Draco D Bio 15", 12, KG14, [5.3,4.7,4.2,3.9,3.5,3.3,3.1], ("30-40","60-70"), 3.8, (30,100), 20, alt=["Draco D Bio Lux 15"]),
  M("Draco D Bio 22", 12, KG14, [5.8,4.9,4.4,4,3.8,3.5,3.1], ("35-45","65-70"), 4.8, (30,100), 20, alt=["Draco D Bio Lux 22"]),
  M("Draco D Bio 30", 13, KG14, [6.2,5.3,4.8,4.4,4.2,3.9,3.7], ("45-55","70-80"), 6.7, (30,100), 20, alt=["Draco D Bio Lux 30"]),
  M("Draco D Bio 50", 13, KG14, [8.7,7.5,6.7,6.1,5.5,5.2,4.8], ("50-60","75-85"), 4.5, (50,100), 22)]),
 ("DRACO BIO", [
  M("Draco Bio 12", 13, KG14, [3.4,3,2.7,2.4,2.2,2,1.8], ("30-35","45-55"), 3, (50,100), 15),
  M("Draco Bio 15", 13, KG14, [4.8,4.2,3.7,3.4,3.1,2.8,2.5], ("55","75-90"), 4.5, (50,100), 15),
  M("Draco Bio 25", 14, KG14, [5.4,4.5,4,3.6,3.4,3.1,2.9], ("55","75-90"), 4.7, (50,100), 15),
  M("Draco Bio 35", 14, KG14, [6.3,5.5,4.9,4.4,4,3.7,3.4], ("35","50-60"), 5.5, (50,100), 15),
  M("Draco Bio 50", 14, KG14, [8,7,6.2,5.6,5.1,4.7,4.3], ("55","75-90"), 4.5, (50,100), 15)]),
]
# Kody typu kotla z rejestru 0x0004 ("Parameters set Number", katalog 23 modeli z RE: uzupelnienia_kaskada_magazyn_info_bufor.json info.line2.model_names) -> model z tabel nastaw.
# Dopasowanie nazw katalog<->tabele to INFERENCE (np. "FBII" = "FII"); modele bez pewnego odpowiednika maja null (aplikacja nie wybiera modelu sama).
KODY = {"10": ("Bio Compact 10kW", None), "18": ("Bio Compact 18kW", "Draco Bio Compact 18"), "120": ("Draco Bio Compact FBII 12kW", "Draco Bio Compact FII 12"), "180": ("Draco Bio Compact FBII 18kW", "Draco Bio Compact FII 18"),
  "230": ("Draco Bio Compact FII 23kW", "Draco Bio Compact FII 23"), "12": ("Draco Bio 12kW", "Draco Bio 12"), "15": ("Draco Bio 15kW", "Draco Bio 15"), "25": ("Draco Bio 25kW", "Draco Bio 25"), "35": ("Draco Bio 35kW", "Draco Bio 35"),
  "50": ("Draco Bio 50kW", "Draco Bio 50"), "75": ("Draco Bio 75kW", None), "2000": ("Tytan Bio 20kW", "Tytan Bio 20"), "2500": ("Tytan Bio 25kW", "Tytan Bio 25"), "3000": ("Tytan Bio 30kW", "Tytan Bio 30"),
  "16": ("Draco Duo Eco 16kW", None), "30": ("Draco Duo Eco 30kW", None), "150": ("Draco Bio D 15kW", "Draco D Bio 15"), "220": ("Draco Bio D 22kW", "Draco D Bio 22"), "300": ("Draco Bio D 30kW", "Draco D Bio 30"),
  "500": ("Draco Bio D 50kW", "Draco D Bio 50"), "1550": ("Draco Bio Lux 15kW", "Draco D Bio 15"), "1220": ("Draco Bio Lux 22kW", "Draco D Bio 22"), "1300": ("Draco Bio Lux 30kW", "Draco D Bio 30")}
def build():
    out = dict(zrodlo="Tekla, 'Tabele nastaw kotlow serii BIO', 02/2025, str. 6-14 (PDF teklakotly.pl; przepisane recznie, sprawdzone iloczynem czas*kg/h)",
               procedura="Wazenie paliwa przy kotle OFF: podawanie 600 s (10 min), zwazyc paliwo [kg] i pomnozyc x6 = test wydajnosci [kg/h]; z tabeli odczytac 'Wyliczony czas podawania' [s] i wpisac w Podawanie max (kociol: Palnik/Serwis/Podawanie max, parametr palnik.max_feeding, zapis w 0.1 s). Tabele przyjeto dla peletu 6 mm.",
               kody_kotla={k: dict(nazwa=v[0], model=v[1]) for k, v in KODY.items()}, grupy=[])
    warn = []
    for gname, ms in G:
        for m in ms:
            ks = [round(t * k, 1) for t, k in zip(m["czas_s"], m["test_kgh"])]
            kmed = sorted(ks)[len(ks) // 2]; m["K"] = kmed
            bad = [(k, t) for k, t, kk in zip(m["test_kgh"], m["czas_s"], ks) if abs(kk - kmed) / kmed > 0.08]
            if bad:
                m["uwagi"] = "w tabeli producenta odstepstwo od zaleznosci czas*kg/h=const (K=%s) dla: %s" % (kmed, "; ".join("%s kg/h -> %s s" % x for x in bad)); warn.append((m["model"], m["uwagi"]))
        out["grupy"].append(dict(grupa=gname, modele=ms))
    names = {m["model"] for _, ms in G for m in ms}
    for k, (_, mod) in KODY.items():
        if mod is not None and mod not in names: raise SystemExit("kody_kotla: nieznany model " + mod)
    return out, warn
if __name__ == "__main__":
    o, w = build(); txt = json.dumps(o, ensure_ascii=False, indent=1) + "\n"
    for m, u in w: print("UWAGA", m, u)
    p = os.path.join(R, "data", "tabele_nastaw.json")
    if "--check" in sys.argv:
        sys.exit(0 if open(p, encoding="utf-8").read() == txt else (print("data/tabele_nastaw.json niezgodny z generatorem") or 1))
    open(p, "w", encoding="utf-8").write(txt); print("zapisano", p, sum(len(g["modele"]) for g in o["grupy"]), "modeli")
