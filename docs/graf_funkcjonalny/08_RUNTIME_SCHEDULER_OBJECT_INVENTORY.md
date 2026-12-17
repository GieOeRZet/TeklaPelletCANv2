# 08 — Audyt inwentarza obiektów runtime i schedulera

**Stan:** częściowy audyt dowodowy; nie jest kompletnym spisem obiektów.
**Firmware:** `FW2213TK_kopia.bin`, SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`.
**Zakres:** tylko rejestracja do globalnego schedulera i obiekty, których cykl życia można powiązać z konkretnym konstruktorem, adresem RAM, vtable i metodą slot 0.

## 1. Wynik audytu

Na podstawie śladów PASS 17 i PASS 76 dwa obiekty mają **bezpośrednio potwierdzony statyczny łańcuch konstruktor bazowy → rejestracja → slot 0**: parameter manager `0x20008D84` i RTC `0x20008D1C`. Dodatkowo trzeci obiekt — CAN poller `0x2002466C` — ma teraz domknięty statyczny łańcuch konstruktor pochodny → base scheduler constructor → rejestracja, wraz z vtable i slot0. Bezpośredni scan binarki wykazał ponadto 54 odwołania BL/B.W do base scheduler constructor w 47 zakresach funkcji; to lista callsite'ów do klasyfikacji, nie liczba obiektów.

Nie ma obecnie podstaw, by publikować kompletną liczbę obiektów planisty jako 227. Ta liczba pozostaje wcześniejszym szacunkiem/zakresem pracy, a nie zweryfikowanym wynikiem enumeracji. Nie wolno wyprowadzać liczby instancji z liczby funkcji, klas, rekordów parametrów ani liczby obiektów widocznych w mapie RAM.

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

## 3. Rejestr potwierdzonych obiektów

| ID | RAM | Konstruktor | Vtable | Slot 0 / tick | Rejestracja | Dowód |
|---|---:|---:|---:|---:|---|---|
| SCHED-001 Parameter manager | `0x20008D84` | `0x0800DDC0` | `0x080A44F0` | `0x08010FCE` | przez base ctor `0x08014824` | PASS 17 |
| SCHED-002 RTC object | `0x20008D1C` | `0x0801044C` | `0x080A446C` | `0x08062638` | przez base ctor `0x08014824` | PASS 76 |
| SCHED-003 CAN poller | `0x2002466C` | `0x080103EC` | `0x080A4568` | `0x080629FC` | BL z `0x080103F6` do base ctor `0x08014824`, r1=30; base ctor rejestruje przez `0x0801478C` | PASS 08/09/43 + raw xref scan |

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
- PASS 43 opisuje schedulerowy układ pól `+0x04=1` (reload) i `+0x05=30` (initial countdown) oraz pierwszą emisję po ok. 3,3 s w emulacji. Jest to **MEASURED/EMULATED** evidence of scheduler participation, nie niezależny statyczny trace wszystkich wywołań konstruktora.
- **Konflikt źródeł:** RAW PACKET 7 opisuje `0x1E` jako scheduler period; PASS 43 rozdziela reload=1 i countdown=30. Dodatkowo PASS 43 podaje adresy `0x080247C8` i `0x08024832/2E`, które są adresami RUNTIME, mimo nagłówkowej deklaracji PROJECT. Po normalizacji RUNTIME→PROJECT odpowiadają `0x080147C8` i `0x08014832/2E`. Nie utożsamiam `0x1E` z reload bez ponownego odczytu instrukcji źródłowych.
- Bramka `object+0x10` jest włączana przez UI/access level; obecność CAN node/heartbeat nie aktywuje pollera. Brak `0x604` przy zamkniętej bramce nie oznacza, że slot0 nie jest schedulerowany.

**Status:** obiekt, vptr, slot0 i rola pollera — STRONG/STATIC; udział w schedulerze — MEASURED/EMULATED; dokładny constructor/base-ctor call-chain i semantyka pól `+4/+5` — częściowo OPEN.

### SCHED-003 — domknięcie base constructor i okresu

Surowy listing canonical BIN (RUNTIME addresses, PROJECT = RUNTIME − 0x10000):
- Pochodny konstruktor pollera: RUNTIME `0x080203EC` / PROJECT `0x080103EC`.
- Callsite: RUNTIME `0x080203F6` / PROJECT `0x080103F6`, BL do base constructor RUNTIME `0x08024824` / PROJECT `0x08014824`.
- Przed BL konstruktor ustawia `r1=30`; base constructor zapisuje `object+0x05 = 30` (initial countdown) oraz `object+0x04 = 1` (reload period), ustawia base vptr i rejestruje obiekt przez `0x0801478C`.
- Pochodny konstruktor ustawia vptr `0x080A4568`; slot0 = `0x080629FC`.
- **Korekta RAW PACKET 7:** `0x1E` jest wartością początkowego countdown, a nie okresem reload. PASS 43 rozdzielił te pola poprawnie; odczyt instrukcji base constructor potwierdza +4=1 i +5=30.
- Base constructor ma **54** surowe odwołania BL/B.W w canonical BIN do RUNTIME `0x08024824`, przypisane do **47** zakresów funkcji z `functions.csv`. Pełna lista callsite'ów: `scheduler_base_ctor_xrefs.csv`. To nie jest 54 obiektów: kilka funkcji ma wiele wywołań, a raw scan nie rozstrzyga jeszcze, które callsite'y są aktywnymi konstruktorami instancji.

### Dodatkowe klasy scheduler-derived zidentyfikowane przez vtable slot0

Raw scan 54 callsite'ów base ctor i vptr stores pozwala powiązać kolejne klasy z metodą slot0. Dla każdej poniższej pozycji potwierdzono callsite do base scheduler ctor oraz vptr store na bazie obiektu. Adresy callsite i funkcji podano jako PROJECT; vtable jest wskaźnikiem RUNTIME.

| Klasa/obiekt | RAM z analizy podsystemu | Callsite base ctor (PROJECT) | Vtable (RUNTIME) | Slot0 (PROJECT) | Status RAM |
|---|---:|---:|---:|---:|---|
| CO1 | `0x200208EC` | `0x080702EA` | `0x080A4460` | `0x0805E3C4` | instancja CO1 znana; dokładne this→RAM do potwierdzenia |
| CWU1 | `0x20022148` | `0x0800FDA6` | `0x080A44B4` | `0x08061D38` | instancja CWU1 znana; dokładne this→RAM do potwierdzenia |
| Bufor | `0x20022090` | `0x0800FE00` | `0x080A4418` | `0x080164F4` | instancja bufora znana; dokładne this→RAM do potwierdzenia |
| Solar | OPEN | `0x0800FD7E` | `0x080A4574` | `0x08063798` | klasa/tick potwierdzone; RAM OPEN |
| Sterownik pompy generycznej | OPEN | `0x080157A6` | `0x080A4508` | `0x0805967C` | klasa/tick potwierdzone; RAM OPEN |
| Sterownik mieszacza generycznego | OPEN | `0x080157C0` | `0x080A44CC` | `0x08059428` | klasa/tick potwierdzone; RAM OPEN |
| Regulator mocy PID | `0x20020FEC` | `0x080157E2` | `0x080A44FC` | `0x0805926C` | obiekt regulatora znany; dokładne this→RAM do potwierdzenia |
| Monitor paliwa | OPEN | `0x0800FE56` | `0x080A44A8` | `0x08054104` | klasa/tick potwierdzone; RAM OPEN |\n| Monitor zasobnika paliwa | OPEN | `0x0800DD32` | `0x080A43B8` | `0x0806423C` | klasa/tick potwierdzone; RAM i kanał wejściowy OPEN |

Dla monitora paliwa slot0 `0x08054104` działa co tick; co 10 wywołań wywołuje `0x08054162` (alarmy 50/51). Dla regulatora mocy slot0 `0x0805926C` odpowiada funkcji kroku PID. Dla CO/CWU/bufora/solaru/pompy/mieszacza slot0 pokrywa się z tickami opisanymi w odpowiednich dokumentach RE.

**Ograniczenie:** base ctor rejestruje obiekt, ale obecna tabela nie dowodzi jeszcze, że RAM pointer z backupu/RE jest dokładnie tym samym `this` przekazanym w danym callsite. Nie należy traktować nieznanego RAM jako braku obiektu; to brak pełnego startup pointer trace.


## 4. Obiekty funkcjonalne, których nie wolno jeszcze utożsamiać z rejestracją schedulerową

Poniższe obiekty i ticki są rozpoznane w analizie logiki, ale dokumentacja źródłowa zebrana w tym audycie nie pokazuje kompletnego łańcucha: konstruktor → base scheduler constructor → wpis na liście. Są więc **kandydatami do dalszego sprawdzenia**, a nie dodatkowymi potwierdzonymi wpisami:

| Obiekt | RAM | Tick/metoda znana z analizy | Czego brakuje |
|---|---:|---:|---|
| CO1 | `0x200208EC` | `0x0806E3C4` | konstruktor, vtable, dowód rejestracji |
| CWU1 | `0x20022148` | `0x08071D38` | konstruktor, vtable, dowód rejestracji |
| Bufor | `0x20022090` | `0x080264F4` | konstruktor, vtable, dowód rejestracji |
| Kocioł | `0x20020ED4` | `0x08068A68` | konstruktor, vtable, dowód rejestracji |
| Palnik | `0x20020C4C` | `0x08062B0C` | konstruktor, vtable, dowód rejestracji |
| Solar | nieustalony w tym rejestrze | `0x08073798` | instancja RAM, konstruktor, vtable, dowód rejestracji |

Nie oznacza to, że obiekty te nie są schedulerowane. Oznacza wyłącznie, że ich wpisu do listy schedulera nie wykazano jeszcze w przywołanych dowodach.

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
- `docs/graf_funkcjonalny/scheduler_vtable_candidates.csv` — 69 candidate vptr stores/slot0 pointers associated with those callsites; candidate classification, not a count of objects.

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
