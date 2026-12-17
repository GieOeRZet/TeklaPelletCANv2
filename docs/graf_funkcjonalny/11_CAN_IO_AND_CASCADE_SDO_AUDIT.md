# 11 — CAN IO i SDO kaskady: domknięcie mapowania źródeł i slave

**Źródła danych:**  
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/live_sources.json`  
- PASS 64 / PASS 67 / PASS 70  
**Tryb:** agregacja i reconciliacja istniejących wyników emulacyjnych; bez nowego zapisu do urządzenia.

## 1. CAN IO — potwierdzone źródła analogowe

Transport PDO:
- PDO1: `0x180 + node`;
- PDO2: `0x280 + node`, kanały analogowe 0..3;
- PDO3: `0x380 + node`, kanały 4..7;
- PDO4: `0x480 + node`, kanały 8..11;
- PDO2–4 niosą 4 × u16 LE; filtr wejściowy przyjmuje ramki pojedynczo, odstęp około 12 ticków, wartość jest średnią z 8 próbek.
- Watchdog modułu: około 300 cykli bez ramki; offline zeruje/invaliduje źródło.

| Moduł | Obiekt RAM | Sloty potwierdzone | PID podstawowe | Dodatkowe/pochodne |
|---|---:|---|---|---|
| CAN IO BIG node 0x56 | `0x20023F54` | 0, 3, 4, 5*, 6 | `0x2001`, `0x215F`, `0x2110`, `0x4000`*, `0x226C` | efekty online obejmują m.in. `0x201A`, `0x2278`, `0x350A`, `0x3607`, alarm register |
| CAN IO 5 node 0x45 | `0x20021A40` | 0, 1, 2, 4, 5, 6, 7, 8, 9 | `0x3171`, `0x2112`, `0x2113`, `0x3172`, `0x2109`, `0x2102`, `0x2103`, `0x2104`, `0x3173` | `0x3174` energia bufora; `0x311C/0x3120` stan/status solaru |
| Lambda node 0x50 | brak RAM w tym rejestrze | PDO2 slot 3 | `0x2120` | `0x371F` średnia tlenu |
| Airflowmeter 1 node 0x54 | brak RAM w tym rejestrze | PDO1 bytes 6–7 | `0x371A` | format 8.8 big-endian, skala ×1469/65536 |
| Airflowmeter 2 node 0x55 | brak RAM w tym rejestrze | PDO1 bytes 6–7 | `0x371E` | format 8.8 big-endian, skala ×1469/65536 |

* Slot 5 node 0x56 jest aktywny warunkowo przy `0x350A=1`; wtedy dostarcza PID `0x4000` temperaturę powrotu. Wcześniejszy PASS 64 nie widział slotu z powodu niepełnej konfiguracji/skanu; PASS 67 i PASS 70 zawierają erratę oraz poprawione wyniki.

### Ważne rozdzielenie źródeł

- Temperatury analogowe i czujniki bufora/solarów pochodzą z PDO modułów.
- `0x3333` (ciśnienie kotła) i `0x3628` (energia całkowita) nie zostały przypisane do analogowych kanałów PDO; PASS 70 wykazał ich dostarczenie przez odpowiedzi kontrolera `0x584/0x42`.
- Stany `0x2277` (pompa kotła) i `0x2007` (stan palnika) są wyliczane przez logikę sterownika, nie są surowymi wejściami CAN IO.
- PID `0x3174` i `0x311C/0x3120` są wartościami pochodnymi, a nie osobnymi wejściami analogowymi.

## 2. Kaskada — SDO do kotłów slave

PASS 70, przy `0x350C=2` i `0x351A=3`, mierzy komunikację z node 5, 6 i 7:

| Slave | Żądanie SDO | Odpowiedź SDO | PID temperatury zdalnej |
|---|---:|---:|---:|
| 1 / node 5 | `0x605` | `0x585` | `0x200A` |
| 2 / node 6 | `0x606` | `0x586` | `0x200B` |
| 3 / node 7 | `0x607` | `0x587` | `0x200C` |

Odczyt:
- SDO upload `0x2001:01`, command `0x40`;
- odpowiedź expedited upload 2 B, command `0x4B`, wartość s16 w dC.

Zapis:
- SDO download `0x3004:01`, command `0x20`;
- badany scenariusz wysyła wartość 0; PASS 70 opisuje obiekt jako „zadana temperatura wirtualnego odbiornika energii”.

**Errata:** wcześniejsze przypisanie slave do węzłów `0x6F..0x71` jest błędne i wycofane. W badanym protokole slave kaskady to node 5/6/7, identyfikowane przez pary request/response powyżej.

## 3. Granica tego, co zostało udowodnione

Zamknięte:
- transport i format PDO;
- konkretne sloty/PID dla modułów 0x56 i 0x45;
- wejście lambda 0x50 i przepływomierze 0x54/0x55;
- oddzielenie wartości pochodnych od wejść;
- SDO poll/write/response do slave 5/6/7 i mapowanie temperatur do PID 0x200A/B/C.

Nadal OPEN:
- pełny wpływ konfiguracji każdego slotu/typu czujnika i wszystkich statusów błędów;
- RAM/vtable dla obiektów 0x50/0x54/0x55;
- korelacja poziomów kaskady i per-boiler demand z wartością SDO `0x3004:01` w wielu stanach;
- zachowanie przy braku odpowiedzi slave/offline i dokładne warunki prezentacji alarmu;
- czy zdalne temperatury `0x200A/B/C` są używane w algorytmie kaskady, czy wyłącznie w UI/diagnostyce.

## 4. Źródła

- `AUTONOMOUS-PASS-64-LIVE-SOURCE-CAN-IO-MODULES-2026-11-23.md`
- `AUTONOMOUS-PASS-67-LIVE-SOURCES-CAN-IO-SIMULATOR-2026-11-23.md`
- `docs/RE_KASKADA_Z_KODU_2026-12-16.md` §5 (errata SDO)
- `data/ui_model/live_sources.json` (slot mapping, controller-fed values, cascade_slaves)
