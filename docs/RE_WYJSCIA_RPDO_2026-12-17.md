# Mapa wyjść testowych → ramki RPDO (pomiar na naszym emulatorze, 2026-12-17)

Źródło: nasz emulator `UiSession` (Unicorn, FW2213TK), skrypt `analiza/tools/outtest_rpdo_map.py`, dane `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/outputs_rpdo_map.json` (22 pozycji; 20 z bezpośrednią różnicą ramki, 2 bez różnicy). Metoda: rozruch, heartbeat modułów `0x56/0x57`, baza ramek TX po 6500 tikach, wymuszenie PID testu = 2 (ZAŁ) przez RX `0x584`, 6500 tików, różnica ramek względem bazy (ramki `0x584/0x6xx` pominięte). Etykieta: **MEASURED (emulator)** dla 20 pozycji, w których wymuszenie spowodowało różnicę ramek (łącznie 28 różnic ramek). Dwie pozycje — pompa CO1 (`0x229D`) i pompa kotłowa (`0x2286`) — nie zmieniły ramki, ponieważ odpowiadające im bity były już aktywne w bazie. Ich mapowanie nie zostało w tym przebiegu niezależnie wyizolowane; nie zaliczam ich do 20 bezpośrednio zmierzonych mapowań. Wynik dla pozostałych pozycji jest zgodny z mapą z `estyma_re` (`PROTOKOL_CAN.md` §7c), którą potraktowałem jako hipotezę do sprawdzenia. Nic nie zapisano do prawdziwego kotła ani modułów.

## Mapa (wartość testu 2 = wymuszone ZAŁ)
Baza `0x256` = `22 08 20 00` (pompa CO1 `B0 0x02` i pompa kotła `B0 0x20` są ZAŁ w bazie — dlatego test = 2 nie zmienia ramki; ich bit gaśnie przy teście = 1).

| wyjście (PID testu) | ramka | bajt.bit / wartość |
|---|---|---|
| Pompa CO1 (`0x229D`) | `0x256` | B0 0x02 (w bazie ZAŁ; **brak różnicy — mapowanie nieizolowane**) |
| Mieszacz CO1 (`0x214A`) | `0x256` | B0 0x04 (kierunek 2; `22`→`26`) |
| Pompa CWU (`0x2296`) | `0x256` | B0 0x10 (`22`→`32`) |
| Pompa kotła (`0x2286`) | `0x256` | B0 0x20 (w bazie ZAŁ) |
| Mieszacz CO2 (`0x214B`) | `0x256` | B0 0x40 (`22`→`62`) |
| Pompa CO2 (`0x229E`) | `0x256` | B1 0x04 (`08`→`0C`) |
| Ruszt (`0x2279`) | `0x256` | B1 0x10 (`08`→`10`: jednocześnie gaśnie B1 0x08) |
| Zapalarka (`0x2284`) | `0x256` | B1 0x20 (`08`→`28`) |
| Podajnik palnika (`0x2295`) | `0x356` | B2 0x01 |
| Podajnik zasobnika (`0x2259`) | `0x456` | B0 0x01 |
| Wentylator spalin (`0x2293`) | `0x456` | B2–3 = `0x02C0` = 704 (u16 LE) |
| Dmuchawa (`0x2283`) | `0x201` (węzeł 1) | B2–3 = `0x0E10` = 3600 = 100 % · 36 |
|  | `0x556` | B0–1 = `0x0400` = 1024 = 100 % · 1024/100 (PWM) |
|  | `0x356` | B0 = 0x01 (opóźnienie triaka dla 100 %, tabela typu `0x3712`) |
| Pompa CO3 (`0x229F`) | `0x340` | B2 0x01 |
| Pompa CO4 (`0x22A0`) | `0x440` | B0 0x01 |
| Mieszacz CO3 (`0x214C`) | `0x240` | B0 0x08 |
| Mieszacz CO4 (`0x214D`) | `0x240` | B0 0x20 |
| Mieszacz powrotu (`0x216D`) | `0x245` i `0x27D` | B0 0x02 (obie ramki) |
| Czyszczenie wymiennika (`0x2285`) | `0x27E` | B0 0x02 |
| Pompa cyrkulacji CWU (`0x374A`) | `0x27E` | B0 0x04 |
| Silnik magazynu 1 (`0x351E`) | `0x27F` | B0 0x02 |
| Silnik magazynu 2 (`0x351F`) | `0x27F` | B0 0x04 |
| Pompa solarna (`0x311F`) | `0x445` | B2 0x01 (B6 0x01 jest już w bazie) |

## Uwagi
- Przy teście pomp CO3/CO4, mieszaczy CO3/CO4/powrotu zmienia się też `0x256`: bit B1 0x08 (stan bazowy „ruszt kierunek 2”) gaśnie (`08`→`00`). Przyczyna (artefakt stanu emulatora albo realna zależność) **OPEN**.
- Podajniki w prawdziwym panelu są impulsowe (test podajnika zasobnika kasuje się po ok. 1 s w `0x08063F88`); w emulatorze bit pojawił się po wymuszeniu w oknie 6500 tików.
- Wartość testu = 1 (wymuś WYŁ) nie była tu mierzona.
- Kodu, który składa te ramki z logiki (`0x08063F88` i klasy wyjść) nie czytałem — mapa jest empiryczna. Dla sterownika zastępczego wystarcza: komenda wyjścia = bity powyżej w ramkach RPDO modułu o danym węźle.


## Korekta pokrycia testu (audyt 2026-12-17)

Ponowne zliczenie pliku JSON potwierdza 22 wpisy testowe, ale tylko **20 wpisów ma co najmniej jedną różnicę ramki**. Łącznie zapisano 28 różnic ramek. Dwa wpisy bez różnicy to pompa kotłowa (PID testu 0x2286) i pompa CO1 (PID testu 0x229D). W obu przypadkach odpowiednie bity są już ustawione w ramce bazowej 0x256 = 22 08 20 00. Wartość testu 2 nie wywołała więc obserwowalnej zmiany. Nie jest to dowód, że PID nie działa; jest to brak izolującego eksperymentu dla tych dwóch wyjść.

W konsekwencji określenie „22/22 mapowane” należy czytać wyłącznie jako 22 pozycje opisane w tabeli, a nie 22 niezależnie zmierzone różnice. W grafie v2 krawędź testowa ma warunek: 20/22 bezpośrednio zaobserwowanych, 2/22 nierozstrzygnięte przez różnicę bazową. Do domknięcia tych dwóch przypadków potrzebna jest zmiana bazowego stanu wyjścia albo test wartości 1 (wymuś WYŁ), przy zachowaniu tego samego pomiaru różnicowego.
