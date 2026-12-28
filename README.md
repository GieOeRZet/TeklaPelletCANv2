# TeklaPelletCANv2

**Moduł ESP32-C6 + CAN, integracja Home Assistant (HACS) z kartami oraz aplikacja Android dla kotłów na pellet ze sterownikiem Estyma igneoTouch.**

> **English summary.** TeklaPelletCANv2 is an independent, unofficial add-on for pellet boilers with the Estyma igneoTouch controller (panel firmware FW2213TK). A small **ESP32-C6 (Seeed XIAO) + MCP2515** module sits on the boiler's CAN bus as an extra node and exposes a REST/WebSocket API on the local network. Clients: a **Home Assistant integration** (installed via HACS) with two Lovelace cards (*classic* = 1:1 copy of the panel screens, *modern* = same content in a glass-style UI) and a native **Android app**. Writes to the boiler need a token with an explicit write permission (read-only by default), happen only after confirmation in the UI, and are verified by read-back. **Not tested on a real boiler end-to-end yet** - see [Status](#status). Documentation is in Polish: [docs/dokumentacja/](docs/dokumentacja/00_START.md). Use at your own risk; the project is not affiliated with the boiler or controller manufacturers and does not replace the original controller.

## Spis treści

[Co to jest](#co-to-jest) · [Zrzuty ekranu](#zrzuty-ekranu) · [Szybki start](#szybki-start) · [Dokumentacja](#dokumentacja) · [Wydania i HACS](#wydania-i-hacs) · [Status](#status) · [Bezpieczeństwo](#bezpieczeństwo) · [Licencja i zastrzeżenia](#licencja-i-zastrzeżenia) · [Współpraca](#współpraca) · [Struktura repozytorium](#struktura-repozytorium)

## Co to jest

Dodatkowy moduł, który podłączasz do magistrali CAN kotła obok oryginalnego panelu. Dzięki niemu możesz **z telefonu i z Home Assistanta** oglądać stan kotła (temperatury, palnik, obiegi CO/CWU, bufor, solary, alarmy) oraz - jeśli sam na to pozwolisz - zmieniać nastawy, tak jak na panelu.

```mermaid
flowchart LR
    K["Kocioł Estyma igneoTouch"] <-- "CAN 125 kbit/s" --> M["Moduł ESP32-C6 + MCP2515<br/>most CAN - API"]
    M <-- "Wi-Fi / HTTP" --> HA["Home Assistant<br/>integracja + karty"]
    M <-- "Wi-Fi / HTTP" --> A["Aplikacja Android"]
```

- **Moduł ESP** to bramka CAN na REST/WebSocket i **lekki portal WWW** (podgląd, nastawy, ustawienia modułu; [opis](docs/WWW_LITE.md)). Pełne interfejsy robią klienci (Android, Home Assistant).
- **Domyślnie tylko odczyt.** Zapis do kotła wymaga tokenu z osobnym uprawnieniem, odbywa się po potwierdzeniu w oknie (OK) i jest weryfikowany odczytem zwrotnym. Żadnych automatycznych zapisów.
- **Dwie karty HA:** *classic* (1:1 z oryginalnym panelem 480x272) i *modern* (te same ekrany i poziomy PIN w wyglądzie „Modern Glass”).
- **Wszystko lokalnie**, bez chmury; aktualizacje przez GitHub Releases, HACS, OTA.
- Cała **analiza panelu** (inżynieria wsteczna, emulator, dowody) jest w tym samym repozytorium - projekt jest samodzielny.

## Zrzuty ekranu

Zrzuty pochodzą z trybu demo/DEV (dane przykładowe), nie z prawdziwego kotła.

| Android: Pulpit | Android: Kocioł | Android: Alarmy |
|---|---|---|
| ![Android Pulpit](https://raw.githubusercontent.com/GieOeRZet/teklapelletcanv2/screenshots/home.png) | ![Android Kocioł](https://raw.githubusercontent.com/GieOeRZet/teklapelletcanv2/screenshots/kociol.png) | ![Android Alarmy](https://raw.githubusercontent.com/GieOeRZet/teklapelletcanv2/screenshots/alarms.png) |

| Karta modern: Pulpit | Karta modern: Menu | Karta modern: Nastawy kotła |
|---|---|---|
| ![Karta modern Pulpit](docs/zrzuty_karta_modern/home_1000_dark.png) | ![Karta modern Menu](docs/zrzuty_karta_modern/menu_1000_dark.png) | ![Karta modern Nastawy](docs/zrzuty_karta_modern/kociol_nastawy_1000_dark.png) |

Karta classic (po lewej karta, po prawej oryginalny panel, dalej różnica):

![Karta classic kontra oryginał](docs/zrzuty_karta_dev/porownanie_0.png)

Więcej: [zrzuty Androida](https://github.com/GieOeRZet/teklapelletcanv2/tree/screenshots), [karta modern](docs/zrzuty_karta_modern/), [porównania karty classic](docs/zrzuty_karta_dev/przeglad_1do1/README.md).

## Szybki start

1. **Wgraj firmware do modułu** przez przeglądarkę (Chrome/Edge): [web installer](https://gieoerzet.github.io/TeklaPelletCANv2/installer/) ([opis](docs/WEB_INSTALLER.md)).
2. **Skonfiguruj moduł** (Wi-Fi, hasło urządzenia, kod odzyskiwania - zapisz go!) aplikacją Android przez Bluetooth albo stroną serwisową ([instrukcja](docs/dokumentacja/01_INSTALACJA_MODULU.md)).
3. **Home Assistant:** HACS → ⋮ → Własne repozytoria → `https://github.com/GieOeRZet/TeklaPelletHA_v2` (Integracja) → pobierz → **restart HA** → *Dodaj integrację → PelletCAN* → hasło urządzenia, uprawnienie *Tylko odczyt* (domyślnie) lub *Odczyt i zapis* ([instrukcja](docs/dokumentacja/02_HOME_ASSISTANT.md)).
4. **Dodaj kartę** na pulpicie ([karty](docs/dokumentacja/03_KARTY_HA.md)):

   ```yaml
   type: custom:pelletcan-classic-card          # albo custom:pelletcan-modern-card
   ```

5. **Android:** pobierz `TeklaPellet.apk` z [wydania](https://github.com/GieOeRZet/TeklaPelletDROIDv2/releases/latest) i sparuj moduł ([instrukcja](docs/dokumentacja/04_ANDROID.md)).
6. Pierwszy zapis do kotła wykonaj **świadomie, przy kotle** ([bezpieczeństwo](docs/dokumentacja/05_UZYTKOWANIE.md#zasada-nr-1-bezpieczeństwo-kotła)).

Wymagania: Seeed XIAO ESP32-C6 + MCP2515, Home Assistant 2025.1.0+, Android 8.0+. Szczegóły: [00_START.md](docs/dokumentacja/00_START.md#wymagania-sprzętowe).

## Dokumentacja

Pełna dokumentacja (po polsku) jest w [docs/dokumentacja/](docs/dokumentacja/00_START.md):

| Rozdział | Dla kogo | Treść |
|---|---|---|
| [00. Start](docs/dokumentacja/00_START.md) | wszyscy | co to jest, architektura, wymagania, co działa a co nie |
| [01. Instalacja modułu](docs/dokumentacja/01_INSTALACJA_MODULU.md) | instalator | flash, Wi-Fi/BLE, parowanie, token zapisu, hasła, OTA |
| [02. Home Assistant](docs/dokumentacja/02_HOME_ASSISTANT.md) | użytkownik, instalator | HACS, konfiguracja, encje, usługi, aktualizacja modułu |
| [03. Karty HA](docs/dokumentacja/03_KARTY_HA.md) | użytkownik | classic i modern, opcje, YAML, poziomy PIN |
| [04. Android](docs/dokumentacja/04_ANDROID.md) | użytkownik | instalacja, parowanie, ekrany, aktualizacje |
| [05. Użytkowanie](docs/dokumentacja/05_UZYTKOWANIE.md) | użytkownik | obsługa i bezpieczeństwo kotła |
| [06. Bezpieczeństwo](docs/dokumentacja/06_BEZPIECZENSTWO.md) | instalator, deweloper | model zagrożeń, token zapisu, OTA, sieć |
| [07. Rozwiązywanie problemów](docs/dokumentacja/07_ROZWIAZYWANIE_PROBLEMOW.md) | wszyscy | FAQ, błędy, diagnostyka |
| [08. Architektura](docs/dokumentacja/08_ARCHITEKTURA.md) | deweloper | monorepo, przepływ danych, generatory, testy, CI |
| [09. Wydania](docs/dokumentacja/09_WYDANIA.md) | deweloper | procedura wydania, HACS, OTA |
| [10. RE panelu](docs/dokumentacja/10_RE_PANELU.md) | deweloper | skąd dane, etykiety dowodów |
| [11. Słownik](docs/dokumentacja/11_SLOWNIK.md) | wszyscy | pojęcia |

Dokumenty techniczne (kontrakt, status, kolejka prac): [docs/README.md](docs/README.md) - m.in. [kontrakt API modułu](docs/API_ESP.md), [status prac](docs/STATUS.md), [zadania](docs/ZADANIA.md), zmiany: [firmware](docs/CHANGELOG_FIRMWARE.md), [Android](docs/CHANGELOG_ANDROID.md), [HA](docs/CHANGELOG_HA.md).

## Wydania i HACS

- Wydania (osobno per komponent): firmware [TeklaPelletCANv2_flash](https://github.com/GieOeRZet/TeklaPelletCANv2_flash/releases/latest), aplikacja [TeklaPelletDROIDv2](https://github.com/GieOeRZet/TeklaPelletDROIDv2/releases/latest), integracja HA [TeklaPelletHA_v2](https://github.com/GieOeRZet/TeklaPelletHA_v2/releases/latest). Wersje komponentów (osobne linie): [`versions/firmware`](versions/firmware), [`versions/android`](versions/android), [`versions/ha`](versions/ha).
- Integracja HA przez **HACS** (własne repozytorium, [`hacs.json`](hacs.json)); po aktualizacji restart HA i Ctrl+F5.
- Aktualizacja modułu: z HA, z aplikacji Android lub skryptem `tools/ota_upload.py` ([AKTUALIZACJE](docs/AKTUALIZACJE.md)).
- Procedura wydania: [09_WYDANIA.md](docs/dokumentacja/09_WYDANIA.md).

## Status

Stan na wersję 0.5.45. Szczegółowy, aktualizowany stan i legenda: [docs/STATUS.md](docs/STATUS.md).

| Element | Stan |
|---|---|
| Moduł ESP (most CAN, REST/WS, parowanie, OTA z rollbackiem) | odczyty **sprawdzone na prawdziwym kotle**; zapisy po 0.5.28 (Test wyjść, tryby, włącznik, paliwo, potwierdzanie alarmów) **niepotwierdzone na kotle** |
| Integracja HA (encje, usługi, zeroconf, aktualizacja modułu) | działa na żywym HA w podstawowym zakresie; zeroconf w sieci IoT i aktualizacja modułu z HA **niesprawdzone** |
| Karta classic | ok. 80%; na żywym HA widziana przez właściciela częściowo |
| Karta modern | ok. 50%; sprawdzona tylko na atrapie |
| Android | ok. 75%; kompilacja i zrzuty w CI, praca z prawdziwym modułem po ostatnich zmianach niepotwierdzona |
| Analiza panelu (RE) | ok. 90% |
| Klient Windows, WWW w ESP | nie rozpoczęte / odłożone |

**Nie zakładaj, że „skompilowane” znaczy „sprawdzone na kotle”.** Lista niesprawdzonych elementów jest w [00_START.md](docs/dokumentacja/00_START.md#co-działa-a-co-nie) i [STATUS.md](docs/STATUS.md).

## Bezpieczeństwo

Kocioł jest prawdziwy. Moduł jest bramką: zapis tylko tokenem z uprawnieniem zapisu (domyślnie tylko odczyt), tylko dla parametrów z modelu, po odczycie zwrotnym; brak automatycznych zapisów; PIN-y poziomów obsługują klienci, nie moduł. API działa po HTTP w sieci lokalnej - **nie wystawiaj modułu do internetu**, trzymaj go w sieci IoT. Pełny opis: [06_BEZPIECZENSTWO.md](docs/dokumentacja/06_BEZPIECZENSTWO.md). PIN-y poziomów dostępu panelu (stała polityka klientów) są w pliku [data/access_levels.json](data/access_levels.json). Zgłoszenia o błędach bezpieczeństwa przekaż właścicielowi repozytorium (bez publikowania szczegółów w otwartym zgłoszeniu).

## Licencja i zastrzeżenia

- Kod i dokumentacja własna autora: **TeklaPelletCAN Non-Commercial License** (użytek osobisty, domowy, edukacyjny i hobbystyczny; **zakaz użycia komercyjnego** bez pisemnej zgody autora; zmiany na tej samej licencji) - pełny tekst: [analiza/LICENSE](analiza/LICENSE).
- Projekt jest **niezależny i nieoficjalny**. Nie jest związany z producentem kotłów ani producentem sterowników, nie jest przez nich zatwierdzony ani wspierany i **nie zastępuje** oryginalnego sterownika - to dodatkowe urządzenie na magistrali CAN.
- **Grafiki panelu (bitmapy producenta) i plik firmware sterownika** (`analiza/FW2213TK_kopia.bin`) są własnością ich właścicieli i znajdują się w repozytorium **na odpowiedzialność właściciela projektu**; wchodzą do firmware/aplikacji w czasie kompilacji. Licencja powyżej ich nie obejmuje.
- **Podłączenie do magistrali CAN kotła i zapis parametrów odbywa się na własne ryzyko** - może naruszyć gwarancję producenta i prowadzić do nieprawidłowej pracy kotła. Oprogramowanie dostarczane „tak jak jest”, bez gwarancji.

## Współpraca

- Błędy i pomysły: [Issues](https://github.com/GieOeRZet/teklapelletcanv2/issues) (bez haseł, tokenów, kodu odzyskiwania, nazwy i hasła Wi-Fi; diagnostykę przejrzyj przed wklejeniem).
- Zmiany w kodzie: zasady w [CLAUDE.md](CLAUDE.md) (minimalne zmiany, weryfikacja po każdej zmianie, brak sekretów w repo, dowody oznaczone MEASURED/STRONG/INFERENCE/OPEN/REJECTED) i [08_ARCHITEKTURA.md](docs/dokumentacja/08_ARCHITEKTURA.md). Praca na gałęziach roboczych, wydania z `main` robi właściciel.
- Najbardziej potrzebne: **testy na prawdziwych kotłach** (zapisy, kaskada, magazyn, różne wersje firmware sterownika) - dokładnie opisz wynik i niepowodzenia.
- Nowy deweloper/agent: zacznij od [docs/README.md](docs/README.md) i [docs/PRZEWODNIK_PRACY.md](docs/PRZEWODNIK_PRACY.md).

## Struktura repozytorium

| Katalog | Zawartość |
|---|---|
| `esp/` | firmware ESP32-C6 (ESP-IDF 5.4); rdzeń `components/tekla_core` testowalny na hoście |
| `custom_components/pelletcan/` | integracja Home Assistant i karty (`www/`) |
| `android/` | aplikacja Android (Kotlin + Compose) |
| `data/` | model urządzenia (`device_model.json`), menu, poziomy dostępu |
| `ui/` | modele wspólne klientów, bitmapy panelu, lekki portal WWW (`lite/`), wkompilowany w firmware |
| `tools/` | generatory, `ota_upload.py`, atrapa API (`mock/`), DEV karty (`card_dev/`) |
| `web_installer/` | strona do pierwszego wgrania (Web Serial) |
| `analiza/` | analiza panelu: firmware sterownika, dekompilacja, emulator, ~230 narzędzi, dowody |
| `archiwum_v1/` | historia: poprzedni produkt PelletCAN v1 (tylko do odczytu) |
| `docs/` | dokumentacja ([indeks](docs/README.md); pełna: [docs/dokumentacja/](docs/dokumentacja/00_START.md)) |
