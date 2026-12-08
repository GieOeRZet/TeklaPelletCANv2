#!/usr/bin/env python3
"""Generator dokumentow docs/RE_BINARKA_PELNA_*.md z danych binarka_pelna/*.json (deterministyczny).
Uzycie: python3 -I analiza/tools/bin_report.py [pokrycie|funkcje|roznice|martwe|odkrycia|podsumowanie|all]"""
import collections, csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bin_common import *

DOCS = os.path.join(ROOT, "docs")
IRQ = ("WWDG PVD TAMP_STAMP RTC_WKUP FLASH RCC EXTI0 EXTI1 EXTI2 EXTI3 EXTI4 DMA1_S0 DMA1_S1 DMA1_S2 DMA1_S3 DMA1_S4 DMA1_S5 DMA1_S6 ADC CAN1_TX CAN1_RX0 CAN1_RX1 CAN1_SCE "
       "EXTI9_5 TIM1_BRK_TIM9 TIM1_UP_TIM10 TIM1_TRG_COM_TIM11 TIM1_CC TIM2 TIM3 TIM4 I2C1_EV I2C1_ER I2C2_EV I2C2_ER SPI1 SPI2 USART1 USART2 USART3 EXTI15_10 RTC_Alarm OTG_FS_WKUP "
       "TIM8_BRK_TIM12 TIM8_UP_TIM13 TIM8_TRG_COM_TIM14 TIM8_CC DMA1_S7 FMC SDIO TIM5 SPI3 UART4 UART5 TIM6_DAC TIM7 DMA2_S0 DMA2_S1 DMA2_S2 DMA2_S3 DMA2_S4 ETH ETH_WKUP CAN2_TX CAN2_RX0 "
       "CAN2_RX1 CAN2_SCE OTG_FS DMA2_S5 DMA2_S6 DMA2_S7 USART6 I2C3_EV I2C3_ER OTG_HS_EP1_OUT OTG_HS_EP1_IN OTG_HS_WKUP OTG_HS DCMI CRYP HASH_RNG FPU UART7 UART8 SPI4 SPI5 SPI6 SAI1 LTDC LTDC_ER DMA2D").split()
HDR = "Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN / REJECTED. Binarka: `analiza/FW2213TK_kopia.bin` (SHA-256 `%s`, 2 031 616 B, RAW 0 -> RT 0x08010000). Generowane przez `analiza/tools/bin_report.py` z `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/`.\n" % SHA

def J(n): return json.load(open(os.path.join(OUT, n), encoding="utf-8"))
def w(name, text): open(os.path.join(DOCS, name), "w", encoding="utf-8").write(text)
def tab(head, rows): return "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n" + "".join("| " + " | ".join(str(c) for c in r) + " |\n" for r in rows)
def pct(a, b): return "%.2f%%" % (100.0 * a / b) if b else "-"

def pokrycie():
    c = J("coverage_map.json"); n = c["size"]; t = c["totals"]; bc = c["by_class"]
    cls_rows = []
    for k, v in sorted(bc.items(), key=lambda kv: -sum(kv[1].values())):
        tot = sum(v.values()); cls_rows.append((k, tot, v.get("WYJASNIONY", 0), v.get("SKATALOGOWANY", 0), v.get("NIEWYJASNIONY", 0), pct(v.get("WYJASNIONY", 0), tot)))
    blk = [(b["raw"], b.get("WYJASNIONY", 0), b.get("SKATALOGOWANY", 0), b.get("NIEWYJASNIONY", 0)) for b in c["by_64k_block"]]
    bigS = sorted([i for i in c["intervals"] if i["state"] == "SKATALOGOWANY" and i["cls"] != "kod"], key=lambda i: -i["len"])[:25]
    unx = sorted(c["unexplained"], key=lambda u: -u["len"])
    nobm = n - sum(sum(bc[k].values()) for k in ("bitmapy", "czcionki", "wypelnienie") if k in bc)
    wo = t.get("WYJASNIONY", 0) - sum(bc[k].get("WYJASNIONY", 0) for k in ("bitmapy", "czcionki", "wypelnienie") if k in bc)
    code = bc.get("kod", {}); codeall = sum(code.values())
    s = "# RE binarki pelnej: MAPA POKRYCIA (etap 1)\n\n" + HDR + "\n"
    s += """Polecenie wlasciciela (2026-12-08): rozebrac cala binarke bit po bicie. Skrypt `analiza/tools/bin_coverage.py` oznacza **kazdy bajt** (etykieta, zrodlo wyjasnienia, stan); wynik: `binarka_pelna/coverage_map.json` (przedzialy + lista niewyjasnionych). Wersja skryptu jest deterministyczna i sprawdza SHA binarki.

## Definicje stanow

- **WYJASNIONY**: znana struktura *i* znane znaczenie z konkretnym zrodlem (dekoder + dane w `data/`, dokument RE, pomiar). Dla kodu: funkcja wymieniona w dokumentacji RE z opisem/rola (patrz etap 2).
- **SKATALOGOWANY**: wiadomo, co to za klasa bajtow (instrukcje funkcji, napis, tablica wskaznikow, tablica liczb), ale znaczenie biznesowe/funkcjonalne jest nieznane albo tylko wywnioskowane (INFERENCE).
- **NIEWYJASNIONY**: nie dalo sie przypisac zadnej klasy mechanicznie (lista ponizej, pelna w JSON).

Uwaga o uczciwosci liczb: 'WYJASNIONY' obejmuje 1,28 MB bitmap i 73 kB glifow czcionek (zdekodowane i wyrenderowane do PNG) oraz 141 kB wymazanego flasha 0xFF. Dlatego podaje sie tez liczbe bez tych trzech klas.

## Wynik laczny

""" + tab(["Stan", "Bajty", "Udzial"], [(k, t.get(k, 0), pct(t.get(k, 0), n)) for k in ("WYJASNIONY", "SKATALOGOWANY", "NIEWYJASNIONY")] + [("razem", n, "100%")])
    s += "\nBez bitmap, czcionek i wypelnienia 0xFF (%d B): WYJASNIONY %d B (%s), reszta SKATALOGOWANA lub NIEWYJASNIONA.\n" % (nobm, wo, pct(wo, nobm))
    s += "\nKod (instrukcje funkcji + pule): %d B, z tego WYJASNIONY %d B (%s); reszta to kod tylko skatalogowany (rola nieznana).\n" % (codeall, code.get("WYJASNIONY", 0), pct(code.get("WYJASNIONY", 0), codeall))
    s += "\n## Wedlug klasy regionu\n\n" + tab(["Klasa", "Bajty", "WYJASNIONY", "SKATALOGOWANY", "NIEWYJASNIONY", "% wyjasn."], cls_rows)
    s += "\nOpisy klas: `kod` = instrukcje funkcji z `functions.json` (Thumb-2, capstone 5.0.7) plus kod-kandydat; `pule literalow` = slowa PC-relative i tablice skokow TBB/TBH; `bitmapy` = tablica deskryptorow 188 x 20 B (0x54450) + dane RGB565 + kanal alfa A8; `czcionki` = 6 list glifow (14 B) + dane 4 bpp; `napisy UI` = tablica 3960 wskaznikow (0x597B8, 8 jezykow x 495) + napisy UTF-16 + tablica atrybutow TypedText (0x61958); `tablice danych` = alarmy (0x4098C), resolver T1/T2, MenuTree, tablica wierszy NASTAW (+ druga kopia 0x4868C), krzywe 16-bit, tablice adresow RAM; `dane inicjalizacyjne` = skompresowany .data IAR (0x96114..0x9694E); `wypelnienie` = 0xFF, zera, NOP-y wyrownania.\n"
    s += "\n## Wedlug bloku 64 kB (RAW)\n\n" + tab(["Blok", "WYJASNIONY", "SKATALOGOWANY", "NIEWYJASNIONY"], blk)
    s += "\n## Najwieksze obszary tylko SKATALOGOWANE (poza kodem)\n\n" + tab(["RAW", "dlugosc", "klasa", "etykieta"], [(i["raw"], i["len"], i["cls"], i["label"][:70]) for i in bigS])
    s += "\n## Obszary NIEWYJASNIONE (%d przedzialow, %d B)\n\n" % (len(unx), sum(u["len"] for u in unx))
    s += "Pelna lista z hexdumpem w `coverage_map.json` -> `unexplained`. Najwieksze 30:\n\n" + tab(["RAW", "dlugosc", "poczatek (hex)", "hipoteza"], [(u["raw"], u["len"], "`" + u["hexdump"][:36] + "`", u["hypothesis"]) for u in unx[:30]])
    small = sum(1 for u in unx if u["len"] <= 4)
    s += "\n%d z %d przedzialow ma <= 4 B (resztki miedzy strukturami: wyrownanie, bajty koncowek puli/tabel). Pozostale to w wiekszosci fragmenty kodu, ktorych granice funkcji nie udalo sie ustalic (bez prologu i bez bezposredniej referencji) oraz niewielkie tablice stalych.\n" % (small, len(unx))
    s += """
## Metoda i ograniczenia

1. Kolejnosc malowania (wyzszy priorytet pierwszy): wektory; dane IAR; bitmapy; czcionki; napisy UI; tablice danych z modelu; nazwy parametrow; kod funkcji i pule; NOP/stuby; 0xFF; napisy ASCII/UTF-16 w reszcie; tablice wskaznikow; krzywe 16-bit; adresy RAM; kod-kandydat; zera; reszta = NIEWYJASNIONY.
2. Granice kodu pochodza z zejscia rekurencyjnego (wektory, cele BL, funkcje wykonane w emulatorze, wskazniki w tablicach, prologi `push {.., lr}` w lukach, kod za koncem znanej funkcji = `gapfill`). Kod, ktory nie spelnia tych kryteriow, ladunek jako `kod-kandydat` (INFERENCE) albo NIEWYJASNIONY.
3. Stan kodu WYJASNIONY wymaga wzmianki adresu funkcji w dokumentacji RE (md/json/csv semantyczne; wykluczone listy pokrycia emulatora). To jest ostrozne kryterium: wiele funkcji jest sprawdzonych w emulatorze, ale bez opisu roli.
4. Nie uruchamiano emulatora ani sprzetu w tym etapie; wszystko z analizy statycznej i istniejacych danych pomiarowych.
"""
    w("RE_BINARKA_PELNA_POKRYCIE.md", s)

def funkcje():
    f = J("functions.json"); F = f["functions"]; n = len(F)
    sub = collections.defaultdict(lambda: collections.Counter())
    for x in F:
        base = x["subsystem"]; prop = x["subsystem_evidence"].startswith("propagacja"); sub[base][("propag." if prop else "bezposr.")] += 1
        sub[base]["WYJ"] += x["state"] == "WYJASNIONA"; sub[base]["bajty"] += x["size"]
    rows = [(k, sum(v[z] for z in ("propag.", "bezposr.")), v["bezposr."], v["propag."], v["WYJ"], v["bajty"]) for k, v in sub.items()]
    rows.sort(key=lambda r: -r[1])
    dead = collections.Counter(x["dead"] for x in F); ex = sum(x["executed_in_emulator"] for x in F)
    src = collections.Counter(x["source"] for x in F)
    big = sorted(F, key=lambda x: -x["size"])[:15]
    ed = sum(len(x["callees"]) for x in F)
    vec = [x for x in F if x["vector"]]
    s = "# RE binarki pelnej: KATALOG FUNKCJI (etap 2)\n\n" + HDR + "\n"
    s += "Dane: `binarka_pelna/functions.json` / `functions.csv` (jedna pozycja na funkcje: adres RT i RAW, rozmiar, zrodlo odkrycia, podsystem, stan, martwy kod, wywolujacy, wywolywani, tablice skokow, odwolania do danych). Narzedzia: `bin_functions.py` (odkrywanie), `bin_catalog.py` (klasyfikacja, graf), `bin_common.py`.\n\n"
    s += "## Liczby\n\n" + tab(["Pozycja", "Liczba"], [("funkcje w katalogu", n), ("WYJASNIONA (adres w dokumentacji RE z rola)", sum(1 for x in F if x["state"] == "WYJASNIONA")), ("TYLKO_SKATALOGOWANA", sum(1 for x in F if x["state"] != "WYJASNIONA")),
        ("wykonane w emulatorze (MEASURED, function_coverage*.csv)", ex), ("krawedzie grafu wywolan (BL/B zewn.)", ed), ("handlery wektorow", len(vec)),
        ("martwe 'scisle' (zero odwolan w binarce)", dead["scisle"]), ("martwe 'przechodnio' (osiagalne tylko z martwych)", dead["przechodnio"]), ("zywe", dead["nie"])])
    s += "\nZrodlo odkrycia funkcji: " + ", ".join("%s=%d" % (k, v) for k, v in src.most_common()) + ". (`emul/doc` = ustalone wczesniej z emulatora/dokumentow, `bl` = cel BL, `vector`, `ptr` = wskaznik w tablicy, `orphan` = prolog w luce, `gapfill` = kod za koncem funkcji.)\n"
    s += "\n## Podsystemy\n\nKlasyfikacja jest wielostopniowa: (1) stale w pulach (adresy peryferiow STM32F4: CAN1/2, RTC, FLASH, RCC, LTDC, DMA2D, I2C...; tablice alarmow, bitmap, napisow, menu) = dowod bezposredni; (2) slowa kluczowe w dokumentacji RE przy adresie funkcji; (3) propagacja po grafie wywolan (slabsza, kolumna 'propag.'). 'nieokreslone' = brak jakiegokolwiek sygnalu.\n\n"
    s += tab(["Podsystem", "funkcji", "bezposr.", "propag.", "w tym WYJASNIONE", "bajty"], rows)
    s += "\nKategorie 'male stuby' i 'stdlib/pomocnicze' to heurystyki ksztaltu (male funkcje bez puli / liczne wywolania), a nie rozpoznanie biblioteki.\n"
    s += "\n## Najwieksze funkcje\n\n" + tab(["adres RT", "rozmiar", "podsystem", "stan"], [(x["addr"], x["size"], x["subsystem"], x["state"]) for x in big])
    s += """
Funkcja `0x08011CE8` (16 532 B, 5 156 instrukcji) to rejestracja katalogu 655 parametrow (nazwy ASCII sa wplecione w kod przed nia: 0x1CA8..0x1CE6) - potwierdza dane `runtime_param_table_655.csv`.

## Metoda i ograniczenia

- Disasm: capstone 5.0.7 (Thumb + M-class). Granica funkcji = zejscie po CFG (bez rozwiazywania skokow posrednich `bx rN`, `blx rN`; TBB/TBH rozpoznawane przez `cmp rX,#N` przed skokiem, N<=300).
- Pule literalow wyznaczane z `ldr/adr/vldr [pc, #imm]`; ich bajty nie sa traktowane jako kod.
- Wywolania posrednie (wirtualne, przez tablice) nie sa krawedziami grafu; ich cele ratujemy przez tablice wskaznikow i stale w puli (adres funkcji z bitem 0). Dlatego kod osiagalny wylacznie przez RAM-owa vtable zbudowana dynamicznie moze byc fałszywie oznaczony jako martwy. Rozstrzygac emulatorem (METODYKA_EMULATOR.md).
- Martwy kod: korzenie = wektory + funkcje wykonane w emulatorze + wskazniki w *zywych* tablicach (tablica zywa, gdy jej adres wystepuje w jakiejs puli lub slowie spoza niej) + wskazniki w rozpakowanym obrazie .data. Zob. `RE_BINARKA_PELNA_MARTWE.md`.
- Pole `data_refs` (stale-adresy wskazujace w obraz) umozliwia szukanie, kto uzywa tablicy; brak trafienia nie dowodzi braku uzycia (adresowanie baza+przesuniecie).
"""
    w("RE_BINARKA_PELNA_FUNKCJE.md", s)

def roznice():
    d = J("diff_vs_model.json"); t = d["texts"]; p = d["parameters"]; a = d["alarms"]; b = d["bitmaps"]; ac = d["ascii_strings"]
    s = "# RE binarki pelnej: ROZNICE binarka vs model produktowy (etap 3)\n\n" + HDR + "\n"
    s += "Dane: `binarka_pelna/diff_vs_model.json`; skrypt `analiza/tools/bin_diff.py`. Model produktowy = `data/device_model.json` + pozostale `data/*.json` (tylko odczyt).\n\n## Napisy UI\n\n"
    s += "- Tablica wskaznikow napisow `0x597B8`: %s. Razem %d wpisow, %d napisow unikalnych (**MEASURED**).\n" % (t["layout"], t["total_entries"], t["unique_strings"])
    s += "- Zgodnosc z `texts_all_languages.csv`: **%d rozbieznosci** na %d x 8 napisow (po normalizacji znakow sterujacych `\\n`/`<W>`), napisow tylko w binarce: %d (**MEASURED**).\n" % (t["mismatches_vs_csv"], t["ids_binary"], t["only_in_binary"])
    s += "- Napisy PL nieobecne w modelu produktowym (ani jako pelna wartosc, ani jako podciag): **%d z 495** (lista ponizej, pelna w JSON). Nie znaczy to bledu: model przechowuje tylko napisy uzywane przez klientow; tu sa m.in. nazwy stanow palnika/trybow ze statusow, dni tygodnia, komunikaty alarmow, teksty dialogow.\n" % len(t["ids_pl_text_not_in_product_model"])
    s += "\n" + tab(["id", "PL"], [(x["id"], x["PL"].replace("\n", " / ")[:60]) for x in t["ids_pl_text_not_in_product_model"][:60]]) + "\n(pierwsze 60; reszta w JSON)\n"
    s += "\n- Napisy UTF-16 poza tablica wskaznikow (nie wskazywane przez zaden wpis): %d (lista w JSON: `texts.strings_utf16_outside_table`).\n" % len(t["strings_utf16_outside_table"])
    s += "\n## Parametry i tablice\n\n"
    s += tab(["Przekroj", "Wynik"], [("PID w katalogu binarki (pid_matrix_655)", p["binary_catalog_pids"]), ("PID w modelu produktowym", p["model_pids"]), ("w binarce, brak w modelu", len(p["in_binary_not_in_model"])), ("w modelu, brak w katalogu binarki", len(p["in_model_not_in_binary"])),
        ("PID z tablicy wierszy NASTAW poza modelem", len(p["row_table_pids_not_in_model"])), ("PID bez klucza UI i bez wiersza tablicy", p["without_ui_key_and_row"]), ("... i bez odpytywania (poll_sequence)", len(p["without_ui_key_row_and_poll"]))])
    s += "\nZbiory PID binarki i modelu sa **identyczne** (655). Tablica wierszy NASTAW zawiera PID spoza katalogu 655: %s (znane z `firmware_row_table.json`: `pid_poza_macierza_655`).\n" % (", ".join(p["row_table_pids_not_in_model"]) or "brak")
    s += "\n## Alarmy\n\n- Tablica alarmow w binarce: %d kodow; model: %d. W binarce a nie w modelu: %s. W modelu a nie w tablicy binarki: %s (model zawiera te kody jako rejestry/zarezerwowane z opisem 'Brak opisu'; **STRONG**, wymaga potwierdzenia w kotle).\n" % (len(a["binary_codes"]), len(a["model_codes"]), a["in_binary_not_in_model"] or "brak", a["in_model_not_in_binary"])
    s += "\n## Bitmapy\n\n- 188 bitmap; widziane w widgetach inwentarza emulatora: %d; wymienione w tablicach (MenuTree, menu_rows, role bitmap): %d; ani widziane, ani wymienione: %d (zob. `RE_BINARKA_PELNA_MARTWE.md`); id bitmap pod kluczami 'bitmap' w modelu produktowym: %d.\n" % (b["seen_in_emulator_widgets"], b["referenced_by_tables"], len(b["never_seen_nor_referenced"]), b["ids_in_model_json_bitmap_keys"])
    s += "\n## Napisy ASCII\n\n- %d przedzialow ASCII poza nazwami parametrow. Rodzaje: %s. Przeglad zawartosci i znaczenia w `RE_BINARKA_PELNA_ODKRYCIA.md`.\n" % (ac["intervals"], ", ".join("%s=%d" % kv for kv in sorted(ac["by_kind"].items(), key=lambda kv: -kv[1])[:6]))
    w("RE_BINARKA_PELNA_ROZNICE.md", s)

def martwe():
    m = J("martwe_nieuzywane.json"); c = m["counts"]
    sc = [x for x in m["functions"] if x["dead"] == "scisle"]; tr = [x for x in m["functions"] if x["dead"] == "przechodnio"]
    s = "# RE binarki pelnej: MARTWE I NIEUZYWANE (etap 4)\n\n" + HDR + "\n"
    s += "Dane: `binarka_pelna/martwe_nieuzywane.json`. Wszystko tu to **INFERENCE** (nieobecnosc odwolan w grafie statycznym i w inwentarzach emulatora), nie dowod, ze element nie jest uzyty.\n\n"
    s += tab(["Kategoria", "Liczba"], [("funkcje martwe 'scisle' (adres nigdzie nie wystepuje)", c["functions_dead_strict"]), ("funkcje martwe 'przechodnio'", c["functions_dead_transitive"]), ("napisy UI niewidziane i niewymienione w tablicach", c["texts"]),
        ("bitmapy niewidziane i niewymienione", c["bitmaps"]), ("napisy UTF-16 poza tablica wskaznikow", c["utf16_free"]), ("PID bez UI, wiersza i odpytywania", c["params"])])
    s += "\n## Funkcje\n\nMartwa = nieosiagalna z wektorow, funkcji wykonanych w emulatorze i tablic wskaznikow z odwolaniem. Hipoteza przeznaczenia jest ogolna (z podsystemu i rozmiaru); konkretna rola wymaga emulacji. Najwieksze 'scisle':\n\n"
    s += tab(["adres RT", "rozmiar", "podsystem", "zrodlo odkrycia", "hipoteza (co moze sie przydac)"], [(x["addr"], x["size"], x["subsystem"], x["source"], x["hypothesis"][:110]) for x in sorted(sc, key=lambda x: -x["size"])[:25]])
    s += "\nNajwieksze 'przechodnio':\n\n" + tab(["adres RT", "rozmiar", "podsystem"], [(x["addr"], x["size"], x["subsystem"]) for x in sorted(tr, key=lambda x: -x["size"])[:15]])
    s += "\nPelne listy (z hipoteza i flaga wykonania w emulatorze) w JSON. `executed_in_emulator` dla martwych jest zawsze falszem z definicji (wykonane = korzen).\n"
    s += "\n## Napisy UI (niewidziane w emulatorze, niewymienione w tablicach)\n\nPrzykladowe (model produktowy ma niektore jako dynamiczne statusy/dni; kolumna 'w modelu'):\n\n"
    ut = m["texts_not_seen_not_referenced"]
    s += tab(["id", "PL", "EN", "w modelu"], [(x["id"], x["PL"].replace("\n", " / ")[:40], x["EN"].replace("\n", " / ")[:40], x["in_model_corpus"]) for x in ut[:45]])
    s += "\n(pierwsze 45 z %d; reszta w JSON). Kandydaci faktycznie nieuzywani: te z `w modelu = False`: %d.\n" % (len(ut), sum(1 for x in ut if not x["in_model_corpus"]))
    s += "\n## Bitmapy niewidziane i niewymienione\n\nid: %s. Hipoteza: warianty ikon (rozne stany/kolory) lub elementy nie uzyte na ekranach panelu w emulowanych stanach; podglad: `data/bitmaps/png/NNN.png` i plansze `sheet_*.png`. Moga sie przydac klientom jako ikony stanow (do oceny wizualnej przez wlasciciela).\n" % ", ".join(str(i) for i in m["bitmaps_not_seen_not_referenced"])
    s += "\n## Napisy UTF-16 poza tablica wskaznikow\n\n" + tab(["RAW", "dlugosc", "tekst"], [(x["raw"], x["len"], x["text"][:50]) for x in m["strings_utf16_not_in_pointer_table"]]) + "\n"
    s += "\n## Sprawdzenie odwolan do tablic (INFERENCE; brak trafienia nie jest dowodem martwoty)\n\n" + tab(["tablica", "zakres RAW", "funkcje ze stala wskazujaca w zakres"], [(k, v["raw"] + ".." + v["end"], v["n_refs"]) for k, v in m["tables_reference_check"].items()])
    s += "\nZadna z tablic, w tym na pewno uzywane (MenuTree, alarmy), nie ma bezposredniej stalej-adresu w pulach: kod adresuje je inaczej (baza + przesuniecie lub adres wyliczony). Sprawdzenie jest zatem **niekonkluzywne**; druga kopia tablicy wierszy (0x4868C) pozostaje OPEN (martwy duplikat albo wariant dla innego modelu).\n"
    s += "\n## Parametry\n\nKazdy z 655 PID ma klucz UI, wiersz tablicy NASTAW albo jest w sekwencji odpytywania (liczba 'bez wszystkiego' = %d). 187 PID nie jest czytanych przez UI (RAPORT AUDYT_BINARKA_VS_MODEL), ale kazdy jest odpytywany przez panel: to znaczy, ze panel zbiera dane, ktorych nie wyswietla (rejestry/znaczniki alarmow, kopie instancji CO2-CO4, wersje modulow); mozliwe do uzycia przez klientow.\n" % c["params"]
    w("RE_BINARKA_PELNA_MARTWE.md", s)

def odkrycia():
    c = J("coverage_map.json"); d = J("diff_vs_model.json"); m = J("martwe_nieuzywane.json"); data = load()
    curves = [i for i in c["intervals"] if i["label"].startswith("tablica 16-bit gladka")]
    ramt = [i for i in c["intervals"] if i["label"].startswith("tablica adresow RAM")]
    cand = [i for i in c["intervals"] if i["label"].startswith("kod-kandydat")]
    # wektory: ktore IRQ maja niestandardowy handler
    vec = [u32(data, 4 * i) for i in range(107)]
    def stub(a):
        r = raw_of(a & ~1); return data[r:r + 4] == b"\xff\xf7\xfe\xbf" or data[r:r + 2] == b"\xfe\xe7"
    used = [(i - 16, IRQ[i - 16], hex(vec[i])) for i in range(16, 107) if not stub(vec[i])]
    sysu = [(i, hex(vec[i])) for i in range(1, 16) if vec[i] and not stub(vec[i])]
    s = "# RE binarki pelnej: ODKRYCIA ZNACZACE (etap 5)\n\n" + HDR + "\n"
    s += "Zasada: tylko udokumentowanie. Kody serwisowe 6666/1992 nie sa implementowane; zadnych zapisow do kotla. Rekomendacja: K = klient (HA/Android/Windows), M = modul ESP, D = tylko dokumentacja/dane.\n\n"
    s += "## 1. Platforma (MCU, wektory, zadania)\n\n"
    s += "- **Tablica wektorow = 0x1AC B = 107 slow = SP + 15 wyjatkow systemowych + 91 IRQ**: dokladnie uklad **STM32F42x/F43x** (INFERENCE; LTDC + DMA2D + 2x bxCAN + FMC w tej rodzinie). RAW 0 = poczatek obrazu pod 0x08010000 (**MEASURED**, SP=0x20013F28, Reset=0x080A3209). Wyjatki systemowe z handlerem: %s. IRQ z handlerem innym niz pusta petla `b .` (**MEASURED**): %d z 91:\n\n" % (", ".join("%d=%s" % x for x in sysu), len(used))
    s += tab(["IRQ", "nazwa (F42x)", "handler RT"], used) + "\n"
    s += "  Wniosek (**MEASURED** z tablicy, interpretacja INFERENCE): przerwania sa uzywane tylko dla **CAN2 RX0** (odbior ramek CAN idzie przez CAN2, nie CAN1), **LTDC** i **DMA2D** (wyswietlacz), **DMA2 stream 3** oraz wyjatkow systemowych `Reset`, `SVC`, `PendSV`, `SysTick` (uklad typowy dla RTOS z portem Cortex-M: SVC/PendSV/SysTick = planista). Brak handlerow dla RTC, I2C (dotyk), USART, FMC, CAN1 - te urzadzenia sa obslugiwane odpytywaniem albo DMA bez przerwan. **D**.\n"
    s += "- Zadania RTOS (nazwy ASCII, **MEASURED**): `GUITask`, `EstymaTask`, `CanRxTask`, `CanTxTask` (0x62EBC..); kolejki `CanMessagesToTransmit`, `ReceivedCanMessages`. **D** (znane z RAPORT_POSTEPU/ETAP6; potwierdzone w binarce).\n"
    s += "- Toolchain: sciezki zrodlowe z asercji `C:\\Estyma\\igneoTOUCH\\app\\nasze\\igneoTFT\\` (kod aplikacji) i `D:\\byg\\t3\\work\\4e0ed215ef697d91\\touchgfx` (biblioteka TouchGFX; IAR). Asercje TouchGFX (`LockFreeDMA_Queue`, `Bitmap database`, `RadioButtonGroup`, `TypedText`...) swiadcza o tym, ze to build z asercjami (nie release). **D**.\n"
    s += "\n## 2. Napisy i jezyki\n\n"
    s += "- 8 blokow jezykowych x 495 napisow w kolejnosci **CZ, ES, EST, EN, LT, PL, RO, SK** (blok n = wskazniki `0x597B8 + 4*(495*n + id)`): 100%% zgodne z `texts_all_languages.csv` (**MEASURED**, 0 rozbieznosci, 2666 napisow unikalnych). Kolejnosc blokow nie jest kolejnoscia menu jezykow panelu; mapowanie wartosci PID `0x0003 Language` (0..30, 8 uzywanych?) na blok pozostaje **OPEN** (do sprawdzenia emulatorem: zmiana jezyka). Rekomendacja: **K/D** - przed dodaniem nowych jezykow w klientach potwierdzic mapowanie.\n"
    s += "- Tablica atrybutow TypedText ma 496 wpisow (font, wyrownanie), a napisow jest 495 na jezyk: wpis nr 495 nie ma napisu w bloku (**INFERENCE**: pozostalosc/wpis graniczny). **D**.\n"
    s += "- Napisy PL nieobecne w modelu produktowym: %d z 495 (lista w ROZNICE). Wsrod nich teksty stanow palnika (Rozpalanie, Rozzarzanie, Wygaszanie, Wybieg, Oczekiwanie...), komunikaty ('Podaj paliwo', 'Zrodlo blokuje', 'Ochrona kotla'), nazwy testow (Test pompy/mieszacza). Rekomendacja: **K** - gdzie klient pokazuje stany palnika, brac etykiety z binarki (STRONG: sa to napisy panelu).\n" % len(d["texts"]["ids_pl_text_not_in_product_model"])
    s += "\n## 3. Tablice i dane wbudowane\n\n"
    s += "- **Nazwy 23 modeli kotla** (0x14540: Bio Compact 10/18 kW, Draco Bio Compact FBII/FII, Draco Bio 12-75 kW, Draco Bio D 15-50 kW, Tytan Bio 20-30 kW, Draco Duo Eco 16/30 kW, Draco Bio Lux 15-30 kW) = lista Tabeli 23 (wszystkie 23 nazwy z `tabela23_modele.csv` znalezione w binarce, **MEASURED**; model zawiera te presety). **K** (wybor modelu: tylko podglad; kody 6666/1992 nie implementowane).\n"
    s += "- **Nazwy wezlow CAN** (0xFB4C: SLAVE 1-3, RADIO GATEWAY, CAN IO BIG/0-7, MODUL LAMBDA, IO BOARD PRO, FLOWMETER 1-2, VIDE GSM/NET WIFI/NET, VIDE ROOM 1-4, CAN GATEWAY 0-7, CAN IO MINI 0-7, UNKNOWN; druga mala tablica 0x47104 SLAVE 1-3, MASTER) = wszystkie 42 nazwy z `can_node_names.csv` znalezione w binarce (**MEASURED**). **M/K** - katalog urzadzen CAN do ekranu 'Siec'.\n"
    s += "- **Napisy Internet/Estyma**: `PASSWORD:`, `PIN:`, `SERIAL:`, `mqtt`, `PIN: %u`, `SERIAL: %u` (0x45914..) i `videRoom PIN %d` (0x5F860): znane z ekranu Internet (INTERNET.json); sam tekst `mqtt` potwierdza, ze panel laczy sie z chmura Estyma po MQTT (INFERENCE). **D** (zgodnie z regula: nie implementujemy chmury).\n"
    s += "- Diagnostyka modulow CAN: formaty `Node ID=%d`, `SW v%d.%d`, `T=%d` (0x4FB40): ekran Siec/Info (zgodne z AUDIT_SIEC). **D**.\n"
    s += "- **9 krzywych 100 x u16** (RAW 0x15A50..0x1617C, krok 0xCC = 204 B, wartosci malejace ok. 800-940 -> 300; pierwsza wartosc 0): **nieudokumentowane**. Kandydat: charakterystyki dmuchawy/przeplywu lub przeliczenia czujnikow dla modeli kotlow (**INFERENCE**; brak stalej-adresu w kodzie, wiec konsument **OPEN**). Rekomendacja: **K/D** - zbadac emulatorem, kto czyta; jesli to krzywe dmuchawy (RAPORT: 'charakterystyki dmuchawy' otwarte), mozna pokazac wykres w klientach. Wykryto tez %d innych gladkich tablic 16-bit w nieklasyfikowanych lukach.\n" % (len(curves))
    s += "- **Druga kopia tablicy wierszy NASTAW** (0x4868C, 186 x 16 B; rozni sie od 0x3F028 wskaznikami opcji): **OPEN** (wariant dla innego typu kotla/jezyka albo martwy duplikat). **D**.\n"
    s += "- Tablice adresow RAM (np. 0x276F8: pary 0x200109C8/0x20010420...): %d wykrytych; to najpewniej rejestry obiektow UI/zadan. **D**.\n" % len(ramt)
    s += "- Napisy asercji i ktorych brak w UI: `Node ID`, `Cannot add Drawable`... sa wylacznie debugowe i nigdy nie sa wyswietlane (nie trafiaja do klientow). **D**.\n"
    s += "\n## 4. Funkcje i kod\n\n"
    s += "- **%d funkcji martwych** (zob. MARTWE) w tym %d 'scisle': potencjalnie warianty obslugi lub kod biblioteki. Zadnej nie nalezy wywolywac; wartosc dla projektu = wzorzec protokolu/obliczen do porownania. **D**.\n" % (m["counts"]["functions_dead_strict"] + m["counts"]["functions_dead_transitive"], m["counts"]["functions_dead_strict"])
    s += "- Kod-kandydat poza katalogiem funkcji (%d obszarow, %d B): fragmenty z malymi funkcjami (np. 0x8B5B0..0x8C130: `movs r0,#0; bx lr` oraz testy bitow pol obiektu `ldr r1,[r0,#4]; cbz ...` powtarzane co 32 B - wzorzec metod klas TouchGFX o tej samej sygnaturze, INFERENCE) i stale/biblioteki. **D**.\n" % (len(cand), sum(i["len"] for i in cand))
    s += "\n## 5. Co NIE zostalo odkryte\n\nBrak nowych PID (zbior 655 identyczny z modelem), brak nowych kodow alarmow poza tablica 68, brak nowych tekstow poza 495. Odkrycia dotycza struktury platformy, 9 krzywych oraz zbioru martwych/nieuzywanych zasobow. Reguly widocznosci, kody serwisowe i ukryte menu: bez nowych ustalen w tym przebiegu (zob. PODSUMOWANIE: ograniczenia).\n"
    w("RE_BINARKA_PELNA_ODKRYCIA.md", s)

def podsumowanie():
    c = J("coverage_map.json"); f = J("functions.json"); F = f["functions"]; n = c["size"]; t = c["totals"]; m = J("martwe_nieuzywane.json"); d = J("diff_vs_model.json")
    unx = c["unexplained"]; code = c["by_class"].get("kod", {})
    expl = sum(1 for x in F if x["state"] == "WYJASNIONA"); dead = sum(1 for x in F if x["dead"] != "nie"); ex = sum(1 for x in F if x["executed_in_emulator"])
    sub_u = sum(1 for x in F if x["subsystem"] == "nieokreslone")
    s = "# RE binarki pelnej: PODSUMOWANIE (etap 6)\n\n" + HDR + "\n"
    s += "Wynik pracy zleconej 2026-12-08 ('rozebrac binarke bit po bicie'). **Nie oglaszamy '100% rozebrane'**: liczby ponizej pokazuja, co jest wyjasnione, co tylko skatalogowane, a co nierozpoznane.\n\n## Liczby\n\n"
    s += tab(["Wielkosc", "Wartosc"], [
        ("bajty razem", n), ("WYJASNIONE", "%d (%s)" % (t["WYJASNIONY"], pct(t["WYJASNIONY"], n))), ("SKATALOGOWANE", "%d (%s)" % (t["SKATALOGOWANY"], pct(t["SKATALOGOWANY"], n))), ("NIEWYJASNIONE", "%d (%s) w %d przedzialach" % (t["NIEWYJASNIONY"], pct(t["NIEWYJASNIONY"], n), len(unx))),
        ("bajty kodu (instrukcje + pule + kod-kandydat)", sum(code.values())), ("kod WYJASNIONY", "%d (%s kodu)" % (code.get("WYJASNIONY", 0), pct(code.get("WYJASNIONY", 0), sum(code.values())))),
        ("funkcje w katalogu", len(F)), ("funkcje WYJASNIONE (opisane w dokumentacji RE)", "%d (%s)" % (expl, pct(expl, len(F)))), ("funkcje tylko skatalogowane", len(F) - expl),
        ("funkcje wykonane w emulatorze (MEASURED)", ex), ("funkcje martwe (scisle + przechodnio)", "%d (%d + %d)" % (dead, sum(1 for x in F if x["dead"] == "scisle"), sum(1 for x in F if x["dead"] == "przechodnio"))),
        ("funkcje bez podsystemu ('nieokreslone')", sub_u),
        ("napisy UI zgodne z CSV", "3960 / 3960 (MEASURED)"), ("PID binarka vs model", "655 = 655, roznica 0"), ("bitmapy niewidziane i niewymienione", len(m["bitmaps_not_seen_not_referenced"])), ("napisy UI niewidziane i niewymienione", len(m["texts_not_seen_not_referenced"]))])
    s += """
## Czego NIE udalo sie wyjasnic i dlaczego

1. **Rola ~%d%% funkcji (%d z %d)**: katalog zna granice, graf wywolan i podsystem (czesc tylko z propagacji), ale nie znaczenie. Brak opisow w dokumentacji RE; rozstrzygniecie wymaga emulacji kazdej funkcji lub dekompilacji recznej (praca rzedu tygodni; nieobjeta tym przebiegiem).
2. **Kod osiagalny tylko posrednio**: skoki/wywolania przez rejestr i wirtualne wywolania na obiektach tworzonych dynamicznie (TouchGFX, CANopen) nie sa krawedziami grafu. Dlatego 'martwy' = kandydat; rozstrzyga sprzet/emulator. Brak sprzetu i brak dedykowanego przebiegu emulatora na wszystkich sciezkach.
3. **%d przedzialow NIEWYJASNIONYCH (%d B)**: w wiekszosci bajty wyrownania/konca pul oraz fragmenty kodu bez prologu (granice funkcji nie do ustalenia bez emulacji). Lista z hexdumpem: `coverage_map.json` -> `unexplained`.
4. **9 krzywych 0x15A50** i tablice adresow RAM: struktura znana, **konsument nieznany** (brak stalej-adresu; dostep przez baza+indeks).
5. **Druga kopia tablicy wierszy (0x4868C)** i tablice bez odwolan w sprawdzeniu stalych: martwe czy wariant - OPEN.
6. **Mapowanie `Language` (0..30) -> blok jezykowy (8 blokow)**: OPEN.
7. **Znaczenie funkcji 'kod-kandydat'** (granice niepewne, INFERENCE).
8. Granica pewnosci stanu kodu: funkcja 'WYJASNIONA' = jest opis w dokumentacji RE (nie sprawdzano ponownie tresci kazdego opisu). Funkcja wykonana w emulatorze bez opisu = SKATALOGOWANA.

## Skrypt kontrolny i odtwarzanie

```
python3 -I analiza/tools/bin_check.py          # SHA, spojnosc liczb JSON, inwarianty (kazdy bajt ma stan; brak nakladania)
python3 -I analiza/tools/bin_functions.py      # odkrywanie funkcji -> binarka_pelna/_discovery.json (~50 s)
python3 -I analiza/tools/bin_catalog.py        # katalog funkcji -> functions.json/.csv
python3 -I analiza/tools/bin_coverage.py       # mapa pokrycia -> coverage_map.json (~40 s)
python3 -I analiza/tools/bin_diff.py           # roznice i martwe -> diff_vs_model.json, martwe_nieuzywane.json
python3 -I analiza/tools/bin_report.py all     # dokumenty docs/RE_BINARKA_PELNA_*.md
```
Wymaga `pip install capstone==5.0.7`. Wyniki sa deterministyczne dla tej samej binarki.

## Dokumenty

`RE_BINARKA_PELNA_POKRYCIE.md`, `..._FUNKCJE.md`, `..._ROZNICE.md`, `..._MARTWE.md`, `..._ODKRYCIA.md` oraz dane w `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/`.
""" % (100 * (len(F) - expl) // len(F), len(F) - expl, len(F), len(unx), sum(u["len"] for u in unx))
    w("RE_BINARKA_PELNA_PODSUMOWANIE.md", s)

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("pokrycie", pokrycie), ("funkcje", funkcje), ("roznice", roznice), ("martwe", martwe), ("odkrycia", odkrycia), ("podsumowanie", podsumowanie)):
        if which in ("all", name): fn()
