# 08 — Audyt inwentarza obiektów runtime i schedulera

**Stan:** częściowy audyt dowodowy; nie jest kompletnym spisem obiektów.
**Firmware:** `FW2213TK_kopia.bin`, SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`.
**Zakres:** tylko rejestracja do globalnego schedulera i obiekty, których cykl życia można powiązać z konkretnym konstruktorem, adresem RAM, vtable i metodą slot 0.

## 1. Wynik audytu

Na podstawie dostępnych, zapisanych śladów PASS 17 i PASS 76 można obecnie uznać za **bezpośrednio potwierdzone dwa konkretne obiekty zarejestrowane w globalnym schedulerze**:

1. parameter manager `0x20008D84`, slot 0 `FUN_08010FCE`;
2. obiekt RTC `0x20008D1C`, slot 0 `FUN_08062638`.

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

- Nie wykonano tu nowego eksperymentu emulacyjnego ani pomiaru na fizycznym kotle.
- Nie podano nowej liczby obiektów — byłoby to nieuzasadnione.
- Nie zmieniono firmware ani kodu aplikacji.
- Ten audyt nie zastępuje pełnego grafu funkcjonalnego; zamyka tylko definicję tego, co obecnie można uczciwie nazwać potwierdzonym obiektem schedulera.

## 7. Źródła wewnętrzne

- `analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-PASS-17-PARAMETER-MANAGER-SCHEDULER-CLOSURE-2026-11-22.md`
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-PASS-76-RTC-SCHEDULER-CLOSURE-2026-11-23.md`
- `docs/RE_PALNIK_Z_KODU_2026-12-16.md`
- `docs/RE_OBIEG_CO_Z_KODU_2026-12-16.md`
- `docs/RE_CWU_Z_KODU_2026-12-16.md`
- `docs/RE_BUFOR_Z_KODU_2026-12-16.md`
- `docs/RE_SOLAR_Z_KODU_2026-12-16.md`
