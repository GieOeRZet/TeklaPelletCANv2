# Graf funkcjonalny FW2213TK — aktualny stan v2

**Projekt:** GieOeRZet/TeklaPelletCANv2  
**Gałąź:** `ccr-be8a1bcb-5t76j0`  
**Firmware:** `FW2213TK_kopia.bin`  
**SHA-256:** `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`  
**Tryb:** read-only względem firmware i urządzenia; zapisy dotyczą dokumentacji RE.

> **Źródło prawdy dla liczb i luk: `STATUS.md` (generowany przez `analiza/tools/graph_export.py` z `functional_graph_v2.json` i CSV; CI sprawdza aktualność).** Raporty 02–22 są zapisem historycznym z daty w nazwie; gdy liczby się różnią, obowiązuje `STATUS.md`. Rejestr luk to `gap_register` w JSON (ID G01–G16, status OPEN/PARTIAL/CLOSED).

## Aktualny model v2

- **106 węzłów, 189 relacji.**
- Confidence: **108 STRONG, 77 MEASURED, 4 OPEN**.
- Validation: **105 STATIC, 81 EMULATED, 3 REAL_DEVICE**.
- 0 dangling edges; brak zduplikowanych ID węzłów.
- Graf zachowuje rozróżnienie pomiędzy dowodem statycznym, pomiarem emulatorowym i pomiarem na prawdziwym kotle.

Pliki bieżącego modelu:
- `functional_graph_v2.json` — model maszynowy.
- `functional_graph_v2_full.mmd` — **pełny** diagram Mermaid (wszystkie węzły i krawędzie), GENEROWANY z JSON.
- `functional_graph_v2.mmd` — ręcznie kuratorowany diagram poglądowy (skrót; nie zawiera wszystkich węzłów, nie jest źródłem liczb).
- `edges_v2.csv` — relacje do filtrowania, GENEROWANY z JSON.
- `STATUS.md` — GENEROWANY stan liczbowy i rejestr luk.
- `functional_graph_v1.json`, `functional_graph_v1.mmd`, `edges_v1.csv` — poprzedni, zachowany baseline v1.
- `scheduler_instances_v2.csv` i `scheduler_classes_v2.csv` — live instancje i agregacja 54 klas z RAM snapshot.
- `scheduler_semantic_fields_v2.csv` — field-level crosswalk sześciu rozpoznanych klas; generowany i commitowany automatycznie przez workflow inventory.

## Co zostało rozszerzone w v2

1. **Runtime scheduler:** stan globalny 0x200246E8, wektor 0x200246F0 (begin/end 0x200246F4/0x200246F8), pętla 0x080147C8 i licznik 0x200248DC. Deterministyczna migawka RAM emulatora zawiera **228 instancji, 54 klasy vptr i 54 unikalne runtime tick targets**; 146 instancji ma przypisaną znaną rolę/klasę, 82 pozostają bez przypisania. Wszystkie 228 mają reload=1; countdown w chwili snapshotu: 227×1 i 1×208. Okres przebiegu **zmierzony na kotle: 0,1 s**, więc bramka regulatora mocy modulo 600 odpowiada 60 s; outer caller schedulera nadal OPEN. Migawka potwierdza aktywną obecność palnika (this 0x20020C4C, vptr 0x080A1BB0, slot0 0x08062B0C) oraz live obiekt kotła 0x20020ED4. Cztery obiekty klasy CO mają vptr 0x080A4460; pierwszy jest znany jako CO1, pozostałych nie nazywamy automatycznie CO2–CO4. Ich pompy +0x30 i mieszacze +0x48 dokładnie pokrywają 4 z 8 instancji pomp i 4 z 5 mieszaczy. Pozostałe pompy: kocioł +0xD0, CWU +0x24/+0x3C, solar +0x24; dodatkowy mieszacz kotła +0xE8. Static vtable scan nie obejmuje 6 vptrów obecnych w snapshotcie; 16 statycznych kandydatów nie występuje w tej jednej migawce. Slot0/constructor crosswalk rozpoznaje provider-backed timed writer (61; vptr 0x080A1CA0), parameter cache (48; vptr 0x080A1BD8), periodic callback dispatcher (1), alarm state monitors (7), CAN module watchdogs (9) i CAN input value trackers (5). Nowy crosswalk RAM wiąże wszystkie 61 writerów i 48 samplerów z provider pointerami i selectorami. Dziewięć obiektów providerów ma potwierdzone tożsamości CAN IO: node 0x40, 0x45, 0x46, 0x56/0x57, 0x78 oraz 0x7A–0x7D. Pięć obiektów klasy alarm_state_monitor i cztery klasy can_module_watchdog są tymi samymi obiektami RAM co wskazane moduły CAN; dwa monitory alarmowe i pięć watchdogów pozostają bez przypisanego node ID. Selector→PID jest zamknięty tylko dla wejść node 0x56 i 0x45 (z warunkowym 0x4000 przy 0x350A=1). Szczegóły: 08_RUNTIME_SCHEDULER_OBJECT_INVENTORY.md, scheduler_semantic_fields_v2.csv i PASS 64/67/70.
2. **Kaskada:** obiekt `0x2002435C`, wejście ze stanu/energii bufora i wyliczanie zapotrzebowania master/slave. PASS 70 mierzy SDO do slave node 5/6/7: request `0x605..0x607`, response `0x585..0x587`, odczyt PID `0x200A/B/C` i zapis obiektu `0x3004:01`. Korelacja wyliczonego zapotrzebowania z wartością SDO pozostaje OPEN.
3. **Warstwa wyjść:** pompa ma statycznie potwierdzone wywołanie virtual setter slot2 pod `0x080596B6` (kanał `this+8`, tryb `channel+8`, wartość `channel+0xA`). Konkretna vtable kanału, mixer→channel oraz dispatcher/encoder→RPDO pozostają OPEN; mapa testów (20/22 różnic) nie jest normalną ścieżką automatyki.
4. **Temperatura zewnętrzna/sezon:** rozdzielone źródło pomiaru, obiekt sezonu i odbiorniki, które używają predykatu lato.
5. **Alarmy:** centralny rejestr (active bit16 / pending-ack bit17) połączony statycznie z palnikiem, kotłem, CWU, buforem, solarem, monitorami paliwa i temperaturą zewnętrzną; ACK i blokady mode są rozdzielone.
6. **Publikacja TX:** publisher 0x0801117C buduje rekord 0x0584/0x42, widoczny przy generycznym queue-send 0x08067224. Hook nie zapisał R0, więc tożsamość kolejki CAN 0x200244EC pozostaje OPEN; adapter 0x0806E59C ma gate wejściowego StdId 0x0604.
7. **Provider persistence:** slot0 GET i slot1 SET providera `0x20008D64` prowadzą do flash lookup/write/commit w `0x08008000/0x0800C000` (PASS 84, STRONG/STATIC); to lokalny backend, odrębny od CAN.
8. **Granice dowodowe:** bufor → agregator nadal INFERENCE; nie przenosimy pewności z tego, że kaskada czyta bufor, na niezależną listę odbiorników kotła.
9. **Settings recovery:** PID 0x3722/0x3723 mają potwierdzone UI keys T2:0x0133/0x0134 i storage 0x20024674/0x20024672; command handler, count writer i źródło danych/flash restore pozostają OPEN.

## Provider/module crosswalk — 2026-12-17

- 61 instancji timed writer: provider pointer w `this+0x10`, selector w `this+0x14`; 48 samplerów: provider pointer w `this+0x20`, selector w `this+0x24`.
- Wszystkie 109 wskaźników/selectorów odczytano z `scheduler_semantic_fields_v2.csv` i zestawiono z wektorem schedulera.
- Dziewięć adresów providerów odpowiada obiektom CAN IO node 0x40, 0x45, 0x46, 0x56/0x57, 0x78 i 0x7A–0x7D. W pięciu przypadkach obiekt ma vptr klasy alarm-state monitor, w czterech vptr klasy CAN watchdog — to wspólne obiekty RAM, nie aliasy.
- Pełny channel→PID crosswalk jest potwierdzony dla node 0x56 i 0x45; pozostałe moduły mają potwierdzone pointery i selectory, ale nie kompletne PID-y.
- Dwa provider targets `0x200100E8`, `0x20010160` (alarm monitors) i `0x20021D20` (watchdog) są klasowo rozpoznane, lecz nie mają przypisanego node ID.
- Selector jest identyfikatorem operacji/slotu interfejsu providera; nie jest sam w sobie PID-em.

## TX adapter gate correction — 2026-12-17

- Raw Thumb body of `FUN_0806E59C` (RAW `0x6E59C`, 112 B) reads poller object `0x2002466C`. It skips the StdId `0x0604` comparison only when byte `+0x09=0` and byte `+0x0A=1`; otherwise the input StdId must be `0x0604`.
- The same adapter loads the queue handle value from global slot `0x200244EC` and calls generic queue-send `0x08057224`. The handle slot is statically identified; the handle value and underlying RTOS queue object address are not resolved here.
- Therefore the static path publisher `0x0801117C` → sink `0x20008D60` → adapter `0x0806E59C` → queue-send is viable for `0x0584/0x42` under the poller gate. The earlier unconditional 0x0604-filter interpretation is incorrect.
- The emulator probe still did not capture caller PC/LR/R0 or poller flags. It measured the frame at generic queue-send, but does not independently prove that this particular event traversed the adapter.

## Główne funkcjonalne ścieżki

- CAN PDO → CAN IO → wejściowe PID → obliczenia CO/CWU/bufora/solar.
- Rekord CO `0x22F5`, żądanie CWU `0x2111`, żądanie bufora `0x2211` → agregacja → zadana kotła `0x2004`.
- Parameter manager `0x20008D84` → provider GET/SET `0x20008D64` → flash persistent table `0x08008000/0x0800C000`.
- Kocioł `0x08068A68` → mode palnika `BO+0xF2` → selektor `0x08063240` → stany palnika → regulator mocy, dmuchawa i dozowanie.
- Cztery live instancje klasy CO mają potwierdzone w snapshotcie pompy (+0x30) i mieszacze (+0x48); wskaźnik pomiaru +0x2A pozostaje statyczną właściwością konstruktora. Nazwy obiegów 2–4 i kanały wyjściowe pozostają OPEN.
- Scheduler → obiekty okresowe: inwentarz runtime obejmuje 228 instancji / 54 klasy / 54 unikalne runtime tick targets; statyczny slot0 inventory ma 51 unikalnych kandydatów; static constructor/base-ctor crosswalk pozostaje osobną warstwą dowodową. Członkostwo w wektorze jest MEASURED/EMULATED, a semantyka większości klas nadal wymaga analizy slot0.
- Testy wyjść: 20/22 pozycji ma bezpośrednią różnicę ramki (28 zmian); 2 pozostają baseline-only → mapa RPDO wyłącznie w trybie testowym.

## Audyty źródłowe w tym katalogu

- `02_PARAMETER_MANAGER_CAN_GRAPH.md` — manager parametrów, scheduler, provider GET/SET i flash persistence (PASS 84), CAN TX/RX.
- `03_PARAMETER_CATALOG_RUNTIME.md` — katalog 260, mapper 568, runtime lookup 660.
- `04_TX_PUBLICATION_PATH_AUDIT.md` — konflikt lokalnej publikacji 0x0584/0x42, generycznego queue-send i adaptera.
- `05_TX_CALLER_TRACE_PROCEDURE.md` — procedura rozstrzygnięcia caller path przez PC/LR.
- `06_UI_MENU_PAGE_WIDGET_GRAPH.md` i `ui_menu_page_widget_v1.mmd` — osobny graf UI.
- `07_PROVIDER_SLOT4.md` — slot providera +0x10; callback target pozostaje OPEN.
- `08_RUNTIME_SCHEDULER_OBJECT_INVENTORY.md` — 54 base-ctor callsites (52 executed=1), uzupełnione o 228 live instancji/54 klasy z RAM snapshot; cztery obiekty klasy CO i ich absolutne dzieci są MEASURED/EMULATED; rozpoznano też 61 provider-backed timed writers, 48 provider-backed parameter caches, periodic callback dispatcher, 7 alarm state monitors, 9 CAN module watchdogs i 5 CAN input value trackers. Pozostałe selector-to-PID mappings, semantyka operacji writerów i source-to-PID klasy input tracker nadal OPEN.
- `scheduler_objects_v1.csv` — 13 pozycji schedulerowych: 12 STRONG/STATIC i 1 OPEN/STATIC; okresy reload/countdown rozdzielone.
- `scheduler_base_ctor_xrefs.csv` — 54 raw BL/B.W references do base constructor w 54 najmniejszych zakresach funkcji (52 executed=1, 2 executed=0).
- `scheduler_vtable_candidates.csv` — 69 kandydatów vptr/slot0 powiązanych z callsite'ami; 67 w funkcjach executed=1.
- `scheduler_slot0_inventory.csv` — 51 unikalnych slot0 targetów, grupowanie po vtable i callsite.
- `09_PID_RUNTIME_MATRIX_AUDIT.md` — ponowne zliczenie macierzy 655 PID/runtime.
- `10_RPDO_TEST_COVERAGE_REAUDIT.md` — 22 wpisy testowe, 20 różnic ramek, 2 pozycje baseline-only.
- `11_CAN_IO_AND_CASCADE_SDO_AUDIT.md` — mapa wejść PDO dla CAN IO 0x56/0x45/0x50/0x54/0x55 oraz SDO slave kaskady.
- `12_ALARM_SUPERVISION_GRAPH_AUDIT.md` — wspólny rejestr alarmów, 20-slot history ring, presenter/ACK, interlock palnika i blokady mode kotła; reset PID 0x404E pozostaje OPEN.
- `13_TX_PUBLISHER_CONFLICT_RECONCILIATION.md` — rozdzielenie ramki 0x0584/0x42, sinka, adaptera 0x0604 i generycznego queue-send; callerzy 0x08056A1C/0x08056A44 nie są dowodem producentów CAN.
- `14_SERVICE_RESET_AND_PROFILE_AUDIT.md` — 0x0005/factory reset, 0x3722/0x3723 settings recovery, 0x3728 indicator i konflikt interpretacji profilu sprzętowego.
- `15_GRAPH_CONSISTENCY_AUDIT.md` — audyt spójności grafu i CSV, korekta nieudowodnionej relacji boiler→NVM oraz klasyfikacja dodatkowych callerów kolejki.
- `16_AUDYT_NIEZALEZNY_2026-12-17.md` — niezależny audyt względem binarki: wynik weryfikacji twierdzeń, defekty D1–D5 (baza adresów, SCHED-013, „klaster” CO1, CI, walidator vs weryfikator), uzupełnienie `MEASURES_PASS_PERIOD`; weryfikator `analiza/tools/verify_functional_graph.py`.
- `analiza/tools/validate_functional_graph.py` — walidator JSON/CSV/README/scheduler inventory; uruchamia go `.github/workflows/graph-audit.yml` przy zmianach grafu.

Dokumenty źródłowe podsystemów:
- `docs/RE_PALNIK_Z_KODU_2026-12-16.md`
- `docs/RE_OBIEG_CO_Z_KODU_2026-12-16.md`
- `docs/RE_CWU_Z_KODU_2026-12-16.md`
- `docs/RE_BUFOR_Z_KODU_2026-12-16.md`
- `docs/RE_SOLAR_Z_KODU_2026-12-16.md`
- `docs/RE_KASKADA_Z_KODU_2026-12-16.md`
- `docs/RE_POMPY_MIESZACZE_Z_KODU_2026-12-16.md`
- `docs/RE_REGULATOR_MOCY_Z_KODU_2026-12-16.md`
- `docs/RE_SEZON_I_TEMP_ZEWN_Z_KODU_2026-12-16.md`
- `docs/RE_WYJSCIA_RPDO_2026-12-17.md`

## Nierozstrzygnięte warunki zakończenia grafu

Grafu nie uznajemy za zakończony, dopóki poniższe obszary nie zostaną rozstrzygnięte lub jawnie sklasyfikowane jako nieosiągalne z dostępnych dowodów:

1. **Scheduler:** outer caller `FUN_080147C8` pozostaje OPEN (brak bezpośredniego Thumb-2 BL/B.W w canonical BIN); globalny licznik `0x200248DC` rośnie raz na przebieg, a power PID ma bramkę modulo 600. Inwentarz ma 13 pozycji (12 STRONG/STATIC, 1 OPEN), 54 base-ctor callsites (52 funkcje executed=1), 69 vptr candidates i 51 unikalnych statycznych slot0 targetów. Nadal OPEN: outer caller FUN_080147C8, semantyka nierozpoznanych klas/slot0, ścieżki konstruktorów dla 6 vptrów nieobecnych w static candidate scan oraz pokrycie innych konfiguracji kotła. Liczba 228 dotyczy jednej migawki emulatora, nie maksymalnej liczby obiektów firmware.
2. **PID READ/WRITE:** automatyczna macierz funkcja/obiekt → PID, z callerem, offsetem storage, guardem i skutkiem ubocznym. Macierz 655 nie jest mapą callerów.
3. **Wyjścia:** normalny call-chain kanał → dispatcher/encoder → CAN TX/RPDO i mapowanie bitów dla pracy automatycznej.
4. **Kaskada:** korelacja poziomów i per-boiler demand z wartością SDO `0x3004:01`, wykorzystanie temperatur `0x200A/B/C` w algorytmie oraz zachowanie offline slave node 5/6/7.
5. **Publikacja panelu:** dokładny caller publishera 0x0584, warunki shadow/local-change, adapter i queue-send; konflikt nie może być pominięty.
6. **NVM:** provider GET/SET → flash table 0x08008000/0x0800C000 jest STRONG/STATIC (PASS 84). PID 0x3722/0x3723 mają już crosswalk UI/storage; OPEN: ich action handler, count writer, źródło odzyskiwanych danych oraz mapowanie PID/catalog/runtime key do rekordów flash.
7. **Warstwy wejściowe:** pełna semantyka konfiguracji/typów czujników, RAM/vtable modułów 0x50/0x54/0x55 oraz walidacja wszystkich statusów błędów/timeoutów.
8. **Alarmy:** pełny katalog producerów, alarmów dynamicznych, RTC w emulatorze i powiązań historii z widgetami UI; reset 0x404E pozostaje OPEN.
9. **Publikacja:** rozstrzygający trace PC/LR publisher → queue, aby ustalić caller ramki 0x0584/0x42; osobno sklasyfikować producentów 0x08056A1C/0x08056A44.
10. **Reset/profile:** pełny skutek PID 0x0005, lokalne odzyskiwanie 0x3722/0x3723 i wybór wariantu 1..7 dla 0x3500/0x3502/0x350B.

## Semantyka

- **Confidence:** STRONG / MEASURED / INFERENCE / OPEN — siła dowodu.
- **Validation:** STATIC / EMULATED / REAL_DEVICE — sposób walidacji.
- MEASURED + EMULATED nigdy nie oznacza pomiaru na prawdziwym kotle.
- Relacja OPEN pokazuje konkretną lukę, a nie twierdzenie o działającym połączeniu.
- Węzły PID, catalog_idx, runtime key, runtime record, storage pointer, provider, publisher, SDO i RPDO są różnymi pojęciami.
- PID-y testów wyjść (np. `0x2295`, `0x2283`, `0x229D`, `0x2296`, `0x214A..0x214D`) nie są automatycznie roboczymi wartościami wyjściowymi.


## Reconciliacja istniejących dowodów — 2026-12-17

Przegląd istniejących raportów podsystemów i audytów 02–16 doprowadził do uporządkowania rejestru luk w `functional_graph_v2.json`: **21 → 16 pozycji**. Usunięto wyłącznie wpisy będące zakresem grafu CALLS, negatywną klasyfikacją dodatkowych callerów albo duplikatami luk wyjść i settings recovery. Nie usunięto nierozstrzygniętej zależności funkcjonalnej.

Macierz `17_EVIDENCE_CLOSURE_MATRIX_2026-12-17.md` rozdziela:
- zamknięte fragmenty: provider GET/SET → flash, logikę CO/CWU/bufora/solaru, algorytm kaskady, abstrakcyjny setter pompy, okres schedulera 0,1 s, historię/ACK alarmów i udokumentowaną warstwę UI;
- częściowo zamknięte ścieżki, których nie wolno rozszerzać poza dostępny dowód;
- 16 rzeczywistych luk wymagających nowego trace'u, mapowania lub analizy binarki.

**Aktualizacja późniejsza tego samego dnia (docs 18–22):** nowa analiza binarki i pomiary zamknęły G06 oraz część G01/G02/G03/G05/G07; sześć krawędzi podniesiono z OPEN do STRONG (wyjścia kanał→bufor→RPDO, kaskada demand→SDO, odzyskiwanie ustawień). Aktualny status każdej luki: `STATUS.md`. Dowody wymagane do zamknięcia pozostałych: `17_EVIDENCE_CLOSURE_MATRIX_2026-12-17.md` (stan z chwili sporządzenia; statusy G-ID wg `STATUS.md`).

## Pelny inwentarz schedulera (2026-12-17, MEASURED na emulatorze)

`scheduler_instances_v2.csv` (228 instancji) i `scheduler_classes_v2.csv` (54 klasy) — z migawki RAM po starcie
(`data/ui_model/graf/ram_after_boot.bin.gz`, generuje `analiza/tools/fwgraph_snapshot.py`, deterministyczna;
tabela: `analiza/tools/fwgraph_inventory.py`). Wszystkie `reload`=1; adresy RUNTIME i PROJECT podane jawnie.
Dostarcza 228 live wskaźników this, 54 grup vptr i agregację klas. Dla 13 statycznych pozycji scheduler_objects_v1.csv pozwala skorelować live RAM z vptr/slot0, ale nie zastępuje trace argumentu this w każdym callsite konstruktora.
Runtime inventory: **228 instancji / 54 klasy / 54 slot0 targetów**. Role klas: 21 z RE, 20 wnioskowanych z odcisku PID (`scheduler_class_roles_v2.csv`), 13 bez PID w tickach (OPEN). (Wcześniejsza liczba „146 instancji z rolą / 33 klasy do analizy” była stanem sprzed analizatora PID.) Dwie duże grupy (61 writerów i 48 cache providera) mają już semantykę klasową, ale ich selector-to-PID mapping nadal wymaga odzyskania; pozostałe klasy pozostają w analizie.

## Mapa PID R/W z kodu (2026-12-17)
`18_ANALIZATOR_PID_RW_2026-12-17.md`, `pid_rw_by_class_v2.csv`, `pid_readers_writers_v2.csv` — generuje `analiza/tools/fwgraph.py`, test `analiza/tools/test_fwgraph.py` (uruchamiany w CI `graph-audit`).

## Baza adresów (D1 zamknięte, 2026-12-17)
Każdy węzeł/krawędź z `firmware_address` ma teraz `address_base` (`runtime` = adres w urządzeniu, `project` = runtime − 0x10000, `mixed`, `unresolved`) i `address_base_evidence` (AUTO_STATIC_EVIDENCE = jednoznaczna granica instrukcji / początek funkcji lub ticku; MANUAL_RE_DOC = rozstrzygnięte wg moich dokumentów RE). Stan: 72 project, 53 runtime, 1 unresolved (`home_ui` 0x08041CC9, OPEN). `verify_functional_graph.py` wymaga pola i sprawdza granicę instrukcji w deklarowanej bazie.

## Ścieżka wyjść (G03, 2026-12-17)
`19_SCIEZKA_WYJSC_KANALY_2026-12-17.md`, `output_channels_v2.csv` (61 kanałów: moduł, id, bajt/bit ramki) — generuje `analiza/tools/fwgraph_outputs.py`; zgodność z pomiarem emulatora 8/10 (kanały cyfrowe).

## Odzyskiwanie ustawień (G07, 2026-12-17)
`20_ODZYSKIWANIE_USTAWIEN_POLLER_2026-12-17.md` — handler i licznik PID 0x3722/0x3723 w ticku pollera CAN.

## Kaskada demand→SDO (G05, 2026-12-17)
`21_KASKADA_ZAPOTRZEBOWANIE_SDO_2026-12-17.md` — payload SDO 0x3004:01 = dolny bajt 0x2211 lub 7.

## Publikacja lokalna (G06, 2026-12-17)
`22_PUBLIKACJA_LOKALNA_TRACE_2026-12-17.md` — trace adaptera TX i bramka (RPDO aktywne => brak 0x584).

## Katalog PID i klasy (G08, 2026-12-17)
`23_KATALOG_PID_RUNTIME_KLASY_2026-12-17.md`, `pid_catalog_runtime_v2.csv` — klasa sidecar = guard zapisu.

## Alarmy: reset pamięci i RTC (G10, 2026-12-17)
`24_ALARMY_RESET_PAMIECI_RTC_2026-12-17.md` — skutek PID 0x404E, writer 0x404D, wskaźnik RTC.

## Katalog producentów alarmów (G09, 2026-12-17)
`25_KATALOG_PRODUCENTOW_ALARMOW_2026-12-17.md`, `alarm_producers_v2.csv`.

## Konfiguracja, profil, kody (G11, 2026-12-17)
`26_KONFIGURACJA_PROFIL_RESET_KODY_2026-12-17.md`, `profile_module_enable_v2.csv`.

## Magazyn paliwa i wejścia modułów (G12, 2026-12-17)
`27_MAGAZYN_PALIWA_MONITOR_WEJSCIA_2026-12-17.md`.

## Lista odbiorników agregatora (G04, 2026-12-17)
`28_AGREGATOR_LISTA_ODBIORNIKOW_2026-12-17.md`.

## Konstruktory schedulera (G13-G15, 2026-12-17)
`29_KONSTRUKTORY_SCHEDULERA_TRACE_2026-12-17.md`, `scheduler_ctor_trace_v2.csv` (228 instancji, this->konstruktor).

## Providery: wejścia/wyjścia modułów (G16, 2026-12-17)
`30_PROVIDERY_WEJSCIA_I_WYJSCIA_MODULOW_2026-12-17.md`, `input_channels_v2.csv`.

## Użycie PID w całej binarce (G02, 2026-12-17)
`31_UZYCIE_PID_W_CALEJ_BINARCE_2026-12-17.md`, `pid_usage_all_v2.csv`.

## Zewnętrzny wołający schedulera (G01, 2026-12-17)
`32_ZEWNETRZNY_WOLAJACY_SCHEDULERA_2026-12-17.md` — zadanie RTOS 0x08072C94.

## Źródło 0x3722 w UI (G07, 2026-12-18)
`33_USTAWIENIE_0x3722_Z_UI_2026-12-18.md`.

## Aktualizacja pełnej analizy — dokumenty 23–32 (2026-12-17)

Bieżący rejestr G01–G16 i liczniki po tych analizach znajduje się wyłącznie w generowanym `STATUS.md`. Dokumenty 23–32 zamykają kolejne obszary:
- G08: PID katalogu ↔ rekord runtime ↔ sidecar/guard;
- G10: reset pamięci alarmów i wskaźnik RTC;
- G11: kody/presety i wybór oczekiwanych modułów CAN po stronie panelu;
- G12: obiekt monitora magazynu paliwa i kanały wejść/wyjścia;
- G13–G15: trace konstruktorów i powiązania `this→RAM`;
- G01: zewnętrzne zadanie RTOS wywołujące scheduler;
- G02: użycie PID w całej binarce;
- G16: kanały wejściowe/wyjściowe i ich moduły CAN.

Dalsze rozstrzygnięcia i korekty:
- G07: `0x0803D4A4` jest presenter setterem `0x3723`, nie dowodem ustawiania `0x3722`; patrz doc 20.
- G09: trzy nierozstrzygnięte kody `raise` są w callsite'ach `0x0806E928/0x0806E9A6/0x0806E9F4` funkcji `0x0806E834`; patrz doc 25.
- G05: dotychczasowy test nie rozdziela wpływu poziomu i żądania bufora; protokół rozstrzygający opisano w doc 21, bez przypisywania mu wyniku pomiarowego.

Nie zmieniać statusów G05/G07/G09 na CLOSED bez wykonania brakujących trace'ów/testów. `STATUS.md` pozostaje źródłem prawdy o statusach i liczbach.

## Audyt pochodzenia (2026-12-21)
`34_AUDYT_POCHODZENIA_2026-12-21.md` — co w dokumentach 19–33 było już znane, a co nowe.

## Porównanie z estyma_re FLOW_GRAF (2026-12-21)
`35_PORWNANIE_Z_ESTYMA_RE_FLOW_GRAF_2026-12-21.md`.

## Weryfikacja odczytami z kotła (2026-12-21)
`36_WERYFIKACJA_ODCZYTAMI_Z_KOTLA_2026-12-21.md` — tylko odczyt, zgodność z grafem.

## NVM (2026-12-21)
`37_NVM_FORMAT_ZAPISU_PARAMETROW_2026-12-21.md` — format zapisu parametrów we flash (emulacja EEPROM).

## Alarmy tablicowe (G09, 2026-12-21)
`38_ALARMY_TABLICOWE_WARUNKI_2026-12-21.md`.

## Harmonogramy tygodniowe (2026-12-21)
`39_HARMONOGRAMY_TYGODNIOWE_2026-12-21.md`.
