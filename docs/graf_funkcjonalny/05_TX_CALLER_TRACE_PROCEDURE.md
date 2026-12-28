# Następny eksperyment: trace callerów publikacji TX

Narzędzie: `analiza/tools/publish_probe_trace.py`.

## Cel

Rozstrzygnąć konflikt pomiędzy:
- PASS 20/38/125: local-change publisher → sink `0x20008D60` → `0x0806E59C` → TX queue;
- CAN-WRITE-ATTACK-01: `0x0806E59C` wymaga wejściowego StdId `0x0604`, podczas gdy local-change frame ma StdId `0x0584`.

## Uruchomienie

Z katalogu `analiza`:

```bash
python3 -I tools/publish_probe_trace.py FW2213TK_kopia.bin out/publish_probe_trace.json
```

Skrypt używa istniejącego `emu_startup.py` i wykonuje analogiczny eksperyment jak `publish_probe.py`: 200 ticków baseline, zmiana Language 0→7, 200 ticków, kolejne 200 ticków bez zmiany.

## Hooki

Wszystkie adresy w skrypcie są RUNTIME:
- publisher `0x0802117C` (PROJECT `0x0801117C`);
- adapter `0x0807E59C` (PROJECT `0x0806E59C`);
- queue send `0x08067224` (PROJECT `0x08057224`).

Dla każdego hooka zapisuje:
- PC hooka;
- R0–R3, SP, LR;
- kandydat call-site `LR-4` (tylko pomocniczo; nie jest dowodem dla tail branch);
- rekord 20 B wskazywany przez R1, jeśli jest dostępny;
- StdId, DLC, Data i metadata.

Hook queue zachowuje zachowanie poprzedniego probe: zwraca sukces kolejki i wraca przez LR. To nadal emulatorowy test z kontrolowanym stubem, nie test fizycznej magistrali.

## Kryteria interpretacji

| Obserwacja po zmianie | Wniosek |
|---|---|
| publisher entry + adapter entry z 0x0584 + queue entry | potwierdza adapter dla 0x0584; wymaga ponownego audytu warunku StdId w 0x0806E59C |
| publisher entry + brak adapter entry + queue entry 0x0584 | istnieje inny caller/adapter; śledzić LR/PC i raw call-site |
| adapter entry z 0x0604, a queue 0x0584 od innego zdarzenia | rozdzielić dwie niezależne ścieżki |
| publisher entry bez queue entry | prześledzić warunek/shadow/guard i stan providera |
| queue entry bez publisher entry | baseline lub inny producent; analizować osobno |

`LR-4` nie jest automatycznie call-site dla tail branch `B.W`. Jeśli wynik wskaże taką ścieżkę, należy sprawdzić listing RAW i zachowany LR z poprzednich ramek.

## Bezpieczeństwo i ograniczenia

- Tylko emulator, bez połączenia z kotłem.
- Skrypt nie wykonuje SDO/CAN write na urządzeniu.
- Wymaga oryginalnej binarki o SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`.
- Skrypt został dodany do repo, ale nie został uruchomiony w tej sesji: canonical BIN nie jest dostępny w środowisku wykonawczym. Nie przedstawiam wyniku eksperymentu, dopóki nie zostanie rzeczywiście uruchomiony.
