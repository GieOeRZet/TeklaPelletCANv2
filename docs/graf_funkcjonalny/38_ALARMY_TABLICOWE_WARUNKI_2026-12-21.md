# 38. Alarmy „tablicowe”: kody liczone z indeksu/węzła i ich warunki (G09) — 2026-12-21

STATIC (disasembler; adresy runtime); nazwy kodów z `alarm_codes_verified.json`. Rozwiązuje trzy „dynamiczne” callsite'y `0x0806E928/0x0806E9A6/0x0806E9F4` oraz callsite'y monitorów/watchdogów, które CSV pokazywał jako pojedyncze kody (123, 110). Wzór wspólny: kod = stała + indeks obiektu; wywołanie raise/clear co 10. przebieg (1 s) po warunku stanu.

## Brak komunikacji z modułem (watchdog/monitor modułów CAN)
- Klasa A `0x0801E878` (moduły CAN IO 0–7 i BIG): licznik ciszy `[+0x14C+0x1C]` rośnie co przebieg do `0x12C` (300 przebiegów = **30 s**) → flaga „timeout” (`[+6+4]`); **raise: węzeł `0x40..0x47` → kod `100..107`, węzeł `0x56` → `110`** (`0x0801E982..9CE`), gdy timeout = 1 **i moduł jest „oczekiwany” (`[+6] = 1`**, ustawiane przez autokonfigurację, doc 26), sprawdzane gdy `licznik mod 10 == 0` i licznik ≥ 0x33. **clear**: timeout = 0 lub moduł nieoczekiwany (`0x0801E9D4..`).
- Klasa B `0x0801DE44` (moduły Mini `0x78..0x7F`): to samo z progiem `0x64` (100 przebiegów = **10 s**); kod `116 + (węzeł − 0x78)` → **`116..123`** (`0x0801DEB2..DEF4`).
- Lambda `115` (`0x08073D38`, zgłoszenie `0x08073D68`) [STRONG, 2026-12-28]: moduł włączony (`0x2123` = 1) i przez 100 przebiegów (ok. 10 s) brak ramek → zgłoszenie; kasowany po powrocie ramek albo przy `0x2123` = 0.
- To łączy się z profilem: moduł „oczekiwany” = flaga z `0x0802847C` (doc 26), więc zmiana konfiguracji sprzętowej włącza/wyłącza alarmy komunikacji.
- Odświeżanie ramek wyjściowych: ten sam tick (`0x0801E878`) wysyła ponownie każdą z 4 ramek RPDO modułu co **50 przebiegów (5 s)** — to okresowe „podtrzymanie” obok wysyłki przy zmianie (doc 19).

## Obwody CO (funkcja `0x0806E834`, indeks obiektu `idx` = 0..3)
| kod | znaczenie (z katalogu) | warunek (wg kodu) |
|---|---|---|
| `20 + idx` (20..23) | uszkodzenie czujnika pokojowego CO1..4 | status czujnika (getter wirtualny) ∈ {1, 2} i konfiguracja czujnika pokojowego aktywna (`0x0806E8F4..92C`) |
| `24 + idx` (24..27) | uszkodzenie czujnika temperatury CO1..4 | status czujnika zasilania obiegu ∈ {1, 2} (`0x0806E8D4..8EE`); clear gdy status 0 |
| `80 + idx` (80..83) | przekroczenie temp. maksymalnej CO | T zasilania > `(ustawienie + 10)·10` d°C przez ponad 1200 sprawdzeń co 1 s = **20 min** (`0x0806E9D0..0x0806E9F4`) [STRONG, poprawione 2026-12-28]. Spadek temperatury zeruje tylko licznik i **nie kasuje** aktywnego alarmu; kasuje go potwierdzenie (kody 80–83 są w tablicy `0x08025230`), brak lub awaria czujnika zasilania albo wyłączenie obiegu z konfiguracji. (ESTYMA_RE `ALARMY.md:145` podaje samoczynne kasowanie; to błąd.) |
| `251 + idx` (251..254) | słaba bateria czujnika pokojowego 1..4 | typ czujnika = 5 (radiowy), wartość baterii `< 0x7D0` (2000 mV), status ≠ 3, opóźnienie `0x2A30` = 10800 sprawdzeń co 1 s (**3 h**) (`0x0806E982..9A6`) |
Kody stałe: `250` słaba bateria czujnika zewnętrznego i `36` (`0x08028714`, wspólny `bl` dwóch ścieżek, doc 25).

## Czujniki temperatury z kodem stałym (wzorzec statusu)
Bufor `31/32` (`0x080266B8`), solar `40/41/42` (`0x08073898`), CWU `30` (`0x08071DD4`): **status czujnika = 0 → clear, 1 lub 2 → raise**, inne wartości (np. „nieskonfigurowany”) → bez akcji; status wynika z kontroli zakresu surowego ADC kanału wejściowego (`wartość − 0x33 ≥ 0xF6D` → błąd, doc 30). Dokładne znaczenie kodów 1 vs 2 (zwarcie/przerwa) nie jest rozróżnione w kodzie panelu (obie dają ten sam alarm).

## Status G09
**Zamknięta** w zakresie „producenci i kody”: wszystkie callsite'y raise mają rozstrzygnięty kod (stały lub wzór z indeksu/węzła); katalog w `alarm_producers_v2.csv` (kolumna `code_formula`). Poza zakresem: powiązanie alarm → widget UI (osobna warstwa UI, doc 06) i dokładna semantyka statusów czujnika 1/2.

Uwaga: kod `0x0801E9D0`/`0x0801DEF4` w `alarm_producers_v2.csv` pokazuje po jednym kodzie reprezentatywnym; pelny zakres dla obu klas w kolumnie `code_formula`.
