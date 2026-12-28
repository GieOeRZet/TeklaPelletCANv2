# Indeks RE: gdzie sprawdzać, zanim zmienimy zachowanie

Powód: reguły zachowania ekranów, widgetów i parametrów są w danych RE (panel Estyma igneoTouch FW2213TK). Zmiana w karcie, aplikacji albo module **bez sprawdzenia tych źródeł** kończy się błędem lub nadrabianiem wnioskami. Ten dokument wskazuje, gdzie szukać. Powstał 2026-12-08 po błędzie przy czasie podajnika (reguła „komórka widoczna, gdy PID ≠ 0” była w `RAPORT_POSTEPU.md`, a poprawkę zrobiono z obserwacji, zanim ją tam sprawdzono).

Opisy plików poniżej pochodzą z nazw, README i stanu repozytorium; dokładną zawartość weryfikuj przed użyciem.

## Procedura (obowiązkowa przed zmianą zachowania)

1. **Zapisz, czego dotyczy zmiana**: ekran, widget, parametr (PID), okno, zachowanie.
2. **Przeszukaj dokumentację i dane** w kolejności z sekcji „Gdzie szukać” (punkty 1–5). Szukaj PID, nazwy ekranu, tekstu z panelu.
3. **Sprawdź rejestr z poprzedniej wersji** (`archiwum_v1/PelletCAN_esphome/rejestry/`): często opisuje, co kocioł faktycznie zwraca.
4. **Jeśli RE milczy**: emulator i narzędzia (sekcja „Narzędzia”); dopiero wtedy kod binarki.
5. **Dopiero potem zmień kod.** W komentarzu i changelogu podaj źródło i etykietę dowodu (MEASURED / STRONG / INFERENCE / OPEN / REJECTED).
6. **Nowe ustalenie** dopisz do odpowiedniego dokumentu z tej listy, żeby następnym razem było znalezione.

## Gdzie szukać

### 1. Raporty i stan prac (zacznij tutaj)
Katalog `analiza/NewEstyma/`:
- `00_AGENT_START_HERE.md`, `01_PROJECT_STATE.md`, `02_WORKFLOW.md`, `03_TOOLING.md`, `05_PLAN_1TO1.md`: wejście do projektu RE, narzędzia, plan 1:1.
- **`RAPORT_POSTEPU.md`**: ustalenia z kolejnych przebiegów (np. reguły widoczności komórek, presentery ekranów).
- `UI_MODEL_LESSONS.md`, `OPEN_POD_MUREM.md`, `BACKLOG.md`, `TODO_UI_RECONSTRUCTION.md`: nauki, otwarte pozycje.
- `METODYKA_EMULATOR.md`, `UI_RECORDER.md`: jak mierzyć w emulatorze.
- `ANIMACJE_TEMPO_KLATEK_2026-12-03.md`: tempo animacji ikon.
- `PARAMETRY_UKRYTE_DOMKNIECIE_2026_12_03.md`, `KODY_SPECJALNE_I_TABELA23_2026-12-03.md`, `POZIOM3_PIN6154_2026-12-03.md`: parametry ukryte, kody, poziom 3.
- `AUDIT_SIEC_INFO_INTERNET_2026-11-24.md`, `AUDYT_BINARKA_VS_MODEL.md`: audyty Sieć/Info/Internet i binarka kontra model.
- Raporty `AUTONOMOUS-PASS-*` w `analiza/analiza_archiwum/FW2213TK-2026-11-22/` (po jednym na przebieg: presentery, dialogi, menu, alarmy, formaty, katalogi).
- Najnowsze uzupełnienia: `docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md`, `docs/RE_UZUPELNIENIA_KASKADA_MAGAZYN_INFO_BUFOR_2026-12-08.md` (gdy gotowy).

### 2. Dane modelu UI (maszynowe)
`analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/` (zacznij od `README.md` i `INDEX.json`):
- `device_model.json`: model produktowy (źródło dla `data/device_model.json`); parametry, listy, menu.
- `menu_tree.json` / `menu_tree.md`, `lists.json`, `list_labels_pl.json`, `list_dialogs.json`, `list_scales.json`, `enum_labels.json`: menu, listy nastaw, etykiety, skale.
- `presenter_widget_map.json`, `real_panel_screens.json`, `screens_config.json`, `bind_raw/` (powiązania ekranów z PID, np. `PAL_*.json`, `KOCIOL_all.json`), `card_bindings/`: **które widgety zależą od których PID i kiedy są widoczne**.
- `home_indicators.json`, `home_config.json`, `home_dialogs.json`, `home_dialogs_widgets.json`, `home_overlays_changed.json`: Pulpit, wskaźniki, okna.
- `internet_screen.json`, `internet_editor.json`, `info_screen.json`, `siec_modules.json`, `audit_siec/`: ekrany Internet, edytor, Info, Sieć.
- `outputs_test.json`: Test wyjść; `program_screen.json`, `program_pids.json`: ekran Program.
- `alarms.json`, `alarm_codes_verified.json`: alarmy.
- `dialogs_edit_pin.json`, `kody_specjalne*`, `level3/`: PIN i poziomy.
- `live_sources.json`, `pid_to_point.json`: źródła wartości na żywo.
- `atlas/` (zrzuty ekranów z emulatora, np. `L0_*_screen.png`), `dialog_shots/`, `dialog_render/`, `real_panel/`: zrzuty oryginału do porównań.
- `coverage_matrix_agent.md/json`, `coverage_matrix_online.json`: macierze pokrycia.

### 3. Dane w katalogu `data/` (poziom wyżej)
`analiza/analiza_archiwum/FW2213TK-2026-11-22/data/`: `pid_matrix_655.csv` (PID, nazwa, typ, zakres, źródło), `poll_sequence_655.csv` (kolejność odpytywania przez panel), `presenter_map.csv`, `resolver_t2.csv`, `ui_key_usage.csv`, `cg_*.csv` (analizy), `bitmaps/`, `alarm_codes_texts.csv`.

### 4. Rejestr z poprzedniej wersji (stary projekt, tylko do odczytu)
`archiwum_v1/PelletCAN_esphome/rejestry/`: `REJESTRY.md`, `katalog-rejestrow.csv`, `panel-fw-parametry-FW2213TK.csv`. Opisują skale, zakresy i zachowanie wartości zmierzone na prawdziwym kotle (np. „0 gdy podajnik nie pracuje”).

### 5. Dokumentacja produktu (nasze karty, aplikacja, API)
`docs/KARTA_MODERN_ZGODNOSC.md`, `docs/AUDYT_CLASSIC_2026-12-07.md`, `docs/ANDROID_ZGODNOSC_RE.md`, `docs/API_ESP.md`, `docs/KLUCZE_ZAMIAST_PID.md`, `docs/PLAN_GLOWNY_2026-12-08.md`.

## Narzędzia (`analiza/tools/`)
- `ui_session.py`, `emu_startup.py`: sesje emulatora panelu (metodyka: `METODYKA_EMULATOR.md`).
- `presenter_map.py`, `presenter_trace.py`, `presenter_widget_map.py`, `bind_screen.py`: powiązania ekranów, presentery.
- `build_device_model.py`, `build_ui_model_index.py`: budowa modelu i indeksu.
- `README` skanera: `analiza/tools/RE-SCANNER-README.md` i wersja w katalogu przebiegu.
- Narzędzia kart: `tools/card_dev/` (atrapa, zrzuty, porównania z oryginałem); generatory `tools/gen_card_layout.py`, `gen_card_rules.py`.
- Binarka: `analiza/FW2213TK_kopia.bin` (adresy runtime = adresy z `decompiled.c` + 0x10000).

## Przykład z błędu (żeby nie powtórzyć)
Czas podajnika (PID `0x226D`) w karcie classic był pokazywany, gdy sama wartość ≠ 0. Źródła: `RAPORT_POSTEPU.md` („widoczność komórki = wartość PID ≠ 0”), `real_panel_screens.json` (PALNIK: liczba `0x226D` jako `number_above` komórki podajnika `0x2251`) i `REJESTRY.md` v1 (`0x226D` = 0, gdy podajnik nie pracuje). Wszystkie trzy wskazywały, że liczba znika z komórką. Poprawka dopiero po obserwacji właściciela; sprawdzenie w RE powinno być pierwsze.

## Ustalenia 2026-12-10 (gdzie szukać)
| Temat | Źródło |
|---|---|
| Rola panelu (węzeł 4, główny sterownik) i modułu „CAN IO BIG” (węzeł `0x56`), pomiar `0x3500` | `RE_CAN_PANEL_PARAMETRY_2026-12-08.md` (uzupełnienie 2026-12-10), `analiza/NewEstyma/AUDIT_SIEC_INFO_INTERNET_2026-11-24.md` |
| Pora roku `0x3729` (liczy panel z `0x3721` i `0x372A`, histereza 2 °C) | `RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md` (wiersz „Pora roku”), `analiza/tools/season_rule_probe.py`, test `tools/card_dev/season_click.js` |
| Rezerwa paliwa `0x3602` (= paliwo `0x3601` < rezerwa `0x3603`, bajt wysoki = poniżej `0x3604`) i przegląd rejestrów „live” | ta sama sekcja „Dodatek 2026-12-10”, `analiza/tools/reserve_rule_probe.py`, `live_overwrite_probe.py`, dane `live_overwrite_probe.json` |
| Krzywa modulacji dmuchawy `0x2261..0x2265` (Palnik) i „Wentylator wspomagający” (Kocioł) | `analiza/analiza_archiwum/FW2213TK-2026-11-20/MULTIPASS-15-GRAPH-056-057-2261-227A-HARD-TRACE-2026-11-20.md` (HARD), `AUDYT_CLASSIC_2026-12-07.md`, test `chart_click.js` |
| „Energia” na Kotle (widoczna wg `0x3629`) | `ANDROID_ZGODNOSC_RE.md`, test `energia_click.js` |
| Tabele nastaw Tekla, presety modeli, katalog `0x0004` | `TABELE_NASTAW.md`, `analiza/NewEstyma/KODY_SPECJALNE_I_TABELA23_2026-12-03.md`, `tabela23_presety_pid.csv` |
| Pomiar pełnego cyklu palnika na prawdziwym kotle (stany, czasy, dmuchawa, wygaszanie) | `RE_CYKL_PALNIKA_POMIAR_2026-12-16.md` |
| Palnik i decyzja kotła z kodu: `mode` (progi ostre, mode 1, ochrona 7 °C), selektor stanów, tick (maks. czas pracy `0x2999`, podaj paliwo, księgowanie paliwa) | `RE_PALNIK_Z_KODU_2026-12-16.md` |
| Obieg CO z kodu: krzywa grzewcza (punkty −20/−10/0/+10 °C, `0x22CD` = +10 °C), `0x22AD`, zapotrzebowanie `0x22F5`; zadana `0x2004` i agregator | `RE_OBIEG_CO_Z_KODU_2026-12-16.md`, `RE_PALNIK_Z_KODU_2026-12-16.md` §6 |
| CWU z kodu: temperatura wynikowa, ładowanie i `0x2111`, pompa, cyrkulacja, antylegionella (środa 01:00, 3 h), alarm 30 | `RE_CWU_Z_KODU_2026-12-16.md` |
| Bufor z kodu: czujniki i alarmy 31/32, energia `0x3174`, ładowanie i `0x2211`, żądanie mocy, pompa, zezwolenie poboru | `RE_BUFOR_Z_KODU_2026-12-16.md` |
| Regulator mocy PID z kodu: okres 60 s, rampa zadanej, wybór nastaw, wzór przyrostowy, anty-windup | `RE_REGULATOR_MOCY_Z_KODU_2026-12-16.md` |
| Temperatura zewnętrzna i sezon lato/zima z kodu (`0x215F`, `0x3721`, `0x3729`, `0x372A`, histereza 2 °C, predykat `0x0806EAF0`) | `RE_SEZON_I_TEMP_ZEWN_Z_KODU_2026-12-16.md` |
| Sterowniki generyczne: pompa (tryby, ćwiczenie: po 12 h postoju na 5 s), mieszacz 3-drogowy (krok co 31, martwa strefa ±1 °C) | `RE_POMPY_MIESZACZE_Z_KODU_2026-12-16.md` |
| Solar z kodu: reguły pompy i statusu `0x3120` (1/0/5/7/3/4), moc `0x2101`, alarmy 40–42 | `RE_SOLAR_Z_KODU_2026-12-16.md` |
| Kaskada z kodu: dyspozytor co 1 s, podniesienie/obniżenie poziomu (energia, góra, czasy), wartości dla slave | `RE_KASKADA_Z_KODU_2026-12-16.md` |
| Mapa 22 wyjść testowych → bity ramek RPDO (`0x256/0x356/0x456/0x201/0x556/0x240/0x340/0x440/0x27x/0x445`), pomiar na naszym emulatorze | `RE_WYJSCIA_RPDO_2026-12-17.md`, `outputs_rpdo_map.json`, `analiza/tools/outtest_rpdo_map.py` |
| Audyt 3×3 całego projektu (2026-12-28): błędy potwierdzone przez trzy zespoły, sprawy sporne, kolejność napraw | `AUDYT_3x3_2026-12-28.md` |
| **Synchronizacja zegara panelu: `0x2165` + bramka `0x372F`** (= 1: panel przyjmuje czas, = 0: ignoruje) [MEASURED w emulatorze]; odczyt w kodzie `0x080727AE`. Uwaga: ESTYMA_RE `PARAMETRY_MARTWE.md:736` podaje `0x372F` jako nieczytany; to błąd | `AUTONOMOUS-PASS-62-RTC-SYNC-FROM-CAN-EXECUTED-2026-11-23.md` |
| Kto zapisuje który rekord PID w kodzie panelu | `analiza/tools/bin_pid_users.py` (brak odwołań ≠ brak zapisu: dostęp bywa przez ogólne API rekordów) |
| Warunki wyzwalania alarmów (paliwo 50/51, czujniki palnika 4/6, serwis 52, magazyn 150/151) i klucz do adresów (`site_runtime` = adres w `decompiled.c` + `0x10000`) | `RE_ALARMY_WARUNKI_2026-12-14.md` |
| Plan pełnej specyfikacji sterownika (warstwy, stan RE, kolejność prac; cel: ewentualny sterownik zastępczy) | `STEROWNIK_ZASTEPCZY_PLAN_RE.md` |
| Jak otworzyć binarkę (format, baza adresów `0x08010000`, narzędzia) | `BINARKA_JAK_OTWORZYC.md` |

| **Zintegrowany graf funkcjonalny FW2213TK** (CAN RX → rekordy PID → odbiorniki → agregator → kocioł/palnik/PID → kanały/wyjścia; wraz z lukami G01–G12 i kryterium zamknięcia) | `docs/RE_GRAF_FUNKCJONALNY_FIRMWARE_2026-12-17.md` |
| **Który tick (klasa/instancja) czyta/zapisuje który PID** (automatycznie z kodu; 228 instancji, test prawdy), PID → piszący/czytający | `graf_funkcjonalny/18_ANALIZATOR_PID_RW_2026-12-17.md`, `pid_rw_by_class_v2.csv`, `pid_readers_writers_v2.csv` (generuje `analiza/tools/fwgraph.py`) |
| **Wyjścia: kanał → moduł → bufor ramki RPDO (bajt/bit), nadawanie przy zmianie** (61 kanałów) | `graf_funkcjonalny/19_SCIEZKA_WYJSC_KANALY_2026-12-17.md`, `output_channels_v2.csv` |
| **Odzyskiwanie ustawień 0x3722/0x3723** (handler, licznik, SDO do node 4) | `graf_funkcjonalny/20_ODZYSKIWANIE_USTAWIEN_POLLER_2026-12-17.md` |
| **Kaskada: zapotrzebowanie → SDO 0x3004:01 do slave (0x605..607), odczyt 0x2001:01** | `graf_funkcjonalny/21_KASKADA_ZAPOTRZEBOWANIE_SDO_2026-12-17.md` |
| **Publikacja lokalna 0x584: publisher → adapter TX → queue-send, bramka adaptera** | `graf_funkcjonalny/22_PUBLIKACJA_LOKALNA_TRACE_2026-12-17.md` |
| **STATUS grafu (liczby, rejestr luk G01-G16) — generowany, obowiązuje przy rozbieżnościach** | `graf_funkcjonalny/STATUS.md` (generuje `analiza/tools/graph_export.py`) |
| **Katalog 260 PID ↔ 655 rekordów runtime ↔ klasa sidecar (guard zapisu użytkownika: klasy 1/3)** | `graf_funkcjonalny/23_KATALOG_PID_RUNTIME_KLASY_2026-12-17.md`, `pid_catalog_runtime_v2.csv` |
| **Alarmy: reset pamięci (0x404E), next/count (0x404C/0x404D), RTC obiektu alarmów** | `graf_funkcjonalny/24_ALARMY_RESET_PAMIECI_RTC_2026-12-17.md` |
| **Wszystkie miejsca raise/clear/active/unconfirmed alarmów w binarce (kod, funkcja, podsystem)** | `graf_funkcjonalny/25_KATALOG_PRODUCENTOW_ALARMOW_2026-12-17.md`, `alarm_producers_v2.csv` |
| **Kody PIN panelu (6666/1992/23 presety modelu), żądanie 0x0005, profil→moduły CAN (0x3500/0x3502/0x2105/0x350B)** | `graf_funkcjonalny/26_KONFIGURACJA_PROFIL_RESET_KODY_2026-12-17.md`, `profile_module_enable_v2.csv` |
| **Magazyn paliwa zewn.: obiekt monitora, silnik, wejścia (0x20022238), klasy wejść modułów CAN** | `graf_funkcjonalny/27_MAGAZYN_PALIWA_MONITOR_WEJSCIA_2026-12-17.md` |
| **Agregator zadanej kotła: lista 7 odbiorników (CWU, CO1-4, bufor, wirtualny), struktura rekordu** | `graf_funkcjonalny/28_AGREGATOR_LISTA_ODBIORNIKOW_2026-12-17.md` |
| **Konstruktory schedulera: this→funkcja-konstruktor dla 228 instancji (trace startu)** | `graf_funkcjonalny/29_KONSTRUKTORY_SCHEDULERA_TRACE_2026-12-17.md`, `scheduler_ctor_trace_v2.csv` |
| **Kanały wejściowe modułów CAN (48: moduł, selektor, konwersja, węzeł) i wyjściowe (61)** | `graf_funkcjonalny/30_PROVIDERY_WEJSCIA_I_WYJSCIA_MODULOW_2026-12-17.md`, `input_channels_v2.csv` |
| **Użycie każdego z 655 PID w całej binarce (funkcje, podsystemy), rodziny indeksowane** | `graf_funkcjonalny/31_UZYCIE_PID_W_CALEJ_BINARCE_2026-12-17.md`, `pid_usage_all_v2.csv` |
| **Kto woła pętlę schedulera: zadanie RTOS 0x08072C94, co 10. iterację (okres 0,1 s)** | `graf_funkcjonalny/32_ZEWNETRZNY_WOLAJACY_SCHEDULERA_2026-12-17.md` |
| **Kto ustawia 0x3722: wiersz KONFIGURACJA #23 „Kopiuj nastawy z innego sterownika”, bramka dostępu poller+0x10** | `graf_funkcjonalny/33_USTAWIENIE_0x3722_Z_UI_2026-12-18.md` |
| **Co w dokumentach grafu 19–33 jest nowe, a co powtórzone (audyt pochodzenia)** | `graf_funkcjonalny/34_AUDYT_POCHODZENIA_2026-12-21.md` |
| Wnioski z grafu dla ESP/klientów (bramka adaptera, ruch SDO panelu, kaskada) | `docs/GRAF_WNIOSKI_DLA_ESP_2026-12-21.md` |
| **Porównanie naszego grafu z estyma_re FLOW_GRAF (zgodności, nowe wskazówki)** | `graf_funkcjonalny/35_PORWNANIE_Z_ESTYMA_RE_FLOW_GRAF_2026-12-21.md` |
| **Potwierdzenie wniosków grafu odczytami z prawdziwego kotła (0x0004=180, ring alarmów, 0x2211=7)** | `graf_funkcjonalny/36_WERYFIKACJA_ODCZYTAMI_Z_KOTLA_2026-12-21.md` |
| **NVM: format zapisu parametrów (2 strony 16 KB, rekord 4 B, klucze 2·idx), brak CRC** | `graf_funkcjonalny/37_NVM_FORMAT_ZAPISU_PARAMETROW_2026-12-21.md` |
| **Alarmy z kodem liczonym (moduły CAN 100-123, obwody CO 20-27/80-83/251-254), czujniki 30-42: warunki** | `graf_funkcjonalny/38_ALARMY_TABLICOWE_WARUNKI_2026-12-21.md` |
| **Harmonogramy tygodniowe: maska u32 na dzień, bit = godzina, funkcja 0x08069714** | `graf_funkcjonalny/39_HARMONOGRAMY_TYGODNIOWE_2026-12-21.md` |
