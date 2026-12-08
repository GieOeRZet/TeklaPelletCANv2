# Changelog - firmware modulu (TeklaPelletCANv2_flash)

Osobna linia wersji (plik `versions/firmware`); historia wspolna wszystkich komponentow do 0.5.47: [CHANGELOG.md](CHANGELOG.md). Format sekcji: `## X.Y.Z - tytul` (workflow wydania wycina sekcje po numerze wersji).

## 0.5.48 — skale i klucze z RE

- Bufor: czujniki T1–T3 (PID 0x3171–3) w katalogu kluczy ze skalą ÷10 i jednostką °C (format „%d.%d°C”, zmierzone w RE).
- Katalog kluczy uzupełniony o nowe parametry z RE (stan WiFi i sygnał kotła, Bufor, Info, serwis) i **zamrożony** (655 par klucz → PID); generator przerywa, gdy zamrożony klucz zniknie albo zmieni PID.
- Bez zmian w protokole i endpointach (zmiany addytywne).

## 0.5.47 — firmware: parametry nieobecne (ABSENT), skale dziesietne
Punkt startowy osobnej linii wersji firmware (wczesniej wspolny numer z aplikacja i HA).

### parametry nieobecne
**Modul ESP: OTA zalecane** (kontrakt addytywny, zgodny wstecz; klienci bez obslugi `absent` dzialaja jak dotad).
- **ESP:** rozroznienie ABSENT (nie ma w kotle) / PENDING / chwilowy blad: PID jest nieobecny po 3 kolejnych nieudanych odczytach przy zywej magistrali albo od razu po SDO abort `0x06020000`/`0x06090011`; martwa magistrala nie oznacza niczego; powrot po pierwszym udanym odczycie; ponowne proby co 120 s; stan tylko w RAM. Pole `absent` w `/api/params`, `/api/p`, `/api/state`, `/api/v` i ramka WS `{"t":"absent"}` (`docs/PARAMETRY_NIEOBECNE.md`, `docs/API_ESP.md` 6b). Logika w `tekla_core/absent.hpp` z testami natywnymi.
- **Skale dziesietne (STRONG, konwencja nazw producenta):** `[dC]`, `[d%]`, `[dm/s]`, `[0.1%]` bez `format.scale` = 1/10: `0x200A-0x200C`, `0x2166-0x2169`, `0x2305-0x2308`, `0x371B-0x371D`. Zapisywalne (`0x2166-2169`, `0x2305-2308`, `0x371B`) maja kodowanie zapisu x10 takze w `/api/param/<pid>` (wartosci surowe 300 -> 30,0). `0x2120` i `0x371F` bez zmian (niepotwierdzone). Wartosc `>= 1500` dC z `0x200A-0x200C` = brak czujnika (v1: surowe 19990).
- **Atrapa/e2e:** symulacja kotla ze starszym firmware i test kontraktu `absent` (REST + WS, powrot po aktualizacji).

Wczesniejsze zmiany firmware (0.5.46 i starsze): [CHANGELOG.md](CHANGELOG.md).
