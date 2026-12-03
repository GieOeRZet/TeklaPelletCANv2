# Tempo klatek animowanych ikon panelu (2026-12-03)

Etykiety: MEASURED = pomiar w emulatorze (ui_session, tick = 1 ms emulatora), STRONG = z firmware, INFERENCE = wniosek.

## Dane z firmware (STRONG)
Silnik animacji `FUN_0803079A / 0x080307AE / 0x08030640` (patrz `analiza_archiwum/FW2213TK-2026-11-20/BATCH-ANIMATION-ENGINE-AND-ACTUATOR-MAPS-2026-11-20.md`): co "tick" animacji licznik `+0x35`++, po osiagnieciu `+0x34` nastepna klatka (kierunek 0: first -> last, potem zawija do first).

| Ikona | Klatki | ticks (`+0x34`) |
|---|---|---|
| Pompa (wszystkie instancje) | 138..143 | 3 |
| Wentylator | 8..10 | 6 |
| Podajnik 1 / 2 | 36..38 / 40..42 | 14 |
| Zapalarka | 65..67 | 18 |
| Ruszt | 58..59 | 25 |

## Pomiar (MEASURED)
Ekran Kocioł, pompa kotła aktywna: ikona pompy (dolny pasek, komorka x=1) zmienia klatke co **~75 ms** (6 klatek, pelny obieg **450 ms**, 5 obiegow w 2,3 s: 410, 870, 1310, 1760, 2210 ms). Zgodne z 3 ticki x **25 ms** => **jeden tick animacji = 25 ms** (INFERENCE co do okresu timera, MEASURED co do wyniku).

## Okresy klatek do uzycia w klientach
pompa 75 ms · wentylator 150 ms · podajniki 350 ms · zapalarka 450 ms · ruszt 625 ms (ostatnie cztery: INFERENCE z ticks x 25 ms, ta sama maszyneria; nie zmierzone osobno).
Kolejnosc klatek: rosnaco, zawijanie do pierwszej (bez ping-ponga). Mieszacz 105/106/107 to stany, nie animacja.

## Blad w karcie HA (do 0.5.38)
Klatki liczone z `Date.now()/300`, ale ekran odswiezany tylko `setInterval(...,1000)` => ikona zmienia sie raz na sekunde, skokowo o 3 klatki. Poprawka: osobny licznik klatek (okres wg tabeli, np. timer 25 ms przestawiajacy tylko `src` ikon), nie petla pelnego odswiezania.
