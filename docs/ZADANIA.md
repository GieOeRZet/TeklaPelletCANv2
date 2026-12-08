# Zadania (priorytety) — aktualizacja 2026-12-03

> **Uwaga 2026-12-08:** punkty 16 i 17 (Kaskada, Magazyn, edytory tekstu, Info linia 2, T1–T3 w Buforze) były opisane jako „brak danych w RE”. To było błędne: oznaczają „jeszcze nie wyciągnięte”. Aktualna lista zadań i wątków: [PLAN_GLOWNY_2026-12-08.md](PLAN_GLOWNY_2026-12-08.md).

Kolejność = rekomendowana. Każde zadanie: cel, gdzie, kryterium „zrobione”. Wszystko, co dotyka zapisu do kotła, wymaga świadomej zgody właściciela i próby na kotle z nim. **Jak pracować: `PRZEWODNIK_PRACY.md`. Stan: `STATUS.md`.**

## A. Weryfikacja na sprzęcie (blokuje ocenę reszty — z właścicielem)
1. **Po OTA modułu ≥0.5.28 przetestuj zapisy po kolei, przy kotle:** Test wyjść (jedno wyjście A→ON→A, np. pompa), tryb CWU (Eko→Komfort), włącznik kotła 0x2005, „Podaj paliwo” (0x2259 = 2 — sprawdź, czy kocioł sam kończy podawanie), suwak paliwa 0x3601. Wynik wpisz do `STATUS.md` (✅/🟡) i `TEST_SPRZETOWY_*.md`. Komunikaty błędów (`verify_failed` z `sent`/`back`) zapisz — to dane do RE.
2. Lista kontrolna sprzętowa z `TEST_SPRZETOWY_2026-11-26.md`: zmiana Wi‑Fi z cofnięciem, zmiana IP z potwierdzeniem, awaryjny AP, OTA z BETA.
3. Odczyt „ukrytych” rejestrów: `pelletcan.probe` z `pids` (zrobione dla 9; reszta z `PARAMETRY_UKRYTE_DOMKNIECIE_2026_12_03.md` do uzupełnienia).

## B. Integracja HA
4. **Aktualizacja firmware modułu z HA** — zaimplementowana w 0.5.35 (HA pobiera z GitHub i wgrywa po LAN; wymaga hasła urządzenia w opcjach integracji). **Do sprawdzenia na żywym HA i module:** encja `update.teklapellet_firmware_modulu` pokazuje nowszą wersję, instalacja przechodzi bez Debiana.
5. ~~Zeroconf w config flow~~ — jest (`async_step_zeroconf` + wpis w `manifest.json`, klucz = `id`); **do sprawdzenia na żywym HA** (czy moduł jest wykrywany po mDNS w sieci IoT).
6. ~~Przegląd pokrycia encjami~~ — zrobiony: `docs/ENCJE_HA_POKRYCIE.md` (144/144 PID-ów list NASTAW w katalogu; od 0.5.37 także CO2–4). Otwarte: decyzja, czy Test wyjść/„Podaj paliwo” mają być encjami (np. `button` z potwierdzeniem); sprawdzenie na żywym HA.
7. Karta „modern”: zapis (jak classic), zgodność z kartą classic, test w żywym HA.

## C. Moduł ESP
8. Wykrywanie konfliktu węzła CAN (domyślnie 95) przy starcie (nasłuch heartbeatów, ostrzeżenie w `/api/identity`/logu).
9. ~~Pole `acked` i potwierdzanie alarmu~~ — zrobione w 0.5.38 (`POST /api/alarms/ack`, usługa HA `confirm_alarm`, karta). Do sprawdzenia na kotle; Android: dodać przycisk potwierdzenia; OPEN: czy kocioł sam ustawia znacznik 0x4038+n po potwierdzeniu.
10. Interfejs WWW w ESP (po akceptacji prototypu `ui/lite/`): osadzenie gz w firmware, serwowanie z `Content-Encoding`, logowanie hasłem urządzenia, aktualizacja `CLAUDE.md` pkt 8 i `API_ESP.md`. Bez wykresów/historii (decyzja).
11. Zegar kotła: zapis tylko ręcznie (opcja automatyczna domyślnie wyłączona).

## D. Android
12. Parowanie tokenem, lista wielu urządzeń, mDNS (`Source.kt`, `App.kt`, `MainActivity.kt`; klucz urządzenia = `id`).
13. Ekran modułu pod nowe API (operacje serwisowe po `POST /api/service/unlock`, Wi‑Fi, IP z `POST /api/net/confirm`, klienci, hasło).
14a. ~~Android: znacznik alarmu na Pulpicie wg reguły panelu (aktywny lub niepotwierdzony; bitmapa 2) i przycisk potwierdzenia alarmu (`POST /api/alarms/ack`).~~ — zrobione (niewydane; do sprawdzenia na kotle po OTA).
14. Okna trybu CO/CWU/kotła i Zasilanie wg wzorca karty (suwak z ikonami trybów, zrzuty `home_dlg_*`); suwak + przyciski ±.
15. Wysyłanie logów/zgłoszeń z aplikacji — **zawieszone** (pomysł: wariant z pośrednikiem bez konta GitHub; patrz rozmowa 2026-12-03).

## E. Karta classic (luki z RE)
16. Kaskada i Magazyn: brak własnego inwentarza w danych RE — uzupełnić RE (emulator, konfiguracja z kaskadą/magazynem), potem przepisać na dane.
17. Edytor tekstu w Internecie (klawiatura rolkowa), okno „Nazwa”, T1–T3 w Buforze, Info (linie 2–3), POTWIERDŹ alarmu — wymagają dopełnienia RE (pozycje OPEN w `PARAMETRY_UKRYTE…`, `RAPORT_POSTEPU.md`).
18. Reguła wypełnień suwaków („gradient tylko przy temperaturze” zgłoszona przez właściciela vs zrzuty oryginału z niebieskimi suwakami temperatur) — potwierdzić z właścicielem.

- **Zrobione 0.5.36:** przesunięcie PID dla CO2–4 w karcie i Androidzie (bug: zapis w CO2 trafiał w CO1). Do sprawdzenia na kotle z ≥2 obwodami.

## F. Inne
19. Klient Windows (`ui/`, ten sam kontrakt co Android) — nie rozpoczęty.
20. Analiza RE: reakcja kotła na 0x0004/0x0005, elementy Home za bramką `level != 0`, 0x3719 (OPEN).

## Stałe zasady przy każdym zadaniu
Minimalne zmiany; testy po zmianie (`sh esp/components/tekla_core/test/run.sh`, `node tools/mock/e2e.js`, DEV karty, kompilacja w CI); po zmianie `data/` lub `tools/app_spec.py` regeneracja (`tools/gen_esp_tables.py`, `tools/gen_app_model.py`, `tools/gen_ha_catalog.py`); zmiana kontraktu API = aktualizacja `docs/API_ESP.md` i `tools/mock/`; wpis w changelogu komponentu (`docs/CHANGELOG_FIRMWARE.md`/`_ANDROID.md`/`_HA.md`); commit + push na gałąź roboczą; raport: WYKONANE / ZMODYFIKOWANE PLIKI / ZACHOWANE / WERYFIKACJA / SKUTKI UBOCZNE / DO SPRAWDZENIA PRZEZ UŻYTKOWNIKA. Nie twórz PR bez polecenia.

## G. Architektura API (TODO, decyzja wlasciciela 2026-12-04: razem z zamiana PID-ow na klucze opisowe)
21. **Klucze opisowe zamiast PID-ow + wartosci juz przeskalowane przez modul.** Dzis `read`/`/api/params` zwraca surowe liczby (np. 0x2110 = 497 zamiast 49.7, 0x2016 w dC, 0x2120 w setnych), a klienci (karta, Android, integracja) skaluja sami (mnozniki w `rules.json`, heurystyki `dc`, `scale()` w modelu). Docelowo: modul trzyma tabele klucz <-> PID <-> kodowanie <-> skala (z `device_model.json` w czasie kompilacji), zwraca i przyjmuje wartosci w jednostkach inzynierskich, a klienci nie znaja PID-ow ani skal. Wariant minimalny (tabela kluczy w ESP, katalog opisowy u klientow) opisany w rozmowie 2026-12-03/04; wymaga zmiany kontraktu `docs/API_ESP.md`, atrapy `tools/mock/`, generatorow i wszystkich klientow, oraz zgody na zmiane kontraktu. Kolejnosc: wydanie obecnej wersji -> ten etap jako osobne wydanie (moduł najpierw rozumie klucze i PID-y, potem klienci, na koncu usuniecie PID-ow z plikow klientow).
