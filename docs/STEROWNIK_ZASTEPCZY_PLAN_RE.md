# Plan RE: pełna specyfikacja sterownika Estyma igneoTouch (FW2213TK) pod ewentualny sterownik zastępczy

Cel (decyzja właściciela 2026-12-14): rozpisać i rozszyfrować wszystko, co robi panel/sterownik, żeby w przyszłości dało się zbudować pełnoprawny sterownik zastępujący igneoTouch. Karty HA, aplikacja i moduł ESP pozostają klientami: pokazują to, co daje kocioł, bez własnej logiki sterowania.

Zasady pracy: źródłem prawdy jest kod binarki (`analiza/FW2213TK_kopia.bin`, dezasemblacja capstone: `analiza/tools/bin_arm_dump.py`, `bin_alarm_sites.py`; adres kodu = offset pliku + `0x8000000`, adresy runtime w CSV = adres kodu + `0x10000`), potem pomiar odczytami z prawdziwego kotła (tylko odczyt) i emulator (`analiza/tools/`). Ghidra tylko pomocniczo (błędne rozmiary funkcji, pomija ok. 520 KB kodu). Etykiety dowodów: HARD / MEASURED / STRONG / INFERENCE / OPEN.

## Warstwy sterownika i stan RE
| Warstwa | Co trzeba wiedzieć | Stan |
|---|---|---|
| 1. Model parametrów | 655 PID: typ, zakres, domyślne, skala, zapis, poziomy PIN | zrobione (`data/device_model.json`, MEASURED) |
| 2. Interfejs użytkownika | ekrany, listy, dialogi, teksty w 8 językach, bitmapy, reguły widoczności | zrobione 1:1 (emulator); 84% bajtów binarki wyjaśnione (`binarka_pelna/coverage_map.json`) |
| 3. Protokół CAN | panel = węzeł 4 (SDO), moduł „CAN IO BIG” = węzeł `0x56`; jak sterownik odczytuje wejścia i ustawia wyjścia BIG, mini 7, lambda, radio | częściowo (`RE_CAN_PANEL_PARAMETRY_2026-12-08.md`, PASS-08 graf obiektów); brak pełnej mapy ramek sterujących wyjściami |
| 4. Alarmy | katalog 31 kodów, warunki zgłaszania i kasowania, progi, histerezy | warunki odczytane dla ok. 20 kodów (`RE_ALARMY_WARUNKI_2026-12-14.md`); zostały alarmy tablicowe (110, 115, 123, 30, 40–43, 31/32) |
| 5. Maszyna stanów palnika | stany `0x2007` (0–10), przejścia, czasy, warunki (rozpalanie, rozżarzanie, praca, wygaszanie, czyszczenie, podtrzymanie, postój) | stany znane; przejścia i czasy OPEN (zaczęte: 131/139/140, alarm = stan 10) |
| 6. Regulacja | modulacja mocy (krzywa dmuchawy `0x2261..65`, wentylator wspomagający), regulator mocy PID (`0x225A`, `0x227B..0x228A`), przepływomierz powietrza, lambda/tlen, podajnik (czasy, test wydajności), zapłon | OPEN (znane tylko PID-y i wartości) |
| 7. Układy hydrauliczne | CO1..4 (pogodówka, krzywa `0x400C`, histereza), CWU (cyrkulacja), bufor, solary, kaskada, zawór mieszający, pompa kotłowa, ochrona powrotu | OPEN |
| 8. Czas i programy | zegar, harmonogramy tygodniowe, pora roku (znane), statystyki, liczniki paliwa, serwis | częściowo (pora roku, rezerwa MEASURED) |
| 9. Bezpieczeństwo | STB, przegrzanie 90 °C (stałe w kodzie), czujniki, tryb awaryjny | częściowo (alarmy 2, 5 odczytane) |
| 10. Trwałość | NVM: format zapisu parametrów, odzyskiwanie ustawień (`0x3723`), język, kody serwisowe | OPEN |

## Kolejność prac (propozycja)
1. Maszyna stanów palnika: pełna tablica przejść i czasów (dezasemblacja funkcji wejścia do stanów, ok. 0x8052b00–0x8054200 i okolic), zestawienie z odczytami `0x2007` na kotle.
2. Mapa ramek CAN do modułów wyjść (co i w jakim obiekcie wysyła sterownik do BIG); potwierdzić odczytem magistrali, bez zapisu.
3. Regulacja: modulacja mocy, regulator mocy, dmuchawa, podajnik.
4. Hydraulika: CO, CWU, bufor, solary, kaskada.
5. Pozostałe alarmy tablicowe, czas/harmonogramy, NVM.

Nowe ustalenia dopisywać do dedykowanych dokumentów i linkować z `INDEKS_RE_GDZIE_SPRAWDZAC.md`.
