# 25. Katalog producentów alarmów (G09) — 2026-12-17

Narzędzie: `analiza/tools/fwgraph_alarms.py` → `alarm_producers_v2.csv` (115 wywołań API alarmów). Źródła scalone: (a) analiza fwgraph z każdej funkcji katalogu jako korzenia (głębokość 2), (b) wcześniejszy skan liniowy `alarm_raise_clear_sites.csv` (`bin_alarm_sites.py`). Adresy runtime. API: raise `0x08025198`, clear `0x08025104`, active `0x0802516C`, unconfirmed `0x08025134`.

## Wynik
- **raise: 36 miejsc, 31 różnych kodów:** 0, 1–6, 30–32, 36, 40–42, 50–53, 110, 115, 123, 131, 139, 140, 150, 151, 160, 161, 201, 203, 250. clear: 45 miejsc; sprawdzenia „active”: 25; „unconfirmed”: 9.
- Zgodność źródeł dla raise: 22 miejsca z identycznym kodem w obu, 10 wykrytych tylko przez jedno źródło (fwgraph nie dochodzi do kodów 30/32/42/51/131/140/203 za rozgałęzieniami z tablicą, skan liniowy nie rozwiązuje kodów przekazywanych w rejestrze: 53/115/250), 3 z kodem dynamicznym (kod wybierany w czasie wykonania, np. alarmy obwodów CO `0x0806E834`, monitory alarmowe `0x0801DE44`, watchdog modułu CAN `0x0801E878`), 1 zbieg ścieżek (`0x08028714`: kody 36 i 250 — dwie ścieżki do jednego `bl`).
- Zgodne z `RE_ALARMY_WARUNKI_2026-12-14.md` §„Kody bez zgłoszenia”: **8, 124, 130, 200, 202 nie mają miejsca raise** ani tu, ani w skanie liniowym (200/130 testowane tylko w pętli palnika; 8/124/202 brak).
- Podział na podsystemy: kolumna `function_subsystem` z `functions.json` (heurystyka katalogu, nie dowód); producenci kodowi: palnik (4, 6, 131, 139, 140, 201, 203), kocioł (2, 5, 50–53 przez agregację), bufor (31/32), solar (40–42), paliwo (50/51/150/151), CO/CWU/pompy (dynamiczne), temperatura zewnętrzna (36/250).

## Status G09
**Częściowo zamknięta:** kompletna enumeracja miejsc wywołań raise/clear/active/unconfirmed w całej binarce z kodami tam, gdzie są stałe (tablica CSV, odtwarzalna). Pozostaje: rozwiązanie 3 miejsc z kodem dynamicznym (wymaga tablic kodów obwodów) oraz powiązanie alarm→widget UI (osobna warstwa, doc 06).
