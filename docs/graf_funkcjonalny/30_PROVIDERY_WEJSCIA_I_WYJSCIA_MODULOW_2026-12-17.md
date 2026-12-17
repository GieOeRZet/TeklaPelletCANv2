# 30. Providery: kanały wejściowe/wyjściowe modułów CAN i ich węzły (G16) — 2026-12-17

Narzędzie: `analiza/tools/fwgraph_outputs.py` → `output_channels_v2.csv` (61 kanałów wyjściowych, doc 19) i **`input_channels_v2.csv` (48 kanałów wejściowych)**. Migawka RAM (MEASURED) + kod `0x0801EBC4` (STATIC).

## Układ
- **61 „timed writerów”** (klasa `0x0801DABA`, vptr `0x080A1CA0`) to dokładnie kanały wyjściowe z doc 19 (moduł `+0x10`, id `+0x14`) — to jest „provider-state writer”.
- **48 „parameter cache”** (klasa `0x0801EBC4`, vptr `0x080A1BD8`) to kanały **wejściowe**: moduł `+0x20`, selektor `+0x24` (numer wejścia w module), tryb konwersji `+0x0E` (0 = NTC temperatura `0x0802534C`; 1 = napięcie z offsetem `0xD05`; 2 = `0x08025358`; 3 = `0x0802536A` ×(0x6667>>18)), wynik w `+0x08` (s16). Tick: odczyt `module.vtable[2](selektor)` → test zakresu (`v−0x33 < 0xF6D`; poza zakresem → flaga błędu `+0x16`), konwersja, **filtr uśredniający `0x08025704`** (okno `+0x18/+0x19` minut: średnia ważona co 1 s).
- **Moduły → węzły CAN** (bajty `module+8/+9`): wejścia 12× węzeł `0x56/0x57` (moduł główny `0x20023F54`), 10× `0x45`, 9× `0x46`, 6× `0x40`, po 2–3× `0x78`, `0x7A`, `0x7B`, `0x7C`, `0x7D`. Kolumny `module_node_a/b` w CSV.
- Właściciele kanałów (`owners_this+field`): obiekty-konsumenci trzymają wskaźniki do cache’ów i czytają `+8`; PID wartości powstaje dopiero w konsumencie.

## Status G16
Węzły dla wszystkich modułów providerów: **zamknięte** (z migawki, wszystkie 61+48 kanałów mają moduł i węzeł). Selektor wejścia → wartość (tryb konwersji, filtr): zamknięty. Pozostaje **PID konsumenta dla każdego wejścia** (konsumenci to klasy czytające `cache+8` — dla węzłów `0x56` i `0x45` zamknięte wcześniej, reszta w kolumnie `owners` bez nazwy PID): status PARTIAL.
