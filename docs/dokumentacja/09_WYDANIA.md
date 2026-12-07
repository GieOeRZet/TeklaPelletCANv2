# 09. Procedura wydania

> Dla: **DEWELOPER / właściciel**. Zasady wersjonowania i powiadomień: [docs/AKTUALIZACJE.md](../AKTUALIZACJE.md). Praktyka (sprawdzona): [docs/PRZEWODNIK_PRACY.md, sekcja 6](../PRZEWODNIK_PRACY.md). Zasady pracy agentów: **agenci nie wydają wersji i nie pushują na `main`** - robi to właściciel/koordynator po przeglądzie.

**Spis treści:** [Wersjonowanie](#wersjonowanie) · [Przed wydaniem](#przed-wydaniem) · [Kroki](#kroki-wydania) · [Co powstaje](#co-powstaje) · [HACS](#hacs-i-integracja) · [OTA modułu](#ota-modułu-i-aplikacja) · [Po wydaniu](#po-wydaniu) · [Kanał BETA](#kanał-beta) · [Pułapki](#pułapki)

## Wersjonowanie

- Jeden numer `X.Y.Z` w pliku `VERSION` (korzeń repo). **patch** = poprawki, **minor** = nowe funkcje, **major** = zmiana kontraktu API.
- Z `VERSION` biorą wersję: firmware ESP, aplikacja Android (`versionName`; `versionCode = X*10000 + Y*100 + Z`) oraz **integracja HA** - tu wersję trzeba podbić **ręcznie w trzech miejscach naraz**: `VERSION`, `custom_components/teklapelletcanv2/manifest.json` (`"version"`) i `custom_components/teklapelletcanv2/const.py` (`VERSION`). CI sprawdza zgodność tych trzech wartości.
- Wpis w [docs/CHANGELOG.md](../CHANGELOG.md) pod nagłówkiem **`## X.Y.Z — krótki tytuł`** (format ma znaczenie: workflow wycina sekcję po numerze wersji jako opis wydania, a aplikacja/HA pokazują ją jako „Co nowego”). Dopisz, czy **moduł wymaga OTA** i czy po aktualizacji potrzebny jest restart HA.

## Przed wydaniem

1. Stan repozytorium czysty, praca zatwierdzona na gałęzi roboczej.
2. CI zielone dla ostatniego commita: `host-tests`, `android-build`, `idf-build` (`gh api repos/<właściciel>/<repo>/commits/<sha>/check-runs`). **Uwaga:** commit zmieniający tylko `analiza/` lub dokumentację **nie uruchamia CI** (filtr ścieżek) - wtedy przejdź lokalnie kroki `host-tests` z `ci.yml` (zgodność modelu `cmp`, `validate_ui_model.py`, generatory + `git diff --exit-code`, `compileall`, `node --check`, test rdzenia).
3. Zrzuty z emulatora Androida (CI) obejrzane; karty sprawdzone w DEV.
4. Zmiany wymagające próby na kotle opisane w CHANGELOG jako niesprawdzone.

## Kroki wydania

1. Podbij wersję: `VERSION`, `manifest.json`, `const.py` (jedna wartość we wszystkich).
2. Dopisz sekcję w `docs/CHANGELOG.md`.
3. Commit na gałąź roboczą; `git fetch origin <gałąź> main` i merge; **konflikty w `docs/zrzuty_android/` (bot) rozwiązuj `git checkout --ours docs/zrzuty_android`**; push gałęzi roboczej i poczekaj na CI.
4. **Push na `main`** (`git push origin HEAD:main`). Workflow **Wydanie** (`release.yml`) uruchamia się, gdy na `main` zmieni się plik `VERSION`.
5. Workflow buduje firmware (ESP-IDF, kontrola, że `tekla_pellet.bin` mieści się w slocie OTA 1 900 544 B), APK (podpisany kluczem wydawniczym z sekretów repo; bez sekretów - kluczem debug z ostrzeżeniem) i publikuje wydanie.
6. Sprawdź stronę [Releases](https://github.com/GieOeRZet/TeklaPelletCANv2/releases/latest): tag `vX.Y.Z`, załączniki, opis.

## Co powstaje

Wydanie `vX.Y.Z` z zasobami:

| Zasób | Użycie |
|---|---|
| `tekla_pellet.bin` | firmware do OTA (HA, Android, `ota_upload.py`, moduł sam) |
| `tekla_pellet_flash.bin` | pełny obraz do pierwszego wgrania (USB, web installer) |
| `tekla_pellet_v1_signed.bin` | aktualizacja ze starego firmware PelletCAN v1 (podpis kluczem deweloperskim) |
| `TeklaPellet.apk` | aplikacja Android |
| `latest.json` | manifest sprawdzany przez moduł (`/api/update`) |

Jeżeli wydanie o danym tagu już istnieje, workflow tylko dokłada pakiet `tekla_pellet_v1_signed.bin` (nie nadpisuje reszty).

Osobno: wydanie **`installer-latest`** (obraz dla web installera; publikuje je `firmware-installer.yml` przy zmianach `esp/`, `tools/`, `data/` na `main`) i strona instalatora na GitHub Pages ([docs/WEB_INSTALLER.md](../WEB_INSTALLER.md)). Wydanie `installer-latest` nie jest oznaczane jako „latest”, aby `releases/latest` wskazywało wydanie `vX.Y.Z`.

## HACS i integracja

- HACS (własne repozytorium, kategoria *Integracja*; `hacs.json` w korzeniu) bierze kod z wydań/tagów repozytorium. Po wydaniu w HACS pojawia się aktualizacja; **po aktualizacji restart HA** (właściciel), a w przeglądarce Ctrl+F5.
- Przy automatyzacji przez narzędzia HACS: `update_information`, potem `download` z numerem wersji. Wywołanie `download` bywa kończone timeoutem (60 s), choć instalacja zwykle przechodzi - **nie powtarzaj**, tylko sprawdź `custom_components/teklapelletcanv2/const.py` na HA.
- Karty ładują się razem z integracją (zasób z parametrem `?v=<wersja>`).

## OTA modułu i aplikacja

- **Moduł ESP:** nowe firmware nie trafia do modułu samo. Wgraj je: z HA (encja *Firmware modułu*, hasło urządzenia w opcjach), z Androida (*Zaktualizuj moduł*) lub `python3 tools/ota_upload.py --host <adres-ip-modułu> --latest` (hasło w zmiennej środowiskowej `TPC_PASSWORD` albo interaktywnie - **nie wpisuj go w plikach i dokumentach**). Moduł po wgraniu wraca do poprzedniej wersji, jeśli nie wstanie zdrowo w ok. 30 s. [01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md#6-aktualizacje-firmware-ota).
- **Zmiana tylko po stronie kart/HA** (np. wersje 0.5.30+ bez zmian modułu) - OTA modułu niepotrzebne; podaj to w CHANGELOG.
- **Aplikacja:** użytkownicy pobierają APK z wydania (aplikacja sama powiadamia o nowej wersji). Aktualizacja „na wierzch” wymaga zgodnego klucza podpisu - klucz (plik `.jks` i hasło) trzymaj **poza repozytorium** (utrata = konieczność odinstalowania aplikacji przy kolejnej wersji).
- Wydania nie podpisują firmware kryptograficznie (zob. [06_BEZPIECZENSTWO.md](06_BEZPIECZENSTWO.md#ota)).

## Po wydaniu

Powiadom właściciela, **co musi zrobić po swojej stronie** (restart HA, OTA modułu, nowy APK) i **czego nie sprawdzono** (zapisy na kotle). Zaktualizuj [docs/STATUS.md](../STATUS.md), jeśli zmienił się stan weryfikacji.

## Kanał BETA

Push na gałąź **`beta`** uruchamia w CI job `publish-beta`: tworzy/aktualizuje wydanie `beta` (przedwydanie) z plikiem `tekla_pellet_beta.bin`. Moduł z odblokowanym kontem DEV może pobrać go po HTTPS ([API_ESP.md, pkt 10](../API_ESP.md)). Funkcja deweloperska, niesprawdzona na sprzęcie.

## Pułapki

| Objaw | Przyczyna / rozwiązanie |
|---|---|
| CI nie ruszyło po commicie | zmieniono tylko pliki poza filtrem ścieżek (np. `docs/`, `analiza/`) - uruchom ręcznie (`workflow_dispatch`) lub sprawdź lokalnie |
| host-tests czerwone: wersje | `VERSION`, `manifest.json`, `const.py` nie zgadzają się |
| host-tests czerwone: kopie | zmieniono `data/` lub specyfikację bez regeneracji (uruchom generatory), albo `data/device_model.json` ≠ źródło w `analiza/` |
| Wydanie się nie utworzyło | plik `VERSION` nie zmienił się w pushu na `main` |
| Opis wydania pusty | brak sekcji `## X.Y.Z` w CHANGELOG (workflow wstawia wtedy odnośnik do pliku) |
| Moduł nie widzi nowszej wersji (`http_-1`) | moduł bez internetu - użyj aktualizacji z HA/Androida/skryptu |
| APK nie instaluje się na starym | zmiana klucza podpisu - odinstaluj starą aplikację |
