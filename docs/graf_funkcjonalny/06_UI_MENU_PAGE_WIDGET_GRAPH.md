# Graf funkcjonalny — przebieg 6: MenuTree → capability → page/widget → PID

**Zakres:** warstwa UI firmware, oddzielona od grafu logiki kotła i od grafu transportu CAN.  
**Firmware SHA-256:** `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`.

## 1. Root MenuTree — twarde elementy

Źródła: PASS 111, PASS 40, `MENU-TREE-2026-11-23.md`, `data/menu_rows_21.csv`, `data/ui_model/menu_tree.json`.

- Root table: PROJECT `0x08042348`, RAW `0x42348`.
- 21 rekordów × 6 B; pola zawierają selector oraz identyfikatory zasobów/bitmap.
- Row array: `object+0x42C`, stride `0x274`, count 21.
- Row constructor: PROJECT `0x0804BB42`.
- Row fields: resource attachments `+0x60` i `+0x8C`; state child `+0xF8`; callback-related fields `+0x26C/+0x270`.

Nie utożsamiać root selector z runtime class. Runtime class jest osobną, mutowalną warstwą stanu.

## 2. Selection → runtime class → dispatch

Główna ścieżka:
`0x0807EB00`:
1. rozwiązuje wybrany row pointer do indeksu przez parent+`0x3B4`, stride `0x274`;
2. przekazuje wybór do `0x0803C064`;
3. `0x0803C064` czyta `0x20005EF0[index]`;
4. wykonuje TBB dispatch runtime class 0..20.

Oddzielna ścieżka sibling/state:
`0x0807EB36 → 0x0803EC18`.
Nie scalać jej z głównym page dispatcherem.

## 3. Root rows i access gate

PASS 111 potwierdza:
- wiersze 0..14 są budowane zawsze;
- wiersze 15..20 są dodawane, gdy access != 0;
- access/PIN to osobna bramka, a capability instalacji to kolejna, niezależna bramka.

| Root row | Selector | Rola |
|---:|---:|---|
| 0 | 0 | Kocioł |
| 1 | 10 | Palnik |
| 2..5 | 1..4 | wspólna rodzina CO1..CO4 |
| 6 | 5 | CWU |
| 7 | 6 | Solary |
| 8 | 7 | Bufor |
| 9 | 8 | Kaskada |
| 10 | 9 | Dodatkowy magazyn paliwa |
| 11 | 11 | Historia alarmów |
| 12 | 13 | Informacje o programie |
| 13 | 17 | Konfiguracja |
| 14 | 15 | Poziom menu / PIN |
| 15..20 | 0,90,97,100,98,95 | rekordy warstwy wtórnej/warunkowej; nie traktować jako zwykłych root navigation items |

PIN access levels z dokumentacji menu:
- 0 → level 0;
- 0900 → level 1;
- 0999 → level 2;
- 6154 → level 3.

## 4. Capability resolver — konfiguracja instalacji

`FUN_0803C178` jest resolverem kwalifikacji/widoczności wiersza, nie handlerem nawigacji.

- Selectory 1..4: internal index `0x10E` / CAN PID `0x2105`; próg widoczności >= numer obiegu.
- Selector 5: internal `0x10F` / CWU configuration PID `0x2106`.
- Selector 6: internal `0x110` / solar PID `0x2108`.
- Selector 7: internal `0x111` / buffer PID `0x2107`.
- Selectory 8/9: wewnętrzne klucze `0x11C` i `0x122`; mapowania wymagają osobnego sprawdzenia przed dopisaniem pełnej semantyki.

Kolejność logiczna:
`Root row → runtime class → capability resolver → eligible/visible`.
Nie jest to równoznaczne z dowodem liczby utworzonych instancji danego modułu.

## 5. Runtime class → first-level destination

Status HARD w PASS 111:

| Runtime class | Destination |
|---:|---|
| 0 | `0x08038008` |
| 1..4 | `0x08038130` (wariant/instancja przez kontekst) |
| 5 | `0x080381E4` |
| 6 | `0x0803809C` |
| 7 | `0x080383B0` |
| 8 | `0x08038278` |
| 9 | `0x080382CA` |
| 10 | `0x080382A6` |
| 11 | `0x080384B0` |
| 12 | ścieżka specjalna `0x080373BA/0x080373E6` |
| 13 | `0x0803850C` |
| 14 | return/no-op |
| 15 | `0x08042318` via object+0x0C |
| 16 | `0x0803856C` |
| 17 | `0x08038568` |
| 18 | `0x08038574` |
| 19 | `0x08038638` |
| 20 | `0x080382EE` |

Classes 1..4 korzystają ze wspólnego machinery; +0x12C działa jako active-instance selector w obserwowanych ścieżkach, a +0x12B jest oddzielnym variant/context selector. Nie nadawać tym polom uniwersalnych nazw typu parent/menu-index.

## 6. Page/widget factory → parameter value

PASS PAGE/WIDGET FACTORY:
`0x0803E714 → 0x08036FF2(context, parameter_id) → 0x0804842C → widget record → 0x0804E5BC(value) → 0x08032316(widget refresh)`.

Widget record addressing:
`widget_base + 0x42C + index * 0x338`.

Resource registry:
- baza `0x0804866C`;
- 188 rekordów;
- 16 B/rekord;
- TypedText base `0x5BE64`;
- typy: 0=139, 1=31, 2=3, 3=12, 4=1, 5=2.

Central resource/presenter dispatcher: `0x080480C0`.
- type 1 → `0x0804E598`;
- type 2/5 → `0x0804E740`;
- type 3 → `0x0804E75A`;
- general path → `0x0804E5BC`.

Nie wszystkie końcowe pola descriptorów i callbacki widgetów są zamknięte.

## 7. CO1..CO4 — wspólna instancjonowana rodzina

Potwierdzone:
- jeden wspólny page/list/factory machinery dla CO1..CO4;
- active-instance selector +0x12C ma wartości 1..4 w śledzonych ścieżkach;
- +0x12B to osobny variant/context selector;
- TypedText 119..122 odpowiadają nazwom „Ogrzewanie obwód 1..4”.

Nie budować czterech niezależnych, hard-coded screen classes. Jednocześnie nie zakładać, że wszystkie pola +0x12A/+0x12B/+0x12C mają jedną uniwersalną semantykę dla wszystkich ekranów.

## 8. Otwarte

1. Pełne połączenie row selection → touch source → callback dla wszystkich 21 rekordów.
2. Pełna semantyka runtime class → destination → final screen/resource dla klas 11/13/15/18/19/20.
3. Wszystkie wiersze capability dla selectorów 8/9 i ich konkretne konfiguracje.
4. Pełny resource descriptor → Bitmap/TypedText → widget → callback → PID graph.
5. Dokładne połączenie UI local write z publisherem CAN; patrz `04_TX_PUBLICATION_PATH_AUDIT.md`.

## 9. Źródła

- `AUTONOMOUS-PASS-111-MENU-TREE-COMPLETE-2026-11-23.md`
- `INSTANCE-CAPABILITY-GRAPH-ATTACK-01-2026-11-22.md`
- `PAGE-WIDGET-FACTORY-RESOURCE-REGISTRY-CLOSURE-01-2026-11-22.md`
- `MENU-TREE-2026-11-23.md`
- `data/menu_rows_21.csv`
- `data/ui_model/menu_tree.json`
- `data/presenter_map.csv`
