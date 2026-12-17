# 28. Lista odbiorników agregatora kotła: czy bufor jest elementem (G04) — 2026-12-17

STATIC + migawka RAM (MEASURED na emulatorze); adresy runtime.

## Dowód
Tick zadanej kotła `0x080690BA` (program 2): `0x080690D0 add r1, r4, #8` → agregator `0x08020CD2(wynik, lista)` z **listą = `boiler+8` (`0x20020EDC`)**. Struktura listy: tablica do 20 wskaźników (`list[i]`), **licznik pod `list+0x50`** (dodawanie `0x08020CB4`: odrzuca przy ≥ 20). Element wskazuje rekord żądania: `+0` flaga aktywności (agregator liczy tylko `==1`), `+2` u16 żądana temperatura (bierze maksimum), `+5` moc (suma, ograniczona do 100) — `0x08020CFA..D34`.

Migawka po starcie (licznik `list+0x50` = **7**):
| # | wskaźnik rekordu | PID żądania (`+2`) | właściciel |
|---|---|---|---|
| 0 | `0x2002214E` | `0x2111` | CWU1 |
| 1 | `0x200208F2` | `0x22F5` | CO1 |
| 2 | `0x200209CA` | (rekord CO2) | CO2 |
| 3 | `0x20020AA2` | (rekord CO3) | CO3 |
| 4 | `0x20020B7A` | (rekord CO4) | CO4 |
| 5 | **`0x200220F8`** | **`0x2211`** (`0x200220FA`) | **bufor** |
| 6 | `0x20008CD6` | — | wirtualny odbiorca energii (klasa `0x0801DBD2`, obiekt `0x20008CD0` = lokalny kocioł kaskady, PID `0x3004`) |
**Bufor jest elementem listy (pozycja 5)**; solar nie ma rekordu w liście (solar nie podnosi zadanej kotła). Wszystkie flagi w migawce = 0 (brak zapotrzebowania), `req=7` (min), `pow=100` poza buforem (`pow=0`).

## Status G04
**Zamknięta**: krawędź `buffer_demand → aggregate` z INFERENCE do STRONG (EMULATED: kolejność i zawartość listy z migawki, rejestracja w konstruktorach przez `0x08020CB4`).
