# Graf funkcjonalny FW2213TK — aktualny stan v2

**Projekt:** GieOeRZet/TeklaPelletCANv2  
**Gałąź:** `ccr-be8a1bcb-5t76j0`  
**Firmware:** `FW2213TK_kopia.bin`  
**SHA-256:** `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`  
**Tryb:** read-only względem firmware i urządzenia; zapisy dotyczą dokumentacji RE.

## Aktualny model v2

- **90 węzłów, 143 relacje.**
- Confidence: **102 STRONG, 23 MEASURED, 1 INFERENCE, 17 OPEN**.
- Validation: **120 STATIC, 20 EMULATED, 3 REAL_DEVICE**.
- 0 dangling edges; brak zduplikowanych ID węzłów.
- Graf zachowuje rozróżnienie pomiędzy dowodem statycznym, pomiarem emulatorowym i pomiarem na prawdziwym kotle.

Pliki bieżącego modelu:
- `functional_graph_v2.json` — model maszynowy.
- `functional_graph_v2.mmd` — diagram Mermaid.
- `edges_v2.csv` — relacje do filtrowania.
- `functional_graph_v1.json`, `functional_graph_v1.mmd`, `edges_v1.csv` — poprzedni, zachowany baseline v1.

## Co zostało rozszerzone w v2

1. **Runtime scheduler:** globalna lista `0x200246E8`, pętla `0x080147C8`, licznik przebiegów `0x200248DC` (inkrementowany raz na wywołanie), parameter manager `0x20008D84`, RTC `0x20008D1C`, provider `0x20008D64`, publication sink `0x20008D60`. Regulator mocy `FUN_0805926C` wykonuje krok przy `counter % 600 == 0`; okres przebiegu **zmierzony na kotle: 1 przebieg = 0,1 s** (krawędź `MEASURES_PASS_PERIOD`: stan 2 = 120 s = 1200 tików, stan 7 = 101 tików = 10 s), więc krok regulatora mocy co 600 przebiegów = 60 s; outer caller nadal OPEN. Manager, RTC i CAN poller mają potwierdzone łańcuchy instancji. Dodatkowo `FUN_0800F288` potwierdza scheduler-derived klasę kotła: startup BL `0x08000CA6`, base ctor `0x08014824` (callsite `0x0800F29C`), vptr `0x080A440C` → slot0 `0x08068A68`; constructor `this→RAM 0x20020ED4` pozostaje OPEN. Ten sam parent tworzy pump `+0xD0`, mixer `+0xE8` i power PID `+0x118`. Z 54 base-ctor callsites 52 są w funkcjach executed=1; osiem dodatkowych klas (CWU, bufor, solar, pump, mixer, power PID, fuel monitor, fuel-store monitor) ma aktywne constructor paths. Kod CO1 leży w większym klastrze executed=1, ale najmniejsze ciało konstruktora nie ma osobnego potwierdzenia wykonania; exact this→RAM i entry callsite pozostają OPEN. Jeden odrębny NVM-related callsite nadal jest unexecuted.
2. **Kaskada:** obiekt `0x2002435C`, wejście ze stanu/energii bufora i wyliczanie zapotrzebowania master/slave. PASS 70 mierzy SDO do slave node 5/6/7: request `0x605..0x607`, response `0x585..0x587`, odczyt PID `0x200A/B/C` i zapis obiektu `0x3004:01`. Korelacja wyliczonego zapotrzebowania z wartością SDO pozostaje OPEN.
3. **Warstwa wyjść:** pompa ma statycznie potwierdzone wywołanie virtual setter slot2 pod `0x080596B6` (kanał `this+8`, tryb `channel+8`, wartość `channel+0xA`). Konkretna vtable kanału, mixer→channel oraz dispatcher/encoder→RPDO pozostają OPEN; mapa testów (20/22 różnic) nie jest normalną ścieżką automatyki.
4. **Temperatura zewnętrzna/sezon:** rozdzielone źródło pomiaru, obiekt sezonu i odbiorniki, które używają predykatu lato.
5. **Alarmy:** centralny rejestr (active bit16 / pending-ack bit17) połączony statycznie z palnikiem, kotłem, CWU, buforem, solarem, monitorami paliwa i temperaturą zewnętrzną; ACK i blokady mode są rozdzielone.
6. **Publikacja TX:** publisher 0x0801117C buduje rekord 0x0584/0x42, widoczny przy generycznym queue-send 0x08067224. Hook nie zapisał R0, więc tożsamość kolejki CAN 0x200244EC pozostaje OPEN; adapter 0x0806E59C ma gate wejściowego StdId 0x0604.
7. **Provider persistence:** slot0 GET i slot1 SET providera `0x20008D64` prowadzą do flash lookup/write/commit w `0x08008000/0x0800C000` (PASS 84, STRONG/STATIC); to lokalny backend, odrębny od CAN.
8. **Granice dowodowe:** bufor → agregator nadal INFERENCE; nie przenosimy pewności z tego, że kaskada czyta bufor, na niezależną listę odbiorników kotła.
9. **Settings recovery:** PID 0x3722/0x3723 mają potwierdzone UI keys T2:0x0133/0x0134 i storage 0x20024674/0x20024672; command handler, count writer i źródło danych/flash restore pozostają OPEN.

## Główne funkcjonalne ścieżki

- CAN PDO → CAN IO → wejściowe PID → obliczenia CO/CWU/bufora/solar.
- Rekord CO `0x22F5`, żądanie CWU `0x2111`, żądanie bufora `0x2211` → agregacja → zadana kotła `0x2004`.
- Parameter manager `0x20008D84` → provider GET/SET `0x20008D64` → flash persistent table `0x08008000/0x0800C000`.
- Kocioł `0x08068A68` → mode palnika `BO+0xF2` → selektor `0x08063240` → stany palnika → regulator mocy, dmuchawa i dozowanie.
- CO1 constructor statycznie osadza pompę (+0x30) i mieszacz (+0x48; wskaźnik pomiaru +0x2A). Powiązanie konstruktora z konkretnym live RAM this pozostaje OPEN; kanały wyjściowe dalej OPEN.
- Scheduler → obiekty okresowe: parameter manager, RTC i CAN poller mają statycznie potwierdzony constructor/base-ctor/vtable/slot0 chain; osiem dodatkowych klas ma aktywne constructor paths.
- Testy wyjść: 20/22 pozycji ma bezpośrednią różnicę ramki (28 zmian); 2 pozostają baseline-only → mapa RPDO wyłącznie w trybie testowym.

## Audyty źródłowe w tym katalogu

- `02_PARAMETER_MANAGER_CAN_GRAPH.md` — manager parametrów, scheduler, provider GET/SET i flash persistence (PASS 84), CAN TX/RX.
- `03_PARAMETER_CATALOG_RUNTIME.md` — katalog 260, mapper 568, runtime lookup 660.
- `04_TX_PUBLICATION_PATH_AUDIT.md` — konflikt lokalnej publikacji 0x0584/0x42, generycznego queue-send i adaptera.
- `05_TX_CALLER_TRACE_PROCEDURE.md` — procedura rozstrzygnięcia caller path przez PC/LR.
- `06_UI_MENU_PAGE_WIDGET_GRAPH.md` i `ui_menu_page_widget_v1.mmd` — osobny graf UI.
- `07_PROVIDER_SLOT4.md` — slot providera +0x10; callback target pozostaje OPEN.
- `08_RUNTIME_SCHEDULER_OBJECT_INVENTORY.md` — audyt inwentarza schedulerowego: 54 base-ctor callsites w 54 najmniejszych zakresach funkcji, 52 executed=1; 8 dodatkowych klas i CO1 z potwierdzoną kompozycją klasy, ale OPEN dla exact this→RAM.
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

1. **Scheduler:** outer caller `FUN_080147C8` pozostaje OPEN (brak bezpośredniego Thumb-2 BL/B.W w canonical BIN); globalny licznik `0x200248DC` rośnie raz na przebieg, a power PID ma bramkę modulo 600. Inwentarz ma 13 pozycji (12 STRONG/STATIC, 1 OPEN), 54 base-ctor callsites (52 funkcje executed=1), 69 vptr candidates i 51 unikalnych slot0 targetów. Nadal OPEN: pełne rozpoznanie semantyczne wszystkich slot0, dokładne this→RAM dla części klas i szacunek ~227 (niepotwierdzony).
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


## Pelny inwentarz schedulera (2026-12-17, MEASURED na emulatorze)

`scheduler_instances_v2.csv` (228 instancji) i `scheduler_classes_v2.csv` (54 klasy) — z migawki RAM po starcie
(`data/ui_model/graf/ram_after_boot.bin.gz`, generuje `analiza/tools/fwgraph_snapshot.py`, deterministyczna;
tabela: `analiza/tools/fwgraph_inventory.py`). Wszystkie `reload`=1; adresy RUNTIME i PROJECT podane jawnie.
Zamyka OPEN „this -> RAM” dla 13 wierszy `scheduler_objects_v1.csv` (zgodne: palnik, kociol, CWU, CO1..4).
Ograniczenie: kolumna `known_role` wypelniona tylko dla instancji znanych z RE; reszta = do analizy statycznej (etap 2).
