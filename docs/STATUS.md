# Status prac (aktualizacja: 2026-11-29)

Legenda: ✅ sprawdzone (test/CI/emulator) · 🟡 kod jest, kompiluje się, ale nie uruchomiony na sprzęcie · ⬜ brak.

## Moduł ESP (`esp/`)
| Element | Stan |
|---|---|
| Most CAN: odczyt SDO, zapis z odczytem zwrotnym, strażnik zapisu, tożsamość węzła (heartbeat/SDO) | 🟡 rdzeń ✅ testy natywne (`esp/components/tekla_core/test`), reszta 🟡 (kompilacja w CI) |
| API REST + WebSocket wg `docs/API_ESP.md`; pełny odczyt/zapis, bez PIN-ów ESP | 🟡 |
| Tożsamość: stały ID z MAC, nazwa, mDNS (TXT: id, name, fw, api, node) | 🟡 |
| Pierwsza konfiguracja (AP + strona serwisowa), parowanie tokenem (do 8 klientów, odwoływanie) | 🟡 |
| Operacje serwisowe po haśle (5 min): Wi‑Fi (z cofnięciem 40 s), IP/DNS (z potwierdzeniem 60 s), nazwa, hasło, restart, reset | 🟡 |
| Awaryjny AP po 3 min bez Wi‑Fi | 🟡 |
| OTA firmware z pliku (zwykły .bin bez klucza, kontrola obrazu, rollback po nieudanym starcie) | 🟡 · skompilowane, niesprawdzone na sprzęcie |
| Konto DEV (osobne hasło) + OTA z kanału BETA przez HTTPS | 🟡 · publikacja BETA w CI (gałąź `beta`), niesprawdzone na sprzęcie |
| Historia alarmów (odczyt rejestrów 0x4011‑0x404B) | ⬜ (`/api/alarms` zwraca pustą listę) |
| Wykrywanie konfliktu węzła CAN (domyślnie 95), synchronizacja czasu, TLS | ⬜ |
| UI z ESP | usunięte celowo (zostaje mała strona serwisowa) |

## Klienci
| Element | Stan |
|---|---|
| Android (Kotlin/Compose): Pulpit (łuk + karty wg konfiguracji), ekrany, nastawy, harmonogramy, konfiguracja kotła, moduł ESP, PIN aplikacji, tryb demo | ✅ kompilacja i uruchomienie w emulatorze (CI, zrzuty w `docs/zrzuty_android/`); 🟡 połączenie z ESP |
| Android: **parowanie tokenem, lista wielu urządzeń, wykrywanie mDNS** | ⬜ (aplikacja loguje się jeszcze hasłem) |
| Android: odcisk palca, WebSocket (teraz odpytywanie co 1 s) | ⬜ |
| Klient WWW | wycofany (decyzja 2026-11-29) do `archiwum_v1/klient_www_v2/`; w `ui/` zostaje wspólny model (`gen/`) i ikony; atrapa API (`tools/mock/`) zostaje do testów i trybu demo |
| Klient Windows | ⬜ (pomysł: oparty o `ui/`) |
| Integracja Home Assistant (`ha/`) | ⬜ |

## Dane i analiza
`data/device_model.json` (655 PID-ów, listy, alarmy, harmonogramy…) ✅ walidacja (`python3 analiza/tools/validate_ui_model.py` → PASS); kopia produktowa zgodna ze źródłem w `analiza/` (CI). Komplet danych do zbudowania interfejsu: `docs/interfejs_kompletny.json`. Plik firmware kotła, dekompilacja i narzędzia emulacji są w `analiza/` (nie uruchamiane ponownie po przeniesieniu poza walidatorem).

## Czego NIE sprawdzono (ważne)
Nic nie było uruchomione na prawdziwym kotle, module ESP ani telefonie. W szczególności niezweryfikowane: działanie MCP2515/CAN, Wi‑Fi, mDNS, zmiana IP/Wi‑Fi z cofnięciem, awaryjny AP, OTA (także BETA po HTTPS), zapis jakichkolwiek wartości do kotła (harmonogramy, nastawy, konfiguracja), test wyjść (sterowanie), okres odpytywania i tempo animacji panelu.

## Jak sprawdzić stan samemu
`sh esp/components/tekla_core/test/run.sh` · `python3 analiza/tools/validate_ui_model.py` · `cd tools/mock && npm i && node server.js` i `node e2e.js` · CI (`.github/workflows/ci.yml`): kompilacja ESP, APK, zrzuty z emulatora.


## Układ flash (4 MB) i rozmiar firmware
NVS 24 kB · otadata 8 kB · phy 4 kB · **ota_0 0x20000 i ota_1 0x1F0000, po 0x1D0000 (1,8125 MB) — układ identyczny jak w v1 (aktualizacja OTA ze starego firmware)** · storage 256 kB (0x3C0000, zarezerwowane). Brak partycji UI (klienci mają własny interfejs). Obraz z BLE+HTTPS+mDNS przy `-Os` zajmuje ok. 1,34 MB, czyli w slocie zostaje ok. 0,5 MB zapasu. Zmiana tablicy partycji wymaga wgrania **jednego pliku `tekla_pellet_flash.bin`** (artefakt CI, adres 0x0) przez UART/USB; kolejne aktualizacje już przez OTA samym `tekla_pellet.bin`.
## Aktualizacja 2026-11-26 — przygotowanie pierwszego testu sprzętowego
- Web installer został utwardzony: przed automatycznym flashowaniem pobiera `manifest.json`, sprawdza projekt/układ/adres/tryb kasowania, rozmiar obrazu i SHA-256; błędny obraz nie jest flashowany.
- Workflow `.github/workflows/firmware-installer.yml` sprawdza rozmiar `tekla_pellet.bin` względem pojedynczego slotu OTA (1,8125 MiB); powyżej 1,60 MiB daje ostrzeżenie, a przekroczenie slotu zatrzymuje build.
- Instalator nadal wykonuje pełne kasowanie i zapis `tekla_pellet_flash.bin` od `0x000000`. Po takim flashu NVS jest puste i urządzenie powinno wejść w pierwszą konfigurację.
- Po flashu plan testu właściciela: BLE provisioning Android → Wi-Fi → mDNS → `/api/identity` → `/api/pair` → REST/WebSocket. Następnie dopiero odczyt CAN z prawdziwego kotła.
- Stan: zmiany kodu przygotowane; wynik CI i faktyczny rozmiar obrazu z bieżącego builda należy potwierdzić po zakończeniu workflow. Sprzęt nadal nie był testowany.

## Aktualizacja 2026-11-26 — kierunek firmware po decyzji właściciela

- Poziomy dostępu/PIN 1-3 zostały usunięte z firmware ESP. ESP jest **Full** dla autoryzowanych klientów.
- Android będzie miał osobno blokadę uruchomienia aplikacji (PIN/biometria) oraz logikę poziomów z oryginalnego panelu; te poziomy nie są przekazywane do ESP.
- Odczyt i zapis są dwustronne, a zapis nadal przechodzi przez model PID, znane kodowanie, zakres, listę blokad i odczyt zwrotny.
- Logi rozszerzono do 64 wpisów w pamięci roboczej i dodano eksport tekstowy przez /api/log/export.
- /api/clients zwraca stan connected dla klientów aktywnie autoryzowanych przez WebSocket oraz łączną liczbę aktywnych połączeń.
- Dodano docs/archiwum/AGENT_CONTINUITY.md jako obowiązkową instrukcję ciągłości pracy.
- Status tej zmiany: CI dla bieżącego commita jest uruchomione; sprzęt nadal NOT TESTED.

## Przejęcie projektu
Stan i zasady przejęcia z 2026-11-26 są zapisane w `docs/archiwum/PRZEJECIE_PROJEKTU_2026-11-26.md`. Dokument rozróżnia TESTED/CONFIRMED, CI PASS, EMULATED, MOCK, INFERENCE i OPEN oraz wskazuje kolejność dalszych prac.


## Aktualizacja 2026-11-28 — Android Modern Glass / autonomiczna iteracja

- Home Modern Glass jest aktywnym ekranem Androida.
- Duży komponent Kocioł został powiększony i obejmuje dynamiczne wskaźniki wyjść; osobny pasek wyjść nie jest renderowany na Home.
- Wskaźniki wyjść używają danych z modelu `screens.kociol.bar`; stan OFF jest przygaszany, stan ON jest aktywny.
- Małe moduły są budowane z jednego template komponentu.
- Home używa paginowanej siatki 2×3 jako stabilnej kompozycji strony.
- Aktywny stan kafla został ograniczony do subtelnego podświetlenia bez kolorowej obwódki.
- Powierzchnie Modern Glass zostały zwiększone pod względem translucency.
- Obowiązuje iteracyjny gate: kod → build → emulator → rzeczywisty PNG → ocena → poprawka → ponowny PNG.
- **Dowód:** wcześniejsze CI run #188/#189/#190 wygenerowały rzeczywiste PNG emulatora. Zmiany po run #190 wymagają kolejnego screenshotu przed oznaczeniem jako zweryfikowane.
- Sprzęt ESP/kocioł nadal nie jest testem tego etapu.



## Aktualizacja 2026-11-29 — Android Home baseline run #251

- **Baseline ustanowiony:** commit `a6caaf37847aa59269207f756f1a01023bd3ffa5`, CI run **#251**.
- Host-tests, IDF build, Android build i Android screenshots zakończyły się SUCCESS.
- Rzeczywisty screenshot Home 1080×2400 z run #251 jest punktem wyjściowym dalszej iteracji.
- Artefakt `android-screenshots`: ID `15299980253`.
- Home został przeorganizowany pod rzeczywisty viewport: Kocioł i grid wykorzystują dostępne miejsce przez weight, dolna belka jest zakotwiczona, a kropki są niezależne od wysokości kafli.
- Kropki: tylko gdy istnieje druga strona; zawsze tuż nad dolną belką.
- Przy jednej stronie: brak kropek i brak przewijania.
- `tools/android_shots.sh` czyści stan aplikacji przed screenshotem, dzięki czemu DEMO jest deterministyczne.
- Pełny dokument przekazania: `docs/archiwum/HANDOFF_2026-11-29_ANDROID_HOME.md`.
- **Otwarte:** dalsze dopracowanie proporcji kafli, Kocioł, ikon i wskaźników wyjść; nie zmieniać ustalonej geometrii bez porównania z baseline'em.


## Aktualizacja 2026-11-29 — Run #318 / kanoniczny punkt wyjścia

- CI run #318: host-tests PASS, idf-build PASS, android-build PASS, android-shots PASS.
- Commit: 0cefee8d7e3398a0dcf975d8d61705901c164a0e.
- Screenshot artifact: android-screenshots, ID 15316412745; Home 1080×2400.
- Prawdziwy PNG z emulatora został pobrany i obejrzany.
- **Run #318 zostaje nowym wizualnym punktem wyjścia** dla Android Home.
- Zastosowany materiał to Frosted Glass: Haze + subtelna warstwa powierzchniowa; kolorowe tło jest świadomym testem materiału, nie docelowym brandingiem.
- Home pozostaje dynamiczny: moduły są komponentami/kafelkami, maks. 6 na stronę, HorizontalPager + snap dla wielu stron.
- Małe kafelki korzystają ze wspólnego GlassTileTemplate.
- Kocioł jest stałym dużym komponentem i zawiera dynamiczne wskaźniki wyjść.
- MenuTree pozostaje źródłem struktury menu; Modern Glass zmienia prezentację, nie logikę MenuTree.
- Pełny dokument: docs/archiwum/ANDROID_HOME_CANONICAL_2026-11-29.md.
- Następny etap: dopracowanie „pazura” wspólnego kafelka, a potem subtelnego światła aktywnego modułu spod szkła.

## Aktualizacja 2026-11-29 — Run #363 / aktualny Android Home

- **Run #363** / CI workflow `46308670801` — PASS.
- Source commit: `707ee0b262e56469143c2701df54de1ae0d3e3ee`.
- host-tests: PASS.
- idf-build: PASS.
- android-build: PASS.
- android-shots: PASS.
- Android screenshot artifact: `android-screenshots`, ID `15328862988`.
- Android debug APK artifact: `tekla-android-debug`, ID `15328937256`.
- Real Home screenshot: `docs/zrzuty_android/home_run.png`.
- Screenshot and APK belong to the same source commit/build lineage.

### Aktualny stan wizualny Android Home

- Tło Home jest aktualnym ciemnym, niebieskim tłem właściciela.
- Nagłówek używa logo ERGIE bez dodatkowych refleksów/dekoracji.
- Akcent Home jest niebieski (`#1597C2`), a nie wcześniejszy pomarańczowy.
- Aktywne kafelki korzystają ze wspólnego, subtelnego niebieskiego światła pod szkłem.
- Małe kafle nadal używają jednego `GlassTileTemplate`.
- Kafel Kocioł pozostaje stałym dużym komponentem z dynamicznymi wskaźnikami wyjść wewnątrz.
- OFF wskaźniki wyjść są ostre i neutralnie przygaszone; nie mają blur/offset.
- Okrągła strzałka ma znaczenie nawigacyjne, nie statusowe.
- Geometria Home nie została zmieniona w tym przebiegu.

### Status dowodów

**CI PASS + EMULATED/CONFIRMED dla wyglądu emulatora.**

Nadal **NOT TESTED ON REAL HARDWARE**: ESP32-C6, prawdziwy kocioł i fizyczny telefon.

## Aktualizacja 2026-11-29 (po przeglądzie zmian ChatGPT) — decyzje właściciela
- **ESP = bramka.** Brak trybu readonly i PIN-ów w firmware (zmiana ChatGPT zaakceptowana), ale zapis wymaga **tokenu z uprawnieniem `write`** (pairing: domyślnie tylko odczyt; zmiana w ekranie „Sparowani klienci”). Sesja z hasła nie zapisuje. Błąd `403 read_only_client`.
- **PIN-y poziomów po stronie klientów** (`data/access_levels.json`: fabryczne 900/999/7153 + PIN deweloperski). Poziom 0 widzi wszystko z poziomu 0; PIN odblokowuje kolejne. HA: poziom z PIN-u w konfiguratorze (PIN niezapisywany).
- **Zegar kotła** (`/api/time`): tylko ręcznie lub opcjonalna synchronizacja automatyczna (domyślnie wyłączona); wymaga tokenu z zapisem. NOT TESTED na kotle.
- **HA**: tryb „tylko odczyt” / „odczyt i zapis” wybierany przy dodawaniu i w „Rekonfiguruj”; przy zapisie encje `number`/`select`/`switch` dla parametrów z list panelu (PID jednoznaczny), zgodnie z poziomem.
- **Pulpit Androida (Modern Glass)**: nowy kierunek do rozwinięcia; do czasu ustaleń nie zmieniany.
- CI instalatora: poprawiono wyrażenia `${{ }}` (publikacja obrazu nie działała).


## Aktualizacja 2026-11-30 — wersjonowanie, aktualizacje, diagnostyka
- Branch `main` + `VERSION` (0.3.0) + workflow `release.yml`; opis: `docs/AKTUALIZACJE.md`. Układ partycji cofnięty do układu v1 (slot 1,8125 MB; obraz ≈1,34 MB mieści się). Pierwsze wgranie nowego układu nadal wymaga pełnego obrazu (USB) **albo** aktualizacji ze starego firmware przez `tools/ota_upload.py --legacy` (niesprawdzone).
- Nowe API: `GET/POST /api/update`, `GET /api/update/status`, `GET /api/diag` (docs/API_ESP.md 10, 13a). Android: *Ustawienia → Aktualizacje* + powiadomienia. HA: encja `update`, diagnostyka, czujniki diagnostyczne.
- Pulpit Androida cofnięty do stanu 7ba183f (przed bump mapami/kopułą): zrzuty CI z kopułą padały (emulator).
- **Niesprawdzone**: kompilacja zmian ESP w tym kroku (CI), działanie `/api/update` i `/api/diag` na sprzęcie, pobieranie z GitHub przez moduł, encja `update` w prawdziwym HA, aktualizacja v1→v2 przez `ota_upload.py --legacy`, podpisywanie APK sekretem.


## Aktualizacja 2026-11-30 (wieczór) — wersja 0.4.0
- Android: nowy wygląd na wszystkich ekranach (zrzuty w `docs/zrzuty_android/`), wskaźniki wyjść wg konfiguracji (pamięć aktywności), poziom PIN jako stan UI, nazwy CO wg liczby obwodów. **Niesprawdzone**: animacje na telefonie, działanie z prawdziwym modułem, aktywne wskaźniki mieszacza ze strzałką w stanie ≠ 0, rozwijana lista zmiany trybu na sprzęcie.
- HA: karta `teklapelletcan-modern-card` (test w Chromium z atrapą hass, tryb ciemny i jasny); karta klasyczna `teklapelletcan-card` nadal tylko do odczytu. **Niesprawdzone**: działanie w prawdziwym Home Assistant, zapis z karty (wymaga tokenu z zapisem i administratora HA), alarmy z modułu (lista historii w ESP jeszcze pusta). Braki w karcie Modern: ekrany Sieć, Internet, Statystyki, Konfiguracja, Test wyjść.
- Podpis APK wydań: klucz właściciela (sekrety repo), odcisk w `docs/AKTUALIZACJE.md`.
