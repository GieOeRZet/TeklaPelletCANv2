# 35. Porównanie z `estyma_re/docs/FLOW_GRAF.md` (2026-12-21)

Źródło: `GieOeRZet/estyma_re` (origin/main `2b19791`, dokument `docs/FLOW_GRAF.md`, generowany `tools/flow_graph.py`; czytane tylko jako **wskazówki** — nasze wnioski opieramy na własnej binarce/emulatorze). Metody różne: tamten graf = statyka literałów + emulacja i **skażenie różnicowe** (zaburzenie jednego wejścia → zmiana ramek TX/PID); nasz = interpretacja abstrakcyjna z rozwiązywaniem vtable (nie widzi tego, czego statyka literałów nie widzi — i odwrotnie: oni nie widzą wywołań wirtualnych, §6 ich dokumentu).

## Zgodności (niezależne potwierdzenia)
| fakt | nasz wynik | estyma_re FLOW_GRAF |
|---|---|---|
| kaskada: SDO do slave'ów | `0x605..607`, `20 04 30 01 V`, V = `0x2211` lub 7; odczyt `0x2001:01` (doc 21, macierz 30/30) | §7c: `0x600+n`, `20 04 30 01 <u32>`, `0x55`(85=`0x2211`) / `0x07`; odczyt `40 01 20 01` |
| pompa CO2/CO3/CO4 | `0x256` B1 bit `0x04`; `0x340` B2; `0x440` B0 (pomiar, doc 19) | §7: `0x256 B1 0x04`, `0x340 B2 0x01`, `0x440 B0 0x01` |
| pompa solarna | `0x445` B2 bit0 (pomiar) | `0x445 B2 0x01` |
| podajnik zasobnika / wentylator wyciągowy | `0x456` B0 / B2–3 | §4/§7: `0x456 B0,2` / `B2,3` |
| zapalarka | `0x256` B1 bit5 (pomiar) | `0x256 B1` (B1 0x02..0x20) |
| nadawcy ramek | adapter/nadawca modułu `0x0801E85A` (doc 19) | §3: nadawcy `0x0801e85a`, `0x0801e878`, `0x0801df64` |

Tym samym pięć naszych niezgodnych testów G03 (pompa solarna, podajnik, zapalarka, wentylator, pompa CO4) jest **potwierdzonych pomiarowo w obu repozytoriach**; luka dotyczy wyłącznie statycznego przypisania „obiekt logiki → kanał” (łańcuch pośredni), nie samego mapowania bit/bajt.

## Nowe wskazówki do weryfikacji u nas
1. **Mapa „słowo ramki RX → PID”** (§5c, skażenie różnicowe): węzły `0x45` (bufor T1/góra/dół `0x3171/0x2112/0x2113/0x3172/0x3173`, solar `0x2109/0x2102/0x2103/0x2101/0x3120/0x2104`), `0x56` (`0x2001`, `0x215F`, `0x2110`, …), `0x57` (`0x3333`, `0x299C`), `0x50` lambda (`0x2120/0x371F`), `0x54/55` (`0x371A/0x371E`), `0x6F–0x71` (`0x200A/B/C`), `0x78` (`0x3640`). To zamyka nasze **G16** („PID konsumenta dla wejść”) do poziomu *kanał → PID*; do weryfikacji w naszym emulatorze (nasz doc 30: moduł/selektor/konwersja; brak PID).
2. **Pośrednik kanał → parametr:** getter kanału `0x0801E508`, publikacja `param_push 0x080215F6` (ich §6/§5b) — nasz analizator potwierdza oba jako funkcje o roli klasy wejść (doc 30).
3. **Zachowania:** stopień kaskady rośnie co `60·0x3517 + 2 s` do `0x351A+1`; mieszacze: impulsy kierunku B co 31 s; statusy solara 4/5/7 nieosiągalne w emulacji (NTC obcina) — nowe względem naszego grafu, do sprawdzenia przed wpisaniem do dokumentacji.

## Rozbieżności / uwagi
- Ich „SLAVE 0x6F–71” (RX TPDO `0x1EF..`) vs nasze SDO węzły 5/6/7 (`0x605..607`): to dwa różne kanały (odbiór temperatury vs zapis komendy) — spójne z errata w `RE_KASKADA`.
- Ich §7c: pierwszy krok stopnia od razu, bo licznik `0x351B` startuje z 5678 — w naszym teście kaskady (doc 21) licznik nadpisywany; różnica zgodna z zastrzeżeniem „na realnym kotle może być inaczej”.

## Status
G03: bez zmiany statusu (mapowanie bajtów potwierdzone, brakuje statycznego łańcucha właściciela). G16: wskazówka do zamknięcia (mapa kanał → PID z §5c) po weryfikacji u nas. Nic z FLOW_GRAF nie podnosi krawędzi w `functional_graph_v2.json`.

## Próba weryfikacji §5c u nas (2026-12-21) — nierozstrzygająca
Skażenie różnicowe w `UiSession` (rozgrzewka 3000 tików, kontrola bez zaburzenia odejmowana jako dryf, jedno słowo TPDO 500→1500, odczyt 655 PID po ~1,2 s) **nie odtworzyło** mapy z `estyma_re`: tylko pierwsze zaburzenie po rozgrzewce dawało zmiany (alarmy/liczniki), kolejne słowa nie dawały zmian PID. Prawdopodobna przyczyna: filtr uśredniający kanału wejściowego (`0x08025704`, doc 30) opóźnia wartość poza okno pomiaru. Narzędzia nie zachowałem (niewiarygodne). **G16 pozostaje PARTIAL**; mapa kanał → PID z estyma_re zostaje wskazówką bez weryfikacji u nas.
