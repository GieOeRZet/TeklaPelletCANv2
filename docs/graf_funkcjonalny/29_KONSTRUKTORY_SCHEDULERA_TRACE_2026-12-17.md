# 29. Konstruktory schedulera: this→RAM dla wszystkich 228 instancji (G13/G14/G15) — 2026-12-17

Trace emulatorowy startu (`analiza/tools/fwgraph_ctor_trace.py`, MEASURED): hook na bazowy konstruktor schedulera `0x08024824` (runtime; `r0`=this, `r1`=startowe odliczanie, `LR`=miejsce powrotu w konstruktorze pochodnym) → `scheduler_ctor_trace_v2.csv`.

## Wynik
- **228 wywołań bazowego konstruktora = 228 unikalnych `this` = dokładnie 228 instancji z `scheduler_instances_v2.csv`** (0 bez śladu). Każdej instancji przypisane jest miejsce wywołania i funkcja-konstruktor pochodny (53 różne funkcje; liczność: 32× po jednej instancji, 61× kanał provider-writer, 48× cache providera, itd.).
- Wszystkie startowe odliczania = 30 poza monitorem magazynu paliwa (`0x20022238`: 1) — spójne z „initial countdown 30” (logika startuje ~3 s po starcie).
- **G14 (CO1):** `this=0x200208EC` ← konstruktor **`0x080802DC`** (LR `0x080802EE`) — zgodnie z korektą „RUNTIME `0x080802DC` (project `0x080702DC`)”; cztery instancje klasy CO to ta sama funkcja konstruktora wołana 4×, nie osobne klasy.
- **G15 (regulator mocy):** `this=0x20020FEC` ← konstruktor **`0x080257D8`** (project `0x080157D8`), LR `0x080257E6` — zamyka „dokładne this→0x20020FEC”.
- Inne: palnik `0x20020C4C` ← `0x0802617C`; kocioł `0x20020ED4` ← `0x0801F288`; monitor magazynu paliwa `0x20022238` ← `0x0801DD2C`.

## Status
G14 i G15 **zamknięte** (this→RAM zmierzone). G13 (wszystkie 54 callsite'y konstruktorów): zamknięta dla ścieżki startu emulatora — każdy z 228 obiektów ma swój callsite; konstruktory niewykonane w tej konfiguracji (2 oznaczone executed=0) pozostają poza zakresem (alternatywne konfiguracje sprzętowe).
