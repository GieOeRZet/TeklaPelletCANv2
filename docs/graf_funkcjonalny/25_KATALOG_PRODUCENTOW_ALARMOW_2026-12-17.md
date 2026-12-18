# 25. Katalog producentów alarmów (G09) — 2026-12-17

Narzędzie: `analiza/tools/fwgraph_alarms.py` → `alarm_producers_v2.csv` (115 wywołań API alarmów). Źródła scalone: (a) analiza fwgraph z każdej funkcji katalogu jako korzenia (głębokość 2), (b) wcześniejszy skan liniowy `alarm_raise_clear_sites.csv` (`bin_alarm_sites.py`). Adresy runtime. API: raise `0x08025198`, clear `0x08025104`, active `0x0802516C`, unconfirmed `0x08025134`.

## Wynik
- **raise: 36 miejsc, 31 różnych kodów:** 0, 1–6, 30–32, 36, 40–42, 50–53, 110, 115, 123, 131, 139, 140, 150, 151, 160, 161, 201, 203, 250. clear: 45 miejsc; sprawdzenia „active”: 25; „unconfirmed”: 9.
- Zgodność źródeł dla raise: 22 miejsca z identycznym kodem w obu, 10 wykrytych tylko przez jedno źródło (fwgraph nie dochodzi do kodów 30/32/42/51/131/140/203 za rozgałęzieniami z tablicą, skan liniowy nie rozwiązuje kodów przekazywanych w rejestrze: 53/115/250), 3 miejsca z kodem nierozstrzygniętym statycznie (callsite `0x0806E928`, `0x0806E9A6`, `0x0806E9F4`, wszystkie w funkcji `0x0806E834`), 1 zbieg ścieżek (`0x08028714`: kody 36 i 250 — dwie ścieżki do jednego `bl`).
- Zgodne z `RE_ALARMY_WARUNKI_2026-12-14.md` §„Kody bez zgłoszenia”: **8, 124, 130, 200, 202 nie mają miejsca raise** ani tu, ani w skanie liniowym (200/130 testowane tylko w pętli palnika; 8/124/202 brak).
- Podział na podsystemy: kolumna `function_subsystem` z `functions.json` (heurystyka katalogu, nie dowód); producenci kodowi: palnik (4, 6, 131, 139, 140, 201, 203), kocioł (2, 5, 50–53 przez agregację), bufor (31/32), solar (40–42), paliwo (50/51/150/151), CO/CWU/pompy (dynamiczne), temperatura zewnętrzna (36/250).

## Status G09
**Częściowo zamknięta:** kompletna enumeracja miejsc wywołań raise/clear/active/unconfirmed w całej binarce z kodami tam, gdzie są stałe (tablica CSV, odtwarzalna). Pozostaje: rozwiązanie 3 miejsc z kodem dynamicznym (wymaga tablic kodów obwodów) oraz powiązanie alarm→widget UI (osobna warstwa, doc 06).


## Reconciliacja trzech dynamicznych wywołań raise — 2026-12-17

Wygenerowany `alarm_producers_v2.csv` lokalizuje trzy wpisy `raise/dynamiczny_kod`:
- callsite RUNTIME `0x0806E928`, funkcja `0x0806E834`;
- callsite RUNTIME `0x0806E9A6`, funkcja `0x0806E834`;
- callsite RUNTIME `0x0806E9F4`, funkcja `0x0806E834`.

Wszystkie trzy callsite'y należą do jednej funkcji. Poprzedni opis sugerujący trzy odrębne przykłady: obwody CO, monitor alarmowy `0x0801DE44` i watchdog `0x0801E878`, nie zgadza się z CSV i zostaje zastąpiony powyższą lokalizacją. W tej samej tabeli wykryte wywołania `raise` w:
- monitorze `0x0801DE44`: callsite `0x0801DEF4`, kod stały 123;
- watchdogu `0x0801E878`: callsite `0x0801E9D0`, kod stały 110.

Nie oznacza to, że te funkcje nie korzystają z kodów dynamicznych w innych ścieżkach; oznacza wyłącznie, że wymienione wywołania `raise` nie są tak sklasyfikowane w aktualnym CSV.

Dalszy dowód wymagany dla trzech callsite'ów CO: trace wejścia do API `0x08025198` z PC/LR, `r0` (obiekt menedżera), `r1` (kod alarmu) oraz stanem obiektu/indeksem obwodu. Osobno prześledzić dynamiczne wywołania `active` w funkcji `0x0806E3C4` (callsite'y `0x0806E7B6` i `0x0806E7C8`), ponieważ testowanie kodu alarmu nie jest producentem nowego alarmu.
