# Android — Productive Release Gate

Stan: 2026-11-28

## Cel

Nie uznajemy wersji Androida za produktywną tylko dlatego, że kod się kompiluje.

Kolejność akceptacji:

1. build debug/release przechodzi,
2. emulator uruchamia aplikację bez crasha,
3. CI zapisuje rzeczywiste PNG z emulatora,
4. Home jest porównany wizualnie z kanoniczną referencją Modern Glass,
5. poprawki geometrii są wykonane na podstawie screenshotu, nie renderu AI,
6. ponowny screenshot przechodzi ocenę,
7. dopiero potem test ścieżki ESP: discovery/pair/WebSocket/REST/write/read-back.

## Kanoniczna referencja Home

Referencja kompozycji:
- nagłówek TeklaPellet/status/alarm,
- duży Kocioł,
- fizyczny pasek wyjść,
- kafle modułów 2×N,
- pager ze snapem,
- kropki stron,
- stała dolna nawigacja.

Źródłem danych i funkcji pozostają reverse/model/API projektu.

## Zasada porównania

Porównujemy:
- proporcje elementów względem wysokości/szerokości ekranu,
- marginesy,
- promienie kafli,
- wysokości Kocioł/output/modules/bottom bar,
- typografię i hierarchię,
- pozycję kropek,
- bezpieczny obszar status/navigation bar,
- intensywność szkła, obramowania i glow.

Nie porównujemy telefonu jako obiektu 3D ani ozdobnej ramki z grafiki referencyjnej.

## Modułowość

Docelowe komponenty:
- MainBoilerCard — stały element Home,
- SmallModuleTile — wspólny template modułów,
- IoTTile — przyszły template urządzeń/IoT,
- OutputIndicator — fizyczny LED,
- FuelHopper — zasobnik,
- PageDots,
- BottomNavigation,
- HomePager.

Późniejsza edycja Home ma zmieniać konfigurację layoutu, a nie komponenty.

Przyszły model:
`HomeLayout = fixedMain + orderedTiles + pages + visibilityRules`

Kocioł pozostaje stały; pozostałe kafle mogą w przyszłości być sortowane/włączane/wyłączane przez użytkownika.

## Aktualny stan

Modern Glass Home został aktywowany jako rzeczywisty ekran Home. CI posiada istniejący job `android-shots`, który instaluje APK w emulatorze Pixel 6 i zapisuje PNG do `docs/zrzuty_android/`.

Po każdym istotnym poprawieniu geometrii trzeba ponownie przejść przez screenshot gate.
