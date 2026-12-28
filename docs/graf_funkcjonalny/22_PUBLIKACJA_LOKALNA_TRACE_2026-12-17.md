# 22. Publikacja lokalnej zmiany parametru → adapter TX → kolejka (G06) — 2026-12-17

Trace emulatorowy (`analiza/tools/publish_probe_trace.py ../FW2213TK_kopia.bin`; harness funkcyjny, MEASURED) + disasembler adaptera `0x0807E59C` (STATIC); adresy runtime.

## Zmierzony łańcuch (jedna zmiana `Language` 0→7)
| krok | hook | LR | r0 | rekord |
|---|---|---|---|---|
| callback managera `0x08020FCE` → publisher `0x0802117C` | publisher_entry | `0x08020FDD` | manager `0x20008D84` | — |
| publisher → **adapter TX `0x0807E59C`** | tx_adapter_entry | `0x080211DD` (BL tuż przed końcem publishera) | sink `0x20008D60` | StdId `0x584`, dane `00 07 00 00 00 01 42 00` |
| adapter → **queue-send `0x08067224`** | queue_send_entry | `0x0807E609` (BL na `0x0807E604`) | uchwyt (w harnessie 0: kolejka nie utworzona) | StdId `0x584`, `42 03 00 01 07 00 00 00` |
Po zmianie: 1 wejście adaptera i 1 queue-send; w kolejnych 200 tickach (bez zmiany) 0 nowych ramek (publisher woła się cyklicznie, ale shadow nie różni się od wartości). **To rozstrzyga konflikt PASS 20/125 vs „adapter tylko 0x0604”: adapter przepuszcza 0x0584 (gdy bramka otwarta, niżej) i jest jedynym ogniwem przed kolejką TX.**

## Adapter `0x0807E59C` (STATIC)
- Kopiuje rekord 20 B z `r1` (u16 StdId, dlc, 8 B danych) do ramki na stosie, ładuje uchwyt z **`[0x200244EC]`** (w migawce po starcie `0x20004DE8` = kolejka FreeRTOS TX) i wywołuje `xQueueGenericSend(handle, &ramka, ticks=1, pos=0)` (`0x0807E604`).
- **Bramka:** wysyła, gdy `(poller+9 == 0 && poller+0xA == 1)` **albo** StdId = `0x0604`; w przeciwnym razie ramka jest po cichu porzucana (`0x0807E5E4..F8`). `poller+9`=1 ustawia odbiór RPDO `0x240..0x257` (`0x08072A9E..A8`), zeruje się, gdy od ostatniej ramki RPDO minęło >100 ticków (10 s); `poller+0xA`=1 po 0x1F ticków od startu. W migawce po starcie: `+9=0`, `+0xA=1` → bramka otwarta.
- **Wniosek (MEASURED w emulacji, `analiza/tools/fwgraph_gate_test.py`; interpretacja poprawiona 2026-12-28):** ramki `0x240..0x257` nadaje sam panel (węzeł 4), więc bramka reaguje na OBCE ramki, czyli na drugi sterownik. Od takiej ramki panel przez ponad 100 tików (10 s) nie nadaje niczego poza `0x0604`: ani `0x0584`, ani ramek wyjść (`0x201`, `0x24x`–`0x55x`), ani heartbeatu `0x704`. Na zwykłej magistrali z jednym panelem bramka jest otwarta i publikacje `0x0584` wychodzą.

## Pomiar bramki (UiSession, pełny emulator panelu, MEASURED)
Zmiana `Language` w pamięci: **bez RPDO** na magistrali → 7 ramek `0x584/0x42` w 2500 ticków (m.in. `42 03 00 01 03 00 00 00` = PID 3 → 3); **z RPDO `0x256` co 500 ticków** → **0 ramek**. Bramka adaptera działa tak, jak wynika z kodu.

## Status G06
**Zamknięta (STATIC + MEASURED):** caller adaptera = publisher `0x0802117C` (LR `0x080211DD`), caller queue-send = adapter (LR `0x0807E609`), uchwyt = slot `0x200244EC` (runtime `0x20004DE8`), bramka potwierdzona pomiarem. Pozostaje: dokładny próg wygaszenia (>100 ticków = 10 s) zmierzony tylko pośrednio (z kodu `0x08072A6C..A78`).
