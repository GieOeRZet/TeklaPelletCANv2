# Przegląd karty classic 1:1 (2026-12-03)

Metryka: % pikseli 480x272 o różnicy jasności > 40 względem zrzutu oryginalnego panelu (emulator FW2213TK), narzędzia `tools/card_dev` (`compare.js`, `compare.py`; scenariusze wartości w `tools/card_dev/scen/`: `lists`, `fuel`, `power`, `prog`, `kociol`, `palnik` ustawiają wartości jak na zrzucie oryginału). „Przed" = karta z commitu 36673b6 zmierzona **tymi samymi** scenariuszami i zrzutami odniesienia, „po" = stan bieżący. Arkusze `sheet_N.png` = [karta | oryginał | różnica].

| ekran / okno | przed % | po % |
|---|---|---|
| program | 13.3 | 2.9 |
| auto | 12.0 | 6.4 |
| power | 8.8 | 2.4 |
| dzien | 8.1 | 2.2 |
| fuel | 8.0 | 1.2 |
| stat | 7.8 | 6.6 |
| cfg | 7.3 | 6.0 |
| pin | 7.0 | 1.5 |
| co1_set | 6.9 | 5.9 |
| num | 6.8 | 4.9 |
| palnik_set | 6.0 | 5.4 |
| cwu_set | 5.9 | 5.1 |
| kociol_set | 5.7 | 5.1 |
| test | 5.0 | 4.8 |
| menu_l1 | 4.8 | 3.5 |
| menu | 4.3 | 3.0 |
| palnik | 4.0 | 3.4 |
| cwu | 3.7 | 3.2 |
| radio | 3.7 | 2.4 |
| bufor | 2.8 | 1.9 |
| solary | 2.5 | 1.7 |
| inet | 2.4 | 2.2 |
| home | 2.3 | 2.3 |
| siec | 2.3 | 2.1 |
| kociol | 2.2 | 1.7 |
| co2 | 2.0 | 1.4 |
| co1 | 2.0 | 1.4 |
| kaskada | 2.0 | 1.1 |
| magazyn | 1.9 | 1.1 |
| data | brak (nowe okno) | 2.6 |
| czas | brak (nowe okno) | 1.4 |

Uwagi: pozostałe różnice w listach/menu/ekranach to głównie antyaliasing i wysokość glifów czcionki (oryginał ma własną czcionkę bitmapową, karta Roboto Condensed; wymiary i położenia zgodne co do 1 px) oraz wartości, których scenariusz nie odtwarza (statystyki 5678, harmonogram). `auto` i `data`/`czas` mają dodatkowo inną wysokość liter tytułu/tekstu oryginału.
