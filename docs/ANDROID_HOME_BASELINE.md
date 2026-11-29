# Stan wyjściowy Pulpitu Androida (Modern Glass) — 2026-11-29

Punkt, od którego zmieniamy wygląd Pulpitu i do którego można wrócić.

- **Gałąź (zapis stanu):** `baseline/android-home-2026-11-29` (commit `79e9639`, kod wizualny Run #363 + poprawki ESP/HA z 2026-11-29; CI zielone).
- **Zrzut:** `docs/baseline/home_run_baseline_79e9639.png` (emulator 1080×2400, tryb demo).
- Tag git nie dał się wypchnąć przez proxy, dlatego baseline jest gałęzią. Powrót: `git checkout baseline/android-home-2026-11-29 -- android/app/src/main/java/pl/tekla/pellet/GlassHome.kt android/app/src/main/res` (albo cały commit).
- Zmiany od baseline opisane niżej w tym dokumencie.

## Zmiany od baseline
1. Logo ERGIE (obraz) zamiast napisu w nagłówku (`res/drawable-nodpi/ergie_logo.png`, tło usunięte, ciemne tony rozjaśnione pod ciemne tło).
2. Szkło kafli (`GlassSurface` w `GlassHome.kt`): nieaktywny = spokojne półprzezroczyste szkło z cienkim jasnym brzegiem; aktywny = niebieskie podświetlenie krawędzi („światło pod szkłem”) jak CO1/CO2 na makiecie.
