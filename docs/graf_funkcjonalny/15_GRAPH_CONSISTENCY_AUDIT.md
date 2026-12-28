# 15 — Audyt spójności grafu v2 i eksportów

> **Uwaga o aktualności (2026-12-17):** ten dokument jest zapisem z chwili sporządzenia. Bieżące liczby, statusy luk i krawędzi: `docs/graf_funkcjonalny/STATUS.md` (generowany; obowiązuje w razie rozbieżności).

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


## 7. Addendum 2026-12-17 — reconciliation after runtime RAM snapshot

The earlier conclusion in §3 that the complete scheduler instance count was unknown and the ~227 estimate was unverified is superseded by the deterministic emulator snapshot committed with scheduler_instances_v2.csv and scheduler_classes_v2.csv.

Measured result for this single emulator configuration:
- 228 unique object pointers in the vector at 0x200246F0;
- 54 vptr classes and 51 unique slot0 targets;
- 125 known-role/class-labeled instances, 103 unassigned;
- reload=1 for all 228; countdown snapshot 227×1 and 1×208.

The snapshot vector is grounded in FUN_08014764/FUN_0801478C/FUN_080147C8: scheduler state 0x200246E8, vector base +8, begin/end fields 0x200246F4/0x200246F8. It is not inferred from constructor xref count.

Cross-check with static vtable candidates: 48 of the 54 measured vptrs intersect the 64 unique static candidate vptrs. Six measured vptrs are not in the static candidate table (0x0808B810, 0x0808B7A0, 0x080A440C, 0x080A1BB0, 0x080A1BC4, 0x08099488); 16 static candidate vptrs are not instantiated in this snapshot. Both sets remain analysis targets.

Runtime membership of the burner is now MEASURED/EMULATED (this 0x20020C4C, vptr 0x080A1BB0, slot0 0x08062B0C), superseding the earlier OPEN membership claim in audit §4. The constructor/registration path remains OPEN.

Four CO-class parents and their embedded pump/mixer children now reconcile exactly by absolute RAM address. The 8 generic pumps and 5 generic mixers are all accounted for by four CO-class parents, boiler, CWU and solar. This closes live composition for this snapshot but not output-channel assignment or the labels CO2–CO4.

The two largest unresolved vptr groups are 0x080A1CA0 (61 instances; slot0 0x0800DABA, not a named function in functions.txt) and 0x080A1BD8 (48 instances; slot0 FUN_0800EBC4, provider GET behavior visible but full class semantics not yet established). The graph remains incomplete; outer caller, class semantics, PID caller matrix, normal RPDO path and cascade-demand correlation remain open.


### 7.1. Slot0/vtable follow-up — provider-backed classes

A subsequent raw Thumb disassembly and constructor/vtable crosswalk resolves two of the largest groups:

- vptr 0x080A1CA0, 61 instances: constructor FUN_0800F150; provider pointer +0x10; selector +0x14; timed state/counter logic in slot0 0x0800DABA; provider write operations through virtual slots 1/2 (entries 0x0800F1A6/0x0800F184).
- vptr 0x080A1BD8, 48 instances: constructor FUN_0800EB68; provider pointer +0x20; selector +0x24; conversion mode +0x0E; status +0x1E; cached values +0x08/+0x0A; provider GET in tick 0x0800EBC4 and cached-value accessors in 0x0800EBA0/0x0800EBB2.
- vptr 0x080A1C78, one instance at 0x200111E0: constructor FUN_0800F1DC, tick 0x0800F224, callback every 10 scheduler ticks.
- vptr 0x080A1BC4, one instance at 0x2002110C: slot0 0x0800F3DC; vtable slots 5–7 share the provider-cache interface entries, but the primary class role is OPEN.

Correction: FUN_0800F1DC does **not** construct the 61-instance vptr 0x080A1CA0 group. That group is constructed by FUN_0800F150. FUN_0800F1DC sets vptr 0x080A1C78 and accounts for the separate single instance above.


### 7.2. Additional alarm/CAN runtime classes

The same RAM snapshot plus slot0/function metadata resolves three further class groups:

- vptr 0x0808B810: 7 alarm state/counter monitors; slot0 0x0800DE44, executed in emulator. Raw disassembly tracks state/counters around object+0x58, sets +0x0A and processes status codes 0x78–0x7F. Exact alarm IDs and subsystem ownership remain OPEN.
- vptr 0x0808B7A0: 9 CAN module watchdogs; slot0 0x0800E878. Existing PASS 64 evidence confirms watchdog counter +0x168 (u16), threshold 300 and offline flag +0x0A. Mapping each object to a concrete CAN node/module remains OPEN.
- vptr 0x080A1C00: 5 CAN input value trackers; constructor FUN_0800EFEC, tick 0x0800F06A, helper 0x08025704. Constructor stores two source pointers at +0x38/+0x3C; cached values are +0x08/+0x0C, with status bytes +0x16/+0x12 and gate +0x2C. Exact source-to-PID/channel mapping remains OPEN.

The runtime role crosswalk now labels 146/228 instances and 21/54 classes; 82 instances and 33 class groups remain without a known role label.



## 8. Re-audyt aktualnego grafu v2 — 2026-12-17

**Zakres:** stan gałęzi po aktualizacji grafu do rewizji 2; wyłącznie odczyt modelu, eksportów i inwentarzy. Nie zmieniano firmware, źródeł, narzędzi ani workflow.

### 8.1. Stan modelu i eksportów

Kontrola bieżących plików na gałęzi `ccr-be8a1bcb-5t76j0`:

| Artefakt / kontrola | Wynik |
|---|---:|
| `functional_graph_v2.json` — węzły | 106 |
| `functional_graph_v2.json` — relacje | 189 |
| Confidence | 97 STRONG / 77 MEASURED / 1 INFERENCE / 14 OPEN |
| Validation | 112 STATIC / 74 EMULATED / 3 REAL_DEVICE |
| Zduplikowane ID węzłów | 0 |
| Zduplikowane relacje (from/to/relation) | 0 |
| Krawędzie wskazujące na nieistniejące węzły | 0 |
| `edges_v2.csv` | 189 rekordów, 12 kolumn |
| `functional_graph_v2.mmd` | reprezentuje wszystkie 189 relacji |
| `scheduler_instances_v2.csv` | 228 rekordów, 10 kolumn |
| `scheduler_classes_v2.csv` | 54 rekordy, 7 kolumn |
| `scheduler_objects_v1.csv` | 13 rekordów, 13 kolumn |

Wszystkie powyższe liczniki zostały ponownie odczytane z plików repozytorium. Eksport CSV i diagram Mermaid są zgodne liczbowo z aktualnym modelem JSON.

### 8.2. Reconciliacja inwentarza schedulera

Migawka RAM emulatora potwierdza **228 unikalnych instancji, 54 klasy vptr i 54 unikalne runtime tick targets**. 146 instancji ma przypisaną rolę, 82 pozostają bez etykiety; role_hint jest wypełnione dla 21 z 54 klas. Osobny statyczny `scheduler_slot0_inventory.csv` zawiera 51 unikalnych kandydatów slot0.

To wynik jednej deterministycznej konfiguracji emulatora — nie maksymalna liczba obiektów dla wszystkich wariantów sprzętu. Nie wolno mieszać tej liczby z 54 statycznymi odwołaniami BL/B.W do konstruktora bazowego ani z 69 kandydatami zapisu vptr. Te zbiory opisują różne poziomy dowodu.

### 8.3. Korekta rejestru OPEN

W `functional_graph_v2.json` skorygowano nieaktualne lub powielone wpisy `known_gaps`:

1. **Scheduler:** usunięto historyczne sformułowanie, że szacunek ~227 jest niezweryfikowaną liczbą instancji. Zastąpiono je wynikiem pomiaru 228 obiektów dla jednej migawki oraz zachowano OPEN dla części ścieżek konstruktorów, etykiet semantycznych i outer callera.
2. **Publisher TX:** scalono powielone opisy. Aktualny stan statyczny: publisher → sink → adapter jest spójny; adapter dopuszcza StdId 0x0584 przy warunku `poller[+0x09]==0 && poller[+0x0A]==1`, a następnie używa uchwytu z globalnego slotu 0x200244EC. Nadal OPEN pozostaje przypisanie konkretnego zdarzenia z `publish_probe` do adaptera (brak PC/LR/R0 i wartości flag w chwili zdarzenia) oraz adres wewnętrznego obiektu kolejki RTOS.
3. **CO1:** doprecyzowano, że live członkostwo czterech obiektów klasy CO oraz absolutne adresy dzieci pompa/mieszacz są potwierdzone snapshotem. Nie zamknięto natomiast statycznego śladu pośredniego wywołania konstruktora CO1 i argumentu `this`; pomiar członkostwa nie zastępuje call-trace konstruktora.

Nie zmieniono krawędzi grafu — powyższe korekty dotyczą wyłącznie aktualności i precyzji rejestru luk. Nie podniesiono żadnego confidence.

### 8.4. Następny etap analizy

Priorytet pozostaje bez zmian:

1. odnaleźć konkretną implementację slotu 2 vtable kanału wyjściowego pompy;
2. znaleźć writer(y) przypisujące wskaźnik kanału do `pump+0x08` oraz odpowiednik dla mieszacza;
3. prześledzić od obiektu kanału do dispatchera, serializatora i bufora CAN TX;
4. dopiero po odtworzeniu normalnego call-chain przypisać automatyczne bity RPDO do pomp, kierunków mieszaczy, podajników i dmuchawy.

Testy PID wyjść pozostają dowodem wyłącznie dla ścieżki testowej. Nie są podstawą do zamknięcia automatycznej ścieżki wyjściowej.

**Zakres zapisu:** wyłącznie `docs/graf_funkcjonalny/functional_graph_v2.json` i niniejsza dokumentacja grafu. Brak zmian poza katalogiem `docs/graf_funkcjonalny/`.


## 9. Reconciliacja istniejącej dokumentacji i redukcja rejestru luk — 2026-12-17

Wykonano przegląd istniejących raportów grafu 02–16 oraz raportów podsystemów: palnik, CO, CWU, bufor, solar, kaskada, pompy/mieszacze, regulator mocy, temperatura zewnętrzna/sezon i wyjścia RPDO. Zakres był dokumentacyjny: bez ponownego uruchamiania analizy binarki, narzędzi ani eksperymentów.

Wynik zapisano w `17_EVIDENCE_CLOSURE_MATRIX_2026-12-17.md`. Macierz:
- oddziela fakty już zamknięte od ich jawnych granic dowodowych;
- zachowuje 16 rzeczywistych luk wraz z minimalnym dowodem potrzebnym do ich zamknięcia;
- przenosi poza `known_gaps` ograniczenie zakresu (graf CALLS 2242 funkcji ≠ graf semantyczny) oraz negatywną klasyfikację callerów `0x08066A1C` i `0x08066A44`;
- scala zduplikowane wpisy o setterze kanału pompy i settings recovery `0x3722/0x3723`.

### 9.1. Co zostało domknięte wyłącznie na podstawie istniejących źródeł

Provider GET/SET → flash table; logika obliczeń CO/CWU/bufora/solaru; agregator kotła i główne ścieżki palnika/regulatora; algorytm poziomowania kaskady; interfejs pompy do abstrakcyjnego kanału (virtual setter slot 2); okres przebiegu schedulera 0,1 s zmierzony na kotle; ring historii alarmów/presenter/ACK; osobny graf UI MenuTree/page/widget. Dla każdej pozycji macierz podaje dokładne pliki źródłowe i granicę tego zamknięcia.

### 9.2. Co pozostało OPEN

Po scaleniu i usunięciu wpisów niebędących lukami rejestr `known_gaps` zawiera 16 pozycji. Najważniejsza pozostaje normalna ścieżka automatycznego wyjścia: konkretna vtable kanału/slot 2 → dispatcher/encoder → RPDO. Mapa testowa 20/22 nie zastępuje tego call-chain. Pozostałe obszary to pełna macierz callerów PID, bufor→lista agregatora, korelacja demand kaskady z SDO, event-level attribution publikacji lokalnej, settings restore, kompletność katalogu PID, pełny katalog producerów alarmów, reset/profile, fuel-store monitor oraz nierozpoznane ścieżki konstruktorów/schedulera/providerów.

### 9.3. Wpływ na model

- Liczba węzłów i relacji pozostaje 106 / 189.
- Nie dodano ani nie usunięto krawędzi.
- Nie zmieniono confidence ani validation żadnej relacji.
- `known_gaps`: 21 → 16; zmiana dotyczy deduplikacji i przeniesienia scope/negative findings, nie ukrycia nierozstrzygniętych zależności.
- Eksporty `edges_v2.csv` i `functional_graph_v2.mmd` nie wymagają przebudowy, ponieważ lista relacji się nie zmieniła.

**Wniosek:** istniejąca dokumentacja została maksymalnie wykorzystana bez dopisywania relacji bez dowodu. Pełne zamknięcie pozostałych luk wymaga nowych śladów statycznych/emulatorowych lub ukierunkowanej analizy binarki.
