# RE: Kaskada, Magazyn, Info (linie 2-3), Bufor T1-T3 (uzupelnienie 2026-12-08)

Dane maszynowe: `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/uzupelnienia_kaskada_magazyn_info_bufor.json` (generator `analiza/tools/build_uzupelnienia_kmib.py`, sklada istniejace dane + nowe ustalenia). Dowody (zrzuty PNG, inwentarze JSON, pomiary): `.../ui_model/uzupelnienia_kmib/`. Narzedzia nowe: `analiza/tools/re_probe_screen.py`, `re_probe_settings.py`, `re_buffer_energy_fit.py`, `re_model_names_dump.py`. Firmware `analiza/FW2213TK_kopia.bin` (SHA-256 `1d679d68...c5071`), emulator wg `METODYKA_EMULATOR.md`, punkt kontrolny `ui_prepare_cfg.py` poziom 1 (Kaskada/Magazyn: `0x350C=1 0x3525=1`). Adresy: RUNTIME (jak `analiza/tools/disasm_thumb.py`); RAW = RUNTIME-0x08010000. Nic nie zmieniono w kartach, Androidzie, ESP, `data/device_model.json` ani w istniejacych plikach `analiza/`.

Zgodnie ze wskazowka: najpierw przejrzano `info_screen.json`, `real_panel_screens.json`, `kody_specjalne_tabela23.json`, `tabela23_modele.csv`, `lists.json`, `list_dialogs.json`, `list_scales.json`, `list_labels_pl.json`, `menu_tree.json`, `card_bindings/`, `layout.json`/`rules.json`, `RAPORT_POSTEPU.md`. Ponizej zaznaczono: **BYLO** (w danych) i **NOWE**.

## 1. INFO (Informacje o programie) - widok vptr 0x0808F638, konstruktor RUNTIME 0x0806F458

Wszystkie teksty powstaja JEDNORAZOWO w konstruktorze (Unicode::snprintf do buforow widoku; zadnego odswiezania). Dotyka tylko naglowek (< MENU, dom). BYLO: tekst linii 1 i regula wersji, stala Estyma. Pozostale pozycje byly OPEN.

| Pozycja | xy | Zrodlo i format | Dowod |
|---|---|---|---|
| Linia 1 `igneoTouch v<ver> TE` | 40,50 (TT 82) | PID 0x3664 (getter 0x08050BA4, klucz 0x198): <2100 `%d.%d%d`=v/100.(v/10)%10 v%10; >=2100 `%d.%d%d%d`=v/1000... ; sufiks `TE` to STALA UTF-16 w kodzie (0x0806F830), NIE PID 0x3665 (klucz 0x199 nie jest czytany przez zaden widget) - BYLO (regula), NOWE (sufiks, odrzucenie 0x3665) | MEASURED + STRONG |
| **Linia 2** nazwa modelu | 40,82 (TT 492) | **PID 0x0004 "Parameters set Number"** (u16, RAM 0x20021FBA) -> `0x080244E4`: wyszukanie po polu +8 rekordow tabeli 23 wskaznikow (RAM 0x20008C50 -> rekordy od 0x20008AE0, nazwa ASCII we flash RAW 0x14540). Numer spoza tabeli = pusty lancuch (brak linii). Kolor: czerwony gdy PID 0x0005 (RAM 0x20021FA7)==1, inaczej bialy | NOWE dla INFO; tabela numerow byla w `kody_specjalne_tabela23.json`/`tabela23_modele.csv` (2026-12-03, bez zwiazku z linia INFO w modelu/karcie). MEASURED: 0x0004=180 -> "Draco Bio Compact FBII 18kW" (zgodne ze zdjeciem wlasciciela), 1220 -> "Draco Bio Lux 22kW", 5 i 999 -> brak |
| **Linia 3** `videRoom PIN %d` | 40,114 (TT 492) | RAM u16 0x2002232E, NIE PID 0x2170 (test 0x2170 nie zmienial tekstu - BYLO). Liczy je 0x080732D4: `(flag + suma 6 polowek 16-bit unikalnego ID STM32 @0x1FFF7A10) mod 10000`. W emulatorze 0 (zadanie startowe nie wykonywane) | NOWE; MEASURED wyswietlanie (zapis RAM 1234 -> "videRoom PIN 1234"); formula STRONG; zwiazek z PID 0x2170 OPEN |
| Linia 4 `Controller by Estyma (www.estyma.pl)` | 40,147 font 2 | stala | BYLO |
| Liczba w rogu | 470,152 (TT 460) | bajt RAM 0x2002232C = 1 gdy sprzetowe CRC32 calego obrazu (0x08010000..+0x1F0000) == 0. Obliczono: CRC `FW2213TK_kopia.bin` = 0 -> **na prawdziwym panelu "1"** (zdjecie: "1"); emulator 0 | NOWE (rozwiazuje OPEN z `info_screen.json`); STRONG + MEASURED wyswietlanie |
| **"Nastepny serwis d.m.rrrr"** | 40,232 (TT 84) | PID 0x3718 (klucz 0x123), widoczny tylko gdy !=0; `%d.%d.%d` bez zer wiodacych, UTC bez strefy (1800000000 -> "15.1.2027") | NOWE (brak w layout.json, bo domyslnie 0); MEASURED + STRONG |

OPEN: zdjecie prawdziwego panelu (v2.118) ma 3 linie i "1" po lewej pod 3. linia - kod FW2213TK daje 4 linie i liczbe po prawej; panel ze zdjecia ma prawdopodobnie inna wersje oprogramowania PANELU (nie mamy bin 2.118). Linia "videRoom PIN" jest per egzemplarz panelu - karta jej nie policzy.

## 2. BUFOR (wiersz 8, widok 0x0808EDB0, ctor 0x08055A8C, update 0x0804DF78)

BYLO: lista nastaw 0x07 (7 wierszy, etykiety, zakresy, poziomy, dialogi suwakowe), widgety i zrodla 0x2112/0x2113/0x2280/0x2115, "%"=0x3174 (klucz 0xFB), T1-T3 zrodla 0x3171-3 (luka: warunek widocznosci OPEN), "7°C" OPEN.

- **T1-T3 (NOWE: warunek)**: widgety (0,80)/(0,120)/(0,160), 76x32, `%d.%d` + `°C` (TT 451, font 2, do prawej), PID 0x3171/3172/3173 (s16 w dC: 549 -> "55.0°C"). Widoczne gdy wartosc != 20022 (0x4E16 = brak danych) **w chwili tworzenia widoku**: settery 0x08055F14/5A/9A tylko zeruja flage widocznosci, nigdy jej nie ustawiaja - po ukryciu zostaja ukryte do ponownego wejscia. Domyslnie (brak modulu CAN IO 0x45) ukryte - dlatego w 8 poprzednich konfiguracjach vis=0. Bez zaleznosci od poziomu/konfiguracji. MEASURED: wartosci (LiveSim) przed wejsciem -> widoczne "55.0/50.2/45.4°C"; po wejsciu -> teksty zmienione, HIDDEN (`bufor_L1_live_*`).
- **Poziom >=1 (NOWE: kod)**: widgety "%" (75,118, w=138, do prawej, TT 452) i "N°C" (416,195, w=62, do prawej, TT 451) sa dodawane do kontenera tylko gdy `model+0x158 != 0` (0x08055D04, 0x08055E88); na L0 sa "osierocone" (stad wczesniejsze "nie rysowane"). Na L>=1 widoczne (zrzut `bufor_L1_live_before_entry.png`).
- **"%" = PID 0x3174, wzor (NOWE, MEASURED)**: `floor(clamp(100 * srednia_5((T-Tmin)/(Tmax-Tmin)), 0, 100))`, T: 0x2112, 0x2113, 0x3171, 0x3172, 0x3173 (dC); Tmin = PID 0x2281 (25), Tmax = PID 0x2115 (65); pojedyncze czujniki bez obcinania. 24 pomiary zgodne, zmiana 0x2115/0x2281 przesuwa wynik, 0x2114/0x2280 bez wplywu (`bufor_energy_fit_all.json`).
- **"N°C" = PID 0x2211 (NOWE: znaczenie)**: klucz 0x9B, setter 0x08055EC6 `%d`. Wartosc = 0x2115 + 0x299B ("Zwiekszenie temperatury zrodla"): 85=65+20, 75=55+20, 75=65+10 (MEASURED); w innym stanie 7 (obserwowane tez na prawdziwym kotle). Przejscie 85<->7 (2026-12-10): `0x2211` to PID **live** (dostarcza kociol), nie wyliczany przez panel: wartosc zrodla przy zapotrzebowaniu bufora (0x2115 + 0x299B), 7 = brak zapotrzebowania (INFERENCE; 7 = dolna granica zakresu 0x2115) - po stronie klientow nie ma warunku do implementacji (karty i Android pokazuja wartosc live) - ZAMKNIETE. To prawdopodobnie "wymagana temp." z `KARTA_POKRYCIE_RE.md` (INFERENCE nazwy).
- Uwagi do danych: `data/keys.json` ma `bufor.t1/t2/t3_measured_temperature` div=1 - zmierzone/kodowe jest 10; klasyczna karta rysuje 0x2280 jako stale "0°C".

## 3. KASKADA (wiersz 9, widok 0x0808EE18)

BYLO (kompletne i zgodne z pomiarem): inwentarz 72 widgetow, reguly grup MASTER/SLAVE1-3, lista nastaw (9 wierszy: 0x351A suwak 1..3; 0x3511-14 suwaki 1..4; 0x3515/16 0..100 %; 0x3517/18 0..240 min), przejscia (< MENU, dom, NASTAWY (359,249)), timery. Wszystko zlozone w nowym JSON (`kaskada.settings_list_0x08`, `.screen`).

NOWE:
- Widocznosc grup potwierdzona z kodu (0x08057040): 0x350C==0 -> wszystko ukryte; MASTER zawsze, SLAVE n gdy 0x351A>=n.
- **Brak danych slave = `---` CZERWONE i MIGAJACE** (wartosc 20022 w 0x200A..0x200C; setter 0x08056BFA; miganie co 20 tikow, 0x08056CD0). Poprawne dane: `%d.%d°`. Wymagana temp. `%d°` (0x400A, 0x200D-F), stopien mocy jedna cyfra. MEASURED zrzut `kaskada_L1_slaves3_default.png`.
- Wiersze nastaw: zawsze wszystkie 9, bez zaleznosci od 0x351A=1/2/3 i od poziomu (MEASURED).
- Ikona bm138 (7,250) stale ukryta (brak settera).

## 4. MAGAZYN (wiersz 10, widok 0x0808EB74)

BYLO: inwentarz, lista nastaw 7 wierszy (L0: 4), para bm29/bm30 przy 0x3529/0x352A (MEASURED); powiazania 0x3522/3523/3524 jako INFERENCE (firmware nadpisuje te PID w emulatorze).

NOWE (FACT-STATIC z setterow 0x0805684C, 0x08056894, 0x080568BC): 0x3522 -> podajnik 1 (bm36, klatki 36-38) i 0x3523 -> podajnik 2 (bm42, 40-42): stan !=0 widoczny, 0 ukryty; 0x3524: 0 -> bm29 (szara kropka), !=0 -> bm30 (zielona), (170,106); 0x3529==0 -> kropki rezerwy ukryte, inaczej 0x352A 0 -> bm29, !=0 -> bm30 (370,157). Wiersze nastaw: L0 4, L>=1 7, niezalezne od 0x3529 (MEASURED).

## 5. Propozycja zmian (opis, bez edycji plikow produktowych)

**layout.json**: `INFO`: dopisac widget daty `{"id":"info_service","x":40,"y":232,"w":300,"h":25,"vis":0,"k":"txt","tid":84}`; poprawic wiersze INFO (y=82 linia 2, y=114 linia 3) na `font 1`, szerokosc wg tresci. `BUFOR`: bez zmian geometrii (widgety sa); flaga `lvl_min:1` dla 0x20016a74 i 0x20016aac.
**rules.json** (generator `tools/gen_card_rules.py`, nowe klauzule):
- `INFO`: `0x20016364(linia 3)`: `{"t":"x","s":{"lit_fmt":"videRoom PIN %d","p":null}}` - rysowac tylko gdy PIN dostepny, inaczej pominac; linia 2: zrodlo `{"tbl":"model_names","p":"0x0004"}` + tabela z `info.line2.model_names` (nowy klucz `tables.model_names`); data: `{"date":"0x3718","fmt":"d.m.rrrr","pfx":"Następny serwis "}` + `{"t":"v","p":"0x3718","m":{"0":0},"g":1}`; liczba w rogu: pominac (zawsze "1" na sprawnym panelu) albo stala "1".
- `BUFOR`: T1-T3 `{"t":"vl","p":"0x3171","not":20022}` (nowa klauzula "zatrzasnieta przy wejsciu": ukryj gdy wartosc brak/20022 w chwili otwarcia ekranu) + `{"t":"x","s":{"p":"0x3171","d":1,"u":"°C","k":0.1}}`; "%" `{"t":"x","s":{"p":"0x3174","d":0,"u":"%"}}` z `{"t":"l","min":1}` (poziom>=1); "N°C" analogicznie z 0x2211; 0x2112/0x2113 jak dotad; 0x2280 zamiast "0°C".
- `KASKADA`: dla tekstow temperatur SLAVE1-3 (0x200A-C): przy braku wartosci `{"t":"x","s":{"nodata":"---","color":"#f00","blink":333}}`.
- `MAGAZYN`: zmienic `e` regul 0x3522/0x3523/0x3524 z INFERENCE na `FACT-STATIC(setter 0x0805684C/0x08056894)`.
**model.json / data/keys.json**: `bufor.t1..t3` div 10, unit °C; `system.unnamed_01`(0x2211) -> nazwa np. `bufor.required_source_temperature` (INFERENCE); w `model.json` nic wiecej (listy juz zgodne: Kaskada/Magazyn jako suwaki).
**Android** (`app.json`/`Compat.kt`): INFO: dodac linie 2 (tabela `model_names` wg 0x0004), date serwisu; Bufor: T1-T3 (zatrzask przy wejsciu), % i N°C przy PIN>=1; Kaskada: `---` czerwone migajace gdy brak danych slave.

## 6. Weryfikacja na emulatorze / zrzucie oryginalu
1. `ui_prepare_cfg.py FW /tmp/L1 1`; `re_probe_screen.py /tmp/L1 10 out.json 0x0004=180 0x3718=1800000000` -> linie 2 i data zgodne z karta (porownanie tekstow, `info_L1_*`).
2. `re_probe_screen.py /tmp/L1 8 out.json L:0x3171=55.1 L:0x3172=50.2 L:0x3173=45.4 L:0x2112=60 L:0x2113=40` -> 3 temperatury + "62%" + "7°C"; wariant `M:` (po wejsciu) ma zostac ukryty.
3. Kaskada: `/tmp/LC` (0x350C=1), wiersz 9, `0x351A=3` -> trzy czerwone `---`.
4. Na zywym panelu (wlasciciel, tylko odczyt): porownac linie INFO ze zdjeciem, odczytac PID 0x0004 (oczekiwane 180) i 0x2211, 0x3174.

## 7. Co dalej OPEN (z powodem)
- Panel ze zdjecia (v2.118): rozjazd ukladu INFO (brak linii videRoom, "1" po lewej) - brak bin 2.118.
- Zwiazek RAM 0x2002232E z PID 0x2170 oraz mozliwosc udostepnienia PIN-u karcie - nie sprawdzano (temat PIN wlasciciela).
- Warunek przejscia 0x2211 85<->7 oraz miejsce w kodzie liczace 0x3174 (wzor jest zmierzony, funkcja nie wskazana).
- ~~Okres migania `---` w ms~~ - ZAMKNIETE 2026-12-10: 20 tikow x 25 ms = **500 ms** (tik animacji = 25 ms: MEASURED w `ANIMACJE_TEMPO_KLATEK_2026-12-03.md`; zastosowanie do migania: INFERENCE); `rules.json` ma `blink: 500`, Android `noDataBlinkMs` = 500.
- T1-T3: zachowanie przy utracie czujnika PO otwarciu (wniosek z kodu, nie zmierzony); zrodlo wartosci 20022 w sciezce odczytu CAN nieustalone.
- Nie znaleziono nowych danych dla przejsc Kaskada/Magazyn poza znanymi (naglowek, NASTAWY); Info nie ma NASTAW.
