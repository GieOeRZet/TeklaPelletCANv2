# RE binarki pelnej: MARTWE I NIEUZYWANE (etap 4)

Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN / REJECTED. Binarka: `analiza/FW2213TK_kopia.bin` (SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`, 2 031 616 B, RAW 0 -> RT 0x08010000). Generowane przez `analiza/tools/bin_report.py` z `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/`.

Dane: `binarka_pelna/martwe_nieuzywane.json`. Wszystko tu to **INFERENCE** (nieobecnosc odwolan w grafie statycznym i w inwentarzach emulatora), nie dowod, ze element nie jest uzyty.

| Kategoria | Liczba |
|---|---|
| funkcje martwe 'scisle' (adres nigdzie nie wystepuje) | 128 |
| funkcje martwe 'przechodnio' | 151 |
| napisy UI niewidziane i niewymienione w tablicach | 73 |
| bitmapy niewidziane i niewymienione | 35 |
| napisy UTF-16 poza tablica wskaznikow | 11 |
| PID bez UI, wiersza i odpytywania | 0 |

## Funkcje

Martwa = nieosiagalna z wektorow, funkcji wykonanych w emulatorze i tablic wskaznikow z odwolaniem. Hipoteza przeznaczenia jest ogolna (z podsystemu i rozmiaru); konkretna rola wymaga emulacji. Najwieksze 'scisle':

| adres RT | rozmiar | podsystem | zrodlo odkrycia | hipoteza (co moze sie przydac) |
|---|---|---|---|---|
| 0x8021a20 | 10076 | RTC | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x803c2b8 | 3464 | UI | emul/doc | funkcja UI poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwisowy) |
| 0x803c2d2 | 3438 | UI | emul/doc | funkcja UI poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwisowy) |
| 0x80101ac | 3132 | boot/sterowniki | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x80a4fe4 | 2086 | UI | gapfill | funkcja UI poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwisowy) |
| 0x8067826 | 1954 | boot/sterowniki | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x803c94c | 1780 | grafika | emul/doc | funkcja grafika poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwi |
| 0x803c964 | 1756 | grafika | emul/doc | funkcja grafika poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwi |
| 0x804fcd4 | 1702 | grafika | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x80359bc | 700 | nieokreslone | emul/doc | funkcja nieokreslone poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb  |
| 0x806d304 | 620 | nieokreslone | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x806d308 | 620 | nieokreslone | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x8035a88 | 496 | nieokreslone | emul/doc | funkcja nieokreslone poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb  |
| 0x805d0b8 | 388 | UI | emul/doc | funkcja UI poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwisowy) |
| 0x8045d70 | 364 | nieokreslone | gapfill | funkcja nieokreslone poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb  |
| 0x806d3c4 | 336 | nieokreslone | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x805f2bc | 316 | UI | emul/doc | funkcja UI poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwisowy) |
| 0x8042a70 | 292 | grafika | emul/doc | funkcja grafika poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwi |
| 0x8063ffc | 226 | nieokreslone | gapfill | funkcja nieokreslone poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb  |
| 0x803c178 | 222 | UI | emul/doc | funkcja UI poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwisowy) |
| 0x8038aa2 | 218 | nieokreslone | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x804b9e4 | 168 | UI | emul/doc | funkcja UI poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb serwisowy) |
| 0x804d7e6 | 142 | parametry/NVM | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x807412a | 138 | UI | orphan | kandydat na funkcje (znaleziony po prologu), nikt nie odwoluje sie do adresu; moze byc fragmentem lub pozostal |
| 0x8034380 | 128 | nieokreslone | emul/doc | funkcja nieokreslone poza grafem wywolan (INFERENCE); moze byc wariantem obslugi (inny model kotla/jezyk/tryb  |

Najwieksze 'przechodnio':

| adres RT | rozmiar | podsystem |
|---|---|---|
| 0x803e358 | 16348 | grafika |
| 0x803ec84 | 14000 | UI |
| 0x803f3a0 | 12180 | UI |
| 0x803fb04 | 10288 | UI |
| 0x80473a6 | 8132 | boot/sterowniki |
| 0x803d68a | 5544 | UI |
| 0x8042bda | 3208 | UI |
| 0x8050e8c | 496 | UI |
| 0x8050e62 | 494 | UI |
| 0x80513e8 | 452 | parametry/NVM |
| 0x804cabc | 378 | parametry/NVM |
| 0x8045d72 | 362 | nieokreslone |
| 0x804a6f8 | 356 | UI |
| 0x804b0a8 | 356 | UI |
| 0x804b928 | 356 | UI |

Pelne listy (z hipoteza i flaga wykonania w emulatorze) w JSON. `executed_in_emulator` dla martwych jest zawsze falszem z definicji (wykonane = korzen).

## Napisy UI (niewidziane w emulatorze, niewymienione w tablicach)

Przykladowe (model produktowy ma niektore jako dynamiczne statusy/dni; kolumna 'w modelu'):

| id | PL | EN | w modelu |
|---|---|---|---|
| 3 | Sterownik | Controller | False |
| 4 | Palnik | Burner | True |
| 7 | Czyszczenie | Cleaning | True |
| 8 | Rozpalanie | Firing up | True |
| 9 | Rozżarzanie | Incandescing | True |
| 10 | Moc 1 | Power 1 | True |
| 11 | Moc 2 | Power 2 | True |
| 13 | Wygaszanie | Burning off | True |
| 15 | Postój | Standby | False |
| 21 | Przegrzanie | Overheat | True |
| 22 | Woda max | Max water | True |
| 23 | Wyłączone | Switched off | False |
| 24 | Chłodzenie | Cooling | False |
| 25 | Test | Test | True |
| 27 | Grzanie | Heating | True |
| 28 | Wybieg | Overrun | True |
| 29 | Oczekiwanie | Waiting | True |
| 31 | Alarm | Alarm | True |
| 32 | Stop | Stop | True |
| 33 | Lato | Summer | True |
| 34 | Źródło blokuje | Source is blocking | False |
| 38 | EKRAN GŁ. | MAIN | True |
| 84 | Następny serwis  | Next service at  | False |
| 85 | Podaj paliwo | Give fuel | True |
| 87 | Powietrze MIN (moc 20%) | Air min (power 20%) | True |
| 88 | Powietrze MIN (moc 100%) | Air max (power 100%) | True |
| 91 | pellets | pellets | False |
| 92 | drewno | wood | True |
| 104 | Test pompy       | Pump test | False |
| 120 | Test pompy       | Pump test | False |
| 121 | Test mieszacza   | Mixing valve test | False |
| 214 | Wtorek | Tuesday | True |
| 215 | Środa | Wednesday | False |
| 216 | Czwartek | Thursday | False |
| 217 | Piątek | Friday | False |
| 218 | Sobota | Saturday | True |
| 219 | Niedziela | Sunday | True |
| 245 | Powietrze wtórne | Air secondary | False |
| 269 | POTWIERDŹ | CONFIRM | False |
| 271 | Przegrzanie procesora | CPU overheating | True |
| 274 | Przegrzanie palnika | Burner overheating | True |
| 277 | Reset procesora | CPU reset | True |
| 278 | STB | STB | True |
| 287 | Zwarcie czujnika CWU | Short HW sensor | True |
| 288 | Przerwa czujnika CWU | HW Sensor break | True |

(pierwsze 45 z 73; reszta w JSON). Kandydaci faktycznie nieuzywani: te z `w modelu = False`: 33.

## Bitmapy niewidziane i niewymienione

id: 1, 2, 3, 4, 5, 6, 7, 10, 16, 18, 26, 33, 43, 44, 45, 57, 102, 103, 104, 110, 117, 118, 125, 144, 145, 146, 147, 151, 152, 160, 161, 164, 166, 182, 183. Hipoteza: warianty ikon (rozne stany/kolory) lub elementy nie uzyte na ekranach panelu w emulowanych stanach; podglad: `data/bitmaps/png/NNN.png` i plansze `sheet_*.png`. Moga sie przydac klientom jako ikony stanow (do oceny wizualnej przez wlasciciela).

## Napisy UTF-16 poza tablica wskaznikow

| RAW | dlugosc | tekst |
|---|---|---|
| 0x1523a | 18 | '¡\xa04ÌPQRS' |
| 0x1524c | 20 | '2¡\xa04ûüýþú' |
| 0x2e610 | 16 | 'ÕÖ×ØÙÚÛ' |
| 0x3bdf0 | 14 | '¶ÕôĒıŏ' |
| 0x4140c | 16 | 'ÕÖ×ØÙÚÛ' |
| 0x415bc | 16 | '¿ÀÁÂÃÄÅ' |
| 0x415cc | 16 | 'èéêëìíî' |
| 0x6f5c4 | 8 | 'ŬŭŮ' |
| 0x6f5dc | 8 | '¯²µ' |
| 0x6f628 | 8 | 'ŬŭŮ' |
| 0x6f640 | 8 | '¯²µ' |


## Sprawdzenie odwolan do tablic (INFERENCE; brak trafienia nie jest dowodem martwoty)

| tablica | zakres RAW | funkcje ze stala wskazujaca w zakres |
|---|---|---|
| tablica wierszy NASTAW 0x3F028 | 0x3f028..0x3fbc8 | 0 |
| druga kopia tablicy wierszy 0x4868C | 0x4868c..0x4922c | 0 |
| 9 krzywych 100x u16 0x15A50 | 0x15a50..0x1617c | 0 |
| MenuTree 0x42348 | 0x42348..0x423c6 | 0 |
| tablica alarmow 0x4098C | 0x4098c..0x40a9c | 0 |
| nazwy modeli kotla 0x14540 | 0x14540..0x14700 | 0 |
| nazwy wezlow CAN 0xFB4C | 0xfb4c..0xfd7c | 0 |
| tablica nazw wezlow 0x47104 | 0x47104..0x47120 | 0 |

Zadna z tablic, w tym na pewno uzywane (MenuTree, alarmy), nie ma bezposredniej stalej-adresu w pulach: kod adresuje je inaczej (baza + przesuniecie lub adres wyliczony). Sprawdzenie jest zatem **niekonkluzywne**; druga kopia tablicy wierszy (0x4868C) pozostaje OPEN (martwy duplikat albo wariant dla innego modelu).

## Parametry

Kazdy z 655 PID ma klucz UI, wiersz tablicy NASTAW albo jest w sekwencji odpytywania (liczba 'bez wszystkiego' = 0). 187 PID nie jest czytanych przez UI (RAPORT AUDYT_BINARKA_VS_MODEL), ale kazdy jest odpytywany przez panel: to znaczy, ze panel zbiera dane, ktorych nie wyswietla (rejestry/znaczniki alarmow, kopie instancji CO2-CO4, wersje modulow); mozliwe do uzycia przez klientow.
