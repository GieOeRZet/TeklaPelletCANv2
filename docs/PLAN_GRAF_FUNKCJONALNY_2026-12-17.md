# Plan: pełny graf funkcjonalny FW2213TK (wejście CAN → logika → wyjścia i parametry publikowane)

Decyzja kierunkowa 2026-12-17 (pomysł właściciela). Cel: jeden graf z dowodami, z którego wynika specyfikacja sterownika zastępczego i **miara kompletności RE** (co jest czytane, co zapisywane, przez kogo, co jest martwe).

## 1. Co już mamy (nie budować drugi raz)
- Graf wywołań: `binarka_pelna/functions.json` (2242 funkcji, `callees`, `callers`), `_discovery.json`.
- Graf CAN: odczyt i zapis parametrów (`AUTONOMOUS-10-PASS-08-CAN-OBJECT-GRAPH`, `PARAMETER-CAN-GRAPH-ATTACK-01`), poller `0x080629FC`, kolejka TX `0x08057224`, nadajnik CAN2.
- Graf UI: `action_graph.py` (ekrany, akcje).
- Wejścia: `ui_model/live_sources.json` (kanały TPDO → PID, NTC, lambda, przepływomierz). Wyjścia: `outputs_test.json`, **`outputs_rpdo_map.json` (22 pozycje: 20 z różnicą ramki, 2 bez — pompa CO1 i kotła są ZAŁ w bazie)**.
- Tablica 655 PID z adresami RAM: `data/runtime_param_table_655.csv`. Skaner vtable: `analiza/tools/vtable_scan.py`.
- Logika opisana ręcznie z kodu (adresy instrukcji): `RE_*_Z_KODU_2026-12-16.md` (palnik, kocioł, CO, CWU, bufor, PID, sezon, pompy/mieszacze, solar, kaskada).
- Narzędzie z nazwami pól: `bin_arm_dump.py --this` (śledzi `obiekt+offset` → PID).

## 2. Czego brakuje
1. Zbiór obiektów logiki (planista `0x080247C8`): **228 instancji i 54 klasy** zmierzone w jednej deterministycznej migawce RAM emulatora; 13 pozycji `scheduler_objects_v1.csv` pozostaje statycznym crosswalkiem konstruktorów, nie liczbą instancji. Dla każdej instancji utrzymywać jawny rekord: obiekt RAM, klasa (vtable), funkcja `tick`, reload/countdown i dowód.
2. Dla każdego ticka i jego callee: **zbiór odczytów i zapisów PID** (pola obiektu → storage → PID), wywołania alarmów, producenci ramek CAN.
3. Warstwa publikacji: `param_push_changed` `0x0802117C` (co panel wysyła do klientów jako `0x584/0x42`).
4. Pamięć nieulotna: zapis/odzyskiwanie ustawień (`0x3722/0x3723`, strony `0x08008000/0x0800C000`) jako węzły grafu.

## 3. Rozważone podejścia
| | opis | ocena |
|---|---|---|
| A | dalej ręczne dokumenty podsystemów | działa, ale wyspy, brak miary kompletności, kosztowne |
| B | w pełni statyczny graf (śledzenie pól + CFG) | pokrycie dobre, ale wywołania pośrednie przez vtable i śledzenie liniowe dają luki |
| **C** | **statyka + weryfikacja dynamiczna** | **wybrane**: statyka daje komplet kandydatów, emulator (zapisy/odczyty pamięci PID w tickach) potwierdza lub obala |

## 4. Etapy (każdy kończy się commitem i testem)
1. **Inwentarz obiektów** → `data/ui_model/graf/objects.json` (obiekt, klasa, tick, okres, wskaźnik `this`).
2. **Biblioteka `analiza/tools/fwgraph.py`**: z `bin_arm_dump` robi moduł (śledzenie pól, CFG po `tbb`/gałęziach), wynik: zbiory R/W PID na funkcję, z adresami instrukcji.
3. **Test prawdy gruntowej**: wynik narzędzia dla palnika, kotła, CO, CWU, bufora musi odtworzyć nasze ręczne dokumenty (zbiory PID, kierunek R/W); rozbieżność = błąd narzędzia albo dokumentu.
4. **Weryfikacja dynamiczna** w emulatorze: hak zapisów/odczytów na storage PID, porównanie z statyką, raport zgodności.
5. **Sklejenie warstw**: TPDO → PID (`live_sources`), PID → bity RPDO (`outputs_rpdo_map`), PID → publikacja (`param_push`), PID → NVM.
6. **Render i raport**: JSON (węzły, krawędzie, dowód), diagramy Mermaid per podsystem, raport kompletności: % PID z zapisem i odczytem, martwe PID, niewyjaśnione obiekty.

## 5. Kryteria
- Każda krawędź ma adres instrukcji albo pomiar; krawędź bez dowodu = `INFERENCE`.
- Raport kompletności liczony z grafu (nie z ręcznych szacunków).
- Pierwszy mierzalny wynik: etapy 1–3 dla kotła i palnika.

## 6. Ryzyka
- Wywołania pośrednie (vtable, wskaźniki w polach): rozwiązywane skanerem vtable i dynamicznie.
- Śledzenie liniowe myli się na rejestrach nadpisywanych w gałęziach: stąd test prawdy gruntowej (etap 3) przed użyciem na całości.

## 7. Aktualizacja 2026-12-17 (wieczór)
Na gałęzi pojawił się gotowy, ręcznie zbudowany graf (`docs/graf_funkcjonalny/`, 90 węzłów, 143 relacje, poziomy dowodu). Zakres etapów 1–6 z tego planu zostaje: graf jest bazą, a brakujące elementy (automatyczne R/W PID dla wszystkich ticków — luka wskazana w jego `known_gaps`) uzupełnia `fwgraph.py` weryfikowany niezależnym `verify_functional_graph.py`. Audyt: `docs/graf_funkcjonalny/16_AUDYT_NIEZALEZNY_2026-12-17.md`.


## Aktualizacja postępu — 2026-12-17

### G01 Scheduler — częściowo domknięty

- Zamiast niezweryfikowanego szacunku ~227 mamy 228 unikalnych instancji z deterministycznej migawki RAM emulatora.
- 54 klasy vptr, 51 unikalnych slot0 targetów, 125 instancji z rozpoznaną rolą/klasą, 103 bez przypisania.
- Weryfikacja obejmuje wektor 0x200246F0, begin/end 0x200246F4/0x200246F8, wskaźniki this, vptr, Thumb slot0, reload/countdown oraz zgodność CSV z surową migawką i firmware.
- Cztery obiekty klasy CO mają potwierdzone live pompy i mieszacze; wszystkie 8 pomp i 5 mieszaczy zostały przypisane do rodziców przez dokładne offsety RAM.
- Palnik jest potwierdzony jako członek schedulera w snapshotcie. Jego konstruktor/ścieżka rejestracji nadal OPEN.
- Nadal OPEN: outer caller FUN_080147C8, semantyka większości klas/slot0, 6 vptrów nieobecnych w static candidate scan, warianty konfiguracji kotła.

### Następny etap — analiza slot0 zamiast dopisywania nazw

Priorytet:
1. Zbudować crosswalk 61 instancji vptr 0x080A1CA0: odczytać pola provider +0x10 i selector +0x14 w RAM, znaleźć callerów FUN_0800F150 i przypisać selector do PID/parametru.
2. Zbudować crosswalk 48 instancji vptr 0x080A1BD8: odczytać provider +0x20, selector +0x24 i conversion mode +0x0E; przypisać 48 pozycji do PID/catalog/runtime keys.
3. Rozpoznać 6 vptrów runtime nieobecnych w statycznym skanie oraz pojedynczy obiekt 0x080A1BC4.
4. Odtworzyć callback i argumenty pojedynczej instancji vptr 0x080A1C78 (FUN_0800F1DC/FUN_0800F224).
5. Crosswalk 9 CAN watchdogów (vptr 0x0808B7A0) do konkretnych node/module ID.
6. Crosswalk 7 alarm state monitors (vptr 0x0808B810) do alarm IDs i producerów.
7. Crosswalk 5 CAN input trackers (vptr 0x080A1C00) do źródeł +0x38/+0x3C, kanałów i PID.
8. Dopiero po tych krokach przypisywać nazwy funkcjonalne pozostałym klasom.
