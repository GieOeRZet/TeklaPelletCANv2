# Web Installer — TeklaPelletCANv2

## Cel

Projekt posiada webowy instalator pierwszego wgrania firmware, podobny w obsłudze do instalatorów ESPHome/WLED.

Instalator działa w przeglądarce przez **Web Serial** i korzysta z **esptool-js**. Nie wymaga osobnej aplikacji ani instalowania Pythona/esptool na komputerze.

## Co robi

1. wykrywa ESP32-C6 przez USB,
2. pobiera najnowszy obraz tekla_pellet_flash.bin z wydania installer-latest,
3. wykonuje pełne kasowanie pamięci flash,
4. zapisuje obraz **od adresu 0x000000**,
5. wykonuje reset ESP.

Obraz tekla_pellet_flash.bin jest wynikiem idf.py merge-bin i zawiera bootloader, tablicę partycji oraz firmware w jednym obrazie.

**Pełne kasowanie jest celowe.** Usuwa także NVS, konfigurację Wi-Fi, hasła, dane OTA i poprzednią konfigurację modułu. Po pierwszym wgraniu moduł powinien być traktowany jak świeży.

## Dostęp

Po uruchomieniu GitHub Pages adres będzie:

https://gieoerzet.github.io/TeklaPelletCANv2/installer/

Jeżeli repozytorium używa innego adresu publikacji, aktualny adres należy sprawdzić w Settings → Pages.

## Wymagania

- komputer z USB,
- XIAO ESP32-C6,
- aktualny Chrome lub Edge z obsługą Web Serial,
- internet podczas pobierania firmware i biblioteki esptool-js.

## Obraz firmware

Workflow .github/workflows/firmware-installer.yml buduje ESP-IDF i publikuje:

- tekla_pellet_flash.bin — obraz do pierwszego wgrania,
- manifest.json — SHA-256 i commit źródłowy.

Wydanie ma stały tag:

installer-latest

Instalator pobiera zawsze ten obraz, więc użytkownik nie musi szukać artefaktu w Actions.

## Ręczny BIN

Instalator zawiera także awaryjny wybór lokalnego pliku .bin. Każdy wskazany plik jest traktowany jako merged image i zapisywany od 0x0 po pełnym wymazaniu.

## Bezpieczeństwo

Instalator nie zna haseł, PIN-ów ani danych kotła. Nie komunikuje się z magistralą CAN. Jego jedynym zadaniem jest flashowanie modułu przez USB.

## Zmiana dokumentacji

Implementacja instalatora jest dodatkowym komponentem repozytorium. Główne instrukcje budowy niezależnej zawierają odnośnik do tego dokumentu.

> Zrzuty CI Androida (nie dotycza instalatora): galaz `screenshots`, opis w `docs/dokumentacja/09_WYDANIA.md`.

## Badanie: skad instalator pobiera plik i co z CORS (2026-12-08)

**Stan dzisiaj.** `web_installer/index.html` pobiera przez `fetch()` dwa pliki z wydania `installer-latest` repo glownego: `https://github.com/GieOeRZet/TeklaPelletCANv2/releases/download/installer-latest/{manifest.json,tekla_pellet_flash.bin}`. Strona jest serwowana z GitHub Pages (`gieoerzet.github.io`, inne pochodzenie niz `github.com`). Wydanie `installer-latest` buduje `firmware-installer.yml` (przy kazdej zmianie `esp/`, `tools/`, `data/`; bez numeru wersji), strone wdraza `pages-installer.yml`.

**Wynik badania (pomiar `curl -I` z naglowkiem `Origin`, bez przegladarki).** Adres `github.com/.../releases/download/...` odpowiada `302 Found` z `Location` na `objects.githubusercontent.com` i **bez naglowka `Access-Control-Allow-Origin`** (to samo dla `releases/latest/download/...` w repo `TeklaPelletCANv2_flash`). Przegladarka wykonujaca `fetch()` z innego pochodzenia wymaga CORS juz na pierwszej odpowiedzi (takze przekierowaniu), wiec **pobieranie z wydania GitHub przez `fetch()` ze strony na `github.io` zwykle konczy sie bledem CORS** (znany problem; GitHub nie daje CORS dla `github.com/.../releases/download`). Nie mam przegladarki w srodowisku agenta, wiec samego bledu nie odtworzylem: **OPEN - wlasciciel sprawdza w Chrome (konsola, zakladka Network) czy dzis przycisk "Polacz i wgraj" pobiera plik**; awaryjnie dziala wybor pliku lokalnego (nie wymaga sieci).

**Do czego sluza dzisiejsze elementy.**
- `installer-latest` - jedyne zrodlo obrazu dla instalatora; **nie jest zbedne**, dopoki instalator pobiera plik sam. Zbudowane z kazdego commitu na `main`/galezi roboczej, a nie z wydania - nie ma gwarancji, ze to ta sama wersja co wydanie.
- `pages-installer.yml` - publikuje sama strone (`/installer/`) przy zmianie `web_installer/`.
- `pages.yml` - **inna rzecz**: reczny podglad WWW lite z atrapa API (`tools/build_lite.py`), dodatkowo kopiuje instalator pod `/installer`; przy recznym starcie nadpisuje strone z `pages-installer.yml` (jedna strona Pages na repo). Nie dotyczy wydan.

**Docelowe rozwiazanie (propozycja, nie wdrozone).** Strona instalatora w publicznym repo `TeklaPelletCANv2_flash` na GitHub Pages **razem z plikiem firmware obok** (to samo pochodzenie, brak CORS): job `publish-firmware` w `release.yml` po wydaniu kopiuje do galezi `gh-pages` repo flash: `index.html` (z `web_installer/`), `tekla_pellet_flash.bin`, `manifest.json` (rozmiar, SHA-256, wersja z `versions/firmware`); `index.html` pobiera `./tekla_pellet_flash.bin` i `./manifest.json` (adresy wzgledne). Skutki: instalator zawsze zgodny z ostatnim wydaniem firmware (numer wersji w manifescie), zbedne staja sie `installer-latest` i `firmware-installer.yml` (drugi pelny build ESP-IDF), `pages-installer.yml` i instalator w `pages.yml`; repo glowne moze byc prywatne. Wymaga: wlaczenia Pages w repo flash (Settings -> Pages -> galaz `gh-pages`), zmiany `RELEASE`/`MANIFEST` w `index.html` na adresy wzgledne, aktualizacji adresu w `docs/dokumentacja/01_INSTALACJA_MODULU.md`. Do czasu zatwierdzenia przez wlasciciela **workflowy `firmware-installer.yml`, `pages-installer.yml`, `pages.yml` zostaja bez zmian**. Alternatywa bez zmian w repo flash: maly proxy CORS (Cloudflare Worker) - odradzane (zewnetrzna zaleznosc).

## Porządki workflow (2026-12-21)
`firmware-installer.yml` i `pages-installer.yml` uruchamiają się teraz **tylko po pushu na `main`** (oraz ręcznie, `workflow_dispatch`); wcześniej budowały też z gałęzi roboczej, dublując kompilację ESP z `ci.yml` (`idf-build`) i mogąc nadpisać publiczną stronę instalatora niewydanym kodem. Konsekwencja: `installer-latest` i strona `/installer/` odpowiadają kodowi z `main` (wydanemu), a nie gałęzi roboczej. Nie usunięto workflow: instalator wciąż pobiera obraz z wydania `installer-latest` repo głównego (brak CORS dla `TeklaPelletCANv2_flash`, patrz wyżej), więc usunięcie byłoby możliwe dopiero po przeniesieniu instalatora do repo `flash` (strona `gh-pages` z firmware obok) i wtedy też repo główne może zostać prywatne.
