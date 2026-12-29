# 09. Procedura wydania

> Dla: **DEWELOPER / właściciel**. Zasady wersjonowania i powiadomień: [docs/AKTUALIZACJE.md](../AKTUALIZACJE.md). Praktyka (sprawdzona): [docs/PRZEWODNIK_PRACY.md, sekcja 6](../PRZEWODNIK_PRACY.md). Zasady pracy agentów: **agenci nie wydają wersji i nie pushują na `main`** - robi to właściciel/koordynator po przeglądzie.

**Spis treści:** [Wersjonowanie](#wersjonowanie) · [Przed wydaniem](#przed-wydaniem) · [Zgodność API](#zgodnosc-miedzy-komponentami-numer-api) · [Proces per komponent](#proces-wydania-per-komponent-krok-po-kroku) · [Co powstaje](#co-powstaje) · [HACS](#hacs-i-integracja) · [OTA modułu](#ota-modułu-i-aplikacja) · [Po wydaniu](#po-wydaniu) · [Kanał BETA](#kanał-beta) · [Pułapki](#pułapki)

## Wersjonowanie

Trzy komponenty, **trzy niezalezne linie wersji** (decyzja wlasciciela 2026-12-08). Wydanie jednego nie wymusza wydania pozostalych. Punkt startowy: wszystkie trzy = 0.5.47.

| Komponent | Plik wersji (zrodlo prawdy) | Repo publiczne wydan | Changelog (= `CHANGELOG.md` w repo publicznym) |
|---|---|---|---|
| firmware modulu ESP | `versions/firmware` | `TeklaPelletCANv2_flash` | [CHANGELOG_FIRMWARE.md](../CHANGELOG_FIRMWARE.md) |
| aplikacja Android | `versions/android` | `TeklaPelletDROIDv2` | [CHANGELOG_ANDROID.md](../CHANGELOG_ANDROID.md) |
| integracja HA + karty | `versions/ha` | `TeklaPelletHA_v2` | [CHANGELOG_HA.md](../CHANGELOG_HA.md) |

- Format: `X.Y.Z`, jedna linia, bez prefiksu `v` (tag w repo publicznym: `vX.Y.Z`). **patch** = poprawki, **minor** = nowe funkcje, **major** = zmiana kontraktu API (wtedy zmienia sie tez numer API, nizej).
- Skad czytana jest wersja: firmware - `esp/CMakeLists.txt` (`PROJECT_VER`) i `esp/main/CMakeLists.txt` (`TPC_FW_VERSION`, pole `fw` w `/api/info`) czytaja `versions/firmware`; Android - `android/app/build.gradle.kts` czyta `versions/android` (`versionName`; `versionCode = X*10000 + Y*100 + Z`); HA - **trzeba podbic reczne trzy miejsca naraz**: `versions/ha`, `custom_components/pelletcan/manifest.json` (`"version"`) i `custom_components/pelletcan/const.py` (`VERSION`).
- `python3 tools/release_tool.py check` (uruchamia je CI w `host-tests`) sprawdza: format `X.Y.Z` trzech plikow, zgodnosc HA (`versions/ha` = manifest = const), **obecnosc sekcji `## X.Y.Z` w changelogu komponentu**, `API_VERSION` w `const.py` = `kApiVersion` w `esp/main/config.hpp`, `MIN_API <= API_VERSION`.
- Nowy wpis changeloga: w pliku **swojego komponentu** pod `## X.Y.Z - krotki tytul` (format ma znaczenie: z tej sekcji powstaje opis wydania, a aplikacja i HA pokazuja ja jako "Co nowego"). Dopisz, czy firmware wymaga OTA i czy po aktualizacji HA potrzebny jest restart. `docs/CHANGELOG.md` to tylko historia wspolna do 0.5.47 - nie dopisujemy tam.

## Zgodnosc miedzy komponentami (numer API)

Skoro wersje sa niezalezne, zgodnosc zapewnia **numer API modulu**, niezalezny od numerow wydan:
- Modul zglasza `api` w `/api/info`, w mDNS (TXT `api`) i w BLE (`kApiVersion` w `esp/main/config.hpp`, dzis **2**). Jest stalym kontraktem opisanym w [API_ESP.md](../API_ESP.md).
- **Zmiany addytywne** (nowe pola, nowe punkty, np. `absent`) **nie zmieniaja numeru API** - klienci ignoruja nieznane pola, a nowe funkcje wlaczaja po wykryciu pola. Numer API rosnie tylko przy zmianie niekompatybilnej (zmiana znaczenia/formatu, usuniecie punktu). Nowe API = nowy **major** firmware i nowe wersje klientow.
- **Zasada minimalnego API:** aplikacja i integracja maja zakres `MIN_API..API_VERSION` obslugiwanych API modulu (w HA: `MIN_API`, `API_VERSION` w `const.py`; w Androidzie dzis stala 2 w `Source.kt`) i **odmawiaja pracy** z modulem spoza tego zakresu, z komunikatem (starszy modul: "zaktualizuj firmware"; nowszy: "zaktualizuj aplikacje/integracje").
- Dzis: wszystkie komponenty = API 2, wiec dowolne kombinacje wersji 0.5.47+ w obrebie API 2 sa dozwolone. Funkcje zalezne od nowszego firmware (np. `absent`) klienty traktuja jako opcjonalne.
- Do wdrozenia w kodzie klientow (propozycja, nie zrobione): zob. raport etapu D1 w [PLAN_GLOWNY_2026-12-08.md](../PLAN_GLOWNY_2026-12-08.md).

## Przed wydaniem

1. Stan repozytorium czysty, praca zatwierdzona na galezi roboczej.
2. CI zielone dla ostatniego commita: `host-tests`, `android-build`, `idf-build` (`gh api repos/<wlasciciel>/<repo>/commits/<sha>/check-runs`). **Uwaga:** commit zmieniajacy tylko `analiza/` lub dokumentacje (poza `docs/CHANGELOG*.md`) **nie uruchamia CI** (filtr sciezek) - wtedy przejdz lokalnie kroki `host-tests` z `ci.yml` (`cmp` modelu, `validate_ui_model.py`, generatory + `git diff --exit-code`, `release_tool.py check`, `compileall`, `node --check`, test rdzenia).
3. Zrzuty z emulatora Androida obejrzane: **galaz `screenshots`** (katalog glowny galezi = zawartosc `docs/zrzuty_android`; orphan, jeden commit nadpisywany force-pushem po kazdym przebiegu `android-shots`, `[skip ci]`; `README.txt` w niej podaje commit zrodlowy) oraz artefakt `android-screenshots` (14 dni). Zrzuty nie trafiaja juz na galaz robocza; `docs/zrzuty_android/` w galezi roboczej to stan historyczny; karty sprawdzone w DEV.
4. Zmiany wymagajace proby na kotle opisane w changelogu jako niesprawdzone.

## Proces wydania per komponent (krok po kroku)

| Krok | Kto | Co |
|---|---|---|
| 1 | wlasciciel/agent | Zmien kod komponentu. Podbij **tylko jego** plik wersji (`versions/<komponent>`; dla HA razem z `manifest.json` i `const.py`). |
| 2 | wlasciciel/agent | Dopisz sekcje `## X.Y.Z - tytul` w `docs/CHANGELOG_<KOMPONENT>.md`. |
| 3 | wlasciciel/agent | Lokalnie: `python3 tools/release_tool.py check` i `python3 tools/test/release_tool_test.py`. Commit na galezi roboczej, `git fetch origin <galaz> main`, merge, push galezi; poczekaj na CI (`host-tests`, `android-build`, `idf-build`). |
| 4 | **wlasciciel** | Push na `main` (`git push origin HEAD:main`). Agenci nie wydaja i nie pushuja na `main`. |
| 5 | CI (`release.yml`) | Job `detect` (`tools/release_tool.py detect`): komponent jest wydawany, jesli jego plik `versions/<k>` zmienil sie w pushu i w jego repo publicznym **nie ma jeszcze tagu** `vX.Y.Z`. Zmiana samego `release.yml` nic nie wydaje (brak zmiany plikow wersji). |
| 6 | CI | Firmware: kompilacja ESP-IDF, kontrola rozmiaru (slot OTA 1 900 544 B), pakiety `tekla_pellet.bin`, `tekla_pellet_flash.bin`, `tekla_pellet_v1_signed.bin`, `latest.json` -> wydanie `vX.Y.Z` w `TeklaPelletCANv2_flash`. Android: APK (klucz wydawniczy z sekretow; bez nich debug z ostrzezeniem) -> wydanie w `TeklaPelletDROIDv2`. HA: synchronizacja `custom_components/` i `hacs.json` do `TeklaPelletHA_v2` (commit na `main`), tag i wydanie. We wszystkich: opis wydania i `CHANGELOG.md` z odpowiedniego `docs/CHANGELOG_*.md`. |
| 7 | **wlasciciel** | Sprawdz strony Releases trzech repo; **wykonaj kroki po swojej stronie** (nizej): OTA modulu, aktualizacja HA + restart, instalacja APK. |

Wymagany sekret repo glownego: `PUBLISH_TOKEN` (fine-grained PAT, Contents: read/write do trzech repo publicznych); bez niego `detect` konczy sie bledem (dry run dziala). Opcjonalnie `ANDROID_KEYSTORE_B64`, `ANDROID_KEYSTORE_PASS` (podpis APK, [AKTUALIZACJE.md](../AKTUALIZACJE.md)).

**Reczne uruchomienie** (Actions -> Wydanie -> Run workflow): wybierz komponent (`firmware`/`android`/`ha`/`all`; liczy sie tylko brak tagu w repo komponentu), **`dry_run` domyslnie wlaczony** - buduje artefakty i pokazuje decyzje `detect`, nic nie publikuje. Wylacz `dry_run` dopiero do prawdziwego wydania.

**Opcja `legacy_main_release` (domyslnie wylaczona).** Dodatkowo tworzy wydanie firmware `vX.Y.Z` w repo glownym. Potrzebna tylko wtedy, gdy w terenie sa moduly, ktore pytaja o `releases/latest` repo glownego (firmware starsze niz ok. 0.5.44 - dzis moduly pytaja `TeklaPelletCANv2_flash`). Gdy repo glowne stanie sie prywatne, stare moduly przestana widziec aktualizacje niezaleznie od tej opcji (aktualizacja wtedy z HA/Androida/`tools/ota_upload.py`). Wydanie w repo glownym jest poza tym zbedne.

## Co powstaje

Firmware (`TeklaPelletCANv2_flash`, tag `vX.Y.Z`):

| Zasob | Uzycie |
|---|---|
| `tekla_pellet.bin` | firmware do OTA (HA, Android, `ota_upload.py`, modul sam) |
| `tekla_pellet_flash.bin` | pelny obraz do pierwszego wgrania (USB, web installer) |
| `tekla_pellet_v1_signed.bin` | aktualizacja ze starego firmware PelletCAN v1 (podpis kluczem deweloperskim) |
| `latest.json` | manifest sprawdzany przez modul (`/api/update`): `{"version","fw"}` (bez pola `apk`: aplikacja ma wlasne wydania) |

Aplikacja (`TeklaPelletDROIDv2`): `TeklaPellet.apk`. Integracja HA (`TeklaPelletHA_v2`): kod w repo (HACS bierze wydanie/tag), bez zalacznikow.

Osobno (do czasu przeniesienia instalatora, [WEB_INSTALLER.md](../WEB_INSTALLER.md)): wydanie `installer-latest` w repo glownym (`firmware-installer.yml`) i strona instalatora na GitHub Pages (`pages-installer.yml`); `pages.yml` to reczny podglad WWW lite. Wydanie `installer-latest` nie jest oznaczane jako "latest".

## HACS i integracja

- HACS (własne repozytorium, kategoria *Integracja*; `hacs.json` w korzeniu) bierze kod z wydań/tagów repozytorium. Po wydaniu w HACS pojawia się aktualizacja; **po aktualizacji restart HA** (właściciel), a w przeglądarce Ctrl+F5.
- Przy automatyzacji przez narzędzia HACS: `update_information`, potem `download` z numerem wersji. Wywołanie `download` bywa kończone timeoutem (60 s), choć instalacja zwykle przechodzi - **nie powtarzaj**, tylko sprawdź `custom_components/pelletcan/const.py` na HA.
- Karty ładują się razem z integracją (zasób z parametrem `?v=<wersja>`).

## OTA modułu i aplikacja

- **Moduł ESP:** nowe firmware nie trafia do modułu samo. Wgraj je: z HA (encja *Firmware modułu*, hasło urządzenia w opcjach), z Androida (*Zaktualizuj moduł*) lub `python3 tools/ota_upload.py --host <adres-ip-modułu> --latest` (hasło w zmiennej środowiskowej `TPC_PASSWORD` albo interaktywnie - **nie wpisuj go w plikach i dokumentach**). Moduł po wgraniu wraca do poprzedniej wersji, jeśli nie wstanie zdrowo w ok. 30 s. [01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md#6-aktualizacje-firmware-ota).
- **Zmiana tylko po stronie kart/HA** (np. wersje 0.5.30+ bez zmian modułu) - OTA modułu niepotrzebne; podaj to w CHANGELOG.
- **Aplikacja:** użytkownicy pobierają APK z wydania repo `TeklaPelletDROIDv2` (aplikacja sama powiadamia o nowej wersji). Aktualizacja „na wierzch” wymaga zgodnego klucza podpisu - klucz (plik `.jks` i hasło) trzymaj **poza repozytorium** (utrata = konieczność odinstalowania aplikacji przy kolejnej wersji).
- Wydania nie podpisują firmware kryptograficznie (zob. [06_BEZPIECZENSTWO.md](06_BEZPIECZENSTWO.md#ota)).

## Po wydaniu

Powiadom właściciela, **co musi zrobić po swojej stronie** (restart HA, OTA modułu, nowy APK) i **czego nie sprawdzono** (zapisy na kotle). Zaktualizuj tabelę *Status* w [README](../../README.md#status) i [00_START.md](00_START.md#co-działa-a-co-nie), jeśli zmieniły się wersje lub stan weryfikacji. Po zmianie wyglądu kart, aplikacji lub portalu odśwież też zrzuty: `docs/zrzuty_karta_modern/` (`tools/card_dev/modern_shot.js`), `docs/zrzuty_www_lite/` (`ui/lite/e2e.js --shots`) oraz `img/` w repozytoriach wydań (CI ich nie nadpisuje).

## Kanał BETA

Od 2026-12-14 BETA to przedwydanie `beta` w publicznym repo **`TeklaPelletCANv2_flash`** (pliki `tekla_pellet_beta.bin`, `beta.json`), tworzone **ręcznie** workflowem `.github/workflows/beta.yml` („Kanał BETA (ręczne)”: Actions → Run workflow, w polu „Use workflow from” wybierasz gałąź do zbudowania). Wersja BETA to `<versions/firmware>-beta.<sha7>`; moduł zgłasza ją w `/api/info`, więc klienci widzą, że BETA jest zainstalowana. Job `publish-beta` w `ci.yml` (push na gałąź `beta`, wydanie w repo głównym) jest stary i nieużywany; adres BETA w module (`kBetaBaseUrl`) wskazuje już na repo flash (wymaga wydania firmware, żeby weszło do modułu).

Wybór kanału: integracja HA ma opcję „Kanał aktualizacji firmware modułu” (stabilny/beta; do 0.5.62 była to encja `select`) i encja `update` sprawdza wtedy przedwydanie `beta` zamiast wydań `vX.Y.Z`; aplikacja Android ma przełącznik „Kanał BETA firmware” w oknie aktualizacji (widoczny po odblokowaniu trybu deweloperskiego). W obu przypadkach klient sam pobiera plik z GitHuba i wgrywa go do modułu, więc moduł nie potrzebuje internetu. Kanał nie zmienia wydań stabilnych.

## Pułapki

| Objaw | Przyczyna / rozwiązanie |
|---|---|
| CI nie ruszyło po commicie | zmieniono tylko pliki poza filtrem ścieżek (np. `docs/`, `analiza/`) - uruchom ręcznie (`workflow_dispatch`) lub sprawdź lokalnie |
| host-tests czerwone: wersje | `release_tool.py check`: `versions/ha`, `manifest.json`, `const.py` nie zgadzają się, brak sekcji `## X.Y.Z` w `CHANGELOG_<KOMPONENT>.md` albo `API_VERSION` ≠ `kApiVersion` |
| host-tests czerwone: kopie | zmieniono `data/` lub specyfikację bez regeneracji (uruchom generatory), albo `data/device_model.json` ≠ źródło w `analiza/` |
| Wydanie się nie utworzyło | plik `versions/<komponent>` nie zmienił się w pushu na `main`, albo tag `vX.Y.Z` już istnieje w repo publicznym komponentu (log joba `detect` mówi dlaczego) |
| Opis wydania pusty | brak sekcji `## X.Y.Z` w `CHANGELOG_<KOMPONENT>.md` (CI `check` tego nie przepuści; narzędzie wstawia wtedy jedną linię) |
| Moduł nie widzi nowszej wersji (`http_-1`) | moduł bez internetu - użyj aktualizacji z HA/Androida/skryptu |
| APK nie instaluje się na starym | zmiana klucza podpisu - odinstaluj starą aplikację |
