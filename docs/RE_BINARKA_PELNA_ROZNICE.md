# RE binarki pelnej: ROZNICE binarka vs model produktowy (etap 3)

Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN / REJECTED. Binarka: `analiza/FW2213TK_kopia.bin` (SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`, 2 031 616 B, RAW 0 -> RT 0x08010000). Generowane przez `analiza/tools/bin_report.py` z `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/`.

Dane: `binarka_pelna/diff_vs_model.json`; skrypt `analiza/tools/bin_diff.py`. Model produktowy = `data/device_model.json` + pozostale `data/*.json` (tylko odczyt).

## Napisy UI

- Tablica wskaznikow napisow `0x597B8`: tablica wskaznikow 0x597B8: 8 blokow x 495 wpisow (kolejnosc blokow: CZ,ES,EST,EN,LT,PL,RO,SK); wpis = RAW + 0x08010000. Razem 3960 wpisow, 2666 napisow unikalnych (**MEASURED**).
- Zgodnosc z `texts_all_languages.csv`: **0 rozbieznosci** na 495 x 8 napisow (po normalizacji znakow sterujacych `\n`/`<W>`), napisow tylko w binarce: 0 (**MEASURED**).
- Napisy PL nieobecne w modelu produktowym (ani jako pelna wartosc, ani jako podciag): **126 z 495** (lista ponizej, pelna w JSON). Nie znaczy to bledu: model przechowuje tylko napisy uzywane przez klientow; tu sa m.in. nazwy stanow palnika/trybow ze statusow, dni tygodnia, komunikaty alarmow, teksty dialogow.

| id | PL |
|---|---|
| 2 | Woda użytkowa |
| 3 | Sterownik |
| 15 | Postój |
| 19 | Przepłukiwanie |
| 23 | Wyłączone |
| 24 | Chłodzenie |
| 30 | Ochrona kotła |
| 34 | Źródło blokuje |
| 36 | W tym trybie temperatura / zadawana jest automatycznie. |
| 46 | WODA |
| 48 | MAGAZYN PALIWA |
| 51 | HISTORIA ALARMÓW |
| 54 | TEST WYJŚĆ |
| 57 | SIEĆ |
| 62 | Ogrzewanie obwód 1 |
| 63 | Ogrzewanie obwód 2 |
| 64 | Ogrzewanie obwód 3 |
| 65 | Ogrzewanie obwód 4 |
| 72 | Historia alarmów |
| 73 | Język (Language)                             PL |
| 75 | Alarm dźwiękowy |
| 78 | Test wyjść |
| 80 | Sieć |
| 82 | igneoTouch v |
| 84 | Następny serwis  |
| 91 | pellets |
| 104 | Test pompy       |
| 106 |  |
| 120 | Test pompy       |
| 121 | Test mieszacza   |
| 208 | Zmiana kotła |
| 209 | Wpisz PIN |
| 213 | Poniedziałek |
| 215 | Środa |
| 216 | Czwartek |
| 217 | Piątek |
| 220 | Pn |
| 221 | Wt |
| 222 | Śr |
| 223 | Cz |
| 224 | Pt |
| 225 | Sb |
| 226 | Nd |
| 235 | Dm. |
| 242 | Pompa CO |
| 243 | Mieszacz CO |
| 245 | Powietrze wtórne |
| 263 | NR:  |
| 264 | KOD:  |
| 265 | Powstanie: |
| 266 | Potwierdz.: |
| 267 | AKTYWNY |
| 268 | NIEAKTYWNY |
| 269 | POTWIERDŹ |
| 334 | Ustaw datę |
| 335 | Styczeń /  / Luty /  / Marzec /  / Kwiecień /  / Maj /  / Cz |
| 336 | jasność= |
| 337 | obroty= |
| 338 | T. palnika= |
| 339 | Ciśnienie= |

(pierwsze 60; reszta w JSON)

- Napisy UTF-16 poza tablica wskaznikow (nie wskazywane przez zaden wpis): 11 (lista w JSON: `texts.strings_utf16_outside_table`).

## Parametry i tablice

| Przekroj | Wynik |
|---|---|
| PID w katalogu binarki (pid_matrix_655) | 655 |
| PID w modelu produktowym | 655 |
| w binarce, brak w modelu | 0 |
| w modelu, brak w katalogu binarki | 0 |
| PID z tablicy wierszy NASTAW poza modelem | 0 |
| PID bez klucza UI i bez wiersza tablicy | 98 |
| ... i bez odpytywania (poll_sequence) | 0 |

Zbiory PID binarki i modelu sa **identyczne** (655). Tablica wierszy NASTAW zawiera PID spoza katalogu 655: brak (znane z `firmware_row_table.json`: `pid_poza_macierza_655`).

## Alarmy

- Tablica alarmow w binarce: 68 kodow; model: 71. W binarce a nie w modelu: brak. W modelu a nie w tablicy binarki: [117, 121, 122] (model zawiera te kody jako rejestry/zarezerwowane z opisem 'Brak opisu'; **STRONG**, wymaga potwierdzenia w kotle).

## Bitmapy

- 188 bitmap; widziane w widgetach inwentarza emulatora: 120; wymienione w tablicach (MenuTree, menu_rows, role bitmap): 93; ani widziane, ani wymienione: 35 (zob. `RE_BINARKA_PELNA_MARTWE.md`); id bitmap pod kluczami 'bitmap' w modelu produktowym: 50.

## Napisy ASCII

- 850 przedzialow ASCII poza nazwami parametrow. Rodzaje: tekst ASCII=221, format printf=95, fragment tekstu ASCII=88, sciezka pliku (assert/debug)=17, nazwa parametru 0x3500 (angiel=1, nazwa parametru 0x3502 (angiel=1. Przeglad zawartosci i znaczenia w `RE_BINARKA_PELNA_ODKRYCIA.md`.
