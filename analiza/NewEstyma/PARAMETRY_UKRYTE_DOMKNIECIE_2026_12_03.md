# Parametry „poza listami panelu” — domknięcie RE i odblokowanie zapisu (2026-12-03)

Stan: decyzja właściciela 2026-12-02 „wszystko odblokowane”; moduł ≥0.5.28 pozwala zapisać wszystkie zapisywalne PID-y (kodowanie *plain*). Poniżej dowody, na których to się opiera, i czego **nie** wiemy.

## Dowody

- **STRONG (decompiled.c, analiza 2026-11-26):** żadna funkcja panelu nie czyta ani nie zapisuje tych 37 kluczy przez getter/setter modelu; builder list NASTAW (`0x0803E714`) nie dodaje ich do żadnej listy przy poziomach 0–2. Wyjątki: „Program” (0x2014/0x2064, okno trybu) i 0x362B (presenter PALNIK czyta przepływomierz).
- **Poziom 3 (PIN 6154):** budowniczy list daje na poziomie 3 te same listy co na 2 (Palnik 28, Konfiguracja 26); 4 „wrappery poziomu 3” (PASS 106) nie mają zidentyfikowanego ekranu — **OPEN**. Kody specjalne 1992/6666 i „Parameters set Number” (0x0004, tabela 23 rekordów, 23. wartość OPEN) mogą ładować zestawy parametrów — **OPEN, niezaimplementowane**.
- **Stare repo (`archiwum_v1`, REJESTRY.md i `panel-fw-mapa-indeks-id.csv`), materiał pomocniczy:** sterownik kotła zna większość tych rejestrów (kolumna „odpowiada na kotle” poniżej), a zakresy/typy zgadzają się z modelem. Na prawdziwym kotle potwierdzone zapisem: testy wyjść (0x2259, 0x2283–0x2285, 0x2295, 0x2296, 0x216D…), tryb CWU/CO1 (0x2014/0x2064), włącznik 0x2005. Wartości odczytane z kotła mają dodatkową flagę 0x0100 (np. 256 = A, 257 = OFF, 258 = ON) — dekoder modułu maskuje dolny bajt, więc klienci widzą 0/1/2; zapis idzie ramką jak panel (`42 pid 01 val32`, wartość bez flagi, MEASURED w emulatorze).

## Tabela (37 PID-ów)

| PID | Etykieta (FW) | Typ/zakres w modelu | Kocioł odpowiada (stare repo) | Uwaga |
|---|---|---|---|---|
| 0x216B | Tryb cichy wymiennika | u8 0…1 | TAK |  |
| 0x3121 | Czas czyszczenia wymiennika [s] | u16 0…30 | TAK |  |
| 0x3122 | Interwał czyszcz. wymiennika [min] | u16 10…600 | TAK |  |
| 0x3750 | Tryb kominiarz | u8 0…1 | NIE | komenda „kominiarz”; kocioł nie odpowiada; ikona 173 bez presentera |
| 0x3123 | Aktywuj alarm wyczyść wymiennik | u8 0…1 | TAK |  |
| 0x3124 | Aktywuj alarm wyczyść palnik | u8 0…1 | TAK |  |
| 0x3701 | Minimalna temp. spalin [°C] | u16 70…120 | TAK |  |
| 0x3709 | Moc nominalna [kW] | u16 4…200 | TAK |  |
| 0x370E | Wstępna dawka paliwa [g] | u16 0…500 | TAK |  |
| 0x299F | Typ paliwa | u8 0…2 | TAK |  |
| 0x215A | F(30%) [m/s] | u16 5…500 | NIE | kocioł nie odpowiada — zapis zakończy się błędem/timeoutem (bezpieczne) |
| 0x215B | F(100%) [m/s] | u16 10…500 | NIE | kocioł nie odpowiada — zapis zakończy się błędem/timeoutem (bezpieczne) |
| 0x370C | Minimalny czas rozpalania [min] | u8 1…6 | TAK |  |
| 0x3010 | Ruch rusztu [kg] | u8 1…20 | TAK |  |
| 0x3012 | Ruch rusztu interwał [min] | u16 1…720 | TAK |  |
| 0x370D | Czas rozgrzewania zapalarki [s] | u16 0…300 | TAK |  |
| 0x370F | Podajnik palnika w wygaszaniu [s] | u16 0…180 | TAK |  |
| 0x2151 | Tryb cichy rusztu | u8 0…1 | TAK |  |
| 0x3702 | Nominalna temp. spalin [°C] | u16 90…240 | NIE | kocioł nie odpowiada — zapis zakończy się błędem/timeoutem (bezpieczne) |
| 0x3703 | Maksymalna temp. spalin [°C] | u16 180…280 | TAK |  |
| 0x300E | Minimalne obroty dmuchawy [*100] | u16 0…5 | TAK |  |
| 0x3000 | Modulacja dmuchawa (drewno) | u8 10…100 | TAK |  |
| 0x3006 | Rozżarzanie dmuchawa (drewno) | u8 1…100 | TAK |  |
| 0x3007 | Podtrzymanie dmuchawa (drewno) | u8 0…50 | TAK |  |
| 0x3005 | Rozpalanie dmuchawa (drewno) | u8 5…100 | TAK |  |
| 0x3705 | Moc dmuchawy podtrzymanie [%] | u8 10…100 | TAK |  |
| 0x3727 | Praca podajnika palnika [s] | u8 0…60 | TAK |  |
| 0x3748 | PP - dawka wstępna [s] | u8 1…8 | NIE | kocioł nie odpowiada — zapis zakończy się błędem/timeoutem (bezpieczne) |
| 0x3008 | Wtórne modulacja MIN [%] | u8 1…100 | TAK |  |
| 0x3009 | Wtórne modulacja MAX [%] | u8 1…100 | TAK |  |
| 0x3713 | Interwał przedmuchu modulacja [min] | u16 30…240 | NIE | kocioł nie odpowiada — zapis zakończy się błędem/timeoutem (bezpieczne) |
| 0x3714 | Czas przedmuchu modulacja [min] | u8 1…30 | TAK |  |
| 0x218A | Praca rusztu | u8 1…1 | NIE | kocioł nie odpowiada — zapis zakończy się błędem/timeoutem (bezpieczne) |
| 0x2064 | Program | u8 0…3 | TAK | okno trybu — zapis potwierdzony na kotle (stare repo) |
| 0x2014 | Program | u8 0…3 | TAK | okno trybu — zapis potwierdzony na kotle (stare repo) |
| 0x362B | Przepływomierz powietrza | u8 0…1 | NIE | kocioł nie odpowiada — zapis zakończy się błędem/timeoutem (bezpieczne) |
| 0x3707 | Typ czujnika spalin | u8 0…1 | TAK |  |
| 0x3617 | Liczba czyszczeń rusztu | u32 0…4294967295 | TAK |  |
| 0x362C | Liczba prób odblokowania rusztu | u16 0…65535 | NIE | kocioł nie odpowiada — zapis zakończy się błędem/timeoutem (bezpieczne) |

## Co nadal otwarte

- Czy któryś z 37 parametrów jest używany w ekranie niewidzianym w emulatorze (poziom 3 / kody specjalne / ekran serwisowy palnika).
- Skala jednostek (np. [m/s] ×0,1) — moduł odblokowanych PID-ów traktuje jako wartość surową (plain), nie przelicza.
- 0x0004 i 0x0005 (reset fabryczny) celowo bez zapisu.

## Pomiar na żywym kotle (2026-12-03, HA `teklapelletcanv2.probe` z polem `pids`, moduł 0.5.29, tylko odczyt)

| PID | Wynik |
|---|---|
| 0x3702 Nominalna temp. spalin | **odpowiada: 120** (= wartość domyślna z modelu) — stare repo mówiło „NIE”, **MEASURED: kocioł odpowiada** |
| 0x3713 Interwał przedmuchu modulacja | **odpowiada: 60** (= domyślna) — jw. |
| 0x215A, 0x215B, 0x3748, 0x218A, 0x3750, 0x362B, 0x362C | **brak odpowiedzi** (dwa kolejne zapytania po ~4 s) — zgodne ze starym repo; zapis zakończy się błędem/timeoutem |

Przy okazji: moduł 0.5.29 czyta już 0x2006 (=1, brak zakazu rozpalania → brak kłódki) i 0x3505 (=1, czujnik zewn. włączony).
