# RE binarki pelnej: KATALOG FUNKCJI (etap 2)

Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN / REJECTED. Binarka: `analiza/FW2213TK_kopia.bin` (SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`, 2 031 616 B, RAW 0 -> RT 0x08010000). Generowane przez `analiza/tools/bin_report.py` z `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/`.

Dane: `binarka_pelna/functions.json` / `functions.csv` (jedna pozycja na funkcje: adres RT i RAW, rozmiar, zrodlo odkrycia, podsystem, stan, martwy kod, wywolujacy, wywolywani, tablice skokow, odwolania do danych). Narzedzia: `bin_functions.py` (odkrywanie), `bin_catalog.py` (klasyfikacja, graf), `bin_common.py`.

## Liczby

| Pozycja | Liczba |
|---|---|
| funkcje w katalogu | 2242 |
| WYJASNIONA (adres w dokumentacji RE z rola) | 219 |
| TYLKO_SKATALOGOWANA | 2023 |
| wykonane w emulatorze (MEASURED, function_coverage*.csv) | 1236 |
| krawedzie grafu wywolan (BL/B zewn.) | 4909 |
| handlery wektorow | 101 |
| martwe 'scisle' (zero odwolan w binarce) | 128 |
| martwe 'przechodnio' (osiagalne tylko z martwych) | 151 |
| zywe | 1963 |

Zrodlo odkrycia funkcji: emul/doc=1570, ptr=309, bl=135, vector=101, gapfill=72, orphan=55. (`emul/doc` = ustalone wczesniej z emulatora/dokumentow, `bl` = cel BL, `vector`, `ptr` = wskaznik w tablicy, `orphan` = prolog w luce, `gapfill` = kod za koncem funkcji.)

## Podsystemy

Klasyfikacja jest wielostopniowa: (1) stale w pulach (adresy peryferiow STM32F4: CAN1/2, RTC, FLASH, RCC, LTDC, DMA2D, I2C...; tablice alarmow, bitmap, napisow, menu) = dowod bezposredni; (2) slowa kluczowe w dokumentacji RE przy adresie funkcji; (3) propagacja po grafie wywolan (slabsza, kolumna 'propag.'). 'nieokreslone' = brak jakiegokolwiek sygnalu.

| Podsystem | funkcji | bezposr. | propag. | w tym WYJASNIONE | bajty |
|---|---|---|---|---|---|
| UI | 861 | 67 | 794 | 107 | 332776 |
| male stuby (gettery/settery/thunki, heurystyka) | 234 | 234 | 0 | 1 | 2918 |
| grafika | 229 | 51 | 178 | 32 | 105874 |
| boot/sterowniki | 206 | 71 | 135 | 8 | 82222 |
| nieokreslone | 205 | 205 | 0 | 6 | 75452 |
| alarmy | 183 | 16 | 167 | 21 | 55862 |
| UI: napisy | 116 | 2 | 114 | 4 | 9088 |
| parametry/NVM | 93 | 18 | 75 | 17 | 76542 |
| CAN/CANopen | 42 | 15 | 27 | 12 | 5468 |
| boot/sterowniki (strefa startowa) | 30 | 30 | 0 | 0 | 918 |
| sterowniki: dotyk/I2C | 24 | 8 | 16 | 5 | 3170 |
| RTC | 19 | 6 | 13 | 6 | 12684 |

Kategorie 'male stuby' i 'stdlib/pomocnicze' to heurystyki ksztaltu (male funkcje bez puli / liczne wywolania), a nie rozpoznanie biblioteki.

## Najwieksze funkcje

| adres RT | rozmiar | podsystem | stan |
|---|---|---|---|
| 0x8011ce8 | 16532 | parametry/NVM | TYLKO_SKATALOGOWANA |
| 0x8015d84 | 16466 | parametry/NVM | TYLKO_SKATALOGOWANA |
| 0x803e358 | 16348 | grafika | TYLKO_SKATALOGOWANA |
| 0x803e570 | 15812 | UI | TYLKO_SKATALOGOWANA |
| 0x803e5d4 | 15712 | grafika | TYLKO_SKATALOGOWANA |
| 0x80408ac | 15382 | UI | TYLKO_SKATALOGOWANA |
| 0x8019ddc | 14750 | parametry/NVM | TYLKO_SKATALOGOWANA |
| 0x803ec84 | 14000 | UI | TYLKO_SKATALOGOWANA |
| 0x8024854 | 13888 | boot/sterowniki | TYLKO_SKATALOGOWANA |
| 0x8024850 | 13886 | boot/sterowniki | TYLKO_SKATALOGOWANA |
| 0x803ef32 | 13314 | UI | TYLKO_SKATALOGOWANA |
| 0x803efea | 13130 | UI | TYLKO_SKATALOGOWANA |
| 0x803f3a0 | 12180 | UI | TYLKO_SKATALOGOWANA |
| 0x8042e80 | 11078 | UI | TYLKO_SKATALOGOWANA |
| 0x80493b2 | 10878 | grafika | TYLKO_SKATALOGOWANA |

Funkcja `0x08011CE8` (16 532 B, 5 156 instrukcji) to rejestracja katalogu 655 parametrow (nazwy ASCII sa wplecione w kod przed nia: 0x1CA8..0x1CE6) - potwierdza dane `runtime_param_table_655.csv`.

## Metoda i ograniczenia

- Disasm: capstone 5.0.7 (Thumb + M-class). Granica funkcji = zejscie po CFG (bez rozwiazywania skokow posrednich `bx rN`, `blx rN`; TBB/TBH rozpoznawane przez `cmp rX,#N` przed skokiem, N<=300).
- Pule literalow wyznaczane z `ldr/adr/vldr [pc, #imm]`; ich bajty nie sa traktowane jako kod.
- Wywolania posrednie (wirtualne, przez tablice) nie sa krawedziami grafu; ich cele ratujemy przez tablice wskaznikow i stale w puli (adres funkcji z bitem 0). Dlatego kod osiagalny wylacznie przez RAM-owa vtable zbudowana dynamicznie moze byc fałszywie oznaczony jako martwy. Rozstrzygac emulatorem (METODYKA_EMULATOR.md).
- Martwy kod: korzenie = wektory + funkcje wykonane w emulatorze + wskazniki w *zywych* tablicach (tablica zywa, gdy jej adres wystepuje w jakiejs puli lub slowie spoza niej) + wskazniki w rozpakowanym obrazie .data. Zob. `RE_BINARKA_PELNA_MARTWE.md`.
- Pole `data_refs` (stale-adresy wskazujace w obraz) umozliwia szukanie, kto uzywa tablicy; brak trafienia nie dowodzi braku uzycia (adresowanie baza+przesuniecie).
