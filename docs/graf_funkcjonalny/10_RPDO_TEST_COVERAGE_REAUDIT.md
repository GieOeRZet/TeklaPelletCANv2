# 10 — Ponowny audyt pokrycia mapy testów wyjść RPDO

**Źródło:** `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/outputs_rpdo_map.json`  
**Blob SHA:** `4488e9f901b2f10df462febb1a91dd48896187fc`  
**Dokument źródłowy:** `docs/RE_WYJSCIA_RPDO_2026-12-17.md`  
**Walidacja:** ponowne przeliczenie istniejącego JSON; nie wykonano nowego eksperymentu emulatorowego.

## 1. Wynik

| Metryka | Wynik |
|---|---:|
| Wpisy wyjść w JSON | 22 |
| Wpisy z co najmniej jedną różnicą ramki | **20** |
| Wpisy bez różnicy ramki | **2** |
| Łączna liczba różnic ramek | **28** |

Dwa wpisy bez różnicy:
- Pompa kotłowa — PID testu `0x2286`;
- Pompa CO1 — PID testu `0x229D`.

Dla obu wpisów bit odpowiadający wyjściu jest już aktywny w bazowej ramce `0x256 = 22 08 20 00`. Wymuszenie testowe o wartości 2 (ZAŁ) nie powoduje więc zmiany bajtu. To nie dowodzi braku działania wyjścia; oznacza brak eksperymentu różnicowego, który odizolowałby jego bit.

## 2. Korekta interpretacji

Wcześniejszy skrót „22/22” oznaczał 22 rekordy w tabeli, a nie 22 niezależnie zmierzone różnice. Poprawna klasyfikacja:
- **20/22** — bezpośrednio widoczna zmiana ramki w eksperymencie emulatorowym;
- **2/22** — stan bazowy już aktywny, mapowanie nieizolowane;
- **0/22** — dowód normalnej automatycznej ścieżki od algorytmu sterowania do RPDO; taki wniosek nie wynika z testu wyjść.

Pozostałe 20 pozycji pozostają pomiarami testowymi, nie mapą automatycznego sterowania.

## 3. Wpływ na graf

W grafie v2:
- węzeł `rpdo_test` opisuje 22 wpisy, z których 20 ma różnicę;
- krawędź `rpdo_test → rpdo` ma warunek 20/22 i 28 różnic ramek;
- normalne kanały pompy, mieszacza, podajnika i dmuchawy prowadzą do `output_dispatch` krawędziami **OPEN**;
- `output_dispatch → rpdo` pozostaje **OPEN**.

Nie podnoszę confidence normalnej ścieżki na podstawie eksperymentu testowego.

## 4. Co domknie brakujące dwa testy

Dla PID `0x2286` i `0x229D` potrzebny jest eksperyment, w którym stan bazowy nie ma już ustawionego bitu, albo wymuszenie wartości 1 (WYŁ) i pomiar różnicy. To nadal będzie test ścieżki testowej. Do automatycznej ścieżki potrzebny jest osobny trace kodu od obiektu kanału wyjściowego przez dispatcher/encoder do bufora CAN TX.

## 5. Bezpieczeństwo

Nie wykonywano żadnego zapisu do fizycznego kotła ani modułów CAN. Wnioski pochodzą wyłącznie z ponownej agregacji istniejącego artefaktu emulatorowego.
