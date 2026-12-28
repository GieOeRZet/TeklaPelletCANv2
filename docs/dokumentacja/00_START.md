# 00. Start: co to jest PelletCAN

> Dokumentacja dla trzech grup czytelników: **UŻYTKOWNIK** (obsługa kotła z telefonu lub z Home Assistanta), **INSTALATOR/SERWIS** (montaż i uruchomienie modułu, aktualizacje, diagnostyka), **DEWELOPER** (kod, dane, wydania).
> Spis wszystkich rozdziałów: [docs/README.md](../README.md#dokumentacja). Ten rozdział jest wstępem dla wszystkich.

**Spis treści:** [Co to jest](#co-to-jest) · [Architektura](#architektura) · [Wymagania sprzętowe](#wymagania-sprzętowe) · [Co działa, a co nie](#co-działa-a-co-nie) · [Którą ścieżkę wybrać](#którą-ścieżkę-wybrać) · [Zastrzeżenia](#zastrzeżenia)

## Co to jest

PelletCAN to **dodatkowy moduł** (ESP32-C6 + kontroler CAN MCP2515) podłączany do magistrali CAN kotła na pellet ze sterownikiem **Estyma igneoTouch** (firmware panelu FW2213TK) oraz oprogramowanie, które pozwala podejrzeć i - jeśli właściciel na to pozwoli - zmieniać nastawy kotła:

- **moduł ESP** - most między magistralą CAN kotła a siecią domową (REST + WebSocket, mDNS) z lekkim [portalem WWW](../WWW_LITE.md) pod adresem modułu;
- **integracja Home Assistant** (instalacja przez HACS) z dwiema kartami interfejsu: **classic** (wierna kopia ekranów panelu Estyma, 480x272) i **modern** (ta sama zawartość w wyglądzie „Modern Glass”);
- **aplikacja Android** (Kotlin + Compose) z pulpitem, ekranami kotła, nastawami, alarmami i aktualizacjami.

To jest projekt **niezależny i nieoficjalny**: nie jest związany z producentami kotła ani sterownika, **nie zastępuje** oryginalnego sterownika - moduł pracuje obok niego jako dodatkowy węzeł na magistrali. Szczegóły i zastrzeżenia: [poniżej](#zastrzeżenia).

## Architektura

```mermaid
flowchart LR
    subgraph Kociol["Kocioł Estyma igneoTouch"]
        ST["Sterownik kotła + panel"]
    end
    ST <-- "magistrala CAN 125 kbit/s" --> MCP["MCP2515"]
    subgraph Modul["Moduł ESP32-C6 (XIAO)"]
        MCP <-- SPI --> ESP["Firmware: most CAN - API<br/>REST + WebSocket, mDNS, BLE (tylko konfiguracja)"]
    end
    ESP <-- "Wi-Fi, HTTP port 80" --> HA["Home Assistant<br/>integracja pelletcan"]
    ESP <-- "Wi-Fi, HTTP" --> AND["Aplikacja Android"]
    HA --> K1["Karta classic<br/>(1:1 z panelem)"]
    HA --> K2["Karta modern<br/>(Modern Glass)"]
    HA --> ENC["Encje, usługi,<br/>aktualizacja modułu"]
    ESP -. "BLE (pierwsza konfiguracja)" .-> AND
    GH["GitHub Releases<br/>+ HACS"] -. "wydania: APK, firmware, integracja" .-> HA
    GH -.-> AND
```

Zasady, które wynikają z tej architektury (pełne uzasadnienie w [06_BEZPIECZENSTWO.md](06_BEZPIECZENSTWO.md)):

1. **Moduł ESP to bramka CAN↔API i lekki portal WWW** (podgląd, nastawy, ustawienia modułu; [opis](../WWW_LITE.md)). Pełne interfejsy robią klienci (Android, Home Assistant).
2. **Zapis do kotła** wymaga tokenu z osobnym uprawnieniem zapisu, odbywa się po potwierdzeniu w interfejsie i jest weryfikowany odczytem zwrotnym. Domyślnie klient dostaje **tylko odczyt**.
3. **PIN-y poziomów dostępu panelu** (poziomy 1-3) obsługują klienci (karta HA, Android); moduł ESP ich nie zna.
4. Wszystko jest identyfikowane **stałym ID modułu** (z adresu MAC), więc można mieć kilka modułów.

## Wymagania sprzętowe

| Element | Wymaganie |
|---|---|
| Kocioł | sterownik Estyma igneoTouch z panelem na magistrali CAN (projekt analizowano na firmware panelu FW2213TK) |
| Moduł | płytka **Seeed XIAO ESP32-C6** + moduł **MCP2515** (SPI), kwarc 16 MHz (jak w poprzednim projekcie; ustawienie w firmware) |
| Magistrala | CAN 125 kbit/s, ramki standardowe 11-bit; moduł zgłasza się jako węzeł o stałym numerze (domyślnie 95, zmienny w konfiguracji firmware) |
| Piny (firmware) | SCK, MISO, MOSI, CS do MCP2515 na wyprowadzeniach XIAO opisanych w `esp/main/config.hpp`; linia INT na GPIO16 (D6), z zapasowym odpytywaniem |
| Sieć | Wi-Fi 2,4 GHz; port 80 (HTTP) w sieci lokalnej lub przez VPN; **bez TLS** (patrz [06_BEZPIECZENSTWO.md](06_BEZPIECZENSTWO.md)) |
| Home Assistant | wersja **2025.1.0 lub nowsza** (`hacs.json`), HACS |
| Android | Android 8.0 (API 26) lub nowszy; BLE do pierwszej konfiguracji modułu |
| Do pierwszego wgrania | komputer z USB i przeglądarką Chrome/Edge (Web Serial), zob. [01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md) |

Schemat okablowania i montażu sprzętowego nie jest częścią tej dokumentacji (dane sprzętowe poprzedniego projektu są w `archiwum_v1/`, tylko do odczytu); sprawdź piny w `esp/main/config.hpp`.

## Co działa, a co nie

Stan na **2026-12-28**: moduł 0.5.54, integracja HA z kartami 0.5.58, aplikacja 0.5.59. Szczegóły i znane błędy: [AUDYT_3x3_2026-12-28.md](../AUDYT_3x3_2026-12-28.md), [ZNALEZISKA_2026-12-28.md](../ZNALEZISKA_2026-12-28.md).

**Sprawdzone na prawdziwym kotle:**

- odczyt wartości na żywo, historia alarmów (odczyt), diagnostyka, parowanie tokenem z zapisem;
- zmiana nastaw (właściciel, moduł 0.5.53);
- ustawienie zegara kotła z telefonu (odczyt po zmianie zgodny, moduł 0.5.53);
- integracja HA na działającym Home Assistant.

**Sprawdzone tylko w testach lub emulatorze, NIEPOTWIERDZONE na kotle:**

- Test wyjść i „Podaj paliwo”;
- potwierdzanie alarmów (poprawione w module 0.5.53; w starszych najpewniej nie działało);
- portal WWW na prawdziwym module;
- aktualizacja modułu z poziomu Home Assistanta;
- wykrywanie modułu przez mDNS między sieciami (zeroconf w HA);
- zmiana Wi-Fi/IP z automatycznym cofnięciem, awaryjny AP, kanał BETA.

**Znane luki i błędy:** moduł nie potrafi sam pobrać aktualizacji z GitHub (błąd A1; wgrywaj z HA, z aplikacji albo z pliku), zapis zegara z kart HA (tylko podgląd; użyj aplikacji lub portalu), klient Windows (nie rozpoczęty). Pełna lista: [AUDYT_3x3, rozdz. 3](../AUDYT_3x3_2026-12-28.md).

> **Uczciwa zasada tej dokumentacji:** jeśli coś nie zostało sprawdzone na sprzęcie, jest to napisane wprost. Nie zakładaj, że „skompilowane” znaczy „działa na kotle”.

## Którą ścieżkę wybrać

| Chcę… | Czytaj |
|---|---|
| uruchomić moduł od zera | [01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md) |
| dodać kocioł do Home Assistanta | [02_HOME_ASSISTANT.md](02_HOME_ASSISTANT.md), potem [03_KARTY_HA.md](03_KARTY_HA.md) |
| używać telefonu z Androidem | [04_ANDROID.md](04_ANDROID.md) |
| wiedzieć, jak bezpiecznie obsługiwać kocioł | [05_UZYTKOWANIE.md](05_UZYTKOWANIE.md), [06_BEZPIECZENSTWO.md](06_BEZPIECZENSTWO.md) |
| naprawić problem | [07_ROZWIAZYWANIE_PROBLEMOW.md](07_ROZWIAZYWANIE_PROBLEMOW.md) |
| rozwijać kod, wydawać wersje | [08_ARCHITEKTURA.md](08_ARCHITEKTURA.md), [09_WYDANIA.md](09_WYDANIA.md), [10_RE_PANELU.md](10_RE_PANELU.md) |
| zrozumieć pojęcia | [11_SLOWNIK.md](11_SLOWNIK.md) |

## Zastrzeżenia

- **Podłączenie do magistrali CAN kotła i zapis parametrów odbywa się na własne ryzyko.** Może naruszyć warunki gwarancji producenta i prowadzić do nieprawidłowej pracy kotła. Oprogramowanie jest dostarczane „tak jak jest”, bez gwarancji (treść: [analiza/LICENSE](../../analiza/LICENSE)).
- Nazwy producentów, grafiki panelu (bitmapy) oraz plik firmware sterownika wykorzystywany do analizy są własnością ich właścicieli; **odpowiedzialność za ich użycie i udostępnianie ponosi właściciel repozytorium** (zasada nr 7 w [CLAUDE.md](../../CLAUDE.md)).
- Moduł nie może być jedynym zabezpieczeniem kotła; zabezpieczenia sprzętowe i sterownik kotła działają niezależnie.
