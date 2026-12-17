# 15 — Audyt spójności grafu v2 i eksportów

**Zakres:** walidacja modelu maszynowego, eksportów CSV, scheduler inventory i twierdzeń o dodatkowych callerach TX.  
**Podstawa:** stan gałęzi przed tym audytem `568325c961aaba10ec98b0134d1d4cfec23482f6`; firmware SHA-256 bez zmian.

## 1. Walidacja strukturalna grafu

Przed korektą model v2 miał:
- 88 węzłów;
- 133 relacje;
- 0 zduplikowanych ID węzłów;
- 0 relacji wskazujących na nieistniejące węzły;
- 0 zduplikowanych krawędzi o tym samym from/to/relation;
- każda relacja miała confidence, validation i evidence.

Po korekcie usuwającej nieudowodnione `boiler → nvm` model miał **87 węzłów i 132 relacje** (93 STRONG, 22 MEASURED, 3 INFERENCE, 14 OPEN; 110 STATIC, 20 EMULATED, 2 REAL_DEVICE). Następnie dodano crosswalk settings recovery oraz powiązane relacje; dlatego aktualny stan v2 opisany w `README.md` i eksportach wynosił **89 węzłów i 136 relacji** przed dodaniem licznika schedulera; bieżący stan po dodaniu licznika schedulera to **90 węzłów i 138 relacji**. Po potwierdzeniu konstruktora schedulowanego kotła oraz jego trzech subobiektów aktualny stan wynosi **90 węzłów i 142 relacje** (102 STRONG, 22 MEASURED, 1 INFERENCE, 17 OPEN; 120 STATIC, 20 EMULATED, 2 REAL_DEVICE). W obu etapach: 0 dangling edges i brak zduplikowanych ID/krawędzi.

Usunięto jedną relację, której opis sugerował potwierdzony kierunek funkcjonalny, mimo że była tylko hipotezą z planu: `boiler → nvm (PERSISTS_TO)`. Węzeł `nvm` opisywał PID-y lokalnego odzyskiwania ustawień 0x3722/0x3723, a nie backend flash providera. Nie ma dowodu, że kocioł jako obiekt zapisuje dane do tej procedury. Backend provider GET/SET → flash jest osobną, zamkniętą ścieżką PASS 84. Lokalne odzyskiwanie pozostaje osobnym węzłem `settings_recovery` z relacją OPEN do managera.

## 2. Kontrola eksportów

### edges_v2.csv

- 142 rekordy danych w aktualnym eksporcie (138 przed potwierdzeniem parent constructor kotła);
- 12 pól w nagłówku i w każdym rekordzie;
- eksport odtworzony z `functional_graph_v2.json`, z prawidłowym quotingiem CSV.

### scheduler_objects_v1.csv

Znaleziono **5 wierszy o 14 polach zamiast 13**. Przyczyną były przecinki w niecytowanych opisach pola `notes`. Taki CSV rozjeżdżał kolumnę `evidence` przy standardowym parserze CSV.

Naprawiono serializację 12 istniejących wierszy zgodnie z RFC 4180; po nowym śladzie konstruktora kotła dodano SCHED-013. Kontrola aktualna: 13 rekordów danych, 13 pól w każdym wierszu, bez utraty treści notatek i źródeł.

Pozostałe pliki scheduler inventory:
- `scheduler_base_ctor_xrefs.csv`: 54 rekordy danych, 15 pól w każdym;
- `scheduler_vtable_candidates.csv`: 69 rekordów danych, 17 pól w każdym;
- `scheduler_slot0_inventory.csv`: 51 unikalnych slot0 targetów.

## 3. Reconciliacja liczników schedulera

Aktualne dowody:
- 54 raw BL/B.W references do base constructor;
- 54 najmniejsze zakresy funkcji w `functions.csv`;
- 52 funkcje oznaczone executed=1, 2 executed=0;
- 69 kandydatów vptr/slot0;
- 67 wierszy kandydatów w funkcjach executed=1;
- 51 unikalnych slot0 targetów.

Nie jest to liczba obiektów. Nie wolno ponownie używać starszego sformułowania „54 callsites w 47 funkcjach”. Nadal nie znamy kompletnej liczby instancji ani nie potwierdziliśmy absolutnego this→RAM dla wszystkich klas. Szacunek ~227 pozostaje niezweryfikowany.

## 4. Dodatkowi callerzy FUN_08057224

PASS 125 klasyfikuje:
- `0x08056A1C` — BL do `FUN_08057224`;
- `0x08056A44` — B.W do `FUN_08057224`.

Dostępny eksport Ghidra `analiza/firmware/FW2213TK-ghidra/decompiled.c` pokazuje caller body `FUN_08056A04` dla pierwszego adresu. Funkcja tworzy uchwyt przez `FUN_080571A4(1,0,3)`, zapisuje go do `DAT_08056AF8`, po czym woła `FUN_08057224(handle,0,0,0)`. Nie ma w tym caller body konstrukcji rekordu CAN ani parametrów StdId/PID/command. Jest to use-case kolejki z pustym wskaźnikiem danych.

Dla `0x08056A44` brak odpowiadającego ciała funkcji w `functions.txt`/dekompilacji; B.W potwierdza transfer sterowania, ale nie semantykę payloadu.

Wniosek: dodatkowe callsite'y nie są producentami CAN potwierdzonymi dowodowo. Pozostają poza ścieżką publishera parametrów. Szczegóły dopisano do `13_TX_PUBLISHER_CONFLICT_RECONCILIATION.md`.

## 5. Korekty znaczników zakresu

- Mapa wyjść ma 22 pozycje testowe, ale tylko 20 z bezpośrednią różnicą ramki; 2 są baseline-only.
- Provider GET/SET → flash table jest STRONG/STATIC (PASS 84). OPEN pozostaje mapowanie PID/catalog/runtime key do flash record oraz procedura użytkownika 0x3722/0x3723.
- Relacja bufor → agregator kotła pozostaje INFERENCE; nie przeniesiono na nią dowodów kaskady.
- Normalny dispatcher/encoder → RPDO pozostaje OPEN, mimo że pompa ma potwierdzony virtual setter slot2.
- Konflikt publisher 0x0584/0x42 vs adapter gate 0x0604 pozostaje OPEN/CONFLICT do czasu trace PC/LR.

## 6. Wynik

Graf v2 i eksporty mają aktualnie **90 węzłów i 142 relacje** (102 STRONG, 22 MEASURED, 1 INFERENCE, 17 OPEN; 120 STATIC, 20 EMULATED, 2 REAL_DEVICE). Ręczna kontrola modelu potwierdza 0 dangling edges i brak zduplikowanych ID/krawędzi; `edges_v2.csv` ma 142 rekordy danych i 12 pól, a `scheduler_objects_v1.csv` ma 13 rekordów danych i 13 pól.

Podczas ponownego audytu wykryto rozjazd walidatora z aktualnym inwentarzem: `scheduler_objects_v1.csv` zawierał już SCHED-013 (13 rekordów), natomiast `analiza/tools/validate_functional_graph.py` nadal wymagał dokładnie 12. Poprawiono oczekiwaną liczbę w walidatorze do 13. README zsynchronizowano z liczbą 13 pozycji (12 STRONG/STATIC, 1 OPEN/STATIC). Zmiana usuwa fałszywy błąd CI wynikający z nieaktualnego limitu; uruchomienie workflow po commicie pozostaje końcowym potwierdzeniem wykonawczym.

Węzeł `scheduler_tick_counter` wiąże inkrementację w `FUN_080147C8` z bramką modulo 600 regulatora mocy. Outer caller i czasowa częstotliwość dispatchu nadal OPEN. Nie oznacza to ukończenia funkcjonalnego modelu. Największe otwarte ścieżki pozostają: pełna macierz caller→PID, automatyczne wyjścia RPDO, korelacja demand kaskady z SDO, lokalne save/restore, dokładny caller publikacji 0x0584 oraz pełna enumeracja instancji schedulera.
