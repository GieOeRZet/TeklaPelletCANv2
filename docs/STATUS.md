# Status prac — stan HISTORYCZNY (2026-12-03, wersja 0.5.34); aktualny stan: `HANDOFF_2026-12-10.md`

Legenda: ✅ sprawdzone (test/CI/emulator/pomiar na żywym module) · 🟡 kod jest i kompiluje się, ale nie sprawdzony na sprzęcie/żywym HA · ⬜ brak.
Starszy, szczegółowy dziennik (do 2026-11-30): `docs/archiwum/STATUS_do_2026-11-30.md`. Jak pracować: `PRZEWODNIK_PRACY.md`. Kolejka: `ZADANIA.md`.

## Co faktycznie sprawdzono na prawdziwym sprzęcie (stan 2026-12-03)
Moduł wgrany przez właściciela, pracuje z prawdziwym kotłem (Estyma igneoTouch, węzeł 95), HA w sieci IoT:
- ✅ odczyt PID-ów (koordynator HA: ~70 wartości, odświeżanie 5 s, 6700+ cykli, 22 błędy sieciowe), tożsamość, token z zapisem, alarmy (historia), diagnostyka;
- ✅ odczyt trybów (0x2002 kocioł, 0x2014 CWU, 0x2064/65 CO), włącznik 0x2005, zakaz rozpalania 0x2006, czujnik zewnętrzny 0x3505 (po 0.5.28+);
- ✅ odczyt dwóch „ukrytych” rejestrów: 0x3702 = 120, 0x3713 = 60 (zgodne z domyślnymi); siedem innych (0x215A, 0x215B, 0x3748, 0x218A, 0x3750, 0x362B, 0x362C) nie odpowiada;
- 🟡 **zapisy po 0.5.28** (Test wyjść, tryb kotła/CWU/CO, włącznik, podanie paliwa 0x2259, suwak paliwa 0x3601) — poprawione w kodzie i testach rdzenia, **nie potwierdzone przez właściciela na kotle**;
- 🟡 OTA przez Debiana (`tools/ota_upload.py --latest`) — wykonane przez właściciela do 0.5.29; wersje ≥0.5.30 nie dotyczą modułu (zmiany tylko karty/HA).

## Moduł ESP (`esp/`) — ok. 85%
| Element | Stan |
|---|---|
| Most CAN: SDO, zapis z odczytem zwrotnym, tożsamość węzła | ✅ na kotle (odczyty), 🟡 zapisy |
| Kodowanie zapisu: każdy zapisywalny PID ma `WE_PLAIN`/`SCALED`/…; brak blokad (decyzja 2026-12-02); wyjątek 0x0004/0x0005 | ✅ test rdzenia, 🟡 na kotle |
| Zestaw PID-ów „na żywo” (w tym 0x2006, 0x3505) + cache 320 wpisów dla pozostałych | ✅ |
| REST + WebSocket wg `API_ESP.md`, parowanie tokenem (zapis = osobne uprawnienie) | ✅ |
| OTA z pliku/`--latest`, rollback po nieudanym starcie | ✅ (wykonane do 0.5.29), BETA po HTTPS 🟡 |
| `/api/update` (moduł sam pyta GitHub) | ⬜ `http_-1` (brak internetu w sieci IoT) — obejście od 0.5.35: HA sprawdza GitHub i wgrywa obraz po LAN |
| Historia alarmów `/api/alarms` + potwierdzanie `POST /api/alarms/ack` (0.5.38) | ✅ odczyt; 🟡 potwierdzanie (kod + test rdzenia; wymaga OTA i próby na kotle); pole `acked` naprawione (= potwierdzony) |
| Wykrywanie konfliktu węzła CAN 95, zegar z kotła, TLS | ⬜ |
| Interfejs WWW osadzony w ESP | ⬜ (prototyp `ui/lite/` w toku; wymaga zmiany pkt 8 w `CLAUDE.md`) |
| Zapis zegara kotła (`/api/time`) | 🟡 tylko ręcznie, nietestowane |

Pamięć: firmware 1,43 MB w slocie 1,9 MB (zapas ok. 460 KB), partycja `storage` 256 KB nieużywana (nie aktualizuje się przez OTA).

## Integracja Home Assistant (`custom_components/pelletcan/`) — ok. 85%
- ✅ encje (połączenie, alarm, ostatni alarm, temperatury, stan palnika), usługa `probe` (z polem `pids`), encje `update` (integracja przez HACS; moduł ⬜ patrz wyżej), tryb odczyt/zapis w konfiguracji (uprawnienie zapisu z konfiguracji integracji, bez wymagania administratora HA), PIN/poziomy **tylko w kartach**;
- WebSocket dla kart: `pelletcan/{subscribe,read,write,alarms,devices,network}`; `alarms` przyjmuje `n` (1–8) i zwraca `text`;
- ✅ zeroconf w config flow (kod; 🟡 niesprawdzony w sieci IoT); 🟡 aktualizacja modułu z HA (0.5.35: pobranie z GitHub po stronie HA + wgranie po LAN; pole „Hasło urządzenia” w opcjach integracji); ⬜ pełne pokrycie encjami (przegląd); potwierdzanie alarmów (brak endpointu w module).

## Karta HA „classic” (`www/pelletcan-classic-card.js`) — ok. 80%
Dopasowanie do oryginału mierzone metryką `% pikseli o różnicy >40` (przed → po przeglądzie 2026-12-03): Paliwo 8,0 → 1,2 · PIN 7,0 → 1,5 · Zasilanie 8,8 → 2,4 · PROGRAM 13,3 → 2,9 · menu 4,3 → 3,0 · listy nastaw 5–7 → 5–6 · Home 2,3. Reszta różnic to głównie czcionka bitmapowa oryginału (Roboto Condensed zamiast niej, wysokość glifów ±1 px).
- ✅ w DEV (atrapa): Home, Kocioł, Palnik, CO, CWU, Solary, Bufor, menu, listy (przewijanie, przełączniki, suwaki), edycja liczby/wyboru, okna Paliwo (suwak na zbiorniku + „Podaj paliwo”), Zasilanie, Auto, PIN, Czas/Data (podgląd), PROGRAM z oknem dnia i „Kopiuj”, Test wyjść, Statystyki, Sieć, Internet, Info, Alarmy; klikanie w oknach z Home (poprawka 0.5.33).
- Luki: Kaskada/Magazyn (brak własnego inwentarza w RE), edytor tekstu w Internecie (kursor/kasowanie OPEN), POTWIERDŹ alarmu (tylko podgląd), zapis zegara, Info uboższe, T1–T3 w Buforze, okno „Nazwa”.
- 🟡 na żywym HA widziane przez właściciela tylko część (Home, Kocioł, Palnik, CO).

## Karta HA „modern” — ok. 50%
Nietykana od 0.4.x; tylko odczyt, testowana na atrapie. Największa luka po stronie HA.

## Aplikacja Android — ok. 75%
- ✅ Pulpit (Modern Glass), ekrany, nastawy, okna paliwa/trybu/zasilania, Test wyjść 22 wyjścia z A/OFF/ON i suwakami mocy (0.5.23), changelog i powiadomienia o aktualizacjach, tryb demo; kompilacja i zrzuty w CI.
- ⬜ parowanie tokenem + wiele urządzeń + mDNS; okna trybu/Zasilania nie są jeszcze 1:1 z kartą; odcisk palca; WebSocket (dziś odpytywanie).
- 🟡 z prawdziwym modułem po zmianach od 0.5.28 niesprawdzone przez właściciela.

## Klient Windows — 0%
Nie rozpoczęty (pomysł: oparty o `ui/gen`).

## Interfejs WWW (lite) — w toku
Prototyp jednej strony ze zwijanymi sekcjami (Kocioł, Palnik, CO, CWU, Bufor, Solary, Kaskada, Magazyn; nastawy poziomu 0 + „poziom 1/2/3” po PIN-ie), na atrapie, bez wykresów (decyzja: bez historii w ESP, by nie zużywać RAM/flash). Opis i wyniki: `docs/WWW_LITE.md` (gdy gotowy).

## Analiza RE panelu — ok. 90%
Domknięte 2026-12-03 (emulator, FACT-DYNAMIC): kody 1992/6666 i tabela 23 (katalog 23 modeli, PID 0x0004/0x0005), poziom 3 (**PIN 7153**, różnica tylko w nagłówku), „Podaj paliwo” (0x2259 → 2, 0x2266, licznik 0x2267), ukryty ekran „Pole Debug”, zasadnicza hipoteza o 37 „ukrytych” parametrach (panel ich nie używa na żadnym poziomie). **OPEN:** reakcja kotła na 0x0004/0x0005, elementy Home za bramką `level != 0`, nazwa kotła w Info, 0x3719, pole `acked` alarmów (RE: bit 17 = niepotwierdzony; dokumenty API/Android odwrotnie).

## Decyzje właściciela (chronologicznie, istotne)
- 2026-11-26: ESP = bramka bez PIN-ów; PIN-y poziomów po stronie klientów.
- 2026-11-29: PIN-y fabryczne poziomów 1–3 (900/999/7153) i PIN deweloperski w `data/access_levels.json`; zapis wymaga tokenu z uprawnieniem `write`.
- 2026-12-02: **wszystkie parametry odblokowane do zapisu** (kodowanie plain); 0x0004/0x0005 pozostają bez zapisu.
- 2026-12-03: wysyłanie logów z aplikacji — zawieszone; interfejs WWW w ESP — tak, bez wykresów, najpierw prototyp na atrapie; „Podaj paliwo” — karta tylko sygnalizuje start (0x2259 = 2), resztą steruje kocioł; wypełnienia suwaków wg oryginału (gradient na suwakach trybów, niebieskie w oknach liczby), reguła „gradient tylko przy temperaturze” zgłoszona przez właściciela — do ponownego potwierdzenia.

## Czego NIE sprawdzono (ważne)
Zapisy do kotła po 0.5.28 (Test wyjść, tryby, włącznik, paliwo); zachowanie kotła po `0x2259 = 2` (czy sam kończy podawanie); karty i aplikacja na żywo po ostatnich wydaniach; aktualizacja modułu z poziomu HA; 37 odblokowanych parametrów serwisowych palnika (brak dowodu, że zapis je zmienia).

## Jak sprawdzić stan samemu
`sh esp/components/tekla_core/test/run.sh` · `python3 analiza/tools/validate_ui_model.py` · `cd tools/mock && npm i && node server.js` i `node e2e.js` · DEV karty: `cd tools/card_dev && node server.js` · CI (`.github/workflows/ci.yml`): kompilacja ESP, APK, zrzuty; na żywym module: usługa HA `pelletcan.probe`.
