# ANDROID HOME — KANONICZNY PUNKT WYJŚCIOWY
## 2026-11-29 — Modern Glass / Frosted Glass / modułowy Home

> STATUS: CANONICAL STARTING POINT
>
> Ten dokument zamraża stan po wielokrotnych iteracjach wizualnych i weryfikacji prawdziwego PNG z emulatora. Nie oznacza finalnego UI. Oznacza, że od tego miejsca dalsze zmiany mają być punktowe i nie mogą przypadkowo cofać ustaleń.

## 1. Cel

Android ma być niezależnym klientem systemu TeklaPelletCAN.

- Kotlin + Jetpack Compose + Material 3.
- Brak WebView.
- Android jest klientem ESP32-C6.
- ESP obsługuje CAN/SDO, walidację, kodowanie, read-back, konfigurację, Wi-Fi, OTA i logi.
- Android nie wymyśla kodowania CAN.
- UI wynika z modelu urządzenia i konfiguracji kotła.
- Tryb DEMO korzysta z tego samego UI, ale z innym DataSource.

## 2. Najważniejsza decyzja: Home NIE jest sztywnym ekranem 2×3

Home jest kompozycją dynamiczną z komponentów/kafelków modułów.

Każdy moduł jest osobnym elementem kompozycji Home: CO1, CO2, CO3, CO4, CWU, Paliwo, Bufor, Solary, Kaskada, Magazyn paliwa oraz kolejne moduły przewidziane przez model.

Widoczność nie jest ustalana ręcznie przez ekran. Jest wyliczana z konfiguracji/modelu.

### Strony

Kafelki są układane w siatkę po 2 kolumny, ale liczba kafelków nie jest stała.

- maksymalnie 6 modułów na jednej stronie,
- jeżeli modułów jest więcej → kolejne strony,
- strony przesuwają się poziomo,
- używany jest HorizontalPager z snapem,
- kropki stron pojawiają się tylko wtedy, gdy istnieje więcej niż jedna strona,
- kropki są zawsze w stałym miejscu tuż nad dolną belką,
- przy jednej stronie nie ma kropek i nie ma pustego pagera.

2×3 jest rozmiarem strony referencyjnej, a nie sztywnym układem aplikacji.

## 3. Duży kafel Kocioł

Kocioł jest stałym, nadrzędnym komponentem Home.

Zawiera grafikę kotła, nazwę, stan pracy, temperaturę rzeczywistą, temperaturę zadaną, moc palnika, zużycie paliwa oraz dynamiczne fizyczne wskaźniki wyjść.

### Grafika kotła

Grafika nie jest przypadkowym obrazkiem. Wybór grafiki jest związany z modelem i parametrem konfiguracji kotła 0x370A / boilerImages. To jest kontynuacja ustaleń z reverse engineeringu panelu.

Nie zastępować tej logiki losową grafiką tylko dlatego, że inny obraz wygląda atrakcyjniej.

## 4. Wyjścia kotła

Wyjścia, które w oryginalnym panelu są prezentowane w obszarze palnika, zostały przeniesione jako dynamiczne wskaźniki wewnątrz dużego kafla Kocioł.

Nie tworzymy osobnego panelu wyjść pod kotłem.

Zasady:
- lista wyjść pochodzi z modelu screens.kociol.bar,
- liczba wskaźników jest dynamiczna,
- niedostępne wyjście nie jest renderowane,
- OFF → ikona przygaszona, jak fizyczny wypalony wskaźnik,
- ON → ikona aktywna,
- wskaźnik jest przede wszystkim ikoną, bez sztucznych kropek i bez dodatkowych okrągłych ramek LED.

To ma przypominać fizyczny panel sterownika, a nie neonowy dashboard.

## 5. Wspólny template małego kafelka

Wszystkie małe kafelki korzystają z jednego komponentu GlassTileTemplate.

Nie tworzyć osobnych stylistycznie kafelków dla CO, CWU, Bufora, Solarów itd.

Każdy moduł dostarcza tylko dane: tytuł, ikonę, główną wartość, drugą wartość, setpoint, stan aktywny, kolor funkcji i akcję kliknięcia.

Template odpowiada za geometrię, padding, typografię, powierzchnię szkła, obramowanie, hierarchię treści, trailing/action i subtelny efekt aktywności.

## 6. Paliwo — ważne znaczenie ikony

Ikona paliwa nie przedstawia poziomu cieczy.

Metafora „szklanki napełnianej wodą” została użyta wyłącznie do opisania sposobu napełniania grafiki, kierunku wypełnienia i wyglądu materiału.

To jest zasobnik paliwa.

Wypełnienie ma być ciągłe, zaczynać się od dołu i rosnąć do góry. Nie używać kropek jako wskaźnika poziomu i nie tworzyć pustych rzędów kropek.

Wartość paliwa nadal pochodzi z modelu/PID, a grafika jest tylko wizualizacją zasobnika.

## 7. Modern Glass / Frosted Glass

To nie jest zwykły szary panel.

Docelowy materiał to Frosted Glass:
- przezroczysta/prześwitująca powierzchnia,
- rozmycie tego, co znajduje się pod szkłem,
- delikatna dyfuzja,
- subtelne odbicie,
- cienka, pojedyncza krawędź,
- brak podwójnej górnej krawędzi,
- brak ciężkiej szarej planszy,
- brak neonowego obrysu.

Najważniejsza właściwość: po zmianie tła szkło nadal pozostaje szkłem. Tło ma być widoczne i rozmyte pod powierzchnią kafelka.

### Technicznie

Aktualna implementacja używa Haze: HazeState, hazeSource i hazeEffect oraz bardzo delikatnej warstwy powierzchniowej.

Wcześniejszy eksperyment z innym runtime blur powodował czarny render w CI i został wycofany. Obecny wariant został sprawdzony na prawdziwym emulatorze w CI.

## 8. Tło testowe

Kolorowe, kontrastowe tło z ostatnich testów jest tłem testowym materiału, a nie ostatecznym brandingiem aplikacji.

Jego zadanie: pokazać, czy Frosted Glass rzeczywiście rozmywa tło, pokazać przeciekanie kolorów przez szkło, ujawnić problemy z przezroczystością i ujawnić podwójne krawędzie.

Dlatego obecnie zostaje jako narzędzie testowe.

## 9. Aktywny kafelek — kierunek dalszego rozwoju

Aktywność modułu nie ma wyglądać jak neonowa obwódka.

Docelowy kierunek: światło wychodzące spod powierzchni szkła / boczne odbarwienie / subtelna poświata wewnątrz materiału.

Przykład: pracująca pompa CO → delikatne zielone światło spod kafelka; aktywna pompa CWU → delikatny niebieski akcent. Bez świecącej ramki, dużych kolorowych konturów i efektu RGB/neon.

To jest kolejny etap. Nie zmieniać teraz materiału bazowego tylko po to, żeby wymusić aktywność.

## 10. Nagłówek

Nagłówek jest częścią tej samej kompozycji materiałowej. Zawiera TeklaPellet, status połączenia, alarm i przestrzeń zgodną z WindowInsets.

Nie może być ciężkim szarym paskiem odciętym od tła.

## 11. Dolna nawigacja

Dolna belka jest stała i również korzysta z materiału Glass. Nie jest częścią pagera modułów.

Jej zawartość jest adaptacyjna do konfiguracji. Aktualny kierunek: Pulpit, Kocioł, CO, CWU, Power, Menu.

## 12. Menu — zachowujemy MenuTree

Tak: struktura MenuTree nie została wyrzucona ani zastąpiona przypadkowym menu Androida.

Źródłem prawdy pozostaje zmierzona struktura oryginalnego MenuTree oraz data/menu_rows.json. Projekt ma evidence-based opis MenuTree w analizie, a tabela 21 pozycji jest odwzorowana w data/menu_rows.json.

Menu obejmuje:
1. Kocioł
2. Palnik
3. Ogrzewanie 1
4. Ogrzewanie 2
5. Ogrzewanie 3
6. Ogrzewanie 4
7. Ciepła woda
8. Solary
9. Bufor
10. Kaskada
11. Dodatkowy magazyn paliwa
12. Historia alarmów
13. Informacje o programie
14. Konfiguracja
15. Poziom menu (PIN)
16. Język
17. Alarm dźwiękowy
18. Test wyjść
19. Statystyki
20. Sieć
21. Internet

Widoczność jest dynamiczna zgodnie z warunkami modelu:
- Ogrzewanie 1: 0x2105 >= 1
- Ogrzewanie 2: 0x2105 >= 2
- Ogrzewanie 3: 0x2105 >= 3
- Ogrzewanie 4: 0x2105 >= 4
- CWU: 0x2106 != 0
- Solary: 0x2108 != 0
- Bufor: 0x2107 != 0
- Kaskada: 0x350C != 0
- Magazyn paliwa: 0x3525 != 0

Android wykorzystuje modelowe menu: ui.m.menu, menuVisible i routeOf. Modern Glass jest warstwą prezentacji, a nie zamiennikiem MenuTree.

## 13. Relacja Home ↔ MenuTree

Home to szybki, wizualny pulpit z modułami. MenuTree to pełna struktura funkcji kotła.

Moduł może być widoczny jako kafelek Home, dostępny z Menu, niewidoczny na Home przy braku konfiguracji i mieć własny ekran szczegółowy.

Home nie zastępuje MenuTree.

## 14. Dynamiczna konfiguracja

Home nie powinien mieć zakodowanego jako niezmiennego zestawu CO1 + CO2 + CWU + Paliwo + Bufor + Solary.

To jest tylko konfiguracja DEMO/reference.

W produkcji obowiązuje przepływ: configuration/model → visible modules → tile components → pages.

Zmiana konfiguracji kotła może zmienić liczbę kafelków, ich kolejność, liczbę stron, zawartość dolnej nawigacji i dostępność pozycji Menu.

## 15. Kryterium dowodowe

Nigdy nie uznajemy wyglądu Androida za gotowy na podstawie renderu AI.

Obowiązuje: analiza → zmiana → commit → CI → APK → prawdziwy emulator → PNG → oględziny → korekta → ponowny PNG.

Prawdziwy PNG z emulatora jest dowodem.

## 16. Aktualny punkt kontrolny — Run #318

- Branch: ccr-be8a1bcb-5t76j0
- Commit: 0cefee8d7e3398a0dcf975d8d61705901c164a0e
- CI run: #318
- host-tests: PASS
- idf-build: PASS
- android-build: PASS
- android-shots: PASS
- screenshot artifact: android-screenshots, ID 15316412745
- Home screenshot: 1080×2400
- prawdziwy PNG został pobrany i obejrzany.

Wniosek: Run #318 zostaje nowym wizualnym punktem wyjścia. Nie wracamy automatycznie do wcześniejszego wyglądu tylko dlatego, że wcześniejsze runy były bardziej szare. #318 jest punktem, w którym materiał Frosted Glass został sprawdzony na mocno kontrastowym tle i można realnie oceniać jego zachowanie.

## 17. Tego nie cofać

- Modern Glass / Frosted Glass.
- Brak neonowego wyglądu.
- Dynamiczny Home.
- Moduły jako kafelki-komponenty.
- Wspólny GlassTileTemplate.
- Maks. 6 modułów na stronę jako ograniczenie kompozycji, nie stała liczba modułów.
- HorizontalPager + snap dla wielu stron.
- Brak kropek przy jednej stronie.
- Kropki w stałym miejscu przy wielu stronach.
- Duży Kocioł jako stały komponent.
- Wyjścia wewnątrz Kocioł.
- Wyjścia dynamiczne z modelu.
- Ikona jako wskaźnik, bez sztucznych kropek.
- Paliwo: ciągłe wypełnienie zasobnika od dołu, bez kropek.
- Grafika kotła dobierana z modelu/original mapping.
- MenuTree zachowane.
- Tło testowe może być mocno kolorowe; szkło ma się na nim poprawnie zachowywać.
- Prawdziwy PNG z emulatora jest obowiązkową weryfikacją.

## 18. Następny etap

Nie przebudowywać od nowa.

1. utrzymać #318 jako baseline,
2. dopracować pazur wspólnego GlassTileTemplate,
3. następnie dodać subtelne światło aktywnego modułu spod powierzchni szkła,
4. sprawdzić różne konfiguracje liczby modułów i stron,
5. sprawdzić alarm,
6. sprawdzić Solary/Bufor i pozostałe ekrany,
7. każdorazowo: CI → prawdziwy PNG → ocena.

Cel: nowoczesny, techniczny, elegancki sterownik przemysłowy — Glass/Frosted, ale spokojny. Nie neonowy dashboard.

## 19. Dokumenty powiązane

- docs/HANDOFF_2026-11-29_ANDROID_HOME.md
- docs/AGENT_CONTINUITY.md
- docs/STATUS.md
- docs/ANDROID_MODERN_GLASS.md
- docs/ANDROID_MODERN_GLASS_WORKLOG.md
- docs/TOOLING_HANDOFF_2026-11-29.md
- data/menu_rows.json
- data/device_model.json
- android/app/src/main/java/pl/tekla/pellet/GlassHome.kt
- android/app/src/main/java/pl/tekla/pellet/App.kt
- analiza/tools/menu_matrix_scan.py
- dokumenty analiza/.../MENUTREE-*


## 20. Run #363 — aktualizacja kanonicznego stanu

Run #363 jest aktualnym zweryfikowanym punktem implementacji po przejściu od wcześniejszej palety orange do obecnego ciemnego niebieskiego brandingu.

### Dowód
- workflow: `46308670801`
- source commit: `707ee0b262e56469143c2701df54de1ae0d3e3ee`
- host-tests: PASS
- idf-build: PASS
- android-build: PASS
- android-shots: PASS
- screenshot artifact: `android-screenshots` ID `15328862988`
- APK artifact: `tekla-android-debug` ID `15328937256`
- real Home PNG: `docs/zrzuty_android/home_run.png`

### Obowiązująca paleta Home

- accent: `#1597C2`
- background family: ciemny niebieski
- neutral glass/text palette: `ModernGlassTheme.kt`
- Power ON: `activeGreen`
- Power OFF: `alarm`

Nie wracać do wcześniejszego pomarańczowego Home bez nowej decyzji właściciela.

### Branding

- header używa ERGIE wordmark,
- bez dodatkowego flame,
- bez glow,
- bez reflection,
- bez dekoracyjnych overlayów.

### Materiał

- wspólny GlassSurface,
- Haze + dark translucent surface,
- shadow + subtle inner bevel,
- aktywność jako światło pod szkłem,
- brak malowanej refleksji,
- brak kolorowych prostokątów,
- brak neonowej obwódki.

### Stany wskaźników

- Kocioł sam nie jest „aktywnym kaflem”; jego aktywność pokazują jego dane i osobne wskaźniki.
- Output OFF = sharp neutral dim glyph.
- Output ON = active glyph.
- Small tile active = subtle shared blue under-glass light.
- Trailing circle/arrow = neutral navigation affordance.

### Geometria

Nie zmieniać ustalonej geometrii bez decyzji właściciela. W Run #363 zachowano:
- Kocioł weight `0.34f`,
- moduły weight `0.53f`,
- output strip `46.dp`,
- spacing `8.dp`,
- bottom bar `74.dp`,
- lowered bottom navigation,
- dots tylko przy wielu stronach.

### Aktualny dokument przejęcia

Pełna instrukcja operacyjna dla nowego agenta/Claude znajduje się w:
`docs/AGENT_HANDOFF_2026-11-29_RUN363.md`.

Ten dokument jest dodatkiem operacyjnym do niniejszego kanonicznego opisu; nie zastępuje modelu, MenuTree ani API.