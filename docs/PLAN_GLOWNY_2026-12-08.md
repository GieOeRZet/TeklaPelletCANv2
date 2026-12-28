# Plan główny (stan 2026-12-08)

Jedno miejsce z pełną listą zadań, decyzji i ryzyk, żeby nic nie umknęło. Aktualizować po każdym etapie. Szczegóły techniczne w dokumentach, do których odsyłają pozycje. Etykiety dowodów: MEASURED / STRONG / INFERENCE / OPEN / REJECTED.

## 0. Decyzje właściciela (obowiązują)

- Nazwa projektu: **PelletCAN**. Karty: `pelletcan-classic-card`, `pelletcan-modern-card` (bez aliasów). Domena HA: `pelletcan`.
- Repozytoria: `TeklaPelletCANv2` (główne, praca), `TeklaPelletDROIDv2` (APK + README), `TeklaPelletCANv2_flash` (firmware + README), `TeklaPelletHA_v2` (integracja + karty + README, bez słowa o API). Publikuje CI repo głównego (sekret `PUBLISH_TOKEN`).
- Każde repo ma własne wersjonowanie i własny changelog (patrz wątek D).
- Repo główne ma stać się prywatne dopiero po przeniesieniu publikacji i po OTA modułu.
- Parametry nieobecne w kotle: ukryte całkowicie (etykieta i wartość) w HA, aplikacji, WWW lite.
- Reguła wiersza „Nazwa” CO: znika tylko, gdy brak pierwszej części.
- Kocioł ma od 2026-12-11 firmware FW2213TK (`0x3664` = 2213); wcześniejsza decyzja o pozostaniu na starym firmware jest nieaktualna. Zapisy działają na prawdziwym kotle; test = zmiana w karcie i odczyt zwrotny.
- **Nic nie wydajemy, dopóki nie zrobimy wszystkiego z tej listy** (decyzja 2026-12-08). Zmiany czekają na gałęzi roboczej.
- RE: „brak danych” oznacza „jeszcze nie wyciągnięte”. Wymagane źródło dla każdej pozycji.
- Edytor tekstu na ekranie Internet (SSID/hasło): zapis **raz po zatwierdzeniu**, nie po każdym znaku jak w panelu (decyzja właściciela 2026-12-08; świadoma różnica względem RE, bo bezpieczniejsza dla kotła i wygodniejsza).
- Czas podajnika pod ikoną (0x226D) widoczny tylko, gdy podajnik pracuje (0x2251 != 0): obserwacja właściciela na prawdziwym panelu (RE mówi „ukryty gdy 0”, zmierzone w emulatorze); zmiana w karcie classic.
- Po wynikach RE: pełna analiza binarki bit po bicie (patrz wątek A), w tym martwe i nieużywane elementy.

## 1. Stan zrobionych etapów

| Etap | Stan |
|---|---|
| Wydanie 0.5.47 (repo główne, `flash`, `DROIDv2`, `HA_v2`) | wydane, zainstalowane w HA i na module |
| Nowa domena `pelletcan`, nowe typy kart, dashboardy i automatyzacje poprawione | zrobione, sprawdzone w HA |
| Ukrywanie parametrów nieobecnych (ESP, HA, karty, Android, lite) | zrobione, karty sprawdzone przez właściciela |
| Kolor strzałek rusztu w karcie modern (bitmapy bm108/bm109) | wydane |
| Czujniki wersji w HA, źródło wydań firmware = repo `flash` | wydane |

## 2. Wątki pracy (4 równoległe)

Zasada własności plików: każdy wątek zmienia tylko swoje pliki; wspólne kontrakty zmieniamy w porozumieniu (katalog kluczy zamrażamy przed wątkiem C).

### A. Reverse engineering firmware
- A1. (w toku) Kaskada, Magazyn, Info linie 2–3, Bufor T1–T3: dokument `RE_UZUPELNIENIA_KASKADA_MAGAZYN_INFO_BUFOR_2026-12-08.md`.
- A2. (w toku) Edytory tekstu (Internet SSID/hasło, Nazwa CO) i reguły będące wnioskami (progi paliwa, etykiety trybów i widgetów, wypełnienia suwaków, wskaźniki Pulpitu): `RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md`.
- A3. **Pełna analiza binarki `FW2213TK_kopia.bin`**:
  1. mapa pokrycia (każdy bajt: kod, tablice, napisy, bitmapy, czcionki, wypełnienie), skrypt liczy % wyjaśnionych bajtów i wypisuje niewyjaśnione zakresy;
  2. katalog wszystkich funkcji z grafem wywołań, pogrupowany według zadań; osobno martwy kod;
  3. wszystkie napisy (PL/EN) i tablice danych, raport różnic względem modelu;
  4. rzeczy martwe i nieużywane (kod, napisy, parametry, bitmapy) zapisane osobno wraz z hipotezą przeznaczenia;
  5. dla każdej funkcji: „wyjaśniona” albo „tylko skatalogowana”.
  Wynik: dokumenty i dane w `analiza/`, powtarzalny skrypt pokrycia.
- A4. Wdrożenie wyników A1–A3 do `data/device_model.json` (przez narzędzia w `analiza/tools/`, nigdy ręcznie) i do klientów (wątek C).
- A5. Otwarte z wcześniejszych audytów: Alarmy L0 (dane niespójne), poziom 3 „NN%” CPU, reakcja kotła na 0x0004/0x0005, 0x3719, duplikat nazwy 0x22CD, `system.unnamed_NN`.

### B. Klucze zamiast PID-ów
- B1. Katalog kluczy (`data/keys.json`) uzupełniony o nowe parametry z A1–A4, zamrożony przed C/B2.
- B2. Integracja HA, karty, Android, WWW lite: przejście na klucze (moduł nadal przyjmuje oba sposoby).
- B3. Usunięcie PID-ów z plików klientów i z publicznych dokumentów (`HA_v2`, `DROIDv2`, `flash`).
- B4. Moduł przestaje przyjmować PID-y (zmiana firmware, wymaga OTA).
- B5. Ukrycie kluczy `system.ssid_part_N`/`key_part_N`? Nazewnictwo kluczy do akceptacji. Wyłączenie z zapisów rejestrów alarmów, 0x2165, 0x372F?
- B6. 27 skal niepotwierdzonych: reguła dziesiętna zastosowana (STRONG); niepotwierdzone zostają 0x2120, 0x371F, 0x372E, temperatury bez jednostki w nazwie (0x2016–2019, 0x2102–2104, 0x3171–3173).

### C. Klienci (karty classic/modern, Android, WWW lite)
- C1. Wdrożenie wyników A1–A2 (Kaskada, Magazyn, Info, Bufor, edytory tekstu, progi).
- C2. Parytet modern z classic na ekranach rzadkich; etykiety będące wnioskami (H-AUTO, H-RĘCZ, „Pokojowa”, „T. maks.”, „Styk”, „Góra/Dół zadana”) zamienione na dane RE (A2).
- C3. Sprawdzić wyświetlanie parametrów po zmianie skali w module (`0x2166`, `0x2305–2308`, `0x371B`) w karcie classic, Androidzie i WWW lite.
- C4. Android: edytory tekstu, ekran modułu pod nowe API, wiersz „Nazwa” zgodny z kartą (zrobione), nazwa aplikacji PelletCAN (do decyzji), podpis APK własnym kluczem (sekret keystore), scenariusz zrzutów z `absent`.
- C5. Pulpit: kafle z nieobecnym parametrem pokazują „…”/„--” (decyzja co ma znikać).
- C6. Wskaźniki i widgety zależne od nieobecnych parametrów w kartach (zmiana `rules.json`/`layout.json` przez generatory).

### D. Infrastruktura i wydania
- D1. **ZROBIONE na gałęzi roboczej (nic nie wydane, 2026-12-08)**: osobne pliki wersji `versions/firmware|android|ha` (start 0.5.47), odczyty w CMake/Gradle/HA, osobne changelogi (`docs/CHANGELOG_FIRMWARE|ANDROID|HA.md`), `release.yml` per komponent (`tools/release_tool.py detect`, test `tools/test/release_tool_test.py`), CI `release_tool.py check`. Numer API (`api: 2`) i `MIN_API` opisane w `09_WYDANIA.md`; **do zrobienia w kodzie klientów**: odmowa pracy poza `MIN_API..API_VERSION` (HA: `config_flow`/`coordinator`; Android: stała 2 w `Source.kt`/`DevicesUi.kt` na zakres + komunikat). Pierwsze prawdziwe wydanie = decyzja właściciela.
- D2. Aplikacja bierze wydania firmware z repo `flash`, wydania aplikacji z `DROIDv2` (zrobione w kodzie, `Updates.kt`); `release.yml` publikuje teraz dokładnie tam (APK → `DROIDv2`, firmware → `flash`, bez wydania w repo głównym; opcja `legacy_main_release` dla starych modułów).
- D3. Porządek w workflowach: **zrobione** `android-shots` (artefakt + osobna gałąź `screenshots`, orphan, force-push, bez commitów PNG na gałąź roboczą; `docs/zrzuty_android/*.png` zostają jako historia). **Zbadane, nie usunięte:** instalator pobiera obraz z `releases/download/installer-latest` (`github.com` odpowiada 302 bez CORS - pobieranie z `github.io` prawdopodobnie nie działa, OPEN: sprawdzić w Chrome), więc `firmware-installer.yml` i `pages-installer.yml` są na razie potrzebne; `pages.yml` to ręczny podgląd WWW lite (nie dotyczy wydań). Docelowo instalator w repo `flash` na Pages z plikiem obok - propozycja w `docs/WEB_INSTALLER.md`, czeka na decyzję. `publish-beta` zostaje (kanał BETA z konta DEV; działa tylko przy publicznym repo głównym).
- D4. Czujniki „Wersja firmware”, „Wersja integracji” (zrobione w kodzie). Aktualizacja firmware z HA po LAN (kod jest; test na żywo tylko za zgodą właściciela).
- D5. Błąd sprawdzania aktualizacji w module (`http_-1`): moduł jest w VLAN bez internetu, więc oczekiwane; HA sprawdza wydania sam.
- D6. Autorzy commitów w repozytoriach publicznych: „noreply” i „claude” z mojej tożsamości commitów; dla nowych użyć adresu GitHub noreply właściciela (wymaga podania ID).
- D7. Prywatność repo głównego: kolejność OTA → publikacja do trzech repo → prywatność; skutki: kanał BETA, GitHub Pages (plan płatny), limit minut Actions. Czysta historia (5,5 GB w `.git`; zrzuty PNG bota) przy nowym starcie repo.
- D8. Rozmiar archiwum (limit 100 MB w HA): rozwiązany podziałem; sprawdzać po każdym wydaniu `HA_v2`. Job `publish-ha` kopiuje tylko `custom_components/`, `hacs.json` i `CHANGELOG.md` do `HA_v2` (bez weryfikacji rozmiaru - sprawdzić po pierwszym wydaniu).
- D9. Licencja w korzeniu repo, kanał kontaktu bezpieczeństwa w README (decyzje właściciela, otwarte).
- D10. Stare repozytoria (`TeklaPelletCAN`, `TeklaPelletDroid`, `TeklaPelletModern-card`, `TeklaPelletClassic-card`, `TeklaPelletCAN_HA`): usuwa właściciel; przed usunięciem `TeklaPelletCAN` zachować archiwum gałęzi `v0.1-baseline-2026-11-20`, `analysis-2105-profile-batch`, `android-new-app`.

### E. Moduł ESP: CAN (z `docs/RE_CAN_PANEL_PARAMETRY_2026-12-08.md`, po wydaniu 0.5.48)
- E1. R4: odczyt i udostępnienie EFLG/TEC/REC MCP2515 w diagnostyce (mało ryzykowne).
- E2. R5: ABAT po timeoucie SDO, żeby nie wysyłać spóźnionych zapytań.
- E3. R3: filtry sprzętowe MCP2515 (RXM=00, maska 0x7FF, RXF0=0x584, RXF1=0x600+węzeł, ew. 0x704) albo odczyt przez pin INT; **przełącznik domyślnie wyłączony**, włączenie po teście na kotle (panel nadaje serie ~8 ramek w ~10 ms, MCP2515 ma 2 bufory RX).
- E4. C8: wykrywanie konfliktu węzła przy starcie (listen-only ≥2,5 s, zapytanie na własne ID, 300 ms); wolne ID zapasowe: 93..99, 104..109, 9..63.
- E5. R2 (opcjonalnie, niski priorytet): SJW 2 (CNF1 0x03 → 0x43).
- Wnioski bez zmian w kodzie: przepływność 125 kbit/s zgodna z panelem, węzeł 95 wolny, heartbeat 1 s zgodny, komentarz `kProduct` w `config.hpp` niezgodny z binarką (panel nazywa węzeł po ID).
- Pomiary na magistrali do zrobienia (właściciel): czas odpowiedzi kotla, EFLG/REC, RX0OVR w seriach panelu.

## 3. Do sprawdzenia na sprzęcie (właściciel)

- Zmiana wartości w karcie (np. `0x2166` 30,0 → 25,0) i odczyt zwrotny przez HA (zapis działa na prawdziwym kotle wg właściciela).
- Zapis w kartach po wdrożeniu nowych skal: `0x2166–2169`, `0x2305–2308`, `0x371B` (surowe 250 przy 25,0).
- Wiersz „Nazwa” CO przy kotle z mniej niż trzema częściami.
- Zasilanie: dla wiersza 0x2166/0x2260 zapis przy OK (nieznany efekt).
- Aktualizacja firmware kotła do wersji RE: odroczona; po niej pełny audyt na żywo i Konfiguracja, CWU cyrkulacja, 0x400C itd.
- Hasło urządzenia zostało wklejone do czatu: zmienić w ustawieniach modułu.
- Aplikacja po zainstalowaniu z `DROIDv2` (APK może mieć podpis debug).

## 4. Zasady pracy

- Minimalne zmiany, weryfikacja po każdej zmianie, raport w formacie z `CLAUDE.md`.
- Zapisy do kotła tylko za zgodą właściciela i po odczycie zwrotnym.
- Żadnych sekretów w repo ani w commitach.
- Każdy etap: commit + push na gałąź roboczą; na `main` tylko w wydaniu (po decyzji właściciela, patrz decyzja „nic nie wydajemy”).
- Po każdym raporcie agenta: przegląd diffu, testy lokalne, CI.
- Dokumentacja aktualizowana razem ze zmianą (README repozytoriów, changelogi, ten plik).
