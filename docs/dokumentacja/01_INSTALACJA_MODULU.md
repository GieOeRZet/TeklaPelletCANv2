# 01. Instalacja i uruchomienie modułu ESP

> Dla: **INSTALATOR/SERWIS**. Wstęp: [00_START.md](00_START.md). Kontrakt techniczny: [docs/API_ESP.md](../API_ESP.md).

**Spis treści:** [Przed startem](#przed-startem) · [1. Pierwsze wgranie](#1-pierwsze-wgranie-firmware) · [2. Pierwsza konfiguracja](#2-pierwsza-konfiguracja-wi-fi-i-hasło) · [3. Parowanie i token z zapisem](#3-parowanie-klienta-i-token-z-zapisem) · [4. Hasła](#4-hasła-i-kod-odzyskiwania) · [5. Portal WWW](#5-portal-www-modułu) · [6. Aktualizacje OTA](#6-aktualizacje-firmware-ota) · [7. Lista kontrolna](#7-lista-kontrolna-po-instalacji)

## Przed startem

- Moduł (XIAO ESP32-C6 + MCP2515) jest podłączony do magistrali CAN kotła zgodnie z [wymaganiami](00_START.md#wymagania-sprzętowe). Kocioł jest prawdziwy: podłączaj magistralę przy odłączonym zasilaniu zgodnie z instrukcją producenta.
- Przygotuj **hasło urządzenia** (min. 8 znaków) i **zapisz kod odzyskiwania**, który pokaże aplikacja przy konfiguracji. **Nie wpisuj ich do żadnych plików repozytorium ani zgłoszeń.**
- Domyślnie każdy nowo sparowany klient ma **tylko odczyt**. Uprawnienie zapisu nadajesz świadomie (pkt 3).

## 1. Pierwsze wgranie firmware

Do pierwszego wgrania służy **web installer** (działa w przeglądarce, bez instalowania Pythona i esptool). Szczegóły i ograniczenia: [docs/WEB_INSTALLER.md](../WEB_INSTALLER.md).

1. Podłącz XIAO ESP32-C6 kablem USB do komputera.
2. Otwórz instalator: `https://gieoerzet.github.io/TeklaPelletCANv2/installer/` (adres zakłada włączone GitHub Pages; jeśli nie działa, sprawdź *Settings → Pages* repozytorium).
3. Użyj **Chrome lub Edge** (Web Serial), wybierz port i uruchom wgrywanie. Instalator pobiera obraz `tekla_pellet_flash.bin` z wydania `installer-latest`, **kasuje całą pamięć flash** i zapisuje obraz od adresu 0x0, po czym resetuje moduł.
4. Pełne kasowanie jest celowe: usuwa konfigurację Wi-Fi, hasła i dane OTA. Po wgraniu moduł jest „fabryczny”.

Alternatywy (tylko gdy web installer nie działa):

- ręczny plik `.bin` w tym samym instalatorze (sekcja „Ręczny BIN”, plik traktowany jak pełny obraz zapisywany od 0x0): pobierz `tekla_pellet_flash.bin` z [wydania](https://github.com/GieOeRZet/TeklaPelletCANv2_flash/releases/latest). Użyj tej drogi, gdy przycisk „Połącz i wgraj firmware” nie pobierze obrazu (GitHub może blokować pobieranie z innej strony, [opis](../WEB_INSTALLER.md));
- `esptool` z plikiem `tekla_pellet_flash.bin` z [wydania](https://github.com/GieOeRZet/TeklaPelletCANv2_flash/releases/latest): `esptool.py --chip esp32c6 write_flash 0x0 tekla_pellet_flash.bin`;
- pełny obraz jest też potrzebny po „zbrickowaniu” modułu albo przy zmianie układu partycji.

Instalator **nie zna haseł ani PIN-ów** i nie komunikuje się z magistralą CAN - jedynie flashuje moduł.

## 2. Pierwsza konfiguracja: Wi-Fi i hasło

Nowy (lub po resecie fabrycznym) moduł jest „nieskonfigurowany” i udostępnia:

- **Bluetooth LE** o nazwie `TeklaPellet-<xxxxxx>` (reklamowane tylko dla modułu nieskonfigurowanego lub bez Wi-Fi od ponad 3 minut; wyłącza się po stabilnym połączeniu z siecią);
- **otwarty punkt dostępowy Wi-Fi** o tej samej nazwie z **portalem WWW** pod adresem `http://192.168.4.1/`.

Wybierz jedną z dróg:

### A. Aplikacja Android (zalecana)

1. Zainstaluj aplikację ([04_ANDROID.md](04_ANDROID.md)), przyznaj uprawnienia Bluetooth (Android 12+: wyszukiwanie i łączenie) oraz lokalizacji (potrzebna, by aplikacja podpowiedziała listę sieci Wi-Fi; można też wpisać nazwę sieci ręcznie).
2. W aplikacji wybierz dodawanie modułu przez Bluetooth, wskaż moduł `TeklaPellet-…`.
3. Podaj nazwę sieci Wi-Fi, hasło Wi-Fi i **nowe hasło urządzenia** (min. 8 znaków).
4. Aplikacja wygeneruje i pokaże **kod odzyskiwania** (20 znaków w grupach po 4). Jest widoczny tylko raz: **zapisz go w bezpiecznym miejscu poza repozytorium**.
5. Moduł zapisze konfigurację, połączy się z Wi-Fi i zostanie automatycznie sparowany z aplikacją.

Łącze BLE jest szyfrowane („Just Works”). Chroni to przed podsłuchem pasywnym, ale nie przed aktywnym atakującym w zasięgu w chwili konfiguracji ([06_BEZPIECZENSTWO.md](06_BEZPIECZENSTWO.md)).

### B. Portal WWW przez punkt dostępowy

1. Połącz telefon/komputer z siecią Wi-Fi `TeklaPellet-<xxxxxx>`.
2. Otwórz `http://192.168.4.1/`, wypełnij formularz pierwszej konfiguracji: wybierz sieć („Szukaj sieci”), podaj hasło Wi-Fi i nowe hasło urządzenia, naciśnij „Połącz i zapisz” i zapisz pokazany kod odzyskiwania.
3. Po chwili (do 40 s) strona pokaże **adres IP modułu** w Twojej sieci (od firmware 0.5.60). Zapisz go, wróć do domowego Wi-Fi i otwórz ten adres. Gdy hasło Wi-Fi jest błędne, strona powie o tym i pozwoli je poprawić. Jeśli telefon rozłączy się z siecią `TeklaPellet-…`, połącz się z nią ponownie; działa jeszcze 5 minut po udanym połączeniu.
4. Starszy firmware restartuje się bez pokazania adresu. Wtedy znajdź moduł po nazwie mDNS `teklapellet-<ostatnie 6 znaków MAC>.local` albo w liście DHCP routera.

Konfiguracja przeżywa restart, zanik zasilania i aktualizacje firmware. Ponowna „pierwsza konfiguracja” zwróci błąd `already_configured` - zmiany robisz już po odblokowaniu serwisowym (pkt 5).

## 3. Parowanie klienta i token z zapisem

Klienci (Android, Home Assistant) **parują się z modułem raz hasłem urządzenia** i dostają **stały token** (hasło nie jest potem przechowywane po stronie klienta, a w module jest tylko skrót tokenu).

| Klient | Jak paruje | Uprawnienie zapisu |
|---|---|---|
| **Home Assistant** | krok „Parowanie” przy dodawaniu integracji | wybierasz **Tylko odczyt** albo **Odczyt i zapis** ([02_HOME_ASSISTANT.md](02_HOME_ASSISTANT.md)); zmiana później przez *Rekonfiguruj → Zmień uprawnienie* |
| **Android** | „Sparuj” przy module z listy mDNS albo po adresie IP | aplikacja prosi o token z uprawnieniem zapisu; włączenie zapisu do kotła w UI jest dodatkowo pod kontrolą aplikacji ([04_ANDROID.md](04_ANDROID.md)) |

Zasady:

- Moduł obsługuje **maksymalnie 8 sparowanych klientów** (kolejny dostaje błąd „too_many_clients”).
- Uprawnienie zapisu można **zmienić lub odebrać** każdemu sparowanemu klientowi w portalu modułu (*Moduł → Sparowani klienci*) po odblokowaniu serwisowym; zmiana działa od razu. Odwołanie tokenu też.
- Zmiana hasła urządzenia **nie odwołuje** tokenów klientów - jeśli podejrzewasz wyciek tokenu, usuń klienta w portalu modułu.
- Sesja zalogowana samym hasłem (portal WWW bez „Zapamiętaj tę przeglądarkę”) **nigdy nie zapisuje do kotła**; zapis wymaga tokenu klienta z uprawnieniem zapisu.

## 4. Hasła i kod odzyskiwania

| Sekret | Do czego | Gdzie jest przechowywany |
|---|---|---|
| **Hasło urządzenia** (min. 8 znaków) | parowanie klientów, odblokowanie serwisowe (zmiany sieci, klienci, OTA) | w module (NVS); u klientów **nie** (tylko token) - wyjątek: opcjonalne hasło OTA w opcjach integracji HA |
| **Token klienta** | codzienna praca klienta | w kliencie (Android: zaszyfrowany w Android Keystore); w module tylko skrót |
| **Kod odzyskiwania** | ustawienie nowego hasła, gdy je zapomnisz, bez fizycznego dostępu | w module tylko skrót; kod zna właściciel |
| **Hasło DEV** (osobne, min. 8 znaków) | kanał BETA (OTA z wydania `beta`) | w module; opcjonalne |
| **PIN-y poziomów kotła** | odblokowanie dalszych pozycji menu w kartach HA i w Androidzie | stała polityka w pliku [data/access_levels.json](../../data/access_levels.json) - **nie** dotyczą modułu ESP |

Zapomniane hasło: w aplikacji (okno parowania → „Nie pamiętam hasła”) podaj kod odzyskiwania i nowe hasło. Moduł **bez** ustawionego kodu odzyskiwania można odzyskać tylko ponownym wgraniem firmware przez USB. Reset fabryczny kasuje także kod.

Po błędnych próbach hasła obowiązuje blokada (5 prób na minutę na adres IP).

## 5. Portal WWW modułu

Pod adresem `http://<adres-modułu>/` jest **portal WWW** (od firmware 0.5.52; zastąpił dawną stronę serwisową): podgląd i nastawy kotła oraz ustawienia modułu w zakładce **Moduł**. Pełny opis: [WWW_LITE.md](../WWW_LITE.md).

| Pulpit | Harmonogram | Ustawienia modułu |
|---|---|---|
| ![Pulpit portalu](../zrzuty_www_lite/01_pulpit.png) | ![Harmonogram w portalu](../zrzuty_www_lite/04_harmonogram.png) | ![Ustawienia modułu](../zrzuty_www_lite/07_modul.png) |

*Zrzuty z atrapy modułu (dane przykładowe).*

**Dostęp:** po zalogowaniu hasłem urządzenia przeglądarka tylko odczytuje. Żeby zmieniać nastawy kotła, wybierz *Moduł → Dostęp → Zezwól na zmiany w kotle* (przeglądarka zostaje sparowana i zajmuje jedno z 8 miejsc klientów).

W zakładce **Moduł** (operacje serwisowe pytają o hasło, odblokowanie jest ważne 5 minut) możesz:

- zmienić sieć Wi-Fi - moduł próbuje się połączyć, a **bez adresu IP po ok. 40 s wraca do poprzedniej sieci** (nowa sieć zapisywana dopiero po sukcesie);
- ustawić stały adres IP - wymaga **potwierdzenia z nowego adresu w ciągu 60 s**, inaczej powrót do poprzednich ustawień;
- zmienić nazwę urządzenia i hasło, zarządzać klientami (lista, uprawnienie zapisu, usuwanie);
- ustawić zegar kotła z przeglądarki;
- zobaczyć diagnostykę i dziennik oraz wyeksportować go do pliku;
- wgrać firmware z pliku, ustawić hasło DEV (kanał BETA);
- wykonać restart lub reset fabryczny (wymaga wpisania potwierdzenia).

Awaryjny AP: jeśli moduł przez ponad 3 minuty nie ma Wi-Fi, ponownie włącza otwarty AP `TeklaPellet-<xxxxxx>` (sam portal modułu; operacje nadal wymagają hasła).

## 6. Aktualizacje firmware (OTA)

Wydania i numeracja: [docs/AKTUALIZACJE.md](../AKTUALIZACJE.md). Plik do aktualizacji przez sieć to **`tekla_pellet.bin`** z wydania (nie `tekla_pellet_flash.bin` - to pełny obraz do USB). Moduł:

- zapisuje obraz do nieaktywnego slotu, sprawdza format i zgodność nazwy projektu,
- restartuje się,
- **jeśli w ciągu ok. 30 s nie wystartuje zdrowo (HTTP + CAN), automatycznie wraca do poprzedniego firmware**.

Ochroną OTA jest **hasło urządzenia** (bez podpisu kryptograficznego): kto je zna, może wgrać własne firmware tego projektu. Chroń hasło i sieć.

| Sposób | Kiedy używać | Wymaga |
|---|---|---|
| **Home Assistant** - encja „Firmware modułu” → *Zainstaluj* | najwygodniejszy; HA pobiera obraz z GitHub i wgrywa po sieci lokalnej (moduł nie potrzebuje internetu) | integracja z uprawnieniem **zapisu** i **hasło urządzenia w opcjach integracji** ([02_HOME_ASSISTANT.md](02_HOME_ASSISTANT.md#aktualizacja-modułu-z-ha)) |
| **Android** - *Ustawienia → Aktualizacje → Zaktualizuj moduł* | telefon pobiera plik z GitHub i wgrywa go modułowi (moduł nie potrzebuje internetu) | hasło urządzenia; token z zapisem |
| **Skrypt `tools/ota_upload.py`** z Debiana/komputera | brak internetu w module, automatyzacja, plik własny | Python 3, hasło urządzenia |
| **Portal modułu** → *Moduł → Aktualizacja* → plik `.bin` | z przeglądarki, plik `tekla_pellet.bin` pobrany ręcznie | hasło urządzenia |
| **USB + web installer** | pierwsze wgranie, moduł „zbrickowany” | kabel USB |
| Moduł „sam z GitHub” (przyciski „Niech moduł pobierze sam”, „Zainstaluj” w portalu) | **nie używaj w obecnych wersjach (do 0.5.57):** kończy się błędem `http_-1` także z internetem (znany błąd A1) | - |

### Skrypt z Debiana / komputera

Hasło podaj **w zmiennej środowiskowej** (nie wpisuj go w historii powłoki ani w plikach repozytorium) albo pozwól skryptowi zapytać interaktywnie:

```bash
# hasło z menedżera haseł wprowadzone do zmiennej tylko na czas sesji
read -rs TPC_PASSWORD && export TPC_PASSWORD
python3 tools/ota_upload.py --host <adres-ip-modułu> --latest
```

`--latest` pobiera z GitHub ostatnie wydanie `vX.Y.Z` i wgrywa `tekla_pellet.bin`. Można też wskazać plik: `python3 tools/ota_upload.py --host <adres-ip-modułu> tekla_pellet.bin`. Skrypt używa tylko biblioteki standardowej Pythona.

### Kanał BETA (opcjonalnie, dla deweloperów)

Po odblokowaniu konta DEV (osobne hasło) moduł może pobrać obraz z wydania `beta` w repo `TeklaPelletCANv2_flash` ([09_WYDANIA.md](09_WYDANIA.md#kanał-beta)). Pobieranie idzie przez HTTPS; to funkcja deweloperska, **niesprawdzona na sprzęcie**. Szczegóły w [API_ESP.md, pkt 10](../API_ESP.md).

### Aktualizacja ze starego firmware PelletCAN v1

Jest osobna ścieżka (plik `tekla_pellet_v1_signed.bin` z wydania wgrywany na stronie starego modułu). Procedura i ostrzeżenia (wszystko po starym firmware zostaje wyczyszczone, powrót do v1 tylko przez USB): [docs/AKTUALIZACJE.md](../AKTUALIZACJE.md#aktualizacja-ze-starego-firmware-pelletcan-v1-bez-kabla--najprościej).

## 7. Lista kontrolna po instalacji

1. Moduł widoczny w sieci (mDNS `_teklapellet._tcp` albo adres IP z routera); strona `http://<adres>/` się otwiera.
2. W Home Assistancie: atrybut `can` encji **Połączenie** = `ok` (moduł odbiera ramki z magistrali). `brak odpowiedzi` przy działającym module znaczy: kocioł/magistrala nie odpowiada - zob. [07_ROZWIAZYWANIE_PROBLEMOW.md](07_ROZWIAZYWANIE_PROBLEMOW.md).
3. Wartości temperatur na karcie/ekranie zgadzają się z panelem kotła.
4. Uprawnienie zapisu nadane **tylko** tym klientom, którzy go potrzebują.
5. Hasło urządzenia i kod odzyskiwania zapisane w bezpiecznym miejscu.
6. Pierwszy zapis testuj **przy kotle**, świadomie, jedną nastawą, i porównaj z panelem ([05_UZYTKOWANIE.md](05_UZYTKOWANIE.md#zasada-nr-1-bezpieczeństwo-kotła)). Pełna lista kontrolna testu sprzętowego: [docs/TEST_SPRZETOWY_2026-11-26.md](../TEST_SPRZETOWY_2026-11-26.md).
