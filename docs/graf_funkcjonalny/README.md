# Graf funkcjonalny FW2213TK — przebieg 1

**Projekt:** GieOeRZet/TeklaPelletCANv2  
**Gałąź:** `ccr-be8a1bcb-5t76j0`  
**Bazowy HEAD analizy:** `4bc9506a26f05468b78be9d650befc56dee63280`  
**Firmware:** `FW2213TK_kopia.bin`  
**SHA-256:** `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`  
**Tryb pracy:** read-only względem firmware i logiki urządzenia; zapis dotyczy wyłącznie dokumentacji RE.

## Zakres przebiegu

Pierwszy dowodowy przekrój: CAN/PDO → wejściowe PID → obliczenia CO/CWU/bufora/solar → agregacja zapotrzebowania → decyzja kotła → stany palnika → regulator mocy i dozowanie → mapa wyjść testowych.

- 38 węzłów i 42 relacje w modelu.
- 30 relacji STRONG, 8 MEASURED, 3 INFERENCE, 1 OPEN.
- Walidacja relacji: 34 STATIC, 6 EMULATED, 2 REAL_DEVICE.

## Główne ustalenia

1. Wejścia PDO są mapowane do PID przez obiekty CAN IO. Node `0x56` dostarcza m.in. temperaturę kotła `0x2001`, zewnętrzną `0x215F` i CWU `0x2110`; node `0x45` dostarcza czujniki bufora i solaru.
2. CO1 tworzy rekord odbiornika z temperaturą `0x22F5`; CWU publikuje żądanie `0x2111`; bufor publikuje `0x2211`.
3. Agregator `0x08020CD2` czyta rekordy odbiorników. Zadana kotła `0x2004` zależy od programu i agregatu; brak aktywnych odbiorników daje wartość 7, nie 60.
4. Kocioł `0x08068A68` wylicza mode i zapisuje go do `BO+0xF2`; palnik `0x08062B0C` wybiera stany pelletu przez `0x08063240`.
5. Regulator mocy działa w modulacji; dmuchawa i dozowanie zależą od stanu palnika.
6. Mapa `outputs_rpdo_map.json` jest pomiarem testów wyjść (22/22) w emulatorze. Nie jest dowodem kompletnej automatycznej ścieżki od algorytmu do fizycznej ramki CAN.

## Krytyczne ograniczenia

- Brak pełnego inwentarza ok. 227 obiektów planisty (RAM, klasa/vtable, tick).
- Brak automatycznego R/W PID dla wszystkich ticków i ich callee.
- Brak pełnego spięcia normalnej automatyki wyjść z bajtami RPDO.
- `param_push_changed` (`0x0802117C`) i pełne reguły publikacji `0x584` wymagają analizy.
- Ścieżka NVM `0x3722/0x3723` i flash `0x08008000/0x0800C000` pozostaje OPEN.
- Graf wywołań 2242 funkcji jest grafem CALLS, a nie grafem semantycznym.

## Semantyka dowodów

- **Confidence:** MEASURED / STRONG / INFERENCE / OPEN — siła dowodu.
- **Validation:** STATIC / EMULATED / REAL_DEVICE — sposób walidacji.
- MEASURED w emulatorze nie oznacza pomiaru na prawdziwym kotle.
- Relacje bez potwierdzenia nie są dopowiadane; pozostają OPEN/INFERENCE.

## Korekty semantyczne

PID-y `0x2295`, `0x2283`, `0x229D`, `0x2296` i `0x214A..0x214D` w mapie wyjść są PID-ami testów, a nie automatycznie roboczymi wartościami wyjściowymi. Kanały wyjściowe są rozdzielone od PID-ów testowych. Przypisanie instancji CO1 do konkretnego obiektu wyjścia oznaczono jako INFERENCE. Bajtowe mapowanie automatycznej ścieżki do RPDO pozostaje OPEN.

Stan pompy solarnej `0x311C/0x3120` jest odrębny od generycznego kanału wyjściowego pompy.

## Pliki

- `functional_graph_v1.mmd` — diagram Mermaid.
- `functional_graph_v1.json` — model maszynowy węzłów i relacji.
- `edges_v1.csv` — relacje do filtrowania.
- `README.md` — niniejszy raport.

## Następny etap

1. Odtworzyć inwentarz obiektów planisty i ich vtable.
2. Zbudować mapę funkcja/obiekt → PID READ/WRITE.
3. Dokończyć normalną ścieżkę obiekt wyjścia → dispatcher → RPDO.
4. Rozdzielić CAN panelu (SDO/0x584) od PDO/RPDO modułów.
5. Opracować osobny graf NVM i inicjalizacji parametrów.

## Rozszerzenia analizy

- `02_PARAMETER_MANAGER_CAN_GRAPH.md` — parameter manager, scheduler, provider persistence i osobna ścieżka CAN TX/RX; uwzględnia korekty PASS 19/124/131.
- `03_PARAMETER_CATALOG_RUNTIME.md` — rozdzielenie katalogu 260, mappera 568 i runtime lookup 660 oraz layout rekordu 0x2C.
- `04_TX_PUBLICATION_PATH_AUDIT.md` — audyt konfliktu lokalnej publikacji 0x0584/0x42 i adaptera 0x0806E59C.
- `parameter_manager_can_v2.mmd` — rozdzielony diagram managera, persystencji, READ TX, RX i lokalnej publikacji.

**Ważna korekta statusu:** eksperyment `publish_probe.py` potwierdza ramkę 0x0584/0x42 w kolejce TX, ale hook nie zapisuje PC/LR call-site. Ponieważ 0x0806E59C ma potwierdzony warunek wejściowego StdId=0x0604, nie przypisuję mu publikacji 0x0584/0x42 bez nowego trace'u. Dokładna ścieżka publisher → queue caller pozostaje OPEN.

- `05_TX_CALLER_TRACE_PROCEDURE.md` — procedura rozstrzygnięcia sporu przez trace PC/LR.
- `analiza/tools/publish_probe_trace.py` — dodany probe emulatorowy rejestrujący wejścia publishera, adaptera i queue-send. Nie został jeszcze uruchomiony, ponieważ canonical BIN nie jest dostępny w środowisku tej sesji.

- `06_UI_MENU_PAGE_WIDGET_GRAPH.md` — osobna warstwa UI: MenuTree, access/capability, runtime class, page/widget factory i bindingi PID.
- `ui_menu_page_widget_v1.mmd` — diagram Mermaid warstwy UI.

Warstwa UI jest celowo osobna od grafu logiki kotła. Root selector, runtime class, access level i installation capability są czterema różnymi pojęciami i nie zostały połączone w jedną uproszczoną etykietę.

- `07_PROVIDER_SLOT4.md` — analiza slotu providera +0x10 na podstawie PASS 132/133; funkcja init/reset-like, ale typ obiektu i callback target pozostają OPEN.\n- `08_RUNTIME_SCHEDULER_OBJECT_INVENTORY.md` — audyt inwentarza obiektów schedulerowych; dwa obiekty mają pełny łańcuch dowodowy, pozostałe ticki są jawnie oznaczone jako kandydaci bez potwierdzonej rejestracji.\n- `09_PID_RUNTIME_MATRIX_AUDIT.md` — ponowne zliczenie 655 wierszy macierzy PID/runtime, rozkładu sidecar class i granic 260/568/655/660; oddziela eligibility od rzeczywistych callerów i skutków.
