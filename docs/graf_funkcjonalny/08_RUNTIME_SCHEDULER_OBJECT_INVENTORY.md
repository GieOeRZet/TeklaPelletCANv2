# 08 — Audyt inwentarza obiektów runtime i schedulera

**Stan:** częściowy audyt statyczny uzupełniony o pełny inwentarz 228 instancji z jednej migawki RAM emulatora; 21 z 54 klas ma już role_hint; 33 grupy nadal wymagają analizy semantycznej.
**Firmware:** `FW2213TK_kopia.bin`, SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`.
**Zakres:** tylko rejestracja do globalnego schedulera i obiekty, których cykl życia można powiązać z konkretnym konstruktorem, adresem RAM, vtable i metodą slot 0.

## 1. Wynik audytu

Trzy obiekty mają bezpośrednio potwierdzony statyczny łańcuch instancji RAM: parameter manager `0x20008D84`, RTC `0x20008D1C` i CAN poller `0x2002466C`. Niezależnie od tego migawka runtime potwierdza 228 członków wektora, w tym kocioł, palnik, cztery obiekty klasy CO, CWU1, bufor, solar, pompy, mieszacze, power PID i monitory paliwa. Dla części klas statyczny callsite konstruktora pozostaje OPEN, mimo że live członkostwo i adres `this` są MEASURED/EMULATED.

Wniosek o braku pełnej liczby obiektów jest historyczny i został superseded przez deterministyczną migawkę RAM emulatora (commit 6442e33a). W tej konkretnej konfiguracji po rozruchu wektor schedulera zawiera **228 unikalnych instancji i 54 klasy vptr**. To liczba zmierzona dla jednego stanu emulatora, nie maksymalna liczba obiektów możliwych we wszystkich konfiguracjach. Nie wyprowadzamy jej z liczby funkcji ani konstruktorów — wynika z enumeracji wskaźników w wektorze runtime.

## 2. Mechanizm schedulera — potwierdzony wspólny szkielet

| Element | Adres PROJECT | Rola | Status |
|---|---:|---|---|
| Global scheduler state | `0x200246E8` | lista obiektów | STRONG |
| Base scheduler constructor | `0x08014824` | inicjalizacja i rejestracja obiektu | STRONG |
| Registration | `0x0801478C` | dodanie obiektu do listy | STRONG |
| Scheduler loop | `0x080147C8` | iteracja, expiry, virtual slot 0 | STRONG |
| List count helper | `0x08017DCE` | liczba elementów | STRONG |
| List capacity/range helper | `0x08017DD8` | wolne miejsce / zakres | STRONG |
| List insert helper | `0x08017DE8` | wstawienie elementu | STRONG |

Pętla pobiera obiekt z listy, obsługuje licznik okresu w bazowej części obiektu, a po expiry wykonuje `object->vtable[0](object)`. Po wywołaniu przywraca licznik. Scheduler nie musi znać typu klasy konkretnego obiektu.

### Globalny licznik przebiegów i otwarty outer caller

`FUN_080147C8` kończy każdy przebieg inkrementacją `*DAT_08014820`. W canonical BIN literal pool pod PROJECT `0x08014820` zawiera wskaźnik RAM `0x200248DC`; odczyt Thumb LDR wewnątrz `FUN_080147C8` wskazuje na ten sam globalny licznik. Niezależny odczyt w `FUN_0805926C` (power PID; LDR pod `0x08059270`, literal `0x08059424`) używa RAM `0x200248DC` i zwraca bez kroku, gdy `counter % 600 != 0`. Zatem próg 600 oznacza 600 przebiegów globalnego schedulera, a nie potwierdzone 600 sekund.

Pełny skan canonical BIN pod kątem bezpośrednich instrukcji Thumb-2 `BL` i `B.W` kierujących do `0x080147C8` nie zwrócił żadnego trafienia. Nie znaleziono też bezpośredniego słowa wskaźnikowego `0x080147C9` w obrazie. To nie wyklucza wywołania przez mechanizm pośredni, callback/RTOS albo adres obliczany w runtime. **Outer caller i częstotliwość dispatchu pozostają OPEN**; nie przypisujemy okresu zegarowego na podstawie samego progu 600.

## 3. Rejestr potwierdzonych obiektów

| ID | RAM | Konstruktor | Vtable | Slot 0 / tick | Rejestracja | Dowód |
|---|---:|---:|---:|---:|---|---|
| SCHED-001 Parameter manager | `0x20008D84` | `0x0800DDC0` | `0x080A44F0` | `0x08010FCE` | przez base ctor `0x08014824` | PASS 17 |
| SCHED-002 RTC object | `0x20008D1C` | `0x0801044C` | `0x080A446C` | `0x08062638` | przez base ctor `0x08014824` | PASS 76 |
| SCHED-003 CAN poller | `0x2002466C` | `0x080103EC` | `0x080A4568` | `0x080629FC` | BL z `0x080103F6` do base ctor `0x08014824`, r1=30; base ctor rejestruje przez `0x0801478C` | PASS 08/09/43 + raw xref scan |
| SCHED-013 Boiler parent | `0x20020ED4` | `0x0800F288` | `0x080A440C` | `0x08058A68` (PROJECT; runtime `0x08068A68`) | startup BL `0x08000CA6`; base ctor callsite `0x0800F29C`, r1=30; live member MEASURED/EMULATED; direct constructor-argument trace OPEN | decompiled.c + raw vtable slot0 + RAM snapshot |

### SCHED-001 — parameter manager

Startup wywołuje konstruktor `0x0800DDC0` z:
- `r0 = 0x20008D84` — manager,
- `r1 = 0x20008D64` — provider,
- `r2 = 0x20008D60` — publication sink.

Konstruktor wywołuje `0x08014824`, a więc rejestruje manager w schedulerze. Vtable managera ma slot 0 prowadzący do `FUN_08010FCE`. Tożsamość provider i sink jest odrębna od managera.

**Ważne:** provider `0x20008D64` i sink `0x20008D60` nie są przez ten dowód kolejnymi obiektami schedulera. Nie należy ich dopisywać do inwentarza zarejestrowanych ticków.

### SCHED-002 — RTC

Startup tworzy obiekt `0x20008D1C` przez konstruktor `0x0801044C`. Konstruktor bazowy rejestruje obiekt przez `0x08014824`. Vtable obiektu wskazuje slot 0 `FUN_08062638`.

Metoda RTC sprawdza m.in. PID `0x372F` i ścieżkę synchronizacji czasu. Warunek `0x372F` należy do metody RTC, nie do globalnego schedulera.


### SCHED-003 — CAN parameter poller

- Obiekt RAM: `0x2002466C`.
- Konstruktor `0x080103EC` zapisuje vptr `0x080A4568`; potwierdzają to RAW PACKET 7 i PASS 08.
- Vtable slot 0 prowadzi do `0x080629FC`; metoda korzysta z runtime table `object+0x18 + counter*0x2C + 0x08` i wywołuje builder READ `0x08062AE4` (StdId `0x0604`, command `0x40`).
- PASS 09 zamyka pola obiektu: `+0x14 = 0x20008D60` (TX adapter object), `+0x18 = 0x20008D84` (runtime parameter table). To oddziela poller od adaptera TX.
- PASS 43 opisuje schedulerowy układ pól `+0x04=1` (reload) i `+0x05=30` (initial countdown); odczyt instrukcji base constructor potwierdza te wartości statycznie. Pierwsza emisja po ok. 3,3 s pozostaje osobnym wynikiem MEASURED/EMULATED.
- **Korekta RAW PACKET 7:** `0x1E` to początkowy countdown zapisany w `object+0x05`, nie okres reload. Base constructor ustawia `object+0x04=1` i `object+0x05=r1`; callsite pollera przekazuje `r1=30`.
- Bramka `object+0x10` jest włączana przez UI/access level; obecność CAN node/heartbeat nie aktywuje pollera. Brak `0x604` przy zamkniętej bramce nie oznacza, że slot0 nie jest schedulerowany.

**Status:** obiekt, vptr, slot0, callchain konstruktora bazowego, rejestracja i semantyka pól `+4/+5` — STRONG/STATIC. Bramka aktywacji pollera i pierwsza emisja po ~3,3 s — MEASURED/EMULATED.

### SCHED-003 — domknięcie base constructor i okresu

Surowy listing canonical BIN (RUNTIME addresses, PROJECT = RUNTIME − 0x10000):
- Pochodny konstruktor pollera: RUNTIME `0x080203EC` / PROJECT `0x080103EC`.
- Callsite: RUNTIME `0x080203F6` / PROJECT `0x080103F6`, BL do base constructor RUNTIME `0x08024824` / PROJECT `0x08014824`.
- Przed BL konstruktor ustawia `r1=30`; base constructor zapisuje `object+0x05 = 30` (initial countdown) oraz `object+0x04 = 1` (reload period), ustawia base vptr i rejestruje obiekt przez `0x0801478C`.
- Pochodny konstruktor ustawia vptr `0x080A4568`; slot0 = `0x080629FC`.
- **Korekta RAW PACKET 7:** `0x1E` jest wartością początkowego countdown, a nie okresem reload. PASS 43 rozdzielił te pola poprawnie; odczyt instrukcji base constructor potwierdza +4=1 i +5=30.
- Base constructor ma **54** surowe odwołania BL/B.W w canonical BIN do RUNTIME `0x08024824`, przypisane do **54 najmniejszych zakresów funkcji** z `functions.csv`; 52 mają `executed=1`, dwa `executed=0` (CO1 i NVM). Pełna lista callsite'ów: `scheduler_base_ctor_xrefs.csv`. Raw scan nie jest liczbą obiektów. Łącznie 69 vptr-store candidates daje 51 unikalnych slot0 targetów; 67 wierszy znajduje się w funkcjach executed=1, 2 w executed=0. Szczegółowa agregacja: `scheduler_slot0_inventory.csv`. Szczególnie 16 vptr candidates (13 vtables) współdzieli slot0 `0x08095B38`; jego semantyka pozostaje OPEN.

### Dodatkowe klasy scheduler-derived zidentyfikowane przez vtable slot0

Raw scan 54 callsite'ów base ctor i vptr stores pozwala powiązać kolejne klasy z metodą slot0. Dla każdej poniższej pozycji potwierdzono callsite do base scheduler ctor oraz vptr store na bazie obiektu. Adresy callsite i funkcji podano jako PROJECT; vtable jest wskaźnikiem RUNTIME.

| Klasa/obiekt | RAM z analizy podsystemu | Callsite base ctor (PROJECT) | Vtable (RUNTIME) | Slot0 (PROJECT) | Status rejestracji |
|---|---:|---:|---:|---:|---|
| CO class (4 instancje) | `0x200208EC`, `0x200209C4`, `0x20020A9C`, `0x20020B74` | `0x080702EA` | `0x080A4460` | `0x0805E3C4` | MEASURED/EMULATED: cztery live obiekty w wektorze; statyczny constructor callsite executed=0, ścieżka konstruktora OPEN; tylko pierwszy nazwany CO1 |
| CWU1 | `0x20022148` | `0x0800FDA6` | `0x080A44B4` | `0x08061D38` | MEASURED/EMULATED: live this w wektorze; constructor parent `0x0800FD98` executed=1 |
| Bufor | `0x20022090` | `0x0800FE00` | `0x080A4418` | `0x080164F4` | MEASURED/EMULATED: live this w wektorze; constructor parent `0x0800FDE8` executed=1 |
| Solar | `0x200221E0` | `0x0800FD7E` | `0x080A4574` | `0x08063798` | MEASURED/EMULATED: live this w wektorze; constructor parent `0x0800FD78` executed=1 |
| Sterownik pompy generycznej | 8 instancji w RAM snapshot | `0x080157A6` | `0x080A4508` | `0x0805967C` | MEASURED/EMULATED: 8 live this pointers; wszystkie dopasowane do rodziców CO/kocioł/CWU/solar |
| Sterownik mieszacza generycznego | 5 instancji w RAM snapshot | `0x080157C0` | `0x080A44CC` | `0x08059428` | MEASURED/EMULATED: 5 live this pointers; cztery CO i jeden kocioł |
| Regulator mocy PID | `0x20020FEC` | `0x080157E2` | `0x080A44FC` | `0x0805926C` | MEASURED/EMULATED: live this w wektorze; constructor `0x080157D8` executed=1 |
| Monitor paliwa | `0x20022300` | `0x0800FE56` | `0x080A44A8` | `0x08054104` | MEASURED/EMULATED: live this w wektorze; constructor parent `0x0800FE50` executed=1 |
| Monitor zasobnika paliwa | `0x20022238` | `0x0800DD32` | `0x080A43B8` | `0x0806423C` | MEASURED/EMULATED: live this w wektorze; przypisanie kanału wejściowego nadal OPEN |

Dla monitora paliwa slot0 `0x08054104` odpowiada analizie alarmów 50/51; jego constructor function jest oznaczona `executed=1`. Dla regulatora mocy slot0 `0x0805926C` odpowiada funkcji kroku PID, a constructor function również ma `executed=1`. Wszystkie statyczne pozycje w tabeli poza klasą CO mają executed=1. Migawka runtime dostarcza live this dla 13 statycznych pozycji/klas, ale bezpośredni argument this w części callsite'ów konstruktorów pozostaje OPEN.

**Korekta SCHED-010:** konstruktor pochodny regulatora mocy to `FUN_080157D8` (PROJECT; RUNTIME `0x080257D8`), nie `0x08014850`. Dekompilacja `FUN_080157D8` bezpośrednio wywołuje `FUN_08014824(param_1, 30)`, po czym ustawia vptr `0x080A44FC`; raw candidate row wskazuje callsite base ctor `0x080157E2`. Pola bazowe: reload `+0x04=1`, initial countdown `+0x05=30`. Tożsamość `this` z RAM `0x20020FEC` pozostaje OPEN.

**Ograniczenie:** migawka potwierdza live wskaźnik this w wektorze i zgodność vptr/slot0, ale nie zawsze dowodzi, który dokładnie callsite przekazał ten adres do konstruktora. Nie należy traktować nieznanego RAM w statycznej tabeli jako braku obiektu.




### Embedded pump instances in CWU1 and solar

The active constructor bodies provide exact relative placement for generic pump subobjects:

- Solar constructor runtime `0x0801FD78` (PROJECT `0x0800FD78`) constructs a generic pump at `this+0x24` via callsite PROJECT `0x0800FD8A`.
- CWU1 constructor runtime `0x0801FD98` (PROJECT `0x0800FD98`) constructs two generic pumps at `this+0x24` and `this+0x3C`, via callsites PROJECT `0x0800FDB2` and `0x0800FDBA`.
- Each child calls the generic pump constructor (runtime `0x080257A0`, PROJECT `0x080157A0`), which sets vtable `0x080A4508`; slot0 is runtime `0x0806967D` / PROJECT `0x0805967C`.

This confirms the **relative object composition**. The later RAM snapshot now maps four CO parents and all corresponding pump/mixer children to exact absolute addresses. It still does not identify which concrete channel pointer is later stored in each pump object's `+0x08` field.

### Korekta konstruktorów generycznych pompy i mieszacza — granica inicjalizacji kanału (2026-12-17)

Dekompilacja `analiza/firmware/FW2213TK-ghidra/decompiled.c` potwierdza dokładne efekty dwóch konstruktorów:

- `FUN_080157A0` (PROJECT): wywołuje `FUN_08014824(param_1, 0x1e)`, zapisuje vptr do `*param_1` i zwraca `param_1`. Nie zapisuje pola `param_1+0x08`. Wobec tego konstruktor generyczny pompy **nie ustala kanału wyjściowego**. Wskaźnik pompy `+0x08` musi być ustawiany przez kod nadrzędny albo późniejszą konfigurację; writer pozostaje OPEN.

- `FUN_080157B8` (PROJECT): wywołuje `FUN_08014824(param_1, 0x1e)`, zapisuje vptr oraz `param_1[7] = param_2`, czyli pole `+0x1C` obiektu mieszacza. W konstruktorze CO1 argument `param_2` pochodzi z `parent this+0x2A` i jest wskaźnikiem pomiarowym. To **nie jest** inicjalizacja kanału wyjściowego. Nie ma podstaw, by utożsamiać mieszacz `+0x1C` z polem kanału.

Wniosek do grafu: zachowuję istniejącą krawędź pompa → abstrakcyjny kanał i jej STRONG dla wywołania wirtualnego settera, ale przypisanie konkretnego kanału do `pump+0x08` pozostaje OPEN. Nie dodaję krawędzi do konkretnego kanału ani do RPDO. Dla mieszacza pole `+0x1C` jest klasyfikowane jako przekazany wskaźnik pomiarowy, a nie kanał.

**Dowód:** ciała `FUN_080157A0` i `FUN_080157B8` w `decompiled.c`; kompozycja CO1 i callsite'y pozostają opisane wyżej w tym dokumencie.

### Boiler — potwierdzenie konstruktora schedulowanego i kompozycji subobiektów

- Konstruktor parent: PROJECT `0x0800F288` (`FUN_0800F288`); bezpośredni caller ze startupu: PROJECT `0x08000CA6`.
- Konstruktor wywołuje `FUN_08014824(param_1, 0x1e)`; raw BL callsite: PROJECT `0x0800F29C`. Base ctor rejestruje obiekt w globalnym schedulerze.
- Końcowy vptr parenta pochodzi z literal `DAT_0800F30C = 0x080A440C`. Vtable slot0 zawiera Thumb pointer `0x08068A69`, czyli entry `0x08068A68` — tick kotła.
- Ten zgodny zestaw: startup caller → parent constructor → base scheduler ctor → vptr slot0 → boiler tick, potwierdza klasę schedulowaną kotła.
- Parent tworzy subobiekty: pump `this+0xD0` przez `FUN_080157A0` (callsite `0x0800F2BE`), mixer `this+0xE8` przez `FUN_080157B8` (callsite `0x0800F2CA`) i power PID `this+0x118` przez `FUN_080157D8` (callsite `0x0800F2DC`).
- **Granica dowodu:** parent `this` nie został jeszcze jednoznacznie przypisany do RAM `0x20020ED4`. Względne offsety subobiektów i ich typy są STRONG/STATIC; absolutne RAM parenta pozostaje OPEN. `0x20020ED4` jest adresem obiektu kotła z analizy podsystemu, nie potwierdzonym jeszcze argumentem `this` konstruktora. Gwiazdka w kolumnie RAM oznacza właśnie to niezamknięte mapowanie.


## 4. Obiekty z nierozstrzygniętą ścieżką tworzenia/rejestracji

Poniższy obiekt ma rozpoznany tick i potwierdzone członkostwo w wektorze schedulera w migawce, ale nie odtworzono dokładnej ścieżki konstruktora lub rejestracji. Nie należy mylić braku callsite'u z brakiem członkostwa:

| Obiekt | RAM | Tick/metoda | Stan |
|---|---:|---:|---|

| Palnik | `0x20020C4C` | `0x08062B0C` | MEASURED/EMULATED — obiekt znajduje się w wektorze schedulera w migawce; konstruktor/ścieżka rejestracji nadal OPEN |

CO1 jest ujęty w tabeli klas z §3: statyczny constructor callsite ma executed=0 i dead=przechodnio, więc sama ścieżka konstruktora pozostaje OPEN. Późniejsza migawka runtime zmienia jednak wniosek o członkostwie: cztery obiekty z vptr 0x080A4460 i slot0 0x0805E3C4 znajdują się w wektorze schedulera. Pierwszy jest mapowany jako CO1; trzech pozostałych nie nazywamy automatycznie CO2–CO4.

## 5. Następna procedura enumeracji — bez zgadywania

Dla każdego kandydata należy zebrać ten sam zestaw dowodów:

1. znaleźć wszystkie bezpośrednie i pośrednie odwołania do funkcji `0x08014824` oraz wariantów konstruktorów bazowych;
2. odtworzyć argument `this` w każdym call-site (nie tylko literalne adresy RAM);
3. powiązać `this` z inicjalizacją vptr i konkretnym konstruktorem klasy pochodnej;
4. prześledzić wpis obiektu do listy pod `0x200246E8` i potwierdzić jego obecność po startupie;
5. odczytać slot 0 vtable i ustalić granice funkcji po korekcji Thumb;
6. odzyskać okres z pól bazowego obiektu oraz potwierdzić, czy pole jest stałe czy zmieniane w runtime;
7. odróżnić obiekty singleton, instancje konfiguracyjne i elementy list dynamicznych;
8. sprawdzić, czy jeden konstruktor tworzy tablicę wielu instancji — liczyć instancje, a nie tylko call-site.

Wynik ma być zapisany jako tabela maszynowa CSV/JSON z polami: `object_id, ram, ctor, ctor_callsite, base_ctor, vptr, slot0, period_field, period_value, registration_evidence, confidence, validation`. Brakujące wartości muszą pozostać puste/OPEN.

## 6. Ograniczenia i decyzje

- W tym przebiegu wykonano statyczny raw Thumb xref scan canonical BIN oraz odczyt instrukcji konstruktora pollera/base scheduler constructor. Nie wykonano nowego eksperymentu emulacyjnego ani pomiaru na fizycznym kotle.
- Nie podano całkowitej liczby obiektów schedulera — enumeracja nadal jest niekompletna.
- Nie zmieniono firmware ani kodu aplikacji.
- Ten audyt nie zastępuje pełnego grafu funkcjonalnego; zamyka tylko definicję tego, co obecnie można uczciwie nazwać potwierdzonym obiektem schedulera.

## 7. Źródła wewnętrzne

- `docs/graf_funkcjonalny/scheduler_base_ctor_xrefs.csv` — 54 raw BL/B.W references to the scheduler base constructor, with containing function ranges.
- `docs/graf_funkcjonalny/scheduler_vtable_candidates.csv` — 69 candidate vptr stores/slot0 pointers associated with those callsites; 67 są w funkcjach executed=1; to nie jest liczba obiektów.
- `docs/graf_funkcjonalny/scheduler_slot0_inventory.csv` — 51 unikalnych slot0 targetów, agregacja po vtable/callsite i statusie wykonania.
- `docs/graf_funkcjonalny/scheduler_objects_v1.csv` — 12 pozycji: 11 STRONG/STATIC i 1 OPEN/STATIC.

- `analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-PASS-17-PARAMETER-MANAGER-SCHEDULER-CLOSURE-2026-11-22.md`
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-PASS-76-RTC-SCHEDULER-CLOSURE-2026-11-23.md`
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-10-PASS-08-CAN-OBJECT-GRAPH-2026-11-22.md`
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-PASS-09-OPEN1-RUNTIME-CLOSURE-2026-11-22.md`
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-PASS-43-CAN-BOOT-TRAFFIC-NODE-TABLE-2026-11-23.md`
- `analiza/analiza_archiwum/FW2213TK-2026-11-21/RAW_PACKET7_OPEN1_P4.txt`
- `docs/RE_PALNIK_Z_KODU_2026-12-16.md`
- `docs/RE_OBIEG_CO_Z_KODU_2026-12-16.md`
- `docs/RE_CWU_Z_KODU_2026-12-16.md`
- `docs/RE_BUFOR_Z_KODU_2026-12-16.md`
- `docs/RE_SOLAR_Z_KODU_2026-12-16.md`


### CO1 constructor composition refinement

CO1's scheduler vtable is `0x080A4460`, slot0 RUNTIME `0x0806E3C4` (PROJECT `0x0805E3C4`). Constructor code begins at RUNTIME `0x080802DC` (PROJECT `0x080702DC`) as a separate 72-byte function (`functions.json`: `executed_in_emulator=false`); it is referenced indirectly by a literal at `0x080119BC` inside function `0x08010E34`. **Erratum 2026-12-17:** the earlier "cluster `0x080702CC`, executed" statement matched a different function because PROJECT addresses were looked up in the RUNTIME-based `functions.json`. It calls base scheduler constructor `0x08014824` with `r1=30`, sets the CO1 vptr, then constructs:

- generic pump at `this+0x30` (RUNTIME callsite `0x080802F6`, constructor `0x080257A0`);
- generic mixer at `this+0x48` (RUNTIME callsite `0x08080302`, constructor `0x080257B8`), passing `this+0x2A` as its second argument.

Both generic child constructors call base scheduler constructor with interval argument 30; base fields are reload=1 and initial countdown=30. The RAM snapshot now confirms four live objects of the CO class at 0x200208EC, 0x200209C4, 0x20020A9C and 0x20020B74, plus their absolute pump/mixer children. The static CO1 constructor cluster still has no direct BL xref to its entry and its constructor argument trace remains OPEN; SCHED-004 is no longer OPEN for runtime membership or absolute child RAM.


## 7. Reconciliacja z pełną migawką RAM schedulera (2026-12-17)

### 7.1. Skąd pochodzi liczba 228

Pliki:
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/graf/ram_after_boot.bin.gz` — deterministyczny zrzut 256 KB RAM emulatora.
- `analiza/tools/fwgraph_snapshot.py` — rozruch 700 tików, następnie 8 rund heartbeat BIG 0x56/0x57 z wait(500 ms), zapis gzip z mtime=0.
- `analiza/tools/fwgraph_inventory.py` — enumeracja wskaźników z wektora schedulera.
- `scheduler_instances_v2.csv` — 228 rekordów instancji.
- `scheduler_classes_v2.csv` — 54 rekordy klas vptr.

Adresy struktury zostały uzgodnione z kodem:
- scheduler state: 0x200246E8;
- vector base: state + 8 = 0x200246F0;
- begin: vector + 4 = 0x200246F4;
- end: vector + 8 = 0x200246F8.
  
`FUN_08014764` inicjalizuje wektor pod state+8; `FUN_0801478C` dopisuje obiekt przez pole +8 i aktualizuje end; `FUN_080147C8` iteruje od begin do end i wywołuje slot0 po wygaśnięciu countdown. Enumeracja używa więc tej samej struktury, którą wykorzystuje kod schedulera.

### 7.2. Wynik migawki

| Miara | Wynik |
|---|---:|
| Unikalne wskaźniki this w wektorze | 228 |
| Klasy vptr | 54 |
| Unikalne cele slot0 | 51 |
| Instancje z przypisaną rolą/klasą | 146 |
| Instancje bez przypisanej roli | 82 |
| Klasy bez role_hint | 33 |
| reload = 1 | 228 |
| countdown snapshot = 1 | 227 |
| countdown snapshot = 208 | 1 |

Wartość countdown jest chwilowym stanem migawki, nie okresem zadania. Okres przebiegu schedulera 0,1 s pochodzi z osobnego pomiaru na prawdziwym kotle; outer caller `FUN_080147C8` nadal nie jest rozpoznany.

### 7.3. Reconciliacja klas z analizą statyczną

- 54 klasy vptr z migawki;
- 64 unikalne vptr w 69 wierszach statycznego `scheduler_vtable_candidates.csv`;
- 48 vptr występuje w obu zbiorach;
- 6 vptr obecnych w migawce nie występuje w statycznym skanie kandydatów: `0x0808B810`, `0x0808B7A0`, `0x080A440C`, `0x080A1BB0`, `0x080A1BC4`, `0x08099488`;
- 16 statycznych kandydatów nie występuje w tej migawce.

To nie jest automatycznie błąd: statyczny skan kandydatów i pojedynczy runtime snapshot mają różne zakresy. Sześć brakujących vptr wymaga odtworzenia ścieżek tworzenia/rejestracji; szesnaście nieobserwowanych kandydatów może być warunkowych lub nieaktywnych w tej konfiguracji.

### 7.4. Potwierdzone członkostwo i kompozycja obiektów

**Palnik:** this=0x20020C4C, vptr=0x080A1BB0, slot0=0x08062B0C. Palnik jest członkiem wektora w tej migawce. To supersedes wcześniejszy wniosek „scheduler registration niepotwierdzona”; nadal OPEN pozostaje dokładny konstruktor lub ścieżka, która dodała go do listy.

**Kocioł:** this=0x20020ED4, vptr=0x080A440C, slot0=0x08068A68. Zgodne z klasą kotła i kompozycją konstruktora FUN_0800F288. Migawka potwierdza live RAM pointer; nie jest to to samo co bezpośredni trace argumentu this w callsite konstruktora.

**Klasa CO:** cztery instancje:
- 0x200208EC — znana jako CO1;
- 0x200209C4;
- 0x20020A9C;
- 0x20020B74.

Każda ma vptr 0x080A4460 i slot0 0x0805E3C4. Dla każdej instancji:
- pump = parent + 0x30 — wszystkie cztery adresy występują jako vptr 0x080A4508;
- mixer = parent + 0x48 — wszystkie cztery adresy występują jako vptr 0x080A44CC.

Pozostałe obiekty potomne domykają pełną liczność:
- boiler 0x20020ED4: pump +0xD0, mixer +0xE8, power PID +0x118;
- CWU 0x20022148: dwie pompy +0x24 i +0x3C;
- solar 0x200221E0: pompa +0x24.

Wynik: dokładnie 8/8 instancji generic pump i 5/5 instancji generic mixer ma adresy zgodne z kompozycją rodziców. To potwierdza adresy obiektów potomnych w snapshotcie. Nie potwierdza jeszcze przypisania konkretnych kanałów wyjściowych ani nazw CO2–CO4.

### 7.5. Dwa największe skupiska nierozpoznanych klas

- **vptr 0x080A1CA0 — 61 instancji, slot0 0x0800DABA.** Konstruktor FUN_0800F150 wywołuje base scheduler ctor z r1=1, ustawia finalny vptr 0x080A1CA0, zapisuje provider pointer pod +0x10 i selector byte pod +0x14. Tick utrzymuje state +0x08, previous state +0x09, counter +0x0C i threshold +0x0E; wartość bazową czyta z +0x06, zapisuje wynik pod +0x0A, po czym wywołuje slot2. Slot1 (entry 0x0800F1A6) i slot2 (0x0800F184) wywołują metody providera przez vtable offsets +0x20/+0x1C oraz +0x18/+0x24. Klasyfikacja: **provider-backed timed state/value writer**. Konstruktor przechowuje provider pointer, ale jego konkretna wartość RAM nie została jeszcze odczytana z 61 instancji; nie zakładamy automatycznie, że jest to singleton 0x20008D64. Konkretne PID/selector nadal wymagają crosswalku.
- **vptr 0x080A1BD8 — 48 instancji, slot0 0x0800EBC4.** Konstruktor FUN_0800EB68 wywołuje base scheduler ctor z r1=30, ustawia provider pointer +0x20, selector byte +0x24, conversion mode +0x0E i initial status +0x1E. Tick pobiera status i wartość przez provider vtable offsets +0x08/+0x0C, konwertuje wartość według trybu +0x0E i zapisuje cache pod +0x08 (oraz dodatkową skalowaną wartość +0x0A w trybie 3); slot1 0x0800EBA0 czyta cache +0x08, a slot2 0x0800EBB2 cache +0x0C. Klasyfikacja: **provider-backed parameter sampler/cache**. Konstruktor i układ pól są STRONG/STATIC; konkretna wartość provider pointer i mapowanie 48 selectorów do PID pozostają OPEN.
- **vptr 0x080A1C78 — 1 instancja, this=0x200111E0, slot0 0x0800F224.** Konstruktor FUN_0800F1DC wywołuje base ctor z r1=1; przechowuje callback/provider object pod +0x14, identyfikator/argument pod +0x10 i bufor od +0x21. Tick inkrementuje licznik +0x1C i co 10 wywołań dispatchuje callback przez slot0 obiektu +0x14, przekazując adres +0x1E. Klasyfikacja: **periodic callback dispatcher**; to osobna klasa, nie konstruktor grupy 61.
- **vptr 0x080A1C00 — 5 instancji, slot0 0x0800F06A.** Konstruktor FUN_0800EFEC ustawia vptr, zachowuje dwa wskaźniki źródeł pod +0x38/+0x3C oraz wartości początkowe pod +0x08/+0x1A. Tick aktualizuje status i licznik, a helper 0x08025704 utrzymuje wartość/średnią w polach +0x10/+0x14/+0x0C. Vtable slot1/slot2 (0x0800F042/0x0800F056) udostępniają cache +0x08/+0x0C ze statusami +0x16/+0x12; wspólny gate statusu jest pod +0x2C. Klasyfikacja: **CAN input value tracker**; konkretne znaczenie dwóch źródeł i pięciu instancji pozostaje OPEN.
- **vptr 0x0808B7A0 — 9 instancji, slot0 0x0800E878.** Klasa watchdog modułów CAN. Licznik [this+0x168] (u16) osiąga próg 300 i cyklicznie się resetuje; [this+0x0A]=1 oznacza moduł offline. Tick jest WYJAŚNIONY i wykonany w emulatorze; mapowanie 9 obiektów na konkretne węzły/moduły nadal wymaga crosswalku.
- **vptr 0x0808B810 — 7 instancji, slot0 0x0800DE44.** Klasa alarm/state monitor. Tick obsługuje liczniki i statusy w obszarze obiektu +0x58, ustawia flagę +0x0A i rozpoznaje kody 0x78–0x7F; funkcja jest sklasyfikowana w subsystemie alarmy i wykonana w emulatorze. Konkretne alarm IDs i przypisanie do podsystemów pozostają OPEN.
- **vptr 0x080A1BC4 — 1 instancja, this=0x2002110C, slot0 0x0800F3DC.** Vtable zawiera w slotach 5–7 wspólne entry 0x0800EBC4/0x0800EBA0/0x0800EBB2, co wskazuje na współdzielony interfejs parameter-cache. Slot0 realizuje odrębną logikę sterownika; nazwa klasy i jej pełna kompozycja pozostają OPEN.

Pozostałe klasy również wymagają analizy slot0 i pól obiektu; liczba klas nie jest równoznaczna z liczbą rozpoznanych podsystemów.

### 7.6. Eksport pól semantycznych i crosswalk runtime

Generator analiza/tools/fwgraph_inventory.py został rozszerzony o eksport scheduler_semantic_fields_v2.csv. Plik powstaje z tej samej migawki RAM i ma jeden wiersz na każdą z 228 instancji; dla sześciu rozpoznanych klas zapisuje pola właściwe dla ich layoutu:

- provider_state_writer (61): provider pointer +0x10, selector +0x14, state/previous/default/applied/counter/threshold;
- provider_parameter_cache (48): provider pointer +0x20, selector +0x24, conversion mode, status i cache;
- periodic_callback_dispatcher (1): callback pointer, callback id, licznik, argument i bufor;
- alarm_state_monitor (7): flagi i liczniki stanu;
- can_module_watchdog (9): watchdog counter +0x168 i offline flag +0x0A;
- can_input_value_tracker (5): wskaźniki źródeł +0x38/+0x3C oraz surowe pola istotne dla dwóch wartości i statusów.

Wartości provider pointer i selector nie są interpretowane jako PID, dopóki nie zostaną skrzyżowane z katalogiem parametrów/runtime table. Eksport celowo zachowuje wartości surowe i offsety, aby nie nadawać im przedwcześnie semantyki.

CI generuje i commit-uje trzy CSV inventory oraz MAPA_REPO przy push/workflow_dispatch; walidator sprawdza 228 wierszy, zgodność this/vptr/known_role i oczekiwane liczności sześciu profili. Pull request wykonuje kontrolę deterministyczności bez zapisu.

### 7.7. Granice dowodowe

- MEASURED/EMULATED oznacza obecność obiektu w jednym wektorze RAM emulatora; nie jest pomiarem na prawdziwym kotle.
- Snapshot nie dowodzi, że każda konfiguracja kotła tworzy identyczny zestaw instancji.
- Membership w schedulerze nie identyfikuje automatycznie konkretnego callsite konstruktora.
- 51 unikalnych slot0 targetów nie oznacza 51 rozpoznanych funkcji; część entry nie ma funkcji w Ghidra export.
- Outer caller, semantyka 33 grup bez role_hint, mapowanie selector-to-PID oraz mapowanie wyjść pozostają OPEN.
