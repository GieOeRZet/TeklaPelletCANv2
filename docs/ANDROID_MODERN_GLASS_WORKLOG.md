# Android Modern Glass — worklog

## Cel i kryterium końcowe

Home Android ma odpowiadać ustalonej referencji wizualnej Modern Glass, ale dane, moduły, stany i nawigacja muszą pochodzić z rzeczywistego modelu projektu i reverse engineeringu.

Nie jest celem stworzenie statycznego mockupu. Każda istotna wersja musi przejść przez rzeczywisty emulator i screenshot PNG.

## Obowiązujące założenia

- Modern Glass = kanoniczny motyw UI.
- Duży Kocioł = stały komponent Home.
- Wskaźniki fizycznych wyjść należą do dużego kafla Kocioł.
- OFF = przygaszona/wypalona bitmapa; ON = aktywna bitmapa.
- Małe kafle = jeden wspólny template + dane modułu.
- Home = paginowana siatka 2×3.
- Widoczność modułów = konfiguracja/model, bez wymyślania modułów.
- Kocioł nie jest zastępowany przez Palnik.
- Przyszła personalizacja Home ma być możliwa architektonicznie, ale nie jest obecnie implementowana.
- Decyzje produktowe użytkownika nie są zmieniane samodzielnie.

## Przebieg 2026-11-28

### Pass 1 — geometria Home
- ustabilizowano siatkę 2×3;
- usunięto rozciąganie kafli przy mniejszej liczbie modułów;
- zachowano HorizontalPager.

### Pass 2 — Modern Glass
- osłabiono aktywne obramowania;
- zwiększono translucency powierzchni;
- zachowano aktywność jako stan komponentu, a nie cechę bazowego kafla.

### Pass 3 — Kocioł
- duży kafel powiększono w dół;
- dynamiczny pasek wyjść usunięto z kompozycji Home jako osobny panel;
- wskaźniki screens.kociol.bar zostały wbudowane w dolną część kafla Kocioł;
- bitmapy wyjść są wygaszane przy OFF;
- ramki animowane są pobierane z modelu fr.

### Pass 4 — header
- użyto istniejącej kanonicznej bitmapy płomienia zamiast nowo rysowanego symbolu;
- alarm korzysta z istniejącej bitmapy.

## Weryfikacja

Ostatni potwierdzony screenshot referencyjny z CI przed tymi zmianami: run #190.

Zmiany od run #190 wymagają nowego:
1. build APK,
2. uruchomienia emulatora,
3. screenshotu Home,
4. wizualnej inspekcji PNG,
5. kolejnego passa, jeżeli geometria lub wygląd odbiega od referencji.

Brak nowego screenshotu nie jest oznaczany jako „gotowe”.

## Ograniczenie środowiska agenta

Agent nie posiada lokalnego checkoutu repozytorium z działającym Android SDK/emulatorem. Kod jest wykonywany przez GitHub connector, a build/emulator jest realizowany przez CI. Nie należy udawać lokalnego builda, jeśli nie ma na niego dowodu.

## Następny krok

Zweryfikować nowy commit na CI i obejrzeć rzeczywisty Home PNG. Następnie korygować proporcje dużego kafla, wskaźników, siatki modułów, headera i dolnej nawigacji do momentu spełnienia referencji.


### Pass 5 — weryfikacja semantyki wskaźników
- sprawdzono źródła modelu i wcześniejsze dowody firmware dotyczące dolnych wyjść Kocioł;
- pompa korzysta teraz z rzeczywistych ramek `pumpFrames` 138–143 podczas stanu ON;
- mieszacz korzysta z potwierdzonych bitmap 106/107 zależnie od stanu 0x216F;
- usunięto martwy komponent osobnego paska wyjść z aktywnego pliku Home;
- nie zmieniono logiki danych ani PID-ów na podstawie domysłu.


### Pass 6 — kontrola spójności po refaktorze
- wykonano ponowną kontrolę aktywnego pliku Home po usunięciu starego panelu wyjść;
- wykryto, że podczas czyszczenia usunięto również wspólne komponenty kafli `GlassModuleTile`, `GlassTileTemplate` i `GlassSurface`;
- przywrócono je natychmiast z poprzedniego poprawnego stanu;
- ponowna kontrola potwierdziła obecność wszystkich trzech komponentów, zintegrowanego `GlassBoilerCard`, `pumpFrames` oraz mapowania mieszacza 106/107;
- osobne renderowanie `GlassOutputStrip` na Home pozostaje usunięte.


### Pass 7 — fizyczny charakter wskaźników
- wskaźniki wyjść w kaflu Kocioł dostały stały układ ikona + podpis;
- OFF pozostaje wizualnie „wypalony” przez redukcję alpha;
- ON zachowuje aktywną bitmapę/animację;
- podpisy są semantyczne dla pump/mixer/grate i nie zmieniają źródła danych.
