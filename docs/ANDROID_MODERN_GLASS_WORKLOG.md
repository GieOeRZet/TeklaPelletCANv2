
## Pass 8 — ponowna weryfikacja po integracji wskaźników

Po zmianie `a6e86d83e5c0401f81c3349d3b4ec312672d6ff1` wymagany jest nowy rzeczywisty zrzut emulatora. Kryterium: duży kafel Kocioł 250dp z fizycznymi wskaźnikami w jego dolnej części; brak osobnego panelu wyjść; siatka Home 2×3; Modern Glass.


## Pass 9 — Baseline run #251 / przekazanie 2026-11-29

### Wykonane
- Home został przeorganizowany tak, aby sekcje wykorzystywały rzeczywistą wysokość viewportu przez `weight()`.
- Grid modułów ma równe wiersze.
- Dolna belka jest zakotwiczona na dole Home.
- Kropki są zakotwiczone bezpośrednio nad belką i nie zależą od wysokości kafli.
- Przy jednej stronie kropki nie są renderowane.
- Przy wielu stronach używany jest HorizontalPager z snapem.
- Skrypt screenshotów czyści stan aplikacji przed instalacją/uruchomieniem, aby DEMO było deterministyczne.

### Weryfikacja
CI run **#251**: host-tests PASS, idf-build PASS, android-build PASS, android-shots PASS.
Rzeczywisty PNG 1080×2400 został wygenerowany. Artifact `android-screenshots` ID `15299980253`.

### Baseline
Screenshot z run #251 jest obecnie punktem wyjściowym do dalszego dopracowania. Nie należy traktować go jako finalnego UI.

### Następne korekty
1. proporcje i gęstość małych kafli,
2. hierarchia i proporcja dużego Kocioł,
3. ikony i fizyczne wskaźniki wyjść,
4. zachowanie stałej pozycji kropek/belki.

Pełny handoff: `docs/HANDOFF_2026-11-29_ANDROID_HOME.md`.


## Run #289 — 2026-11-29

- Commit: `6cddd36adc13c79afe612c4aae562e6579554ec8`
- CI: run #289 / `46254495321` — PASS.
- Home verified from the real CI PNG: `docs/zrzuty_android/home.png` / artifact `android-screenshots`.
- Change from the previous baseline:
  - boiler card reduced vertically (weight 0.39) so its lower edge no longer dominates the Home screen;
  - boiler output indicators moved into a 50dp lower strip and reduced to 28dp glyphs, keeping them inside the main boiler glass card;
  - frosted-glass material made slightly more translucent and given broad, low-contrast diffusion washes;
  - no neon outlines, no extra circular LED frames, and no second top border were introduced.
- Run #288 exposed that runtime `.blur()` on the inner glass layer caused the CI screenshot to render black. That implementation was removed immediately; the final #289 implementation uses deterministic Canvas gradients only, preserving the frosted visual without a runtime blur dependency.
- Visual result: the main boiler card is tighter from the bottom, indicators sit higher, and the glass has a softer/frosted read while remaining calm rather than neon.
- Next visual pass should continue from #289, not from #286/#287. Do not reintroduce runtime blur unless verified on the Android CI emulator first.


## Run #290–#292 — 2026-11-29 — iteracyjne zacieśnianie Kocioł → wyjścia

- **Run #290 / commit `a17aff7b376b323befb9855e1cc58bbc9b5c2fb8` / CI `46255394235` — PASS.**
  - Kocioł zmniejszony z weight 0.39 do 0.36.
  - Pasek wyjść zmniejszony do 46dp, ikony pozostają jedynymi wskaźnikami stanu.
  - Aktywne obwódki małych kafli przygaszone, aby uniknąć neonowego efektu.
  - Rzeczywisty PNG run #290 został obejrzany.
- **Run #291 / commit `7767bb0c98a7cc22921fa8819627c1186bf2652f` / CI `46255846210` — PASS.**
  - Treść głównego kafla przesunięta o 10dp w dół, żeby zmniejszyć pustą przestrzeń pomiędzy temperaturą/setpointem a wskaźnikami wyjść.
  - Rzeczywisty PNG run #291 został obejrzany.
- **Run #292 / commit `05c00dec0788595ff88f29d957fb1fbac5ac8bcf` / CI `46256323857` — PASS.**
  - Główny kafel zmniejszony ponownie do weight 0.34.
  - Obszar dynamicznych kafelków zwiększony do weight 0.53, zachowując układ zależny od konfiguracji i HorizontalPager.
  - Rzeczywisty PNG run #292 został obejrzany.

### Stan po #292
- Odstęp pomiędzy główną treścią Kocioł a wskaźnikami wyjść jest wyraźnie mniejszy i główny kafel nie ma już zbędnego ciężaru od dołu.
- Wyjścia pozostają **wewnątrz głównego kafla**, dynamiczne z modelu `ui.m.screens["kociol"].bar`, bez osobnego panelu.
- Wskaźniki są ikonami, bez dodatkowych kropek/okrągłych ramek LED.
- Małe kafle nadal korzystają z jednego wspólnego `GlassTileTemplate`.
- Paliwo korzysta z `HopperIcon`: wizualna metafora szklanego zasobnika, ciągłe wypełnienie od dołu i delikatna fala; **nie jest to interpretowane jako ciecz**.
- Glass pozostaje frosted/smoked i spokojny; nie wprowadzamy neonowych obrysów ani runtime blur, który wcześniej powodował czarny render CI.

### Następny cel wizualny
Nie ruszać już bez potrzeby geometrii całego Home. Kolejny pass ma być punktowy: dopracowanie charakteru wspólnego małego kafla, ikon oraz materiału Frosted Glass na podstawie rzeczywistego PNG #292.


## Run 317 — 2026-11-29 — korekta po regresji tła i układu
- Zweryfikowany prawdziwy PNG z CI: dolna szara połowa nie była efektem Frosted Glass, tylko uszkodzonym/truncated zasobem `modern_glass_test_bg.jpg`.
- Przywrócono pełne kolorowe tło testowe bez szarego końca.
- Przywrócono ustalony układ Home: nagłówek na górze, duży kafel kotła, dynamiczny pager kafelków, dolna nawigacja zakotwiczona na dole.
- Nie zmieniano modelu dynamicznych kafelków ani zasady stron przewijanych w prawo.
- Potwierdzenie: CI Run #317, wszystkie joby PASS, prawdziwy `home.png` sprawdzony wizualnie.
- Kolejny etap: dopracowanie materiału Frosted Glass i hierarchii/pazura bez ponownego naruszania geometrii ekranu.


## Run #318 — 2026-11-29 — KANONICZNY PUNKT WYJŚCIA

- Commit: 0cefee8d7e3398a0dcf975d8d61705901c164a0e.
- CI #318: host-tests PASS, idf-build PASS, android-build PASS, android-shots PASS.
- Screenshot artifact: android-screenshots ID 15316412745.
- Rzeczywisty Home 1080×2400 został pobrany i obejrzany.

### Co uznajemy za osiągnięte
- Frosted Glass działa na pełnym, kontrastowym tle testowym i pozostawia widoczną rozmytą treść pod szkłem.
- Nie ma neonowych obrysów ani podwójnej górnej krawędzi.
- Każdy mały kafel korzysta ze wspólnego template.
- Home jest dynamiczny i stronowany poziomo; 2×3 jest tylko rozmiarem strony, nie stałą liczbą modułów.
- Duży Kocioł jest stały i zawiera dynamiczne wskaźniki wyjść.
- MenuTree pozostaje zachowany.

### Status
**RUN #318 = NOWY KANONICZNY PUNKT WYJŚCIA.**

Dalsze prace mają być iteracyjne i punktowe. Najpierw dopracowanie „pazura” wspólnego template, potem subtelne światło aktywnego modułu spod powierzchni szkła.

Pełna specyfikacja: docs/ANDROID_HOME_CANONICAL_2026-11-29.md.

## Run #319–#320 — „pazur” + OFF jako zaparowane szkło — 2026-11-29

### Run #319 — commit `afdd85a6c093bcb22fea74932782f890264a9396`
- CI #319: host-tests PASS, android-build PASS, idf-build PASS, android-shots PASS.
- Dodano subtelną, asymetryczną głębię materiału Frosted Glass: miękka refleksja + delikatne przyciemnienie dolnej części powierzchni.
- Zredukowano kolorową poświatę nieaktywnych kafli; stan bazowy jest neutralny.
- Duży Kocioł nadal ma dynamiczną listę wyjść z modelu.
- OFF dla wyjść pozostaje bez koloru.

### Run #320 — commit `d6511b7146f7e760d5ea209298f770e703d6b381`
- CI #320: host-tests PASS, android-build PASS, idf-build PASS, android-shots PASS.
- OFF wyjścia dostało testowy efekt **„zaparowane lustro / ślad palca”**: miękki, neutralny ghost + wyraźniejszy jasny ślad ikony, bez koloru i bez kropek.
- Efekt jest celowo subtelny — ma wyglądać jak znak na matowym/zaparowanym szkle, a nie jak neon.
- Prawdziwy PNG `home_run.png` z CI został pobrany i obejrzany; efekt nie powoduje regresji geometrii Home.

### Ocena po własnym przebiegu
**Run #320 jest aktualnym punktem wizualnym do dalszego „pazura”.** Frosted Glass jest już czytelny na kontrastowym tle, a małe kafle zachowują jeden template. Następny przebieg powinien rozwijać charakter materiału i hierarchię, bez zmiany ustalonego układu/dynamiki. Aktywne podświetlenie kafla pozostaje osobnym kolejnym etapem.

## Run #363 — 2026-11-29 — aktualny checkpoint po zmianie tła/logo/palety

### Wykonane
- Home używa aktualnego ciemnego, niebieskiego tła właściciela.
- Nagłówek używa logo ERGIE.
- Usunięto z nagłówka dodatkowe refleksy/dekoracje.
- Home accent został przełączony na niebieski `#1597C2`.
- Aktywne małe kafle używają wspólnego niebieskiego efektu światła pod szkłem.
- Nie przywrócono indywidualnych kolorów modułów.
- OFF wskaźniki w dużym Kocioł są ostre, neutralne i tylko przygaszone.
- Okrągła strzałka ma charakter nawigacyjny, nie statusowy.
- Geometria Home została zachowana.

### Implementacja
- `App.kt`: pełnoekranowe tło Home + Haze source; brak dodatkowej malowanej refleksji.
- `GlassHome.kt`: ERGIE header, Home geometry, pager, module grid, GlassTileTemplate, GlassSurface, output glyphs.
- `ModernGlassTheme.kt`: centralna paleta.
- `tools/android_shots.sh`: deterministyczny screenshot gate.

### Weryfikacja
- CI run #363 / workflow `46308670801` — PASS.
- source commit: `707ee0b262e56469143c2701df54de1ae0d3e3ee`.
- Real emulator PNG: `docs/zrzuty_android/home_run.png`.
- Screenshot artifact: `15328862988`.
- APK artifact: `15328937256`.
- PNG został pobrany i obejrzany.

### Reguła następnego przebiegu
Nie ruszać geometrii. Kolejna korekta ma być pojedynczą, kontrolowaną zmianą materiału/aktywności/ikon. Po zmianie obowiązkowo CI → emulator → PNG → oględziny.

### OPEN
- dalsze dopracowanie „pazura” wypukłego/frosted materiału,
- dokładna siła aktywnego światła,
- test wielu konfiguracji modułów i stron,
- testy funkcjonalne z prawdziwym ESP/kotłem.