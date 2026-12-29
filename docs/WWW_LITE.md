# Portal WWW modułu PelletCAN

Stan 2026-12-28: portal jest **wkompilowany w firmware i wydany w 0.5.52**. Sprawdzony na atrapie z prawdziwym kontraktem API (`ui/lite/e2e.js`, 49 sprawdzeń) i skompilowany w CI; **nieuruchamiany na prawdziwym module**. Decyzja właściciela 2026-12-22: moduł ma własny portal (zmienia dawną zasadę „ESP nie serwuje UI”).

## Co to jest
Jedna strona pod adresem modułu (`http://<adres>/`, w trybie AP `http://192.168.4.1/`). Prawie odpowiednik aplikacji: te same kolory (jasny/ciemny z `Theme.kt`), bez grafik; zamiast obrazka kotła **nazwa modelu** (`0x0004` → tabela 23 modeli). Czysty JS, zero zasobów z internetu. Zastąpiła starą stronę serwisową (`service_page.hpp`, usunięta) i obejmuje wszystkie jej funkcje.

| Miejsce | Zawartość |
|---|---|
| Pulpit | model, stan palnika, temperatura i zadana, zewnętrzna/pora roku, zasilanie (z potwierdzeniem), alarm, kafle ekranów wg konfiguracji kotła, paliwo (ustawienie ilości, „Podaj paliwo”) |
| Ekrany kotła | wartości i wyjścia, program, harmonogram tygodniowy, nastawy poziomu 0, po PIN-ie grupy poziomów 1–3 (jak panel); nazwa obwodu CO, wykresy wentylatorów jako 5 punktów |
| Menu | kolejność i poziomy z `menu_rows` panelu: alarmy (z potwierdzaniem), informacje, konfiguracja, PIN; od poziomu 1 język, alarm dźwiękowy, test wyjść, statystyki, sieć CAN, internet kotła |
| Moduł | dostęp, aktualizacja (wydanie z GitHub albo plik `.bin`), zegar kotła, Wi‑Fi, adres IP z potwierdzeniem, nazwa, hasło, kod odzyskiwania, sparowani klienci, diagnostyka i dziennik, restart, reset; po PIN-ie deweloperskim konto DEV i BETA |
| Pierwsza konfiguracja | wybór sieci, hasło, kod odzyskiwania; próba połączenia i uzyskany adres IP (od 0.5.60) |

## Zasady
- **Żadnych zapisów automatycznych.** Zapis nastawy = okno i „Zapisz”; przełączniki zapisują po dotknięciu; zasilanie i test wyjść pytają. Edycja jest zablokowana, dopóki wartość nie została odczytana.
- **Dostęp:** logowanie hasłem = sesja tylko do odczytu, token w `sessionStorage` (do zamknięcia karty). „Zapamiętaj tę przeglądarkę” = parowanie z zapisem, token w `localStorage` (zajmuje jedno z 8 miejsc klientów). Hasło nie jest zapisywane; operacje serwisowe pytają o nie co 5 min.
- PIN-y sprawdza strona (`data/access_levels.json`), poziom wygasa po 5 min bezczynności.
- Zmiana IP: odnośnik do nowego adresu przenosi token w kotwicy `#ip=` (nie trafia do serwera, od razu usuwany z paska) i wysyła `POST /api/net/confirm`.
- Tekst z sieci tylko przez `textContent`; nagłówek CSP pozwala łączyć się wyłącznie z modułem i zabrania osadzania w ramce.
- Zapytania idą **kolejno jednym gniazdem** (serwer modułu jest jednowątkowy): `/api/state` co 3 s, brakujące wartości widoku co 3 s (do 10 razy), potem co 12 s; alarmy co 20 s; karta w tle nie odpytuje.
- Reguły widoczności i skale = `Compat.kt` (surowe dC dla `0x3171–3`, `0x200A–C`, `0x2016–9`, `0x2102–4`; CO n = PID bazowy + n − 1). `absent` ukrywa wiersz.

## Pliki
```
ui/lite/src/{index.tpl.html,app.css,app.js}   źródła
ui/lite/src/mock.js                           atrapa w przeglądarce (tylko demo)
tools/build_lite.py [--check]                 dane z ui/gen + data/ -> esp/main/portal.html.gz (firmware) i ui/lite/dist/index.html (demo)
ui/lite/e2e.js [--shots]                      test na tools/mock/server.js; zrzuty: docs/zrzuty_www_lite/
esp/main/web.cpp h_page                       GET / i /index.html, gzip wprost z flash
```
Po zmianie źródeł albo danych: `python3 tools/build_lite.py` i commit `portal.html.gz` (CI: `--check` + e2e). Rozmiar: ok. 82 KB, **27 KB po gzip** (limit 40 KB; stara strona zajmowała 13 KB). Slot OTA miał 22 % zapasu.

Podgląd bez modułu: otwórz `ui/lite/dist/index.html` (parametry w `mock.js`) albo `cd tools/mock && node server.js` i `http://localhost:8099/` (hasło `demo`, `MOCK_SETUP=1` = pierwsza konfiguracja).

## Czego nie ma / do sprawdzenia
- Bez wykresów historii, tabel nastaw z kalkulatorem i Bluetooth (zostają w aplikacji).
- Na module sprawdzić: czas ładowania i pamięć (`heap_min`), pracę równolegle z HA i aplikacją, wgranie pliku, zmianę IP, pierwszą konfigurację na telefonie w trybie AP.
- Portal używa PID-ów, nie kluczy (etap 4 planu kluczy).
