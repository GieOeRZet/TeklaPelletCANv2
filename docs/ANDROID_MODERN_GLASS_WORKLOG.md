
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
