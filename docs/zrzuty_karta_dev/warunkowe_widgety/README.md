# Karta classic: widgety warunkowe (przed / po)

Zrzuty z DEV (`tools/card_dev`, atrapa modułu). `w_*_przed_po.png` = [karta przed | karta po] w scenariuszu `warunki` (czujnik pokojowy CTP1 w CO1, termostat w CO2, czujnik CO, mieszacz, bufor/solary, kaskada z 2 slave, magazyn z czujnikami). `zero_*_karta_oryginal_roznica.png` = [karta | oryginał z emulatora | różnica] w stanie zerowym (zgodność nie pogorszona).

## Metryka (% pikseli o różnicy > 40 względem zrzutu oryginału, stan zerowy; `tools/card_dev/metric.py`)

| Ekran | przed | po |
|---|---|---|
| Kocioł | 1.7 | 1.7 |
| Palnik | 3.4 | 3.4 |
| CO1 | 1.4 | 1.4 |
| CO2 | 1.4 | 1.4 |
| CWU | 3.2 | 3.2 |
| Solary | 1.7 | 1.7 |
| Bufor | 1.9 | 1.9 |
| Kaskada (scen. `zerocasc`) | 1.1 | 1.1 |
| Magazyn (scen. `zerocasc`) | 1.1 | 1.1 |

W stanie zerowym oryginał ma ukryte widgety warunkowe, więc metryka nie rośnie; zysk widać w scenariuszu `warunki` (zrzuty `w_*`), którego oryginał nie ma — porównanie jest z inwentarzem widgetów i regułami z RE, nie z pikselami oryginału.

## Co jest nowego (zrzuty `w_*`)
- CO1: zadana pokojowa w kapsule (21.0), temperatura pokojowa (21.5, czcionka 64), nazwa obwodu, temp. z czujnika CO (62.4) + Tmax (70 przesunięte za tekstem), „60°C” (wymagana), mieszacz (kierunek strzałki), napis statusu w czcionce z inwentarza.
- CO2 (typ czujnika 4): styk termostatu (bm177 = stan 0, bm178 = stan 1 wg reguł; kształt styku wg bitmap: 177 zwarty, 178 rozwarty).
- Kocioł: mieszacz z kierunkiem strzałki. Palnik: „spaliny[°C]”, „tlen[%]”. CWU: „wymagana temp.”, pompa. Bufor: „%”. Kaskada i Magazyn: pełne układy z inwentarza panelu.

## Luki (OPEN — nie rysowane, bo brak danych RE)
Lista pełna: pole `gaps` w `www/rules.json`. Skrót: teksty czujnika radiowego CO (mV, %, s, wersja); „wymagana temp.” Bufora (416,195); T1–T3 Bufora (nieznany warunek widoczności); „obroty=” i „1:0” Palnika; części 2/3 nazwy obwodu; warunek widoczności napisu „Ochrona kotła”; Solary — brak widgetów warunkowych w probkach. Powiązania oznaczone INFERENCE (pole `e` w rules.json) wymagają potwierdzenia na prawdziwym kotle.
