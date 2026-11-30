# Instrukcja ciągłości pracy agentów — TeklaPelletCANv2

Aktualizacja: 2026-11-26

## 1. Cel projektu
Budujemy niezależny system dla kotła Estyma igneoTouch.
- ESP32-C6 + MCP2515 jest bramką i sterownikiem między CAN kotła a klientami.
- Android i Home Assistant są klientami.
- ESP obsługuje pełny dwustronny odczyt i zapis: CAN/SDO, zapis parametrów, odczyt zwrotny i potwierdzenie.
- Zachowanie i dostępność funkcji wynikają z rzeczywistego modelu urządzenia i konfiguracji kotła.
- Nie kopiujemy UI Androida ani WWW jako architektury ESP.
- BLE służy do pierwszej konfiguracji i odzyskiwania; normalna komunikacja klientów odbywa się po Wi-Fi/API.
- Strona WWW w ESP jest stroną serwisową, nie głównym interfejsem kotła.

## 2. Obowiązujące decyzje właściciela
1. Brak poziomów dostępu/PIN 1-3. Nie projektować nowych funkcji zależnych od poziomu PIN.
2. Zapis do kotła ma być funkcjonalnie pełny, ale nadal ograniczony do PID-ów, które model oznacza jako zapisywalne i dla których istnieje znane kodowanie. Zawsze wykonuj odczyt zwrotny.
3. Logi mają być dostępne do eksportu.
4. Lista klientów ma pokazywać klientów sparowanych oraz informację, którzy są aktualnie podłączeni przez WebSocket.
5. Dokumentacja jest częścią implementacji: po każdym większym etapie aktualizuj status, kontrakt API i ten dokument.
6. Nie deklaruj TESTED dla sprzętu, jeżeli test był tylko w CI, emulatorze albo mocku.
7. Nie wracaj do pełnego reverse engineeringu bez konkretnej luki potrzebnej produktowi.

## 3. Kolejność zapoznania się z repozytorium
Nowy agent czyta dokładnie w tej kolejności:
1. README.md
2. docs/AGENT_CONTINUITY.md
3. docs/PRZEJECIE_PROJEKTU_2026-11-26.md
4. docs/STATUS.md
5. docs/ZADANIA.md
6. docs/API_ESP.md
7. docs/INSTRUKCJA_BUDOWY_NIEZALEZNEJ.md
8. data/device_model.json
9. data/menu_rows.json
10. odpowiednie źródła analiza/, tylko gdy implementowana funkcja wymaga ich dowodu
11. kod konkretnego modułu dopiero po ustaleniu kontraktu.
Przed zmianą należy przeczytać pełną treść plików bezpośrednio związanych z funkcją.

## 4. Źródła prawdy
- RE i dowody: analiza/
- model produktu: źródła analizy -> data/device_model.json
- konfiguracja/menu: data/menu_rows.json
- kontrakt ESP: docs/API_ESP.md
- stan projektu: docs/STATUS.md
- backlog: docs/ZADANIA.md
- klient referencyjny: ui/
- Android: android/
- HA: ha/

Nie wpisuj wiedzy do data/device_model.json, jeśli powinna zostać dodana do źródeł analizy i wygenerowana.

## 5. Jak pracować
Przed zmianą:
- sprawdź aktualny HEAD i gałąź;
- pobierz dokładne wersje plików, których dotkniesz;
- ustal, czy zmiana jest kodem, kontraktem API, generowanym artefaktem czy dokumentacją;
- nie mieszaj zmian niezwiązanych z zadaniem.
Po zmianie:
- uruchom dostępne testy lokalne;
- sprawdź kompilację/CI;
- jeżeli zmieniono kontrakt API, zaktualizuj docs/API_ESP.md i tools/mock/;
- jeżeli zmieniono model, uruchom generatory;
- zaktualizuj docs/STATUS.md;
- wpisz decyzje i skutki do tego dokumentu, jeżeli zmiana wpływa na przyszłych agentów;
- commit + push na domyślną gałąź projektu.

## 6. Statusy dowodów
- TESTED / CONFIRMED — rzeczywisty test/pomiar;
- CI PASS — test/kompilacja w CI;
- EMULATED — emulator;
- MOCK — serwer-atrapa;
- INFERENCE — wniosek;
- OPEN — nierozstrzygnięte.
Kompilacja nie oznacza działania na ESP.

## 7. ESP — obowiązująca architektura
esp/ jest aktywnym firmware.
Android/HA -> Wi-Fi/API -> ESP32-C6 -> MCP2515 -> CAN 125 kbit/s -> Estyma node 4
ESP ma własny model, walidację, kodowanie, polling, SDO, zapis i odczyt zwrotny.
Stałe przyjęte przez projekt: ESP node 95, kocioł node 4, CAN 125 kbit/s, XIAO ESP32-C6 + MCP2515. Bieżące piny są w esp/main/config.hpp; nie kopiuj ich z archiwum_v1.

## 8. Zapis do kotła
Nie dodawaj surowego zapisu omijającego model.
Prawidłowy przepływ: klient -> autoryzacja -> PID/model -> zakres -> kodowanie -> CAN/SDO -> odczyt zwrotny -> potwierdzony stan -> WebSocket.
Dla błędu CAN lub rozbieżności read-back klient dostaje błąd, a nie fałszywe potwierdzenie.
Poziomy PIN nie są elementem tego przepływu.

## 9. Logi
Logi mają być użyteczne diagnostycznie i eksportowalne. Każdy agent dodający istotne zdarzenie powinien użyć istniejącego mechanizmu logowania.

## 10. Klienci
Rozróżniaj klienta sparowanego, który posiada trwały token, oraz klienta aktywnie podłączonego przez WebSocket. Lista klientów ma pokazywać oba stany.

## 11. Czego nie robić
- Nie przenoś starego ESPHome jako podstawy obecnego firmware.
- Nie przywracaj UI do ESP jako głównego interfejsu.
- Nie kopiuj Androida/WWW do firmware.
- Nie wymyślaj PID-ów, kodowania, zakresów ani konfiguracji.
- Nie oznaczaj funkcji jako działającej na sprzęcie bez fizycznego testu.
- Nie umieszczaj sekretów, PIN-ów, haseł, SSID ani tokenów w repo.
- Nie twórz nowych poziomów dostępu.

## 12. Raport końcowy każdego etapu
**WYKONANE** — ...
**ZMIENIONE PLIKI** — ...
**ZACHOWANE** — ...
**WERYFIKACJA** — ...
**SKUTKI UBOCZNE** — ...
**OTWARTE** — ...
**NASTĘPNY KROK** — ...

Ten dokument ma sprawić, że kolejny agent kontynuuje pracę, a nie odtwarza historię rozmów.

## 13. Tryb pracy Android/UI — decyzja właściciela, 2026-11-28

Praca nad interfejsem Android ma być prowadzona **autonomicznie i iteracyjnie**, bez oczekiwania na kolejne polecenie „kontynuuj”.

Obowiązujący cykl:
1. odczytaj aktualny kod, model i dokumentację,
2. wykonaj zmianę zgodną z ustaleniami właściciela,
3. sprawdź kod pod kątem błędów i regresji,
4. uruchom dostępne testy lokalne; jeżeli środowisko agenta nie ma checkoutu repo/SDK, użyj CI jako obowiązkowego testu wykonawczego,
5. pobierz i obejrzyj **rzeczywisty screenshot z emulatora**,
6. porównaj go z kanoniczną referencją Modern Glass,
7. popraw geometrię, proporcje, stany i kompozycję,
8. powtarzaj aż kryteria akceptacji będą spełnione,
9. po każdym większym etapie dokumentuj założenia, decyzje, zmiany, wyniki i otwarte punkty w `docs/`.

**Nie uznaje się renderu AI za dowód działania UI. Dowodem jest PNG z rzeczywistego emulatora.**

### Kanoniczne decyzje Home z 2026-11-28

- Duży kafel **Kocioł jest stałym komponentem Home**.
- Kafel Kocioł obejmuje również **dynamiczne fizyczne wskaźniki wyjść**. Nie tworzyć osobnego panelu wyjść pod kotłem.
- Wyjście OFF ma wyglądać jak **wypalony/przygaszony fizyczny wskaźnik**; ON jest aktywne/świecące.
- Małe kafle są oparte na wspólnym komponencie/template.
- Home zachowuje siatkę 2×N; docelowa kompozycja referencyjna może używać 2×3 na stronę.
- Modern Glass jest kanonicznym wyglądem, nie tylko paletą kolorów.
- Nie dodawać modułów ani elementów na podstawie domysłu. Widoczność wynika z modelu/config.
- Zmiana wymagająca decyzji produktowej właściciela = zatrzymać się i zapytać. Zwykłe błędy implementacyjne = naprawiać autonomicznie.

### Weryfikacja

Każda istotna zmiana Home wymaga:
- build,
- uruchomienia emulatora,
- screenshotu Home,
- oceny rzeczywistego PNG,
- kolejnego przebiegu, jeśli obraz nie spełnia referencji.



## 14. Baseline przekazania Android Home — 2026-11-29

Pełny handoff: `docs/HANDOFF_2026-11-29_ANDROID_HOME.md`.

### Punkt kontrolny
- Baseline commit: `a6caaf37847aa59269207f756f1a01023bd3ffa5`
- Ostatni udany CI: run **#251**.
- Realny screenshot Home 1080×2400 z run #251 jest nowym punktem wyjściowym.
- Artefakt screenshotów: ID `15299980253`.
- Od tego miejsca nie cofać geometrii bez porównania z baseline'em.

### Obowiązujące zachowanie Home
- Kropki tylko przy >1 stronie.
- Przy jednej stronie brak kropek i brak przewijania.
- Kropki zawsze w stałej pozycji tuż nad dolną belką.
- Dolna belka jest stała.
- Kocioł jest stałym dużym komponentem i zawiera fizyczne wskaźniki wyjść.
- Małe kafle są wspólnym template.
- Grafiki mogą być własne, ale muszą pasować do elementu i Modern Glass.


## 15. Android Home — kanoniczny punkt wyjścia 2026-11-29

Run #318 został przyjęty jako nowy wizualny baseline. Nie cofać Modern Glass do wcześniejszego szarego wariantu bez konkretnego dowodu regresji.

Obowiązują dodatkowo:
- Home jest dynamiczną kompozycją modułów, nie sztywnym 2×3.
- Maksymalnie 6 modułów na stronie; HorizontalPager + snap przy wielu stronach.
- Małe kafle mają wspólny GlassTileTemplate.
- Kocioł jest stałym dużym komponentem z dynamicznymi wyjściami wewnątrz.
- Wyjścia są ikonami; OFF ma wyglądać jak wypalony wskaźnik, ON jak aktywny; bez kropek i neonowych ramek.
- Paliwo używa ciągłego wypełnienia zasobnika od dołu; metafora szklanki opisuje sposób wizualizacji, nie ciecz.
- MenuTree jest zachowany jako struktura/model nawigacji; Modern Glass jest warstwą prezentacji.
- Kolorowe tło testowe służy do oceny Frosted Glass.
- Kolejny etap: „pazur” template, następnie subtelne światło aktywnego kafelka spod powierzchni szkła.

Pełna specyfikacja: docs/ANDROID_HOME_CANONICAL_2026-11-29.md.

## 16. Run #363 — obowiązujący handoff Android Home — 2026-11-29

Pełny dokument operacyjny: `docs/AGENT_HANDOFF_2026-11-29_RUN363.md`.

### Zweryfikowany punkt
- CI workflow run: `46308670801`
- source commit: `707ee0b262e56469143c2701df54de1ae0d3e3ee`
- host-tests: PASS
- idf-build: PASS
- android-build: PASS
- android-shots: PASS
- screenshot artifact: `android-screenshots` ID `15328862988`
- APK artifact: `tekla-android-debug` ID `15328937256`
- real emulator Home: `docs/zrzuty_android/home_run.png`

### Obowiązujące decyzje po Run #363
- Home background = aktualny ciemny niebieski background właściciela.
- Header = właścicielski ERGIE wordmark, bez dodatkowego glows/refleksów.
- Home accent = blue `#1597C2`; nie wracać do starego orange.
- Małe kafle = jeden wspólny GlassTileTemplate.
- Aktywny kafel = subtelne niebieskie światło pod szkłem; nie kolorować każdego modułu inną barwą.
- OFF output = ostry, neutralny, przygaszony glyph; zero blur/offset.
- Trailing circle/arrow = neutralny przycisk wejścia głębiej, nie LED.
- Geometria Home jest zamrożona.
- Frosted Glass pozostaje materiałem bazowym; runtime blur eksperyment, który powodował czarny CI render, jest zabroniony bez ponownej weryfikacji.

### Reguła dla kolejnego agenta
Nie przebudowywać Home od zera. Najpierw przeczytać `docs/AGENT_HANDOFF_2026-11-29_RUN363.md`, następnie aktualny kod i ostatni realny PNG. Każda istotna zmiana UI kończy się CI + prawdziwym PNG + oględzinami.

### Rozróżnienie dowodów
Run #363 potwierdza build i emulator. **Nie potwierdza działania na prawdziwym ESP/kotle/telefonie.**