# Temperatura zewnętrzna i sezon lato/zima — odczyt z kodu FW2213TK (2026-12-16)

Źródło: binarka, `analiza/tools/bin_arm_dump.py --this r0=0x20024630`. Obiekt temperatury zewnętrznej `0x20024630`; tick `0x0806EA62`, odczyt czujnika `0x0806EA96`, decyzja sezonu `0x0806EAC8`, predykat lata `0x0806EAF0`. Etykieta: **STRONG** (kod); zgodność z odczytem właściciela.

## 1. Pola obiektu
| offset | RAM | PID | znaczenie |
|---|---|---|---|
| +0x0C | `0x2002463C` | `0x215F` | temperatura zewnętrzna chwilowa [dC] |
| +0x0E | `0x2002463E` | `0x3721` | temperatura uśredniona [dC] |
| +0x12 | — | — | status czujnika (0 = OK) |
| +0x13 | `0x20024643` | `0x2164` | „Weather validity left time [min]” (licznik) |
| +0x1C | `0x2002464C` | `0x3729` | **Is summer time** |
| +0x1D | `0x2002464D` | `0x372A` | **próg lata** [°C] |

## 2. Tick (`0x0806EA62`)
Co wywołanie: licznik this+0x1A rośnie; po 600 (≈ 60 s) licznik zeruje się i `0x2164` maleje o 1 (do 0). Następnie `0x0806EA96` pobiera pomiar z obiektu czujnika (metody wirtualne): `0x215F` (+0xC), `0x3721` (+0xE), status (+0x12); do obu dodawana jest korekta (pole +0x10 = **`0x3747` „Outside calibration [dC]”** (`0x20024640`, s16, −30..+30, czyli ±3,0 °C)). Uśrednianie (okres `0x3720` godzin) wykonuje obiekt czujnika, nie ten tick.

## 3. Sezon (`0x0806EAC8`)
- `0x3721` ≥ 10·`0x372A` → **lato** (`0x3729` := 1);
- `0x3721` ≤ 10·(`0x372A` − 2) → **zima** (`0x3729` := 0);
- pomiędzy: bez zmian (histereza 2 °C).
Predykat `0x0806EAF0` zwraca `0x3729` ≠ 0. Używają go obieg CO (zob. `RE_OBIEG_CO_Z_KODU_2026-12-16.md`: lato wymaga także `0x3505` ≥ 1 i `0x2315` = 1 — do weryfikacji w kodzie obiegu) i CWU (`RE_CWU_Z_KODU_2026-12-16.md` §4).

## 4. Dane z kotła właściciela (odczyt tylko do odczytu, 2026-12-16)
`0x215F` = 19 i `0x3721` = 19 w **dC** (1,9 °C; encja HA „Temperatura zewnętrzna” pokazuje 1,7–1,9 °C po skali ×0,1), `0x372A` = 18 °C (180 dC), `0x3729` = 0. Wg §3: 19 dC < 180 dC → **zima** → `0x3729` = 0 ✔ (zgodne z odczytem). Uwaga: liczby 0x215F/0x3721 zwracane przez moduł są w dC (jak w modelu), próg `0x372A` w °C — kod porównuje `10·0x372A` z dC.

## 5. Otwarte
- ~~Pole korekty +0x10~~ ZAMKNIĘTE [MEASURED w danych]: **`0x3747` „Outside calibration [dC]”** (`0x20024640`, s16, −30..+30, czyli ±3,0 °C), dodawane do `0x215F` i `0x3721` (`0x0806EAB6..0x0806EAC4`).
- Uśrednianie `0x3720` (godziny) w obiekcie czujnika (klasa wejścia).
- Warunki lata w obiegu CO (`0x3505` ≥ 1 i `0x2315` = 1) — odczytać w kodzie obiegu (`0x0806E4BC..0x0806E4D8` używa `0x806EAF0`).
