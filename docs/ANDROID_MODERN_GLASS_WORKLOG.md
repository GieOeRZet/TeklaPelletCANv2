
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
