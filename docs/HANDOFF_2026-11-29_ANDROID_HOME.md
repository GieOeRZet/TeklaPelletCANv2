# HANDOFF — Android Home / Modern Glass — 2026-11-29

## Punkt kontrolny
- Repo: `GieOeRZet/TeklaPelletCANv2`
- Branch: `ccr-be8a1bcb-5t76j0`
- Baseline commit: `a6caaf37847aa59269207f756f1a01023bd3ffa5`
- Ostatni udany CI: **run #251**
- Run #251: host-tests, idf-build, android-build, android-shots = **SUCCESS**
- Screenshot artifact: `android-screenshots`, ID `15299980253`
- Baseline Home: rzeczywisty `home.png` z emulatora 1080×2400.
- Ten screenshot jest punktem wyjściowym dalszej pracy, nie końcem prac.

## Obowiązujące decyzje właściciela
1. Modern Glass jest kanonicznym wyglądem Home.
2. Duży **Kocioł** jest stałym komponentem Home.
3. Fizyczne wskaźniki wyjść są **wewnątrz Kocioł**, nie w osobnym panelu.
4. OFF = przygaszony/wypalony wskaźnik; ON = aktywny.
5. Małe kafle mają wspólny template.
6. Widoczność modułów pochodzi z modelu/config — nie wymyślać modułów.
7. Home jest 2×N; maks. 6 modułów na stronie.
8. Gdy wszystko mieści się na pierwszej stronie: **brak przewijania i brak kropek**.
9. Gdy są 2+ strony: HorizontalPager + snap.
10. Kropki są **zawsze w tym samym miejscu, tuż nad dolną belką**.
11. Dolna nawigacja jest stała.
12. Grafiki/ikony nie muszą pochodzić z oryginału; mogą być własne, ale muszą pasować do elementu i całego Modern Glass.
13. Render AI nie jest dowodem. Dowodem jest PNG z rzeczywistego emulatora.
14. Zwykłe błędy implementacyjne naprawiać autonomicznie. Zmiany produktowe wymagają decyzji właściciela.

## Co zrobiono w ostatniej iteracji

### Geometria Home
Home został przebudowany tak, aby używał rzeczywistej wysokości viewportu telefonu:
- Kocioł + grid korzystają z `weight()`,
- grid ma równe wiersze,
- dolna belka jest zakotwiczona na dole,
- kropki są niezależne od wysokości kafli,
- kropki są tuż nad belką,
- przy jednej stronie kropki są całkowicie ukryte.

### Deterministyczny DEMO
`tools/android_shots.sh` przed instalacją wykonuje `adb shell pm clear pl.tekla.pellet`, żeby screenshot nie dziedziczył starego stanu aplikacji.

### Kocioł
- centralny duży kafel,
- dane stanu/temperatury/mocy,
- fizyczne wyjścia w jego dolnej części,
- brak osobnego output panelu,
- grafika DEMO jest neutralna.

### Kafle
- wspólny `GlassTileTemplate`,
- neutralny idle,
- subtelny aktywny stan,
- Modern Glass surface,
- model-driven wartości i widoczność,
- paliwo korzysta z logiki zasobnika.

### Ikony
Usunięto niespójne surowe bitmapy z czarnymi prostokątami z głównej kompozycji Home i wprowadzono spójne glyphy Compose/Modern Glass. Nadal wymagają dalszego dopracowania jakościowego.

## Pliki, które trzeba znać
- `android/app/src/main/java/pl/tekla/pellet/GlassHome.kt` — główna kompozycja Home i komponenty
- `android/app/src/main/java/pl/tekla/pellet/ModernGlassTheme.kt` — warstwa motywu
- `android/app/src/main/java/pl/tekla/pellet/Theme.kt` — integracja theme
- `android/app/src/main/java/pl/tekla/pellet/App.kt` — routing/scaffold
- `android/app/src/main/java/pl/tekla/pellet/MainActivity.kt` — edge-to-edge
- `tools/android_shots.sh` — realne screenshoty
- `.github/workflows/ci.yml` — CI
- `docs/ANDROID_MODERN_GLASS.md`
- `docs/ANDROID_MODERN_GLASS_WORKLOG.md`
- `docs/ANDROID_PRODUCTIVE_GATE.md`
- `docs/AGENT_CONTINUITY.md`
- `docs/STATUS.md`

## Co robić dalej
Nie przebudowywać wszystkiego od nowa.

Kolejność:
1. Obejrzeć baseline run #251.
2. Porównać go z referencjami właściciela: Home + alarm + Solary + Bufor.
3. Wybrać największą różnicę wizualną.
4. Poprawić jedną grupę problemów.
5. CI → realny PNG → ocena.
6. Dopiero następna korekta.

Najważniejsze otwarte punkty:
- dopracować proporcje i gęstość małych kafli,
- dopracować centralny Kocioł i jego hierarchię,
- dopracować ikony i output indicators,
- zachować stałą pozycję kropek/belki,
- nie dopuścić do regresji układu 1-strona/2-strony.

## Status
**BASELINE ESTABLISHED — RUN #251.**
Od tego miejsca kolejny agent ma kontynuować bez cofania się do starych runów, chyba że porównanie wskaże konkretną regresję.


## Aktualizacja — 2026-11-29 — Run #318 jako nowy baseline

Run #318 jest nowym **wizualnym punktem wyjścia** Android Home. Prawdziwy screenshot 1080×2400 został pobrany i obejrzany po zakończeniu CI. Zachowujemy: dynamiczne moduły, strony HorizontalPager, wspólny GlassTileTemplate, duży Kocioł z dynamicznymi wyjściami, MenuTree oraz Frosted Glass. Kolorowe tło pozostaje tłem testowym materiału.

Pełna specyfikacja i zasady są zapisane w docs/ANDROID_HOME_CANONICAL_2026-11-29.md.