# Dokumentacja PelletCAN

- [HANDOFF_2026-12-10.md](HANDOFF_2026-12-10.md): przekazanie sesji (stan, w toku, kolejność, decyzje, środowisko)
- [INDEKS_RE_GDZIE_SPRAWDZAC.md](INDEKS_RE_GDZIE_SPRAWDZAC.md): gdzie szukać reguł w RE przed każdą zmianą zachowania
- [PLAN_GLOWNY_2026-12-08.md](PLAN_GLOWNY_2026-12-08.md): pełna lista zadań, decyzji i ryzyk (wątki A–D)

Aktualne wersje: pliki `versions/firmware`, `versions/android`, `versions/ha` (osobne linie wersji komponentów; jedno źródło prawdy na komponent). Opis projektu, zrzuty i szybki start: [README.md](../README.md) w korzeniu repo.

## Dokumentacja

Pełna, uporządkowana dokumentacja po polsku w katalogu [dokumentacja/](dokumentacja/00_START.md), dla trzech grup czytelników: **U** = użytkownik, **I** = instalator/serwis, **D** = deweloper.

| Rozdział | Dla | Treść |
|---|---|---|
| [00. Start](dokumentacja/00_START.md) | U I D | co to jest, schemat architektury, wymagania sprzętowe, co działa a co nie |
| [01. Instalacja modułu](dokumentacja/01_INSTALACJA_MODULU.md) | I | web installer, Wi-Fi/BLE, portal WWW, parowanie, token z zapisem, hasła, aktualizacje OTA |
| [02. Home Assistant](dokumentacja/02_HOME_ASSISTANT.md) | U I | HACS, konfiguracja, uprawnienie zapisu, zeroconf, encje, usługi, aktualizacja modułu z HA |
| [03. Karty HA](dokumentacja/03_KARTY_HA.md) | U | karty classic i modern, opcje (`entry_id`, `mode`, `level`, `screen`, `max_width`, `mirror`), YAML, ekrany, poziomy PIN |
| [04. Android](dokumentacja/04_ANDROID.md) | U | APK, parowanie, ekrany, poziomy, alarmy, aktualizacje |
| [05. Użytkowanie](dokumentacja/05_UZYTKOWANIE.md) | U | obsługa kotła i jego bezpieczeństwo |
| [06. Bezpieczeństwo](dokumentacja/06_BEZPIECZENSTWO.md) | I D | model zagrożeń, token zapisu, OTA, sieć IoT |
| [07. Rozwiązywanie problemów](dokumentacja/07_ROZWIAZYWANIE_PROBLEMOW.md) | U I | FAQ: brak połączenia, `can_timeout`, starsze firmware kotła, karta, błędy zapisu |
| [08. Architektura](dokumentacja/08_ARCHITEKTURA.md) | D | monorepo, przepływ danych, model, generatory, karty, Android, testy, CI |
| [09. Wydania](dokumentacja/09_WYDANIA.md) | D | procedura wydania, HACS, OTA |
| [10. RE panelu](dokumentacja/10_RE_PANELU.md) | D | skąd dane, etykiety dowodów, odesłanie do `analiza/` |
| [11. Słownik](dokumentacja/11_SLOWNIK.md) | U I D | pojęcia |

## Dokumenty techniczne i robocze

Poniższe dokumenty są dla deweloperów i agentów (stan prac, kontrakt, historia). To wybór najważniejszych; pełna lista: [MAPA_REPO.md](MAPA_REPO.md).

| Dokument | Po co |
|---|---|
| `PRZEWODNIK_PRACY.md` | **zacznij tu:** jak ruszyć, jak szukać (mapa repo i RE), jak sprawdzać (DEV, testy, probe), procedura wydania, pułapki |
| `AUDYT_3x3_2026-12-28.md`, `ZNALEZISKA_2026-12-28.md` | **znane błędy**: co naprawiono, co otwarte, kolejność napraw |
| `STATUS.md` | **historyczny** stan z 2026-12-03 (0.5.34); aktualny skrót: `dokumentacja/00_START.md` |
| `ZADANIA.md` | dawna kolejka prac (w większości wykonana); aktualne zadania: `PLAN_GLOWNY_2026-12-08.md` i audyt |
| `API_ESP.md` | **kontrakt API** modułu (REST/WS/BLE); zmiana = aktualizacja tego pliku i `tools/mock/` |
| `AKTUALIZACJE.md` | wersjonowanie, wydania, powiadomienia o nowych wersjach, aktualizacja modułu (aplikacja, HA, Debian/skrypt, USB) |
| `CHANGELOG_FIRMWARE.md`, `CHANGELOG_ANDROID.md`, `CHANGELOG_HA.md` | zmiany per komponent (od 0.5.47); `CHANGELOG.md` = indeks i historia wspólna do 0.5.47 |
| `WEB_INSTALLER.md` | pierwsze wgranie przez przeglądarkę (USB) |
| `INSTRUKCJA_BUDOWY_NIEZALEZNEJ.md` | mapa zasobów, protokół CAN/SDO, komendy dla budujących własnego klienta |
| `ANDROID_MODERN_GLASS.md`, `ANDROID_HOME_BASELINE.md`, `UI_ZASADY.md` | wygląd i zasady interfejsu Androida |
| `TEST_SPRZETOWY_2026-11-26.md` | lista kontrolna pierwszego testu na sprzęcie |
| `PROMPT_DLA_AGENTA.md` | polecenie startowe dla agenta |
| `ESP_API_V2.md` | **historyczny** szkic projektowy (nieaktualny w szczegółach; obowiązuje `API_ESP.md`) |
| `KARTA_MIRROR.md` | opcja kart HA `mirror` (tryb lustra, tylko odczyt) |
| `ZMIANA_NAZW_PELLETCAN.md` | zmiana nazw HA na PelletCAN: co sie zmienilo i co zrobic po aktualizacji |
| `ENCJE_HA_POKRYCIE.md` | pokrycie encjami HA względem panelu (liczby, luki, decyzje) |
| `WWW_LITE.md` | portal WWW w module (wydany w firmware 0.5.52) |
| `TABELE_NASTAW.md` | tabele nastaw kotłów Tekla i kalkulator czasu podawania (Android) |
| `zrzuty_karta_dev/` | porównania karty HA z oryginałem (DEV), tabela przed/po |
| `archiwum/` | stare przekazania i dzienniki prac (tylko do odczytu) |
| gałąź `screenshots`, katalog `baseline/` | zrzuty ekranu z emulatora (CI) i punkt odniesienia wyglądu |
