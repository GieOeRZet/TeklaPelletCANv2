# Karta classic: pokrycie danych RE (element z inwentarza -> jest / brak / rozbiezny)

Stan: 2026-12-03 (uzupelnienia po audycie 2026-12-07: `docs/AUDYT_CLASSIC_2026-12-07.md`), karta bez zmiany wersji. Dane: inwentarze widgetow panelu (`widgets_inv_pass61_L0.json`, `..._cascade_fuelstore_L0.json`, `..._home_L0.json`), `www/layout.json`, `www/rules.json`; DOM karty zrzucany przez `tools/card_dev/coverage.js`, porownanie `tools/card_dev/coverage.py` (bitmapa: id + polozenie +-2 px, albo samo polozenie i rozmiar = bitmapa inna dla animacji/stanu; tekst: kotwica wg wyrownania +-5 px). Scenariusze: zerowy (jak stan kontrolny emulatora: `zerofull`/`zerocasc`) i `warunki`.

Werdykty: JEST | JEST(warunkowo) = widoczny w scenariuszu `warunki` | BRAK | ROZBIEZNY | OK(nie rysowany: osierocony) = widget z parent==0 (niepodpiety do drzewa; MEASURED, oryginal go nie rysuje) | LUKA(warunkowy) = vis=0 domyslnie, karta nie ma reguly (OPEN, dane RE nie podaja warunku).

## Wynik automatyczny: ocena rozbieznosci (reczna)
Pozostale ROZBIEZNY/BRAK to artefakty dopasowania lub scenariusza, nie bledy karty:
- Palnik bm109 (167,230), Magazyn bm30, Kaskada slave 2, Palnik tlen: scenariusz zerowy ma ustawione PID-y wlaczajace (0x2123, 0x3524, 0x351A); bm109/108 to dwie klatki strzalki w tym samym miejscu.
- CO1 teksty (238,45)/(313,45): trafiaja w wysrodkowana nazwe obwodu (falszywy trafiony); sa osierocone, nie rysowane.
- CO2-4 nazwa obwodu BRAK: scenariusz nie ma nazw (pusty tekst).
- Kociol bm13: scenariusz ustawia 0x370A=1 (bm11); domyslnie wg pid_matrix 3 -> bm13 (poprawiono domyslna karty z 2 na 3).
- HOME: elementy wskazane jako LUKA to pozycje nakladek/okien bez reguly w danych RE (`home_indicators.json`: reszta wskaznikow OPEN).

## Poprawki wynikajace z przegladu (MEASURED w emulatorze, 2026-12-03)
- Palnik: ikona rusztu i strzalki sa widoczne zawsze (vis=1 w kazdym stanie), karta ukrywala je przy 0x2276=0.
- CWU: kafel harmonogramu (347,112) zamiast 117 (CWU 3.2 -> 1.3 % metryki).
- Scenariusze zerowe DEV: domyslne maski programu (pid_matrix) i tryb CWU 0x2014=1 (eco) jak w emulatorze.
- Liczba pod wentylatorem = 0x2254, pod podajnikiem = 0x226D (nie 0x299C); `obroty=` przy 0x299D!=0; tlen = 0x2120/100; styk bm177 przy 0x2301=1, bm178 przy 0.
- Nie rysowane (osierocone): `wymagana temp.` (CO, CWU, Bufor), % bufora, `Ochrona kotla` (status CO), teksty czujnika radiowego, `#%` w naglowku.
- Bufor: teksty obok temperatur = 0x2280 (gora) i 0x2115 (dol).
- Nazwa obwodu: 3 czesci (0x2321/0x2325/0x2329), urywana na pierwszym NUL.
- Odczyt `read` oddaje surowe liczby modulu: dodano mnozniki `k` (0x2016 dC, 0x2120 setne, 0x200A-C dC) i `dc` dla nastaw CO.

## Listy nastaw, menu, okna (porownanie z modelem i zrzutami)
| Obszar | Zrodlo RE | Stan karty | Status |
|---|---|---|---|
| Listy nastaw (13 list, 214 wierszy: etykiety, PID, min/max/krok, typ edytora, poziom) | `data/device_model.json` -> `www/model.min.json`, `lists.json`, `list_dialogs.json`, `list_scales.json`, `menu_tree.json` | 0 rozbieznosci (`tools/card_dev/audit_dump.js` + `audit_lists.py`: liczba wierszy na poziom 0-3, etykiety, edytor, min/max, skala, opcje, instancje CO1-4), kolejnosc wg poziomu monotoniczna we wszystkich listach; poziomy 0-3 wg PIN | JEST (po poprawkach audytu 2026-12-07) |
| Wiersz Kociol idx 3 (`chart_or_special`, klucz 0x48, poziom 1) | `lists.json`, `firmware_row_table.json` (typ 5, opcja STATYSTYKI), emulator L2 | wiersz "Wentylator wspomagajacy [%]" z ikona bm 55 + okno charakterystyki 5 punktow (PID 0x2268/0x226E/0x226F/0x2275/0x227A) | JEST (MEASURED, audyt 2026-12-07; `docs/AUDYT_CLASSIC_2026-12-07.md`) |
| Widocznosc wierszy wg konfiguracji | `screens_config.json` | reguly ustawien Solary/Bufor to przesuniecie wierszy menu (teksty CO), nie wlasciwosc listy | brak reguly wewnatrz list |
| Okna liczby/wyboru/tekstu | zrzuty `list_*_dialogs_sheet` | metryki num/radio w tabeli DEV (porownanie arkuszowe, nie 1:1 pikselowe) | JEST (kosmetyka OPEN) |
| Okno Nazwa (CO1-4) | pomiar 2026-12-03 i 2026-12-07 (zrzut okna, uklad) | edytor tekstu + wartosc nazwy w wierszu (3 x u32 BE, modul >= 0.5.40) | JEST (INFERENCE: pelne zestawy znakow, wypelnienie biezaca nazwa) |
| Edytor SSID/hasla (Internet, klawiatura rolkowa) | `internet_editor.json` | nie zrobione (pole tylko do odczytu) | OPEN |
| Alarmy: lista + POTWIERDZ | `alarms.json`, ws `alarm_ack` | dziala; test prawdziwym klikiem myszy -> `teklapelletcanv2/alarm_ack n=4` | JEST |
| Home, menu, PIN, Paliwo, Zasilanie, Auto, Czas/Data, PROGRAM, Test wyjsc, Statystyki, Siec, Internet, Info | przeglad 0.5.31-0.5.38 | metryki % rozniacych sie pikseli w `docs/zrzuty_karta_dev/` | JEST (Czas/Data tylko podglad) |

### Pomiar edytora tekstu (Nazwa CO1), emulator, MEASURED
Okno: tytul, znak wybrany nad przyciskami, przyciski ^ v OK < (rzad 1) i ABC abc 123.0 ?!& (rzad 2), duzy OK. ^/v zmienia znak, OK dopisuje do bufora (bez zapisu), < kasuje ostatni, ABC startuje od A, abc od a, 123.0 od 0, ?!& od pierwszego ^ = `!`. Zapis dopiero po duzym OK: ramki 0x584 na 0x2321 (4 znaki, u32 big-endian) i 0x2325 (kolejne 4); sekwencja `BDDD`+`a0!` dala 0x42444444 i 0x61302100. Brak pelnych zestawow znakow cyfr/symboli i wartosci dla 3. czesci. **Zaimplementowano 2026-12-07** (`_nameDialog`, uklad wg zrzutu emulatora: przyciski 52x36 w y=177 i y=212, x = 40/91/142/193; modul >= 0.5.40 ma `WE_PLAIN` dla 0x2321..0x232A); pelne zestawy znakow poza A-Z/a-z/0-9 oraz wypelnienie biezaca nazwa to INFERENCE. Dla Internetu (0x3730..0x373B) edytor jest innym ukladem - OPEN.

## Tabele per ekran (automat)

### HOME (JEST=16, ROZBIEZNY=4, OK=9, LUKA=6)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x20016504 | img | 138,197 | 31 | 0 |  |  | JEST(warunkowo) |
| 0x20016530 | img | 207,197 | 32 | 0 |  |  | JEST(warunkowo) |
| 0x2001655c | img | 276,197 | 32 | 0 |  |  | JEST(warunkowo) |
| 0x20016588 | img | 345,197 | 32 | 1 |  |  | JEST |
| 0x200165b4 | img | 414,197 | 28 | 1 |  |  | JEST |
| 0x200165e0 | img | 86,229 | 51 | 1 |  |  | JEST |
| 0x2001660c | img | 86,229 | 52 | 1 |  |  | JEST |
| 0x20016638 | img | 360,7 | 181 | 0 |  |  | JEST(warunkowo) |
| 0x20016944 | txt | 20,0 | 475 | 1 | tak |  | ROZBIEZNY |
| 0x200169f0 | txt | 55,5 | 213 | 1 |  |  | JEST |
| 0x20016a24 | txt | 0,5 | 444 | 1 |  |  | JEST |
| 0x20017d38 | img | 19,15 | 184 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017d64 | img | 19,15 | 185 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017d90 | img | 10,10 | 70 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x2001918c | img | 83,11 | 23 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200191b8 | img | 170,11 | 23 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x2001b1c0 | txt | 403,6 | 458 | 0 |  |  | JEST(warunkowo) |
| 0x2001b1f8 | txt | 403,28 | 458 | 0 | tak |  | OK(nie rysowany: osierocony) |
| 0x2001b230 | txt | 115,6 | 458 | 0 |  |  | LUKA(warunkowy) |
| 0x2001b2d0 | img | 400,143 | 156 | 0 |  |  | LUKA(warunkowy) |
| 0x2001b2fc | img | 185,220 | 72 | 0 |  |  | ROZBIEZNY |
| 0x2001b328 | txt | 358,53 | 447 | 1 |  |  | JEST |
| 0x2001b360 | txt | 180,35 | 459 | 1 |  |  | JEST |
| 0x2001b398 | txt | 82,202 | 453 | 1 |  |  | JEST |
| 0x2001b3d0 | img | 398,53 | 122 | 1 |  |  | JEST |
| 0x2001b3fc | txt | 365,53 | 469 | 0 |  |  | ROZBIEZNY |
| 0x2001b430 | txt | 159,130 | 6 | 1 |  |  | JEST |
| 0x2001b6d0 | img | 363,118 | 158 | 0 |  |  | LUKA(warunkowy) |
| 0x2001b744 | txt | 368,110 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x2001b788 | img | 365,134 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x2001b84c | img | 75,4 | 154 | 0 |  |  | LUKA(warunkowy) |
| 0x2001b8d8 | txt | 247,33 | 454 | 0 | tak |  | OK(nie rysowany: osierocony) |
| 0x2001b91c | txt | 277,33 | 455 | 0 | tak |  | ROZBIEZNY |
| 0x2001b964 | txt | 322,33 | 456 | 0 | tak |  | OK(nie rysowany: osierocony) |
| 0x2001b9a8 | txt | 367,33 | 457 | 0 | tak |  | OK(nie rysowany: osierocony) |

### KOCIOL (JEST=17, LUKA=8, OK=1, BRAK=1)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 211,10 | 40 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 9,239 | 138 | 1 |  |  | JEST |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 1 |  |  | JEST |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016894 | img | 40,70 | 13 | 1 |  |  | BRAK |
| 0x20016918 | img | 398,53 | 122 | 1 |  |  | JEST |
| 0x20016944 | img | 40,235 | 35 | 0 |  |  | LUKA(warunkowy) |
| 0x200169b4 | txt | 180,65 | 459 | 1 |  |  | JEST |
| 0x200169ec | txt | 358,53 | 447 | 1 |  |  | JEST |
| 0x20016a24 | txt | 230,180 | 341 | 0 |  |  | LUKA(warunkowy) |
| 0x20016a5c | txt | 7,43 | 340 | 0 |  |  | LUKA(warunkowy) |
| 0x20016a94 | txt | 80,180 | 339 | 0 |  |  | LUKA(warunkowy) |
| 0x20016af8 | img | 81,237 | 105 | 0 |  | tak | JEST(warunkowo) |
| 0x20016b24 | img | 100,234 | 107 | 0 |  | tak | LUKA(warunkowy) |

### PALNIK (JEST=24, LUKA=10, OK=7, ROZBIEZNY=3)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 210,10 | 41 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 7,250 | 138 | 0 |  |  | LUKA(warunkowy) |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 0 |  |  | LUKA(warunkowy) |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016894 | img | 40,90 | 17 | 1 |  |  | JEST |
| 0x200168c0 | img | 167,230 | 109 | 0 |  |  | ROZBIEZNY |
| 0x200168ec | img | 167,230 | 108 | 1 |  |  | JEST |
| 0x20016944 | img | 40,235 | 38 | 0 |  |  | LUKA(warunkowy) |
| 0x20016980 | img | 81,235 | 42 | 0 |  |  | JEST(warunkowo) |
| 0x200169bc | img | 122,235 | 67 | 0 |  |  | LUKA(warunkowy) |
| 0x200169f8 | img | 1,235 | 8 | 0 |  |  | JEST(warunkowo) |
| 0x20016a34 | img | 161,235 | 59 | 1 |  |  | JEST(bm inna: animacja/stan) |
| 0x20016ae8 | txt | 270,50 | 345 | 1 |  |  | JEST |
| 0x20016b20 | txt | 270,100 | 344 | 1 |  |  | JEST |
| 0x20016b58 | txt | 270,75 | 343 | 1 |  |  | JEST |
| 0x20016b90 | txt | 270,125 | 336 | 1 |  |  | JEST |
| 0x20016bc8 | txt | 5,200 | 460 | 0 |  |  | JEST(warunkowo) |
| 0x20016c70 | txt | 38,200 | 460 | 0 |  |  | LUKA(warunkowy) |
| 0x20016ca8 | txt | 145,200 | 460 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016d18 | txt | 270,150 | 342 | 0 |  | tak | ROZBIEZNY |
| 0x20016dc0 | txt | 270,175 | 338 | 1 |  |  | JEST |
| 0x20016df8 | txt | 270,200 | 337 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016ea0 | txt | 160,125 | 374 | 0 |  | tak | JEST(warunkowo) |
| 0x20016ed8 | txt | 103,127 | 457 | 1 |  |  | JEST |
| 0x20017014 | img | 0,0 | 80 | 1 | tak |  | ROZBIEZNY |
| 0x20017178 | txt | 300,2 | 426 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200171ac | txt | 340,2 | 427 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200171e0 | txt | 380,2 | 428 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200172d0 | img | 9,10 | 186 | 0 | tak |  | OK(nie rysowany: osierocony) |
| 0x200172fc | img | 9,10 | 187 | 0 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017328 | img | 0,0 | 70 | 0 | tak |  | OK(nie rysowany: osierocony) |

### OGRZEWANIE1 (JEST=29, LUKA=8, OK=5, ROZBIEZNY=2)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 179,10 | 42 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 9,239 | 138 | 1 |  |  | JEST |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 1 |  |  | JEST |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016898 | img | 80,113 | 148 | 1 |  |  | JEST |
| 0x200168c4 | img | 111,113 | 149 | 1 |  |  | JEST |
| 0x200168f0 | img | 123,113 | 149 | 1 |  |  | JEST |
| 0x2001691c | img | 135,113 | 149 | 1 |  |  | JEST |
| 0x20016948 | img | 147,113 | 149 | 1 |  |  | JEST |
| 0x20016974 | img | 159,113 | 149 | 1 |  |  | JEST |
| 0x200169a0 | img | 171,113 | 149 | 1 |  |  | JEST |
| 0x200169cc | img | 183,113 | 149 | 1 |  |  | JEST |
| 0x200169f8 | img | 195,113 | 149 | 1 |  |  | JEST |
| 0x20016a24 | img | 207,113 | 149 | 1 |  |  | JEST |
| 0x20016a50 | img | 219,113 | 150 | 1 |  |  | JEST |
| 0x20016a7c | img | 255,70 | 177 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016aa8 | img | 255,70 | 178 | 0 |  | tak | LUKA(warunkowy) |
| 0x20017584 | txt | 357,60 | 447 | 0 |  | tak | LUKA(warunkowy) |
| 0x200175c8 | txt | 235,52 | 446 | 0 |  | tak | JEST(warunkowo) |
| 0x2001760c | txt | 23,80 | 447 | 0 |  | tak | LUKA(warunkowy) |
| 0x20017650 | txt | 71,80 | 448 | 1 |  | tak | JEST |
| 0x20017694 | txt | 429,195 | 451 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200176d8 | txt | 238,45 | 454 | 1 | tak |  | ROZBIEZNY |
| 0x2001771c | txt | 268,45 | 455 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017764 | txt | 313,45 | 456 | 1 | tak |  | ROZBIEZNY |
| 0x200177a8 | txt | 358,45 | 457 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200177ec | txt | 230,170 | 30 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017820 | img | 423,62 | 130 | 1 |  |  | JEST |
| 0x20017878 | img | 40,237 | 105 | 0 |  | tak | JEST(warunkowo) |
| 0x200178a4 | img | 59,234 | 107 | 0 |  | tak | LUKA(warunkowy) |
| 0x200181ac | txt | 138,45 | 468 | 1 |  | tak | JEST(warunkowo) |

### OGRZEWANIE2 (JEST=30, LUKA=6, OK=7, BRAK=1)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 179,10 | 43 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 9,239 | 138 | 1 |  |  | JEST |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 1 |  |  | JEST |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016898 | img | 80,113 | 148 | 1 |  |  | JEST |
| 0x200168c4 | img | 111,113 | 149 | 1 |  |  | JEST |
| 0x200168f0 | img | 123,113 | 149 | 1 |  |  | JEST |
| 0x2001691c | img | 135,113 | 149 | 1 |  |  | JEST |
| 0x20016948 | img | 147,113 | 149 | 1 |  |  | JEST |
| 0x20016974 | img | 159,113 | 149 | 1 |  |  | JEST |
| 0x200169a0 | img | 171,113 | 149 | 1 |  |  | JEST |
| 0x200169cc | img | 183,113 | 149 | 1 |  |  | JEST |
| 0x200169f8 | img | 195,113 | 149 | 1 |  |  | JEST |
| 0x20016a24 | img | 207,113 | 149 | 1 |  |  | JEST |
| 0x20016a50 | img | 219,113 | 150 | 1 |  |  | JEST |
| 0x20016a7c | img | 255,70 | 177 | 0 |  | tak | JEST(warunkowo) |
| 0x20016aa8 | img | 255,70 | 178 | 0 |  | tak | JEST(warunkowo) |
| 0x20017584 | txt | 357,60 | 447 | 0 |  | tak | LUKA(warunkowy) |
| 0x200175c8 | txt | 235,52 | 446 | 0 |  | tak | LUKA(warunkowy) |
| 0x2001760c | txt | 23,80 | 447 | 0 |  | tak | LUKA(warunkowy) |
| 0x20017650 | txt | 71,80 | 448 | 1 |  | tak | JEST |
| 0x20017694 | txt | 429,195 | 451 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200176d8 | txt | 238,45 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x2001771c | txt | 268,45 | 455 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017764 | txt | 313,45 | 456 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200177a8 | txt | 358,45 | 457 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200177ec | txt | 230,170 | 30 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017820 | img | 423,62 | 130 | 1 |  |  | JEST |
| 0x20017878 | img | 40,237 | 105 | 0 |  | tak | JEST(warunkowo) |
| 0x200178a4 | img | 59,234 | 107 | 0 |  | tak | JEST(warunkowo) |
| 0x200181ac | txt | 138,45 | 468 | 1 |  | tak | BRAK |

### OGRZEWANIE3 (JEST=26, LUKA=10, OK=7, BRAK=1)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 179,10 | 44 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 9,239 | 138 | 1 |  |  | JEST |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 1 |  |  | JEST |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016898 | img | 80,113 | 148 | 1 |  |  | JEST |
| 0x200168c4 | img | 111,113 | 149 | 1 |  |  | JEST |
| 0x200168f0 | img | 123,113 | 149 | 1 |  |  | JEST |
| 0x2001691c | img | 135,113 | 149 | 1 |  |  | JEST |
| 0x20016948 | img | 147,113 | 149 | 1 |  |  | JEST |
| 0x20016974 | img | 159,113 | 149 | 1 |  |  | JEST |
| 0x200169a0 | img | 171,113 | 149 | 1 |  |  | JEST |
| 0x200169cc | img | 183,113 | 149 | 1 |  |  | JEST |
| 0x200169f8 | img | 195,113 | 149 | 1 |  |  | JEST |
| 0x20016a24 | img | 207,113 | 149 | 1 |  |  | JEST |
| 0x20016a50 | img | 219,113 | 150 | 1 |  |  | JEST |
| 0x20016a7c | img | 255,70 | 177 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016aa8 | img | 255,70 | 178 | 0 |  | tak | LUKA(warunkowy) |
| 0x20017584 | txt | 357,60 | 447 | 0 |  | tak | LUKA(warunkowy) |
| 0x200175c8 | txt | 235,52 | 446 | 0 |  | tak | LUKA(warunkowy) |
| 0x2001760c | txt | 23,80 | 447 | 0 |  | tak | LUKA(warunkowy) |
| 0x20017650 | txt | 71,80 | 448 | 1 |  | tak | JEST |
| 0x20017694 | txt | 429,195 | 451 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200176d8 | txt | 238,45 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x2001771c | txt | 268,45 | 455 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017764 | txt | 313,45 | 456 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200177a8 | txt | 358,45 | 457 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200177ec | txt | 230,170 | 30 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017820 | img | 423,62 | 130 | 1 |  |  | JEST |
| 0x20017878 | img | 40,237 | 105 | 0 |  | tak | LUKA(warunkowy) |
| 0x200178a4 | img | 59,234 | 107 | 0 |  | tak | LUKA(warunkowy) |
| 0x200181ac | txt | 138,45 | 468 | 1 |  | tak | BRAK |

### OGRZEWANIE4 (JEST=26, LUKA=10, OK=7, BRAK=1)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 179,10 | 45 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 9,239 | 138 | 1 |  |  | JEST |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 1 |  |  | JEST |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016898 | img | 80,113 | 148 | 1 |  |  | JEST |
| 0x200168c4 | img | 111,113 | 149 | 1 |  |  | JEST |
| 0x200168f0 | img | 123,113 | 149 | 1 |  |  | JEST |
| 0x2001691c | img | 135,113 | 149 | 1 |  |  | JEST |
| 0x20016948 | img | 147,113 | 149 | 1 |  |  | JEST |
| 0x20016974 | img | 159,113 | 149 | 1 |  |  | JEST |
| 0x200169a0 | img | 171,113 | 149 | 1 |  |  | JEST |
| 0x200169cc | img | 183,113 | 149 | 1 |  |  | JEST |
| 0x200169f8 | img | 195,113 | 149 | 1 |  |  | JEST |
| 0x20016a24 | img | 207,113 | 149 | 1 |  |  | JEST |
| 0x20016a50 | img | 219,113 | 150 | 1 |  |  | JEST |
| 0x20016a7c | img | 255,70 | 177 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016aa8 | img | 255,70 | 178 | 0 |  | tak | LUKA(warunkowy) |
| 0x20017584 | txt | 357,60 | 447 | 0 |  | tak | LUKA(warunkowy) |
| 0x200175c8 | txt | 235,52 | 446 | 0 |  | tak | LUKA(warunkowy) |
| 0x2001760c | txt | 23,80 | 447 | 0 |  | tak | LUKA(warunkowy) |
| 0x20017650 | txt | 71,80 | 448 | 1 |  | tak | JEST |
| 0x20017694 | txt | 429,195 | 451 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200176d8 | txt | 238,45 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x2001771c | txt | 268,45 | 455 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017764 | txt | 313,45 | 456 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200177a8 | txt | 358,45 | 457 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200177ec | txt | 230,170 | 30 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20017820 | img | 423,62 | 130 | 1 |  |  | JEST |
| 0x20017878 | img | 40,237 | 105 | 0 |  | tak | LUKA(warunkowy) |
| 0x200178a4 | img | 59,234 | 107 | 0 |  | tak | LUKA(warunkowy) |
| 0x200181ac | txt | 138,45 | 468 | 1 |  | tak | BRAK |

### CWU (JEST=19, LUKA=4, OK=2)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 216,10 | 46 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 9,239 | 138 | 0 |  |  | LUKA(warunkowy) |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 1 |  |  | JEST |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016894 | img | 48,240 | 138 | 0 |  |  | JEST(warunkowo) |
| 0x200168d0 | img | 100,60 | 179 | 1 |  |  | JEST |
| 0x200168fc | img | 117,85 | 175 | 1 |  |  | JEST |
| 0x20016928 | img | 120,140 | 62 | 1 |  |  | JEST |
| 0x20017404 | txt | 180,50 | 459 | 1 |  |  | JEST |
| 0x2001743c | txt | 352,65 | 447 | 1 |  |  | JEST |
| 0x20017474 | txt | 429,195 | 451 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200174d0 | img | 423,67 | 126 | 1 |  |  | JEST |

### SOLARY (JEST=19, LUKA=5, OK=1)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 208,10 | 49 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 9,239 | 138 | 0 |  |  | LUKA(warunkowy) |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 0 |  |  | LUKA(warunkowy) |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x200168c0 | img | 163,57 | 179 | 1 |  |  | JEST |
| 0x200168ec | img | 80,57 | 172 | 1 |  |  | JEST |
| 0x20016918 | img | 183,115 | 62 | 1 |  |  | JEST |
| 0x20016944 | txt | 280,110 | 17 | 1 |  |  | JEST |
| 0x20016978 | txt | 0,52 | 461 | 1 |  |  | JEST |
| 0x200169b0 | txt | 0,168 | 461 | 1 |  |  | JEST |
| 0x200169e8 | txt | 256,57 | 462 | 1 |  |  | JEST |
| 0x20016a20 | txt | 258,154 | 463 | 1 |  |  | JEST |

### BUFOR (JEST=18, LUKA=7, OK=3)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 213,10 | 47 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 9,239 | 139 | 1 |  |  | JEST |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 0 |  |  | LUKA(warunkowy) |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016894 | img | 77,65 | 179 | 1 |  |  | JEST |
| 0x200168c0 | img | 115,78 | 15 | 1 |  |  | JEST |
| 0x200168ec | txt | 0,135 | 465 | 1 |  |  | JEST |
| 0x20016924 | txt | 320,143 | 464 | 1 |  | tak | JEST |
| 0x2001695c | txt | 0,50 | 465 | 1 |  |  | JEST |
| 0x20016994 | txt | 320,58 | 464 | 1 |  | tak | JEST |
| 0x200169cc | txt | 0,80 | 451 | 0 |  |  | LUKA(warunkowy) |
| 0x20016a04 | txt | 0,120 | 451 | 0 |  |  | LUKA(warunkowy) |
| 0x20016a3c | txt | 0,160 | 451 | 0 |  |  | LUKA(warunkowy) |
| 0x20016a74 | txt | 75,118 | 452 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x20016aac | txt | 416,195 | 451 | 1 | tak |  | OK(nie rysowany: osierocony) |

### KASKADA (JEST=27, LUKA=12, OK=1, ROZBIEZNY=1)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 201,10 | 58 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 7,250 | 138 | 0 |  |  | LUKA(warunkowy) |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 0 |  |  | LUKA(warunkowy) |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016894 | img | 460,205 | 68 | 0 |  | tak | JEST(warunkowo) |
| 0x200168c0 | img | 460,205 | 25 | 0 |  | tak | JEST(warunkowo) |
| 0x200168ec | txt | 205,195 | 348 | 1 |  | tak | JEST |
| 0x20016924 | txt | 320,195 | 460 | 0 |  | tak | JEST(warunkowo) |
| 0x200169d8 | txt | 50,180 | 493 | 1 |  | tak | JEST |
| 0x20016a10 | txt | 50,100 | 494 | 1 |  | tak | JEST |
| 0x20016a48 | txt | 75,90 | 493 | 1 |  | tak | JEST |
| 0x20016a80 | txt | 80,150 | 493 | 1 |  | tak | JEST |
| 0x20016ab8 | img | 58,70 | 14 | 1 |  | tak | JEST |
| 0x20016b74 | txt | 150,180 | 493 | 1 |  | tak | JEST |
| 0x20016bac | txt | 150,100 | 494 | 1 |  | tak | JEST |
| 0x20016be4 | txt | 175,90 | 493 | 1 |  | tak | JEST |
| 0x20016c1c | txt | 180,150 | 493 | 1 |  | tak | JEST |
| 0x20016c54 | img | 158,70 | 14 | 1 |  | tak | JEST |
| 0x20016d10 | txt | 250,180 | 493 | 0 |  | tak | JEST(warunkowo) |
| 0x20016d48 | txt | 250,100 | 494 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016d80 | txt | 275,90 | 493 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016db8 | txt | 280,150 | 493 | 0 |  | tak | ROZBIEZNY |
| 0x20016df0 | img | 258,70 | 14 | 0 |  | tak | JEST(warunkowo) |
| 0x20016eac | txt | 350,180 | 493 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016ee4 | txt | 350,100 | 494 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016f1c | txt | 375,90 | 493 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016f54 | txt | 380,150 | 493 | 0 |  | tak | LUKA(warunkowy) |
| 0x20016f8c | img | 358,70 | 14 | 0 |  | tak | LUKA(warunkowy) |

### MAGAZYN (JEST=16, LUKA=6, OK=1, ROZBIEZNY=1)

| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |
|---|---|---|---|---|---|---|---|
| 0x200160dc | txt | 166,10 | 48 | 1 |  |  | JEST |
| 0x20016154 | txt | 12,6 | 436 | 1 |  |  | JEST |
| 0x2001621c | img | 390,9 | 94 | 1 |  |  | JEST |
| 0x20016248 | img | 350,10 | 162 | 0 |  |  | LUKA(warunkowy) |
| 0x20016274 | txt | 439,0 | 454 | 1 | tak |  | OK(nie rysowany: osierocony) |
| 0x200162f8 | img | 7,250 | 138 | 0 |  |  | LUKA(warunkowy) |
| 0x20016368 | img | 344,225 | 159 | 1 |  |  | JEST |
| 0x200163c0 | img | 37,226 | 171 | 1 |  |  | JEST |
| 0x200163ec | img | 77,226 | 171 | 1 |  |  | JEST |
| 0x20016418 | img | 117,226 | 171 | 1 |  |  | JEST |
| 0x20016444 | img | 157,226 | 171 | 1 |  |  | JEST |
| 0x20016470 | img | 197,226 | 171 | 1 |  |  | JEST |
| 0x2001673c | img | 366,127 | 158 | 0 |  |  | LUKA(warunkowy) |
| 0x200167b0 | txt | 371,119 | 466 | 0 |  |  | LUKA(warunkowy) |
| 0x200167f4 | img | 368,143 | 63 | 0 |  |  | LUKA(warunkowy) |
| 0x20016894 | img | 100,80 | 0 | 1 |  |  | JEST |
| 0x200168c0 | img | 40,235 | 42 | 0 |  | tak | LUKA(warunkowy) |
| 0x200168fc | img | 1,235 | 36 | 0 |  | tak | JEST(warunkowo) |
| 0x20016938 | img | 170,106 | 30 | 0 |  | tak | ROZBIEZNY |
| 0x20016964 | img | 170,106 | 29 | 1 |  | tak | JEST |
| 0x20016990 | img | 370,157 | 30 | 0 |  | tak | JEST(warunkowo) |
| 0x200169bc | img | 370,157 | 29 | 0 |  | tak | JEST(warunkowo) |
