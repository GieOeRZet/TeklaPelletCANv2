# STATUS grafu funkcjonalnego FW2213TK (GENEROWANY - nie edytowac)

Generuje `analiza/tools/graph_export.py` z `functional_graph_v2.json` i CSV. W razie rozbieznosci z innymi raportami **obowiazuje ten plik** (raporty 02-22 sa zapisem historycznym z daty w nazwie).

## Model
- wezly: 106, krawedzie: 189
- krawedzie wg confidence: MEASURED=77, OPEN=5, STRONG=107
- krawedzie wg validation: EMULATED=80, REAL_DEVICE=3, STATIC=106
- adresy firmware wg bazy: project=72, runtime=53, unresolved=1

## Scheduler (MEASURED, migawka emulatora)
- instancje: 228, klasy: 54
- role klas: INFERENCE_PID_NAMES=20, OPEN=11, RE_DOC=21, STATIC_CODE_READ=2

## Mapa PID (STATIC, fwgraph.py)
- PID wg statusu: NIE_WYSTEPUJE_W_TICKACH=234, READER_ONLY=249, WRITER+READER=135, WRITER_ONLY=37

## Wyjscia
- kanaly: 61 (cyfrowe 39, analogowe 22)

## Rejestr luk (16): CLOSED=6, OPEN=4, PARTIAL=6

| ID | status | skrot | dokumenty |
|---|---|---|---|
| G01 | PARTIAL | Scheduler: 228 instancji, 54 klasy (MEASURED, jedna migawka emulatora). Role klas: 21 z RE, 20 wnioskowanych z odcisku PID (scheduler_class_roles_v2.c | 08, 18, scheduler_class_roles_v2.csv |
| G02 | PARTIAL | CZĘŚCIOWO ZAMKNIĘTE (2026-12-17, doc 18): fwgraph.py daje mapę tick→PID R/W dla 228 instancji z testem prawdy; OPEN: wejścia spoza schedulera (CAN/UI/ | 18 |
| G03 | PARTIAL | ZAMKNIĘTE W CZĘŚCI (2026-12-17, doc 19): kanał(vptr 0x080A1CA0, setter 0x0801F184)→moduł(vtable 0x18/0x24)→bufor ramki +0x100→nadawca przy zmianie; zg | 19 |
| G04 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 28): lista odbiorników agregatora = boiler+8 (0x20020EDC), 7 elementów: CWU, CO1-4, bufor (rekord 0x200220F8, PID 0x2211, p | 28 |
| G05 | PARTIAL | ZAMKNIĘTE W CZĘŚCI (2026-12-17, doc 21): payload SDO 0x3004:01 do slave'a N = dolny bajt PID 0x2211 (bufor+0x6A) gdy 0x3519 >= poziom slave (0x3512..1 | 21 |
| G06 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 22): trace MEASURED publisher 0x0802117C -> adapter 0x0807E59C (LR 0x080211DD) -> queue-send 0x08067224 (LR 0x0807E609), uc | 22 |
| G07 | PARTIAL | ZAMKNIĘTE W CZĘŚCI (2026-12-17, doc 20): handler = tick poller 0x080729FC (0x3722 → SDO upload req 0x604 do node 4, 1 parametr/tick), count writer = 0 | 20 |
| G08 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 23): relacja 260 PID katalogu <-> 655 rekordów runtime <-> klasa sidecar (0 live,1 command,2 tylko-system,3 setting) <-> gu | 23, 03, 09 |
| G09 | PARTIAL | CZĘŚCIOWO ZAMKNIĘTE (2026-12-17, doc 25): pełna enumeracja 115 wywołań API alarmów (raise 36 miejsc/31 kodów, clear 45, active 25, unconfirmed 9), ala | 25, 12 |
| G10 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 24): 0x404E=1 (lub kontrola ringu 0x08024FBE) -> reset 0x08024F98: czyszczenie 20 rekordów, 0x404C=1, 0x404D=0, 0x404E<-0;  | 24, 12 |
| G11 | CLOSED | ZAMKNIĘTE po stronie panelu (2026-12-17, doc 26): kody 6666 (0x0005=1), 1992 (+365 d serwis), 23 presety modelu (0x0005=1 + 0x0004=kod); flaga wygasa  | 26, 14 |
| G12 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 27): monitor 0x20022238; silnik 0x20024504 (+0x3C, kanał 0x20010DC0 modułu 0x20010160), wejścia 0x200103D0/E4 (+0x40/+0x44) | 27, 08 |
| G13 | OPEN | Of 54 raw base-ctor BL/B.W callsites in 54 smallest function ranges, 52 containing functions are marked executed=1 and two executed=0 (one NVM method  | 08 |
| G14 | OPEN | CO1/runtime composition: four live CO-class parents and their absolute pump/mixer child addresses are reconciled in the RAM snapshot; the first parent | 08 |
| G15 | OPEN | SCHED-010 constructor correction: derived power PID constructor is PROJECT 0x080157D8 (RUNTIME 0x080257D8), not 0x08014850; it directly calls base cto | 08 |
| G16 | OPEN | Provider-backed scheduler crosswalk (2026-12-17): 61 timed writers and 48 parameter caches now have measured provider-pointer/selector groups. Nine pr | 08, 07 |

## Dokumenty numerowane: 27 (02 .. 28)
