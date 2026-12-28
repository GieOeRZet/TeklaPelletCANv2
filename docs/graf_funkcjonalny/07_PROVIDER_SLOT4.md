# Graf funkcjonalny — przebieg 7: provider vtable slot +0x10

**Źródła:** PASS 126, PASS 131, PASS 132, PASS 133.  
**Firmware SHA-256:** `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`.

## 1. Identyfikacja slotu — HARD

Provider object `0x20008D64` ma vptr runtime `0x080A31F0`, PROJECT `0x080931F0`, RAW `0x931F0`.

Vtable:
- slot 0 → `0x0801DB31` (GET, implementacja RAW `0xDB30`);
- slot +0x04 → `0x0801DB79` (SET, implementacja RAW `0xDB78`);
- slot +0x08 = NULL;
- slot +0x0C = NULL;
- slot +0x10 → Thumb pointer `0x080617FF`, funkcja startuje w runtime `0x080617FE`, RAW `0x517FE`.

PASS 131 rozstrzyga, że `0x080617FE` jest osobną funkcją 38 B, nie interior entry sąsiedniej funkcji.

## 2. Instrukcje funkcji 0x080617FE — HARD

Zakres 38 B, od `0x080617FE` do `0x08061823`:

| Runtime | Instrukcja / efekt |
|---:|---|
| 0x080617FE | `B510` — push {r4,lr} |
| 0x08061800 | `4604` — r4 = r0 (zachowaj this) |
| 0x08061802 | `488C` — load literal `0x200248A4` |
| 0x08061804 | `6020` — store literal do [this+0] |
| 0x08061806 | `488E` — load literal `0x200248A8` |
| 0x08061808..0x0806180C | dereference pointer chain; przygotuj callback |
| 0x0806180E | `4788` — BLX r1 (pośredni callback) |
| 0x08061810..0x08061816 | wywołanie `0x08061E78` z r0=this+0x24 |
| 0x08061818..0x0806181E | wywołanie `0x08062674` z r0=this+0x10 |
| 0x08061820 | r0 = this |
| 0x08061822 | `BD10` — pop {r4,pc} |

Literal values:
- `0x200248A4`;
- `0x200248A8`.

## 3. Helper effects — HARD

`0x08061E78` (10 B):
- NOP;
- `MOVS r1,#0`;
- `STR r1,[r0,#8]`;
- `STR r1,[r0,#12]`;
- BX LR.

Ponieważ wywołanie przekazuje `r0 = this+0x24`, helper zeruje słowa obiektu głównego pod:
- `this+0x2C`;
- `this+0x30`.

`0x08062674` (entry region 18 B) zaczyna się od `BX LR`; wywołanie z slot-4 wraca natychmiast. Pozostałe bajty regionu nie są wykonywane w tym wywołaniu.

## 4. Semantyczna klasyfikacja

To nie jest metoda GET/SET. Zachowanie jest zgodne z **inicjalizacją/resetem obiektu**:
1. zapisuje wskaźnik `0x200248A4` w polu this+0;
2. wykonuje callback przez pointer chain zaczynający się od `0x200248A8`;
3. zeruje pola this+0x2C i this+0x30 przez helper;
4. wywołuje no-op entry z this+0x10;
5. zwraca oryginalny wskaźnik this.

Nie nazywać tego jeszcze metodą persistence/EEPROM/flash ani biznesową zmianą stanu. Dokładny typ obiektu i sens globalnych struktur pozostają OPEN.

## 5. Relacje do grafu

| From | Relation | To | Confidence |
|---|---|---|---|
| Provider vtable slot +0x10 | DISPATCHES_TO | `0x080617FE` | STRONG |
| `0x080617FE` | WRITES_POINTER | `[this+0] = 0x200248A4` | STRONG |
| `0x080617FE` | INDIRECT_CALLS | target via `0x200248A8` | OPEN (target unresolved) |
| `0x080617FE` | CALLS | `0x08061E78(this+0x24)` | STRONG |
| `0x08061E78` | CLEARS | `this+0x2C, this+0x30` | STRONG |
| `0x080617FE` | CALLS | `0x08062674(this+0x10)` | STRONG |
| `0x08062674` | RETURNS_IMMEDIATELY | caller | STRONG |

## 6. Otwarte

1. Kto i kiedy ustawia `0x200248A4` oraz `0x200248A8`.
2. Jaki konkretny target jest pobierany przez pointer chain i wykonywany przez BLX.
3. Jaki jest rzeczywisty typ obiektu przekazanego do slotu +0x10.
4. Czy wyzerowane pola this+0x2C/+0x30 mają wpływ na provider lifecycle, czy należą do obiektu pomocniczego.

## 7. Dowody

- `AUTONOMOUS-PASS-126-PROVIDER-SLOT4-EXACT-TARGET-2026-11-23.md`
- `AUTONOMOUS-PASS-131-PROVIDER-SLOT4-FUNCTION-START-CORRECTION-2026-11-23.md`
- `AUTONOMOUS-PASS-132-PROVIDER-SLOT4-BODY-RAW-TRACE-2026-11-23.md`
- `AUTONOMOUS-PASS-133-PROVIDER-SLOT4-SEMANTIC-NARROWING-2026-11-23.md`
