# 27. Monitor magazynu paliwa zewnętrznego: obiekt RAM i wskaźniki kanałów (G12) — 2026-12-17

STATIC + migawka RAM (adresy runtime). Klasa slot0 `0x0807423C` (1 instancja).

## Obiekt i jego wskaźniki (z migawki)
Instancja **`0x20022238`** (`this`). Pola wskaźnikowe: `+0x30` kanał wyjścia (klasa `0x0801DABA`, `0x20010DD8`); **`+0x3C` = obiekt silnika magazynu `0x20024504`** (klasa `0x08075630`; jego `+0x10` = kanał wyjściowy `0x20010DC0` modułu rozszerzeń `0x20010160`, ramka `0x27F` z testu wyjść: transport/podajnik magazynu), **`+0x40` i `+0x44` = dwa wejścia `0x200103D0`, `0x200103E4`** (klasa `0x0801ED10`; oba wskazują moduł rozszerzeń `0x20010160`, kanały wejściowe 1 i 2), **`+0x4C` = menedżer alarmów `0x20021E90`**.

## Logika (tick `0x0807423C`)
Dopóki silnik wołany jest przez vtable (start `slot1`, stop `slot2` na `[+0x3C]`), licznik cykli `+0x08` rośnie przy każdym zakończeniu cyklu silnika; po przekroczeniu limitu `[+0x4B]` (próg prób) silnik jest zatrzymywany, liczniki zerowane i **zgłaszany alarm `0x96` = 150** (`0x080742CE`); alarm **151** (`0x97`) w gałęzi `0x08074344` (drugi czujnik). Stan czujników z `0x0801ED7E` na wejściu `+0x40` (`+0x49`) steruje flagą `+0x48`; alarm aktywny (`0x0802516C`) resetuje cykl.

## Reguły napełniania (`0x3525` = 1)
[STRONG, kod; 2026-12-28] Nadzorca `0x0807DE58`, co 0,1 s. Poziom = 100·`0x3601`/`0x3600` (`0x08064216`). Start (`0x08074372`), gdy czujnik „pełny” nieaktywny (`+0x48` ≠ 1): poza godzinami ciszy przy poziomie < 50 %; w pierwszym przebiegu ciszy (`0x3508`..`0x3509`, domyślnie 22–6) już przy < 80 %; w dalszym trakcie ciszy nowych startów nie ma. Gdy „pełny” trwa nieprzerwanie: po ok. 10 s (101 przebiegów) stop (`0x08074378`), po ok. 60 s od jego pojawienia się (601 przebiegów) `0x3601` := `0x3600` (`0x0806422C`), czyli ilość paliwa sama skacze do pojemności zasobnika. `+0x4B` = `0x352B` „max cycles no.” (`0x20022283`, domyślnie 15, zakres 5–100): po tylu cyklach bez „pełny” stop i alarm 150. Cykl silników (za ESTYMA_RE PSEUDOKOD §13.1, INFERENCE do sprawdzenia w `0x08075630`): rozbieg 5 s, transport `0x3520`, dobieg `0x3526`, opróżnianie `0x3521`; drugi silnik w rytmie `0x3527`/`0x3528`.

## Klasy wejść modułów CAN (odczytane z kodu; zamykają część „13 klas bez roli”)
- `0x0801ECB8` (16 inst.): czyta wartość z modułu (`module.vtable[2](kanał)`), flaga `+6` = wartość ≥ `0x7FF`, `+7` = brak odczytu.
- `0x0801ED10` (4 inst.): wejście cyfrowe z debounce — wartość z modułu ≥ `0x7D0` (2000) liczona przez licznik `+0x12` do progu `+0x13`, wynik w `+6`; błąd odczytu → `+8=1`.
(Klasy te nie dotykają PID w tickach, stąd wcześniejszy status OPEN w `scheduler_class_roles_v2.csv`; teraz rola `STATIC_CODE_READ`.)

## Status G12
**Zamknięta:** obiekt RAM monitora `0x20022238`, wskaźnik silnika `0x20024504`, wejścia `0x200103D0/0x200103E4`, kanał wyjścia/moduł `0x20010160`, alarmy 150/151. `+0x4B` = `0x352B` (limit cykli), `+0x48` = 1: czujnik „pełny” aktywny. Otwarte w szczególe: `+0x49`.
