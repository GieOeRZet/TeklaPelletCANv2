# Audyt aplikacji Android i integracji HA — 2026-12-22

Zakres: `Source.kt`, `Compat.kt`, `Model.kt`, `App.kt` (listy, harmonogram, alarmy, test wyjść, okna), `DevicesUi.kt`, `InternetUi.kt`; `custom_components/pelletcan/*.py`, katalog encji; `web.cpp`, `auth.cpp`, `net.cpp`; zgodność z `docs/API_ESP.md`. Kart HA nie przeglądano od nowa (`AUDYT_CLASSIC_2026-12-07.md`, testy w CI). Poprawki są na gałęzi roboczej, niewydane; Android i firmware zweryfikowane kompilacją, nie na sprzęcie.

| # | Gdzie | Błąd | Dowód | Stan |
|---|---|---|---|---|
| 1 | Android | synchronizacja zegara wysyłała UTC, a kocioł trzyma czas lokalny: cofnięcie zegara i harmonogramów o 1–2 h | MEASURED: `0x2165` z kotła = 06:24 przy 05:28 UTC; RE PASS 62 | poprawione |
| 2 | Android | temperatura pokojowa `0x2016–9` i solary `0x2102–4` bez dzielenia przez 10 | MEASURED: `rules.json` (234 → 23,4), `live_SOLARY.json` (553 → 55,2) | poprawione |
| 3 | Android | harmonogram edytowalny przed odczytem: zapis kasował dzień | kod | poprawione |
| 4 | Android | wersja „TeklaPellet 0.1” wpisana na stałe; opis „pomarańczowe” przy niebieskim motywie; wiersz „Potrzebna” | kod, RE CWU | poprawione |
| 5 | Moduł | pierwsza konfiguracja: skan Wi‑Fi wymagał tokenu, którego nie ma; 401 kasowało formularz | kod | poprawione |
| 6 | HA | ponowne parowanie: `KeyError: id`, gdy moduł był offline przy otwarciu okna | kod | poprawione |
| 7 | HA | „Nazwa” CO jako liczba 0…4294967295 z możliwością zapisu | kod, `CoName` | usunięta z katalogu |
| 8 | HA | średni tlen `0x3613–6` 10 razy za duży | MEASURED: `list_scales.json` | poprawione |
| 9 | HA | `confirm_alarm` bez obsługi błędu odczytu alarmów | kod | poprawione |
| 10 | CI | `host-tests` czerwony (brak `schema_version` w `outputs_rpdo_map.json`), przez co dalsze kroki testu nie działały | log CI | poprawione |

## Zostaje (do decyzji lub drobne)
- Android: gdy odczyt alarmów się nie uda, ekran pokazuje „Brak alarmów” zamiast błędu (portal WWW rozróżnia).
- Android: zapis harmonogramu wymaga PIN-u poziomu 1; karty i portal nie wymagają.
- HA: czujnik „Alarm” patrzy tylko na najnowszy wpis; starszy, wciąż aktywny alarm go nie włączy.
- HA: zapis z karty może zrobić każdy zalogowany użytkownik (otwarte od 2026-12-07).
- `0x2254` „Moc dmuchawy modulacja” w katalogu HA wskazuje stan dmuchawy, nie krzywą.
