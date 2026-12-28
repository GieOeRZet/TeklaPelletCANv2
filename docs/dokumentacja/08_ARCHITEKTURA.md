# 08. Architektura (dla dewelopera)

> Dla: **DEWELOPER**. Wprowadzenie: [00_START.md](00_START.md). Zasady pracy: [CLAUDE.md](../../CLAUDE.md), praktyczny przewodnik: [docs/PRZEWODNIK_PRACY.md](../PRZEWODNIK_PRACY.md). Kontrakt API: [docs/API_ESP.md](../API_ESP.md).

**Spis treści:** [Monorepo](#monorepo) · [Przepływ danych](#przepływ-danych) · [Model urządzenia](#model-urządzenia-device_modeljson) · [Generatory](#generatory) · [ESP](#moduł-esp) · [Integracja HA](#integracja-ha) · [Karty](#karty-ha) · [Android](#android) · [Testy](#testy) · [CI](#ci) · [Gałęzie](#branch-workflow) · [Zasady](#zasady-dla-zmian)

## Monorepo

| Katalog | Zawartość |
|---|---|
| `esp/` | firmware ESP32-C6 (ESP-IDF 5.4); `main/` (REST/WS `web.cpp`, `bus.*` CAN, `auth.*`, `ota.*`, `net.*`, `ble.*`, portal WWW `portal.html.gz`), `components/mcp2515/` (sterownik SPI), `components/tekla_core/` (rdzeń **testowalny natywnie**: ramki SDO, model, strażnik zapisu, live, JSON, tożsamość); tabele modelu są **generowane** (`tekla_core/gen/`) |
| `custom_components/pelletcan/` | integracja HA (config flow, koordynator, platformy, usługi, komendy WebSocket) i **karty** (`www/`) |
| `android/` | aplikacja Kotlin + Compose (`app/src/main/java/pl/tekla/pellet/`) |
| `data/` | produktowy model (`device_model.json`, `menu_rows.json`), `access_levels.json` |
| `ui/` | modele wspólne dla klientów (`gen/app.json`, `gen/model.min.json`), bitmapy panelu (`assets/ic/`), lekki portal WWW (`lite/`), wkompilowany w firmware |
| `tools/` | generatory, `ota_upload.py`, atrapa API (`mock/`), DEV karty (`card_dev/`), zrzuty Androida |
| `analiza/` | środowisko inżynierii wstecznej panelu (patrz [10_RE_PANELU.md](10_RE_PANELU.md)) |
| `web_installer/` | strona do pierwszego wgrania (Web Serial + esptool-js), publikowana przez GitHub Pages |
| `docs/` | dokumentacja; ta „pełna dokumentacja” w `docs/dokumentacja/`, stare dokumenty zostają |
| `archiwum_v1/` | historia (poprzedni produkt PelletCAN v1), tylko do odczytu |
| `ha/` | opis integracji (README) |

Projekt jest **samodzielny**: do budowy nie potrzebuje żadnych innych repozytoriów. Rozwój odbywa się tylko tutaj, a CI publikuje gotowe wydania do trzech publicznych repozytoriów (kodu i dokumentacji komponentu nie zmienia się tam ręcznie; wyjątkiem są ich `README.md` i `img/`):

| Repozytorium wydań | Zawartość | Co nadpisuje wydanie |
|---|---|---|
| [TeklaPelletCANv2_flash](https://github.com/GieOeRZet/TeklaPelletCANv2_flash) | firmware modułu | pliki wydania, `CHANGELOG.md` |
| [TeklaPelletDROIDv2](https://github.com/GieOeRZet/TeklaPelletDROIDv2) | aplikacja (APK) | plik wydania, `CHANGELOG.md` |
| [TeklaPelletHA_v2](https://github.com/GieOeRZet/TeklaPelletHA_v2) | integracja HA i **obie karty** (jedna paczka) | `custom_components/`, `hacs.json`, `CHANGELOG.md` |

## Przepływ danych

```mermaid
sequenceDiagram
    participant K as Kocioł (CAN)
    participant E as Moduł ESP
    participant C as Koordynator HA
    participant W as Karta HA (WebSocket HA)
    participant A as Aplikacja Android
    E->>K: odczyt parametrów (SDO) - zestawy "na żywo" cyklicznie
    K-->>E: wartości
    C->>E: GET /api/v (co ~5 s), /api/info, /api/diag, /api/alarms
    W->>C: pelletcan/subscribe
    C-->>W: migawka wartości + stan połączenia
    W->>C: pelletcan/read (parametry spoza zestawu live)
    C->>E: GET /api/p?keys=...
    W->>C: pelletcan/write (po OK w oknie)
    C->>E: PUT /api/p/{nazwa} (token z zapisem)
    E->>K: zapis (kodowanie z modelu) + odczyt zwrotny
    E-->>C: wartość po odczycie / błąd (verify_failed, can_timeout...)
    A->>E: REST (co ~1 s) i zapisy z tokenem klienta
```

- **CAN → ESP:** moduł jest węzłem na magistrali (125 kbit/s), odpytuje kocioł protokołem SDO. Zestaw parametrów „na żywo” czytany jest cyklicznie, pozostałe w tle po zapytaniu klienta (cache). Szczegóły protokołu i komend: [docs/INSTRUKCJA_BUDOWY_NIEZALEZNEJ.md](../INSTRUKCJA_BUDOWY_NIEZALEZNEJ.md).
- **ESP → API:** REST (token `Bearer`) i WebSocket `/ws` (zestawy `sub`, zmiany co ok. 250 ms). Kontrakt: `docs/API_ESP.md` (API wersja 2). Atrapa z tym samym kontraktem: `tools/mock/`.
- **API → klienci:** HA przez koordynator (`coordinator.py`: odczyt stanu co kilka sekund, rzadziej `info`/`diag`/alarmy/PID-y spoza zestawu) i komendy WebSocket HA dla kart (`subscribe`, `read`, `write`, `alarms`, `alarm_ack`, `devices`, `network`); Android - własny klient REST (`Source.kt`).
- Docelowo (zadanie G w [docs/ZADANIA.md](../ZADANIA.md)): klucze opisowe zamiast numerów rejestrów i wartości przeskalowane w module - wymaga zmiany kontraktu i zgody właściciela.

## Model urządzenia (`device_model.json`)

- **Źródło prawdy** powstaje w analizie: `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/device_model.json` (tam poprawiamy dane, narzędziami `analiza/tools/`). `data/device_model.json` to **kopia produktowa**; CI sprawdza zgodność (`cmp`).
- Zawiera m.in. ok. 655 parametrów (typ, zakres, skala, jednostka, zapisywalność i kodowanie zapisu `panel_write`), listy nastaw panelu i poziomy, harmonogramy, alarmy, menu.
- `data/menu_rows.json` - wiersze menu (warunki widoczności z konfiguracji kotła). `docs/interfejs_kompletny.json` - komplet danych dla budujących interfejs.
- **Etykiety dowodów** w danych i dokumentach: MEASURED / STRONG / INFERENCE / OPEN / REJECTED ([10_RE_PANELU.md](10_RE_PANELU.md)). Każdy plik JSON w `data/ui_model/` musi mieć pole `evidence` zaczynające się od etykiety (walidacja: `python3 analiza/tools/validate_ui_model.py`).

## Generatory

Po zmianie danych/specyfikacji uruchom (CI sprawdza, że wyniki są aktualne, `git diff --exit-code`):

| Polecenie | Wynik |
|---|---|
| `python3 tools/gen_esp_tables.py` | `esp/components/tekla_core/gen/*.inc` (PID-y, kodowania zapisu, poziomy, listy) oraz `ui/gen/*` |
| `python3 tools/gen_app_model.py` (+ `tools/app_spec.py`) | `ui/gen/app.json` i kopia dla Androida |
| `python3 tools/gen_ha_catalog.py` | `custom_components/pelletcan/catalog.json` (katalog encji, pod kluczami) i `keymap.json` (klucz ↔ numer, przejściowe; po zmianie zestawu „na żywo” w `live.hpp`) |
| `python3 tools/gen_card_layout.py` | `www/layout.json` + `www/bm/` (inwentarze widgetów panelu) |
| `python3 tools/gen_card_rules.py` | `www/rules.json` (reguły widgetów warunkowych) |
| `python3 tools/gen_card_icons.py` | ikony do kart |
| `python3 tools/build_interface_spec.py` | `docs/interfejs_kompletny.json` |

Nigdy nie edytuj plików generowanych ręcznie. Kopie (`ui/gen` → `www/`, `android/.../assets/`, `data/access_levels.json` → klienci) muszą być zgodne bajt w bajt - CI to sprawdza.

## Moduł ESP

- Rdzeń `tekla_core` jest niezależny od ESP-IDF i testowany na hoście: `sh esp/components/tekla_core/test/run.sh`.
- Zapis: handler REST → `plan_write` (strażnik: zapisywalność, kodowanie, zakres, NaN/Inf) → ramka SDO → **odczyt zwrotny** (do 4 prób) → ewentualnie powtórka → `verify_failed` z `sent`/`back`. Szczegóły: [docs/PRZEWODNIK_PRACY.md](../PRZEWODNIK_PRACY.md#5-moduł-esp-i-zapis-do-kotła--zasady-techniczne).
- Pamięć: obraz ok. 1,4 MB w slocie OTA 1,9 MB (zapas ok. 460 KB); partycja `storage` nieużywana. Dbaj o RAM/flash (zasada 6 w CLAUDE.md).
- Kompilacja ESP-IDF tylko w CI (kontener `espressif/idf:v5.4.1`), lokalnie zwykle niedostępna. Opis katalogu: [esp/README.md](../../esp/README.md).
- **Zasada:** ESP serwuje tylko lekki portal WWW (limit 40 KB gzip), pełne UI robią klienci; zmiana kontraktu = aktualizacja `docs/API_ESP.md` i `tools/mock/`.

## Integracja HA

Pliki: `__init__.py` (rejestracja zasobów kart, usług `probe`/`confirm_alarm`, komend WebSocket), `config_flow.py` (zeroconf → parowanie → wybór encji; rekonfiguracja; opcje; reautoryzacja), `coordinator.py`, `api.py` (klient HTTP modułu), `catalog.py`/`catalog.json` (parametry jako encje), platformy `binary_sensor`/`sensor`/`number`/`select`/`switch`/`update`, `diag_sensor.py`, `diagnostics.py`, `strings.json` i `translations/`. Wersja integracji: `manifest.json` i `const.py` (muszą zgadzać się z `versions/ha`). Nie zmieniaj `entity_id`/`unique_id`/nazw usług bez zgody właściciela (CLAUDE.md, pkt 8).

## Karty HA

- **Classic** (`www/pelletcan-classic-card.js`): scena stała **480x272** skalowana do szerokości (`_fit`), układ z `layout.json` (pozycje widgetów i bitmapy panelu wyliczone z inwentarzy RE), reguły widocznosci i podmiany bitmap/tekstów z `rules.json` (widgety warunkowe), dane z `model.json`/`model.min.json`, `app.json`. Okna we współrzędnych sceny; współrzędne okien z Pulpitu = inwentarz + (5, 12) px.
- **Modern** (`www/pelletcan-modern-card.js`): ta sama zawartość i logika, własny render (szklane kafle, scena 960x544 skalowana), wspólne pliki danych.
- Obie rejestrują się jako `customCards`, ładowane przez `add_extra_js_url` z wersją (`?v=`). Opcja `mirror`: karta przepuszcza przez `callWS` tylko komendy odczytu.
- Pułapki (m.in. `pointer-events` w oknach z Pulpitu, jeden właściciel pliku karty naraz, testy prawdziwymi kliknięciami): [PRZEWODNIK_PRACY.md, sekcja 4](../PRZEWODNIK_PRACY.md#4-karta-ha-classic--jak-ją-rozwijać-i-sprawdzać-dev).
- **DEV:** `cd tools/card_dev && node server.js` (classic, port 8130), `node modern_server.js` (modern, port 8131) - karta z atrapą modułu, porównanie ze zrzutami oryginału (`compare.js`, `compare.py`, metryka różnic pikseli). Opis: [tools/card_dev/README.md](../../tools/card_dev/README.md). Zgodność z RE: [KARTA_POKRYCIE_RE.md](../KARTA_POKRYCIE_RE.md), [KARTA_MODERN.md](../KARTA_MODERN.md), [KARTA_MODERN_ZGODNOSC.md](../KARTA_MODERN_ZGODNOSC.md).

## Android

Pliki w `android/app/src/main/java/pl/tekla/pellet/`: `App.kt` (ekrany, okna), `Source.kt` (źródło danych: demo lub moduł; klient REST), `Devices.kt`/`DevicesUi.kt` (parowanie, mDNS, wiele modułów, token w Keystore), `Ble.kt` (pierwsza konfiguracja), `GlassHome.kt`/`GlassKit.kt`/`ModernGlassTheme.kt` (Pulpit i motyw), `Compat.kt` (reguły zgodności z RE), `Security.kt` (PIN poziomów, blokada aplikacji), `Updates*.kt` (wydania i OTA), `CrashLog.kt`. Modele ekranów (`assets/app.json`, `assets/model.min.json`, `assets/ic/`) są kopiami `ui/gen` (CI porównuje). Minimalnie API 26, `applicationId` `pl.tekla.pellet`. Opisy: [android/README.md](../../android/README.md), [ANDROID_ZGODNOSC_RE.md](../ANDROID_ZGODNOSC_RE.md), [UI_ZASADY.md](../UI_ZASADY.md). Wersja (`versionName`/`versionCode = X*10000+Y*100+Z`) pochodzi z `versions/android`.

## Testy

| Co | Jak |
|---|---|
| rdzeń ESP (natywnie) | `sh esp/components/tekla_core/test/run.sh` |
| model panelu | `python3 analiza/tools/validate_ui_model.py` (po `pip install pillow`) |
| atrapa API i zgodność dokument/firmware/atrapa | `cd tools/mock && npm i && node server.js` (hasło `demo`), `node e2e.js`; test klienta HA: `tools/mock/ha_api_test.py` |
| integracja HA | `python3 -m compileall -q custom_components/pelletcan` (kompilacja); działanie na żywym HA - ręcznie |
| karty | `node --check` obu plików JS; DEV z atrapą i testy kliknięć (`tools/card_dev/`, `modern_click.js`) |
| Android | kompilacja i zrzuty w CI (emulator, tryb demo) |
| sprzęt | `pelletcan.probe`, [lista kontrolna](../TEST_SPRZETOWY_2026-11-26.md) - **tylko właściciel, na kotle** |

Zielone testy na atrapie **nie dowodzą**, że działa sprzęt (CAN, Wi-Fi, mDNS, OTA).

## CI

Workflow w `.github/workflows/`:

| Plik | Uruchamia się | Co robi |
|---|---|---|
| `ci.yml` | push zmieniający kod/dane (filtr ścieżek; **zmiana samej dokumentacji nie uruchamia CI**), PR, ręcznie | host-tests (zgodność modelu, generatory, kompilacja Pythona, składnia kart, zgodność kopii, testy rdzenia), kompilacja ESP-IDF (esp32c6), kompilacja APK, testy kart prawdziwą myszą, zrzuty Androida z emulatora (na gałąź `screenshots`) |
| `beta.yml` | ręcznie | przedwydanie `beta` firmware w `TeklaPelletCANv2_flash` |
| `release.yml` | push na `main` zmieniający `versions/*` (albo ręcznie, domyślnie dry run) | wydanie per komponent w repo publicznym: firmware → `…_flash`, Android → `DROIDv2`, HA → `HA_v2` (patrz [09_WYDANIA.md](09_WYDANIA.md)) |
| `firmware-installer.yml` | push na `main` zmieniający `esp/`, `tools/` lub `data/` (albo ręcznie) | buduje obraz do web installera i publikuje wydanie `installer-latest` |
| `pages-installer.yml` | zmiany w `web_installer/` | publikuje web installer na GitHub Pages |
| `pages.yml` | ręcznie | podgląd lekkiego WWW z atrapą API |

## Branch workflow

- **`main`** = wydania. Praca na gałęziach roboczych (np. `ccr-…`); scalanie do `main` po sprawdzeniu.
- Agenci/deweloperzy **nie wydają wersji** i nie pushują na `main` bez polecenia; wydanie robi właściciel/koordynator po przeglądzie CI i zrzutów.
- Zrzuty Androida z CI trafiają tylko na gałąź `screenshots`, nie do `docs/`.
- Zasada „jeden plik = jeden właściciel”: nie edytuj równolegle tego samego pliku karty (naprawa z HEAD bywała konieczna).
- GitHub z tych środowisk: tylko REST (`gh api`), GraphQL (`gh pr`, `gh release`) jest zablokowany.

## Zasady dla zmian

1. Minimalne zmiany, bez refaktoryzacji „przy okazji”; nie zmieniaj działających elementów bez potrzeby.
2. Weryfikuj po każdej zmianie; **nie twierdź, że coś działa, jeśli nie sprawdzono** - oznacz niesprawdzone.
3. Raport po zadaniu: WYKONANE / ZMODYFIKOWANE PLIKI / ZACHOWANE / WERYFIKACJA / SKUTKI UBOCZNE / DO SPRAWDZENIA PRZEZ UŻYTKOWNIKA.
4. Bezpieczeństwo kotła i brak sekretów w repo: [06_BEZPIECZENSTWO.md](06_BEZPIECZENSTWO.md).
5. Zmiana kontraktu API = `docs/API_ESP.md` + `tools/mock/` + klienci; bump wersji zgodnie z [AKTUALIZACJE.md](../AKTUALIZACJE.md): patch = poprawki, minor = nowe funkcje, major = zmiana kontraktu.
6. Każde wydanie: wpis w changelogu komponentu ([firmware](../CHANGELOG_FIRMWARE.md), [Android](../CHANGELOG_ANDROID.md), [HA](../CHANGELOG_HA.md)).
