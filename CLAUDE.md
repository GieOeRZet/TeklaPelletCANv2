# TeklaPelletCANv2 - zasady pracy

## OBOWIĄZKOWE NA START KAŻDEJ SESJI (decyzja właściciela 2026-12-08)

Właściciel musiał wielokrotnie upominać, żeby najpierw sprawdzać dokumentację i dane RE, zamiast zgadywać. Dlatego:

A. **Przeczytaj w całości, w tej kolejności:** `docs/HANDOFF_2026-12-10.md` (stan i w toku), `docs/PLAN_GLOWNY_2026-12-08.md` (zadania i decyzje), `docs/INDEKS_RE_GDZIE_SPRAWDZAC.md` (gdzie szukać reguł RE), `docs/PRZEWODNIK_PRACY.md`. Gałąź robocza: `ccr-be8a1bcb-5t76j0` (`git fetch origin ccr-be8a1bcb-5t76j0`); wydania idą z `main` po decyzji właściciela.
B. **Mapa repozytorium:** `docs/MAPA_REPO.md` (generowana: `python3 tools/gen_repo_map.py`; po dodaniu lub zmianie nazwy dokumentu uruchom ją ponownie) wymienia KAŻDY dokument z tytułem. Przejrzyj ją na starcie.
C. **Przed każdą zmianą zachowania i przed każdym twierdzeniem o stanie lub o tym, co jest w RE:** znajdź w mapie i przez `git grep -il <temat>` WSZYSTKIE dokumenty i dane dotyczące tematu (docs/, analiza/, archiwum_v1/rejestry/) i **przeczytaj je w całości, nie tylko nagłówki**. W raporcie wypisz, co przeczytano. „Brak danych w RE” wolno napisać tylko z listą przeszukanych źródeł; domyślnie znaczy „jeszcze nie wyciągnięte”.
D. **Nie zgaduj i nie polegaj na pamięci rozmowy:** stan wydań, wersje, CI, HA, moduł sprawdzaj w repo, w `gh api`, w usłudze `pelletcan.probe` itd. Nowe ustalenie dopisz do właściwego dokumentu (żeby następnym razem było znalezione).
E. **Subagenci:** każde zlecenie dla agenta musi zawierać pkt A–D (lista dokumentów do przeczytania, zakaz zgadywania, wymóg wypisania źródeł). Maksymalnie dwóch agentów naraz (limit użycia 5 h).
F. **Wydania, zapisy do kotła i operacje poza repo (restart HA, usuwanie, zmiany środowiska):** tylko po decyzji właściciela. Pozostałe zasady poniżej obowiązują dalej.

## Zasady projektu

1. **Projekt samodzielny (monorepo)**: nie korzystamy z żadnego innego repozytorium. Cała analiza panelu, emulacja, dekompilacja, narzędzia, bitmapy i plik firmware sterownika są w `analiza/`; stary produkt v1 i dane sprzętowe PelletCAN w `archiwum_v1/` (tylko do odczytu, bez zgodności ze starym API v1).
2. **Bezpieczeństwo urządzenia**: kocioł jest prawdziwy. ESP to bramka: zapis do kotła tylko tokenem z uprawnieniem zapisu (`write`, nadawane przy parowaniu; domyślnie tylko odczyt), tylko dla PID z `device_model.json` (kodowanie `panel_write`), po odczycie zwrotnym. Żadnych automatycznych zapisów ani testów zapisu na prawdziwym kotle bez właściciela (synchronizacja zegara tylko ręcznie lub jako opcja domyślnie wyłączona).
3. **Sekret w repo = zakaz**: hasła urządzenia, kody odzyskiwania, tokeny, klucze, SSID/hasła Wi-Fi nigdy nie trafiają do kodu ani commitów (repo publiczne). **Wyjątek (decyzja właściciela 2026-11-29):** fabryczne PIN-y poziomów dostępu panelu Estyma (poziomy 1-3, z firmware, jawne w `analiza/`) oraz PIN deweloperski klientów są stałymi polityki i leżą w `data/access_levels.json` (kopiowane do klientów); obsługują je klienci (Android, HA, kolejne), ESP ich nie zna. Kody specjalne panelu 6666/1992 zapisują parametry i NIE są implementowane. PIN deweloperski odblokowuje tylko widoczność opcji (np. BETA/OTA); niczego, co omijałoby uprawnienie zapisu tokenu albo hasło DEV.
4. **Dane**: `data/device_model.json` to kopia produktowa modelu wygenerowanego w `analiza/` (`analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/device_model.json`); poprawki danych robimy w `analiza/` (narzędzia `analiza/tools/`), potem kopiujemy i regenerujemy (CI sprawdza zgodność kopii). Etykiety dowodów: MEASURED / STRONG / INFERENCE / OPEN / REJECTED.
5. **Minimalne zmiany**, bez refaktoryzacji przy okazji, weryfikacja po każdej zmianie, raport: WYKONANE / ZMODYFIKOWANE PLIKI / ZACHOWANE / WERYFIKACJA / SKUTKI UBOCZNE / DO SPRAWDZENIA PRZEZ UŻYTKOWNIKA.
6. Git: commit + push na koniec etapu (CI oszczędnie), PR-ów nie tworzyć bez polecenia. Język dokumentacji: polski.
7. Grafiki panelu (bitmapy producenta) i plik firmware sterownika `analiza/FW2213TK_kopia.bin` są na odpowiedzialność właściciela; wchodzą do firmware/aplikacji w czasie kompilacji (nie pobierane za każdym razem).
8. **Portal WWW w module (decyzja właściciela 2026-12-22, zmienia dawne „ESP nie serwuje UI”)**: moduł to most CAN↔API i lekki portal WWW bez grafik (`docs/WWW_LITE.md`; źródła `ui/lite/src`, po zmianie `python3 tools/build_lite.py`, limit 40 KB gzip). Pełne interfejsy robią klienci (Android, HA). Kontrakt API: `docs/API_ESP.md` (zmiana kontraktu = aktualizacja dokumentu i serwera-atrapy `tools/mock/`).
