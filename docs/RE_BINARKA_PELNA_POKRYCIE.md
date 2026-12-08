# RE binarki pelnej: MAPA POKRYCIA (etap 1)

Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN / REJECTED. Binarka: `analiza/FW2213TK_kopia.bin` (SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`, 2 031 616 B, RAW 0 -> RT 0x08010000). Generowane przez `analiza/tools/bin_report.py` z `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/`.

Polecenie wlasciciela (2026-12-08): rozebrac cala binarke bit po bicie. Skrypt `analiza/tools/bin_coverage.py` oznacza **kazdy bajt** (etykieta, zrodlo wyjasnienia, stan); wynik: `binarka_pelna/coverage_map.json` (przedzialy + lista niewyjasnionych). Wersja skryptu jest deterministyczna i sprawdza SHA binarki.

## Definicje stanow

- **WYJASNIONY**: znana struktura *i* znane znaczenie z konkretnym zrodlem (dekoder + dane w `data/`, dokument RE, pomiar). Dla kodu: funkcja wymieniona w dokumentacji RE z opisem/rola (patrz etap 2).
- **SKATALOGOWANY**: wiadomo, co to za klasa bajtow (instrukcje funkcji, napis, tablica wskaznikow, tablica liczb), ale znaczenie biznesowe/funkcjonalne jest nieznane albo tylko wywnioskowane (INFERENCE).
- **NIEWYJASNIONY**: nie dalo sie przypisac zadnej klasy mechanicznie (lista ponizej, pelna w JSON).

Uwaga o uczciwosci liczb: 'WYJASNIONY' obejmuje 1,28 MB bitmap i 73 kB glifow czcionek (zdekodowane i wyrenderowane do PNG) oraz 141 kB wymazanego flasha 0xFF. Dlatego podaje sie tez liczbe bez tych trzech klas.

## Wynik laczny

| Stan | Bajty | Udzial |
|---|---|---|
| WYJASNIONY | 1707412 | 84.04% |
| SKATALOGOWANY | 320686 | 15.78% |
| NIEWYJASNIONY | 3518 | 0.17% |
| razem | 2031616 | 100% |

Bez bitmap, czcionek i wypelnienia 0xFF (533689 B): WYJASNIONY 209726 B (39.30%), reszta SKATALOGOWANA lub NIEWYJASNIONA.

Kod (instrukcje funkcji + pule): 291960 B, z tego WYJASNIONY 44540 B (15.26%); reszta to kod tylko skatalogowany (rola nieznana).

## Wedlug klasy regionu

| Klasa | Bajty | WYJASNIONY | SKATALOGOWANY | NIEWYJASNIONY | % wyjasn. |
|---|---|---|---|---|---|
| bitmapy | 1283385 | 1283385 | 0 | 0 | 100.00% |
| kod | 291960 | 44540 | 247420 | 0 | 15.26% |
| napisy UI | 155774 | 145844 | 9930 | 0 | 93.63% |
| wypelnienie | 141377 | 141136 | 241 | 0 | 99.83% |
| czcionki | 73165 | 73165 | 0 | 0 | 100.00% |
| napisy ASCII | 40617 | 10768 | 29849 | 0 | 26.51% |
| tablice danych | 29468 | 5058 | 24410 | 0 | 17.16% |
| pule literalow | 9818 | 982 | 8836 | 0 | 10.00% |
| nieznane | 3518 | 0 | 0 | 3518 | 0.00% |
| dane inicjalizacyjne | 2106 | 2106 | 0 | 0 | 100.00% |
| naglowek/wektory | 428 | 428 | 0 | 0 | 100.00% |

Opisy klas: `kod` = instrukcje funkcji z `functions.json` (Thumb-2, capstone 5.0.7) plus kod-kandydat; `pule literalow` = slowa PC-relative i tablice skokow TBB/TBH; `bitmapy` = tablica deskryptorow 188 x 20 B (0x54450) + dane RGB565 + kanal alfa A8; `czcionki` = 6 list glifow (14 B) + dane 4 bpp; `napisy UI` = tablica 3960 wskaznikow (0x597B8, 8 jezykow x 495) + napisy UTF-16 + tablica atrybutow TypedText (0x61958); `tablice danych` = alarmy (0x4098C), resolver T1/T2, MenuTree, tablica wierszy NASTAW (+ druga kopia 0x4868C), krzywe 16-bit, tablice adresow RAM; `dane inicjalizacyjne` = skompresowany .data IAR (0x96114..0x9694E); `wypelnienie` = 0xFF, zera, NOP-y wyrownania.

## Wedlug bloku 64 kB (RAW)

| Blok | WYJASNIONY | SKATALOGOWANY | NIEWYJASNIONY |
|---|---|---|---|
| 0x0 | 3479 | 62011 | 46 |
| 0x10000 | 32010 | 33116 | 410 |
| 0x20000 | 51803 | 13701 | 32 |
| 0x30000 | 10500 | 54785 | 251 |
| 0x40000 | 15045 | 49835 | 656 |
| 0x50000 | 39647 | 25850 | 39 |
| 0x60000 | 7671 | 57615 | 250 |
| 0x70000 | 58998 | 6538 | 0 |
| 0x80000 | 54585 | 10736 | 215 |
| 0x90000 | 57547 | 6375 | 1614 |
| 0xa0000 | 65536 | 0 | 0 |
| 0xb0000 | 65536 | 0 | 0 |
| 0xc0000 | 65536 | 0 | 0 |
| 0xd0000 | 65534 | 2 | 0 |
| 0xe0000 | 65534 | 2 | 0 |
| 0xf0000 | 65534 | 2 | 0 |
| 0x100000 | 65532 | 4 | 0 |
| 0x110000 | 65536 | 0 | 0 |
| 0x120000 | 65534 | 1 | 1 |
| 0x130000 | 65532 | 4 | 0 |
| 0x140000 | 65536 | 0 | 0 |
| 0x150000 | 65536 | 0 | 0 |
| 0x160000 | 65534 | 2 | 0 |
| 0x170000 | 65536 | 0 | 0 |
| 0x180000 | 65536 | 0 | 0 |
| 0x190000 | 65536 | 0 | 0 |
| 0x1a0000 | 65530 | 6 | 0 |
| 0x1b0000 | 65536 | 0 | 0 |
| 0x1c0000 | 65509 | 27 | 0 |
| 0x1d0000 | 65462 | 74 | 0 |
| 0x1e0000 | 65532 | 0 | 4 |

## Najwieksze obszary tylko SKATALOGOWANE (poza kodem)

| RAW | dlugosc | klasa | etykieta |
|---|---|---|---|
| 0x6c808 | 5438 | napisy ASCII | sciezka pliku (assert/debug): 'C:\\Estyma\\igneoTOUCH\\app\\nasze\\ign |
| 0x6b608 | 4608 | tablice danych | tablica wskaznikow/zer (1152 slow) |
| 0x7eb6c | 3796 | tablice danych | tablica wskaznikow/zer (949 slow) |
| 0x4868c | 2976 | tablice danych | druga kopia tablicy deskryptorow wierszy (186 x 16 B; rozni sie wskazn |
| 0x64b04 | 2468 | napisy UI | napis UI UTF-16 niewystepujacy w CSV tekstow |
| 0x8f7f4 | 2020 | tablice danych | tablica wskaznikow/zer (505 slow) |
| 0x15a4e | 1838 | tablice danych | tablica 16-bit gladka (krzywa/charakterystyka; 919 wartosci) |
| 0x691d0 | 780 | tablice danych | tablica wskaznikow/zer (195 slow) |
| 0x69d48 | 720 | tablice danych | tablica wskaznikow/zer (180 slow) |
| 0x276f8 | 640 | tablice danych | tablica adresow RAM (160 slow) |
| 0x6e2c8 | 604 | tablice danych | tablica wskaznikow/zer (151 slow) |
| 0x94398 | 564 | tablice danych | tablica wskaznikow/zer (141 slow) |
| 0x6e048 | 516 | tablice danych | tablica wskaznikow/zer (129 slow) |
| 0x6e77c | 464 | tablice danych | tablica wskaznikow/zer (116 slow) |
| 0x639e8 | 408 | tablice danych | tablica wskaznikow/zer (102 slow) |
| 0x91b94 | 380 | tablice danych | tablica wskaznikow/zer (95 slow) |
| 0x6f018 | 336 | tablice danych | tablica wskaznikow/zer (84 slow) |
| 0x68ff0 | 320 | tablice danych | tablica wskaznikow/zer (80 slow) |
| 0x386a8 | 312 | tablice danych | tablica wskaznikow/zer (78 slow) |
| 0x69af8 | 296 | tablice danych | tablica wskaznikow/zer (74 slow) |
| 0x35a34 | 222 | napisy ASCII | fragment tekstu ASCII: 'sliderBackground.getWidth() ==' |
| 0x6f1d8 | 216 | tablice danych | tablica wskaznikow/zer (54 slow) |
| 0x64a2c | 214 | napisy UI | napis UI UTF-16 niewystepujacy w CSV tekstow |
| 0x873a8 | 196 | tablice danych | tablica wskaznikow/zer (49 slow) |
| 0x6556c | 194 | napisy UI | napis UI UTF-16 niewystepujacy w CSV tekstow |

## Obszary NIEWYJASNIONE (439 przedzialow, 3518 B)

Pelna lista z hexdumpem w `coverage_map.json` -> `unexplained`. Najwieksze 30:

| RAW | dlugosc | poczatek (hex) | hipoteza |
|---|---|---|---|
| 0x8ffd8 | 984 | `c3 68 42 68 02 eb 63 02 db 07 51 bf ` | tablica stalych/liczb (INFERENCE) |
| 0x90410 | 480 | `c3 68 42 68 02 eb 63 02 db 07 51 bf ` | tablica stalych/liczb (INFERENCE) |
| 0x40eb8 | 136 | `43 01 ee 00 ff 00 44 01 ef 00 ff 00 ` | tablica stalych/liczb (INFERENCE) |
| 0x4107c | 132 | `43 01 ee 00 ff 00 44 01 ef 00 ff 00 ` | tablica stalych/liczb (INFERENCE) |
| 0x6dedc | 124 | `44 3a 5c 62 79 67 5c 74 33 5c 77 6f ` | tekst/ASCII lub dane tekstowe |
| 0x90608 | 120 | `c3 68 42 68 02 eb 63 02 db 07 51 bf ` | tablica stalych/liczb (INFERENCE) |
| 0x6f598 | 44 | `ac 00 ad 00 af 00 b0 00 b1 00 b3 00 ` | tablica stalych/liczb (INFERENCE) |
| 0x43c2e | 42 | `06 00 01 00 08 00 02 00 09 00 03 00 ` | tablica stalych/liczb (INFERENCE) |
| 0x448fe | 42 | `1a 00 01 00 1b 00 02 00 1c 00 03 00 ` | tablica stalych/liczb (INFERENCE) |
| 0x464ee | 38 | `11 00 01 00 12 00 02 00 13 00 03 00 ` | tablica stalych/liczb (INFERENCE) |
| 0x4b95e | 35 | `21 15 11 0e 0d 0c 0b 0b 0a 0a 09 09 ` | tablica stalych/liczb (INFERENCE) |
| 0x91b50 | 24 | `19 e0 fc ff 31 11 fd ff c9 fe f7 ff ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x3bdfe | 22 | `1f 00 3b 00 5a 00 78 00 97 00 b5 00 ` | tablica stalych/liczb (INFERENCE) |
| 0xeaa4 | 20 | `00 01 02 03 04 05 06 07 08 09 0a 0b ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x35fb8 | 20 | `41 ea 03 0c 50 ea 4c 0c 52 ea 0c 0c ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x360d0 | 20 | `41 ea 03 0c 50 ea 4c 0c 52 ea 0c 0c ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x57d5c | 20 | `a5 a5 a5 a5 a5 a5 a5 a5 a5 a5 a5 a5 ` | tablica stalych/liczb (INFERENCE) |
| 0xedd0 | 16 | `02 7a 00 2a 1d bf c0 88 08 80 01 20 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x3600c | 16 | `0c 0d a4 eb 13 56 35 2e 50 dc 45 ea ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x363a6 | 16 | `50 ea 41 0e 1c bf 52 ea 43 0e 02 e0 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x44d3e | 16 | `00 f6 1c 12 91 42 04 bf c0 6b f8 f7 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x62c84 | 16 | `7b 48 00 f0 2f b9 7c 48 00 68 01 68 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x391c8 | 14 | `0f 48 10 49 02 88 51 f8 22 10 41 60 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x413da | 14 | `42 f6 b8 11 42 58 c0 6b 00 21 00 f0 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x3f018 | 13 | `10 00 5f 00 ff ff 02 00 8c f5 07 08 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x415ac | 13 | `18 00 19 00 1a 00 1b 00 1c 00 1d 00 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x4867c | 13 | `10 00 5f 00 ff ff 02 00 f0 f5 07 08 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x6f5cc | 13 | `6f 01 70 01 b6 00 b7 00 af 00 b8 00 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x6f630 | 13 | `6f 01 70 01 b6 00 b7 00 af 00 b8 00 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |
| 0x1925e | 12 | `10 f8 01 1b 11 b1 10 f8 01 1b fb e7 ` | dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?) |

369 z 439 przedzialow ma <= 4 B (resztki miedzy strukturami: wyrownanie, bajty koncowek puli/tabel). Pozostale to w wiekszosci fragmenty kodu, ktorych granice funkcji nie udalo sie ustalic (bez prologu i bez bezposredniej referencji) oraz niewielkie tablice stalych.

## Metoda i ograniczenia

1. Kolejnosc malowania (wyzszy priorytet pierwszy): wektory; dane IAR; bitmapy; czcionki; napisy UI; tablice danych z modelu; nazwy parametrow; kod funkcji i pule; NOP/stuby; 0xFF; napisy ASCII/UTF-16 w reszcie; tablice wskaznikow; krzywe 16-bit; adresy RAM; kod-kandydat; zera; reszta = NIEWYJASNIONY.
2. Granice kodu pochodza z zejscia rekurencyjnego (wektory, cele BL, funkcje wykonane w emulatorze, wskazniki w tablicach, prologi `push {.., lr}` w lukach, kod za koncem znanej funkcji = `gapfill`). Kod, ktory nie spelnia tych kryteriow, ladunek jako `kod-kandydat` (INFERENCE) albo NIEWYJASNIONY.
3. Stan kodu WYJASNIONY wymaga wzmianki adresu funkcji w dokumentacji RE (md/json/csv semantyczne; wykluczone listy pokrycia emulatora). To jest ostrozne kryterium: wiele funkcji jest sprawdzonych w emulatorze, ale bez opisu roli.
4. Nie uruchamiano emulatora ani sprzetu w tym etapie; wszystko z analizy statycznej i istniejacych danych pomiarowych.
