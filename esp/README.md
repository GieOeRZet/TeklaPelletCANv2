# esp: firmware modułu (XIAO ESP32-C6 + MCP2515)

Most CAN ↔ API (REST + WebSocket) z lekkim [portalem WWW](../docs/WWW_LITE.md). Pełne interfejsy robią klienci (Android, Home Assistant). Kontrakt: [API_ESP.md](../docs/API_ESP.md).

- **Instrukcja użytkownika:** [docs/dokumentacja/01_INSTALACJA_MODULU.md](../docs/dokumentacja/01_INSTALACJA_MODULU.md)
- **Gotowe pliki:** [TeklaPelletCANv2_flash, wydania](https://github.com/GieOeRZet/TeklaPelletCANv2_flash/releases/latest)
- **Zmiany:** [CHANGELOG_FIRMWARE.md](../docs/CHANGELOG_FIRMWARE.md)

## Układ

| Miejsce | Zawartość |
|---|---|
| `components/tekla_core` | część bez sprzętu: ramki SDO, tablice modelu (**generowane**), strażnik zapisu, JSON, walidacje; testy natywne: `sh components/tekla_core/test/run.sh` |
| `components/mcp2515` | sterownik kontrolera CAN |
| `main/bus.*` | kolejka i odczyt cykliczny CAN, tożsamość węzła, heartbeat |
| `main/web.cpp`, `portal.html.gz` | REST/WS i portal WWW (źródła w `ui/lite/src`, budowa `tools/build_lite.py`) |
| `main/auth.*` | hasło urządzenia, sesje, parowanie tokenem, odblokowanie serwisowe, konto DEV |
| `main/net.*`, `main/ble.*` | Wi-Fi i AP, zmiana sieci/IP z cofnięciem, mDNS; pierwsza konfiguracja przez Bluetooth |
| `main/ota.*` | aktualizacja z pliku i kanał BETA (podpis ECDSA P-256) |
| `main/config.hpp` | stałe: piny, węzły, czasy, adresy wydań |

Piny MCP2515: SCK 19, MISO 20, MOSI 18, CS 17, INT 16 (z awaryjnym odpytywaniem), kwarc 16 MHz, SPI 1 MHz. Antena: domyślnie wbudowana w XIAO; zewnętrzną U.FL wybiera się w działaniu (`POST /api/antenna`, portal, encja HA).

## Budowanie

W CI (`idf-build`, kontener `espressif/idf:v5.4.1`). Lokalnie, ESP-IDF 5.4.x: `cd esp && idf.py set-target esp32c6 && idf.py build`. Partycje: `partitions.csv` (dwa sloty OTA).

## Zachowanie w skrócie

- Zapis do kotła tylko z tokenem z prawem zapisu, tylko dla PID z modelu, z odczytem zwrotnym. Sesja z samego hasła wyłącznie odczytuje. PIN-ów poziomów moduł nie zna, obsługują je klienci.
- Ustawienia modułu (Wi-Fi, IP, hasło, klienci, OTA, restart, reset) wymagają odblokowania hasłem na 5 minut.
- Nowy firmware jest uznawany za poprawny po ok. 30 s działania, inaczej wraca poprzedni.

## Stan

Odczyty, zmiana nastaw i zegar potwierdzone na prawdziwym kotle (0.5.53, 2026-12-28). Znane błędy, w tym niedziałające samodzielne pobieranie aktualizacji (A1), pętla restartów bez MCP2515 (A2) i niepełny reset fabryczny (A4): [AUDYT_3x3_2026-12-28.md](../docs/AUDYT_3x3_2026-12-28.md). Brak TLS: używaj modułu tylko w sieci lokalnej.
