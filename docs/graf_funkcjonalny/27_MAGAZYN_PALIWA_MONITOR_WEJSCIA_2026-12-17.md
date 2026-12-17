# 27. Monitor magazynu paliwa zewnętrznego: obiekt RAM i wskaźniki kanałów (G12) — 2026-12-17

STATIC + migawka RAM (adresy runtime). Klasa slot0 `0x0807423C` (1 instancja).

## Obiekt i jego wskaźniki (z migawki)
Instancja **`0x20022238`** (`this`). Pola wskaźnikowe: `+0x30` kanał wyjścia (klasa `0x0801DABA`, `0x20010DD8`); **`+0x3C` = obiekt silnika magazynu `0x20024504`** (klasa `0x08075630`; jego `+0x10` = kanał wyjściowy `0x20010DC0` modułu rozszerzeń `0x20010160`, ramka `0x27F` z testu wyjść: transport/podajnik magazynu), **`+0x40` i `+0x44` = dwa wejścia `0x200103D0`, `0x200103E4`** (klasa `0x0801ED10`; oba wskazują moduł rozszerzeń `0x20010160`, kanały wejściowe 1 i 2), **`+0x4C` = menedżer alarmów `0x20021E90`**.

## Logika (tick `0x0807423C`)
Dopóki silnik wołany jest przez vtable (start `slot1`, stop `slot2` na `[+0x3C]`), licznik cykli `+0x08` rośnie przy każdym zakończeniu cyklu silnika; po przekroczeniu limitu `[+0x4B]` (próg prób) silnik jest zatrzymywany, liczniki zerowane i **zgłaszany alarm `0x96` = 150** (`0x080742CE`); alarm **151** (`0x97`) w gałęzi `0x08074344` (drugi czujnik). Stan czujników z `0x0801ED7E` na wejściu `+0x40` (`+0x49`) steruje flagą `+0x48`; alarm aktywny (`0x0802516C`) resetuje cykl.

## Klasy wejść modułów CAN (odczytane z kodu; zamykają część „13 klas bez roli”)
- `0x0801ECB8` (16 inst.): czyta wartość z modułu (`module.vtable[2](kanał)`), flaga `+6` = wartość ≥ `0x7FF`, `+7` = brak odczytu.
- `0x0801ED10` (4 inst.): wejście cyfrowe z debounce — wartość z modułu ≥ `0x7D0` (2000) liczona przez licznik `+0x12` do progu `+0x13`, wynik w `+6`; błąd odczytu → `+8=1`.
(Klasy te nie dotykają PID w tickach, stąd wcześniejszy status OPEN w `scheduler_class_roles_v2.csv`; teraz rola `STATIC_CODE_READ`.)

## Status G12
**Zamknięta:** obiekt RAM monitora `0x20022238`, wskaźnik silnika `0x20024504`, wejścia `0x200103D0/0x200103E4`, kanał wyjścia/moduł `0x20010160`, alarmy 150/151. Otwarte w szczególe: dokładna semantyka licznika `+0x4B` (konfiguracja) i znaczenie flag `+0x48/+0x49`.
