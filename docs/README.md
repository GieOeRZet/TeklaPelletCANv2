# Dokumentacja TeklaPelletCANv2

Aktualna wersja: plik `VERSION` w korzeniu repo (jedno źródło dla firmware ESP, aplikacji Android, integracji HA i wydań).

| Dokument | Po co |
|---|---|
| `PRZEWODNIK_PRACY.md` | **zacznij tu:** jak ruszyć, jak szukać (mapa repo i RE), jak sprawdzać (DEV, testy, probe), procedura wydania, pułapki |
| `STATUS.md` | co działa, co jest tylko skompilowane, czego nie sprawdzono na sprzęcie; decyzje właściciela |
| `ZADANIA.md` | kolejka prac |
| `API_ESP.md` | **kontrakt API** modułu (REST/WS/BLE); zmiana = aktualizacja tego pliku i `tools/mock/` |
| `AKTUALIZACJE.md` | wersjonowanie, wydania, powiadomienia o nowych wersjach, aktualizacja modułu (aplikacja, HA, Debian/skrypt, USB) |
| `CHANGELOG.md` | historia wydań |
| `WEB_INSTALLER.md` | pierwsze wgranie przez przeglądarkę (USB) |
| `INSTRUKCJA_BUDOWY_NIEZALEZNEJ.md` | mapa zasobów, protokół CAN/SDO, komendy dla budujących własnego klienta |
| `ANDROID_MODERN_GLASS.md`, `ANDROID_HOME_BASELINE.md`, `UI_ZASADY.md` | wygląd i zasady interfejsu Androida |
| `TEST_SPRZETOWY_2026-11-26.md` | lista kontrolna pierwszego testu na sprzęcie |
| `PROMPT_DLA_AGENTA.md` | polecenie startowe dla agenta |
| `ESP_API_V2.md` | **historyczny** szkic projektowy (nieaktualny w szczegółach; obowiązuje `API_ESP.md`) |
| `ENCJE_HA_POKRYCIE.md` | pokrycie encjami HA względem panelu (liczby, luki, decyzje) |
| `WWW_LITE.md` | prototyp lekkiego interfejsu WWW (gdy gotowy) |
| `zrzuty_karta_dev/` | porównania karty HA z oryginałem (DEV), tabela przed/po |
| `archiwum/` | stare przekazania i dzienniki prac (tylko do odczytu) |
| `zrzuty_android/`, `baseline/` | zrzuty ekranu z emulatora (CI) i punkt odniesienia wyglądu |
