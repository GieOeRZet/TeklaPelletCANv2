# STATUS grafu funkcjonalnego FW2213TK (GENEROWANY - nie edytowac)

Generuje `analiza/tools/graph_export.py` z `functional_graph_v2.json` i CSV. W razie rozbieznosci z innymi raportami **obowiazuje ten plik** (raporty 02-22 sa zapisem historycznym z daty w nazwie).

## Model
- wezly: 106, krawedzie: 189
- krawedzie wg confidence: INFERENCE=1, MEASURED=77, OPEN=4, STRONG=107
- krawedzie wg validation: EMULATED=81, REAL_DEVICE=3, STATIC=105
- adresy firmware wg bazy: project=72, runtime=53, unresolved=1

## Scheduler (MEASURED, migawka emulatora)
- instancje: 228, klasy: 54
- role klas: INFERENCE_PID_NAMES=20, OPEN=11, RE_DOC=21, STATIC_CODE_READ=2

## Mapa PID (STATIC, fwgraph.py)
- PID wg statusu: NIE_WYSTEPUJE_W_TICKACH=234, READER_ONLY=249, WRITER+READER=135, WRITER_ONLY=37

## Wyjscia
- kanaly: 61 (cyfrowe 39, analogowe 22)

## Rejestr luk (16): CLOSED=10, PARTIAL=6

| ID | status | skrot | dokumenty |
|---|---|---|---|
| G01 | PARTIAL | Scheduler: 228 instancji, 54 klasy (MEASURED). Role klas: 21 z RE, 20 wnioskowanych z PID, 2 odczytane z kodu, 11 bez roli (OPEN). Pętlę 0x080247C8 wo | 08, 18, 29, 32, scheduler_class_roles_v2.csv |
| G02 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 18+31): mapa PID R/W z kodu dla ticków (228 instancji) i dla całej binarki (2242 funkcje jako korzenie): 565/655 PID z dost | 18, 31 |
| G03 | PARTIAL | CZĘŚCIOWO ZAMKNIĘTE (2026-12-17, doc 19): kanał->moduł->bufor ramki->nadawca przy zmianie; mapping bajt/bit dla modułów klasy A i B (cyfrowe i analogo | 19 |
| G04 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 28): lista odbiorników agregatora = boiler+8 (0x20020EDC), 7 elementów: CWU, CO1-4, bufor (rekord 0x200220F8, PID 0x2211, p | 28 |
| G05 | PARTIAL | PARTIAL; formuła demand→SDO jest statycznie odtworzona, ale istniejący test nie rozdziela poziomu od PID 0x2211, bo tick bufora nadpisuje wymuszenie.  | 21 |
| G06 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 22): trace MEASURED publisher 0x0802117C -> adapter 0x0807E59C (LR 0x080211DD) -> queue-send 0x08067224 (LR 0x0807E609), uc | 22 |
| G07 | PARTIAL | PARTIAL; handler pollera 0x080729FC i writer licznika 0x3723 są zamknięte. UI: panel key 0x0133/PID 0x3722 to element command/switch (indeks 23 listy  | 20, 33 |
| G08 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 23): relacja 260 PID katalogu <-> 655 rekordów runtime <-> klasa sidecar (0 live,1 command,2 tylko-system,3 setting) <-> gu | 23, 03, 09 |
| G09 | PARTIAL | PARTIAL; enumeracja API alarmów jest kompletna w zakresie rozpoznanym przez CSV. Trzy dynamiczne wywołania raise to callsite 0x0806E928, 0x0806E9A6, 0 | 25, 12 |
| G10 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 24): 0x404E=1 (lub kontrola ringu 0x08024FBE) -> reset 0x08024F98: czyszczenie 20 rekordów, 0x404C=1, 0x404D=0, 0x404E<-0;  | 24, 12 |
| G11 | CLOSED | ZAMKNIĘTE po stronie panelu (2026-12-17, doc 26): kody 6666 (0x0005=1), 1992 (+365 d serwis), 23 presety modelu (0x0005=1 + 0x0004=kod); flaga wygasa  | 26, 14 |
| G12 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 27): monitor 0x20022238; silnik 0x20024504 (+0x3C, kanał 0x20010DC0 modułu 0x20010160), wejścia 0x200103D0/E4 (+0x40/+0x44) | 27, 08 |
| G13 | CLOSED | ZAMKNIĘTE dla ścieżki startu (2026-12-17, doc 29): 228/228 instancji ma callsite bazowego konstruktora i funkcję-konstruktor (scheduler_ctor_trace_v2. | 29, 08 |
| G14 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 29): CO1 this=0x200208EC <- konstruktor 0x080802DC (LR 0x080802EE); cztery instancje CO = ta sama funkcja wołana 4x. | 29, 08 |
| G15 | CLOSED | ZAMKNIĘTE (2026-12-17, doc 29): regulator mocy this=0x20020FEC <- konstruktor 0x080257D8 (project 0x080157D8), LR 0x080257E6. | 29, 08 |
| G16 | PARTIAL | CZĘŚCIOWO ZAMKNIĘTE (2026-12-17, doc 30): 61 writerów = kanały wyjściowe (doc 19), 48 cache = kanały wejściowe (moduł, selektor, tryb konwersji, filtr | 30, 19, 08 |

## Dokumenty numerowane: 32 (02 .. 33)
