# 32. Zewnętrzny wołający pętli schedulera: zadanie RTOS sterujące (G01) — 2026-12-17

STATIC + harness emulatora (`first-task: task_pc=0x08072C95`); adresy runtime.

## Łańcuch
1. **Zadanie RTOS `0x08072C94`** (wskaźnik `0x08072C95` w tabeli tworzenia zadań `0x08072EB0`; pierwsze zadanie uruchamiane w harnessie emulatora) — pętla nieskończona: init przy pierwszym wejściu (`0x200248E6`), potem w każdej iteracji: `0x080730D4` (obiekt `0x20024730`, parametr 10), `0x08072F18(&0x200243E8, 10)`, **`0x080677C2(&czas_wybudzenia, 10)` = opóźnienie okresowe 10 jednostek RTOS** (czas bazowy z `0x08067952`), licznik iteracji **`u16 [0x200243E6]`++**.
2. **Co 10. iterację** (`0x08072CF8..D0A`: `licznik mod 10 == 0`): `0x08072D0C bl 0x0801D92C` → `0x0801D92C`: `bl 0x08024764` (przygotowanie/blokada) i **ogon `b.w 0x080247C8` = pętla schedulera** (`0x0801D936`) — to jedyne wywołanie pętli w binarce.
3. Stąd **okres przebiegu schedulera = 10 iteracji × 10 jednostek** = 100 jednostek RTOS; przy takcie 1 ms → **0,1 s**, co zgadza się z pomiarem na prawdziwym kotle (doc 08/RE_CYKL).
4. Inne okresowe wyzwalacze tej samej pętli: `licznik mod 6000 == 0` (`0x1770`) → `0x08070518`; kolejne dzielenia przez stałe (`0xA3D7`, `0xAEC3` — mnożenie przez odwrotność) dla okresów 50 i 6000 iteracji; po każdym przebiegu schedulera odczyt `0x200248E7` i aktualizacja obiektu `0x20024820` (`0x080731A8/AA`).

## Status
Luka „outer caller schedulera” w G01 **zamknięta**: wołającym jest zadanie RTOS `0x08072C94`, wyzwalanie co 10. iterację pętli 10-jednostkowej. G01 pozostaje PARTIAL tylko z powodu 11 klas bez roli.
