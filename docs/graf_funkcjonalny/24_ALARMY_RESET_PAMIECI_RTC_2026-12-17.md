# 24. Menedżer alarmów: reset pamięci (PID 0x404E), źródło next/count, wskaźnik RTC (G10) — 2026-12-17

Obiekt `0x20021E90`, tick `0x08024E6C` (STATIC + RAM snapshot; adresy runtime). Odnosi się do `12_ALARM_SUPERVISION_GRAPH_AUDIT.md` §7 i `RE_ALARMY_WARUNKI_2026-12-14.md`.

## Układ obiektu (potwierdzone polami PID)
`+0x0C` tablica 20 rekordów × 0x18 B (bity: 0–15 kod, 16 aktywny, 17 oczekuje na potwierdzenie; `+0x10` czas wystąpienia = PID `0x4024..`, `+0x14` czas potwierdzenia = `0x4038..`; PID `0x4010/0x4011` = rekordy 0/1), **`+0xFC` = PID `0x404C` „next index”** (storage `0x20021F8C`), **`+0xFD` = PID `0x404D` „number of alarms”**, **`+0x104` = PID `0x404E` „Request reset alarm memory”** (storage `0x20021F94`), `+0x108` = wskaźnik RTC, `+0x10C` = obiekt konfiguracji `0x20021FA0`.

## Tick (co przebieg; ostatnia część co 10 przebiegów = 1 s)
1. Dla każdego z 20 rekordów: jeśli bit 17 ustawiony (oczekuje na potwierdzenie): `+0x14 ← [RTC+0xC]` (czas potwierdzenia), po czym dla 14 kodów z tabeli (`0x08024E80` + `0x3AC`) rekord o pasującym kodzie jest zdejmowany z aktywności (bit 16 zerowany), a na końcu bity 17 i 18 rekordu zerowane (`0x08024ED2`). (Zgodne z moimi wcześniejszymi ustaleniami: ACK panelu zeruje bit 17.)
2. Liczy rekordy z niezerowym czasem wystąpienia → **`0x404D` (`+0xFD`)** (`0x08024EE6`) — to jest jedyny writer licznika; **`0x404C` (`+0xFC`)** jest pozycją zapisu w ringu (ustawianą przez raise `0x08025198`, zerowaną/ustawianą na 1 przez reset).
3. **Reset pamięci alarmów:** co 1 s: `0x08024F00 bl 0x08024FBE` (kontrola spójności ringu: dla liczby rekordów <0x14 i ≠0 skan 20 pozycji szukający rekordu z kodem i czasem niezerowymi; wynik niezerowy ⇒ reset) **albo** `0x404E == 1` (`0x08024F08`). Reset `0x08024F98`: zeruje wszystkie 6 słów każdego z 20 rekordów (10 iteracji × 2 rekordy), ustawia **`0x404C = 1`**, **`0x404D = 0`**, a po powrocie **`0x404E ← 0`** (`0x08024F16`) — flaga jest jednorazowa.
4. Dalej: wskaźnik stanu alarmów dla sygnalizacji (`0x08024F18..`): kody stanu 3/4 (alarm krytyczny), 2/1/5 — przekazywane do `0x0801D9D4` (obiekt `[this+8]`), 0 gdy brak aktywnych.

## Wskaźnik RTC (zamknięte)
`[0x20021E90+0x108] = 0x20008D1C` (migawka RAM) = obiekt RTC z listy schedulera (klasa „RTC” `0x08072638`, doc 08); znacznik czasu = `[RTC+0xC]` (migawka: `0x3A259880` — wartość startowa emulatora, nie czas rzeczywisty).

## Status G10
Zamknięta: skutek `0x404E` (czyszczenie 20 rekordów, `0x404C=1`, `0x404D=0`, flaga zerowana), jedyny writer `0x404D` (`0x08024EE6`), obiekt RTC (`0x20008D1C`). Otwarte w szczególe: dokładna reguła `0x08024FBE` (kiedy kontrola spójności wymusza reset) i zdarzenia kasujące `0x404C` poza resetem.
