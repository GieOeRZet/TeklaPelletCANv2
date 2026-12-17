# Graf funkcjonalny — przebieg 2: parameter manager, scheduler i granica CAN TX

**Baza:** firmware `FW2213TK_kopia.bin`, SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`.  
**Źródła pierwotne:** `AUTONOMOUS-PASS-17-PARAMETER-MANAGER-SCHEDULER-CLOSURE-2026-11-22.md`, `AUTONOMOUS-PASS-18-PROVIDER-VTABLE-GET-CLOSURE-2026-11-22.md`, `AUTONOMOUS-10-PASS-08-CAN-OBJECT-GRAPH-2026-11-22.md`.  
**Status:** rekonstrukcja architektury statycznej; brak pełnego trace'u wszystkich wywołań runtime.

## 1. Potwierdzony łańcuch parameter managera

Konstruktor PROJECT `0x0800DDC0` dostaje argumenty:
- `this = 0x20008D84` — parameter manager;
- `provider = 0x20008D64`;
- `publication_sink = 0x20008D60`.

Wykonuje bazowy konstruktor scheduler `0x08014824`, instaluje vptr managera `0x080A44F0`, zapisuje provider pod `this+0x7178` i sink pod `this+0x7180`.

Startup `0x080001AC` wywołuje konstruktor managera z powyższymi obiektami. Scheduler rejestruje obiekt przez `0x0801478C` w managerze `0x200246E8`; pętla scheduler `0x080147C8` iteruje zarejestrowane obiekty i wywołuje virtual slot 0 po upływie interwału.

Vtable managera `0x080A44F0`, slot 0 → `0x08010FCE`. Funkcja ta prowadzi do obsługi wartości i publikacji (m.in. `0x08011368`, `0x0801117C` według PASS 17). To potwierdza architektoniczną drogę scheduler → manager → obsługa parametrów, ale niezależny trace pojedynczego expiry/ticka pozostaje dodatkową walidacją.

## 2. Provider: obiekt znany, implementacje GET/SET nadal OPEN

Obiekt provider `0x20008D64` jest konstruowany przez `0x0800DB08`; konstruktor zapisuje vptr `0x080A31F0`. Funkcja `0x0801143C` wykonuje pośrednie wywołanie przez interfejs providera.

**Ważna korekta źródeł:** PASS 18 jawnie wycofuje wcześniejsze przypisanie slotów vtable providera do `0x0801DB31` i `0x0801DB79`. RAW pod `0x0A31F0` zawiera bajty `0xFF`, a wskazane targety nie są potwierdzonymi wejściami funkcji w obrazie. Mogą być materializowane runtime, ale nie ma na to w tym dowodzie wystarczającego potwierdzenia.

Wniosek:
- provider object i jego vptr: STRONG/HARD;
- konkretne sloty GET/SET i ich implementacje: OPEN;
- skaner vtable jest narzędziem do generowania kandydatów, nie do automatycznego awansowania ich do faktów.

Stary wpis w `functions.csv` opisujący `0x0801DB31/0x0801DB79` jako potwierdzone GET/SET jest sprzeczny z korektą PASS 18. W dalszym grafie pierwszeństwo ma jawna korekta PASS 18; wpis CSV wymaga oznaczenia jako historyczny/stale.

## 3. Publication sink i transport CAN TX

Obiekt sink `0x20008D60` ma vptr `0x080A4544`; slot 0 → `0x0806E59C`. Ta funkcja:
1. przyjmuje ramkę o identyfikatorze `0x0604`;
2. kopiuje ramkę do lokalnego bufora `0x14` bajtów;
3. korzysta z kolejki TX `0x200244EC`;
4. wysyła przez prymityw kolejki `0x08057224` do ścieżki CanTxTask/CAN2.

Niezależny raport CAN object graph potwierdza także:
- `0x08062AE4` konstruuje ramkę READ DLC=8, command `0x40`, StdId `0x0604`;
- wywołuje adapter pośrednio przez `[object+0x14]`, a nie bezpośrednim BL do `0x0806E59C`;
- tabela dispatch `0x08094508` ma slot 5 → `0x0806E59C`, slot 8 → `0x080629FC`;
- `0x0806E59C` przekazuje ramkę do kolejki TX.

Nie wolno scalać producenta ramki, obiektu adaptera i transportu kolejki w jeden węzeł. To osobne granice architektoniczne.

## 4. RX write path — odrębna od READ TX

Dla gałęzi odpowiedzi `0x0584` z warunkiem `data[3] >> 5 == 2` raport wskazuje:
`0x08062A90 → 0x08062B22 → 0x08011812`.

Jest to ścieżka przyjęcia odpowiedzi/zapisu parametru, niezależna od producenta ramki READ `0x08062AE4`. Nie utożsamiać:
- `0x0604` — żądanie READ wychodzące;
- `0x0584` — odpowiedź/publikacja przychodząca do panelu;
- RPDO modułów — osobna warstwa sterowania wyjściami.

## 5. Otwarte prace

1. Odtworzyć runtime zawartość provider vtable `0x080A31F0` i rzeczywiste targety pośredniego wywołania `0x0801143C`.
2. Zmierzyć scheduler expiry → `0x08010FCE` w emulatorze i skorelować z trace.
3. Ustalić pełną listę PID wybieranych przez `0x0801117C` i reguły publikacji.
4. Prześledzić pełny RX `0x0584` od dispatcher'a do update parametru.
5. Oznaczyć historyczny wpis `functions.csv` jako superseded/retracted, bez kasowania surowego źródła.

## 6. Relacje do dopisania do grafu

| From | Relation | To | Confidence | Validation |
|---|---|---|---|---|
| Startup `0x080001AC` | CONSTRUCTS | Manager `0x20008D84` | STRONG | STATIC |
| Manager `0x20008D84` | SCHEDULED_BY | Scheduler `0x200246E8` | STRONG | STATIC |
| Scheduler loop `0x080147C8` | DISPATCHES_SLOT0 | Manager vtable `0x080A44F0` → `0x08010FCE` | STRONG | STATIC |
| Manager | REFERENCES_PROVIDER | `0x20008D64` | STRONG | STATIC |
| Provider | HAS_VPTR | `0x080A31F0` | STRONG | STATIC |
| Provider | GET/SET_SLOT_TARGET | UNKNOWN | OPEN | — |
| Manager | REFERENCES_PUBLICATION_SINK | `0x20008D60` | STRONG | STATIC |
| Sink | VIRTUAL_SLOT0 | `0x0806E59C` | STRONG | STATIC |
| `0x0806E59C` | QUEUES_TX | `0x200244EC` → `0x08057224` | STRONG | STATIC |
| READ builder `0x08062AE4` | INDIRECT_CALL | `[object+0x14]` | STRONG | STATIC |
| RX handler `0x08062A90` | CALLS | `0x08062B22` → `0x08011812` | STRONG | STATIC |

## Zasada utrzymania

Każdy wpis musi zachować osobno: obiekt, vptr, slot, target, wywołanie pośrednie, kolejkę i kontroler CAN. Kandydat z wyszukania wskaźników nie staje się potwierdzonym slotem bez konstruktora, runtime vptr-store lub obserwacji rzeczywistego indirect call.
