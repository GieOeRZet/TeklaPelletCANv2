# Plan RE: pełna specyfikacja sterownika Estyma igneoTouch (FW2213TK) pod ewentualny sterownik zastępczy

Cel (decyzja właściciela 2026-12-14): rozpisać i rozszyfrować wszystko, co robi panel/sterownik, żeby w przyszłości dało się zbudować pełnoprawny sterownik zastępujący igneoTouch. Karty HA, aplikacja i moduł ESP pozostają klientami: pokazują to, co daje kocioł, bez własnej logiki sterowania.

Zasady pracy: źródłem prawdy jest kod binarki (`analiza/FW2213TK_kopia.bin`, dezasemblacja capstone: `analiza/tools/bin_arm_dump.py` (od 2026-12-16 adresy runtime = offset pliku + `0x08010000`, nazwy PID, tabele `tbb`, test `test_bin_arm_dump.py`; stara baza `--project` = runtime − `0x10000`), `bin_alarm_sites.py` (baza projektu), potem pomiar odczytami z prawdziwego kotła (tylko odczyt) i emulator (`analiza/tools/`). Ghidra tylko pomocniczo (błędne rozmiary funkcji, pomija ok. 520 KB kodu). Etykiety dowodów: HARD / MEASURED / STRONG / INFERENCE / OPEN.

## Warstwy sterownika i stan RE
| Warstwa | Co trzeba wiedzieć | Stan |
|---|---|---|
| 1. Model parametrów | 655 PID: typ, zakres, domyślne, skala, zapis, poziomy PIN | zrobione (`data/device_model.json`, MEASURED) |
| 2. Interfejs użytkownika | ekrany, listy, dialogi, teksty w 8 językach, bitmapy, reguły widoczności | zrobione 1:1 (emulator); 84% bajtów binarki wyjaśnione (`binarka_pelna/coverage_map.json`) |
| 3. Protokół CAN | panel = węzeł 4 (SDO), moduł „CAN IO BIG” = węzeł `0x56`; jak sterownik odczytuje wejścia i ustawia wyjścia BIG, mini 7, lambda, radio | **wejścia i transport zamknięte** (MEASURED, `live_sources.json`, PASS 8/37/43/62/64/67/70/73/78/85): poller `0x604` i odbiór `0x584`, serwer SDO węzła 4, heartbeat, tablica nazw węzłów, **wejścia PDO** `0x180/0x280/0x380/0x480+węzeł` z mapą kanał → PID dla BIG (`0x56`), CAN IO 5 (`0x45`), lambdy (`0x50`) i przepływomierzy (`0x54/0x55`), **krzywa NTC** (12-bit ADC → d°C), reguły odbioru (odstęp ok. 12 tików, średnia z 8 próbek, watchdog ok. 300 cykli), kaskada (zapytania `0x605..0x607`), **synchronizacja zegara** (`0x584` PID `0x2165` + bramka `0x372F`). **OPEN:** ramki, którymi panel **steruje wyjściami** modułów (okresowe nadawania panelu `0x201`, `0x240..0x247`, `0x250..0x27F`, `0x340..`, `0x356`, `0x378..`, `0x440..`, `0x456`, `0x540..`, `0x556`; zawartość nie rozpisana) oraz most „zapis lokalny → CAN TX” (`CAN-WRITE-ATTACK-01`) |
| 4. Alarmy | katalog 31 kodów, warunki zgłaszania i kasowania, progi, histerezy | warunki odczytane dla ok. 20 kodów (`RE_ALARMY_WARUNKI_2026-12-14.md`); zostały alarmy tablicowe (110, 115, 123, 30, 40–43, 31/32) |
| 5. Maszyna stanów palnika | stany `0x2007` (0–10), przejścia, czasy, warunki (rozpalanie, rozżarzanie, praca, wygaszanie, czyszczenie, podtrzymanie, postój) | **przejścia z kodu zamknięte** (selektor `0x08063240`, handlery 0/1/2/5/6/7/8/10, `mode` z kotła: `RE_PALNIK_Z_KODU_2026-12-16.md`); pełny cykl 1→2→5→(8)→6→0 zmierzony na kotle (`RE_CYKL_PALNIKA_POMIAR_2026-12-16.md`); OPEN: czasy i progi wewnątrz handlerów |
| 6. Regulacja | modulacja mocy (krzywa dmuchawy `0x2261..65`, wentylator wspomagający), regulator mocy PID (`0x225A`, `0x227B..0x228A`), przepływomierz powietrza, lambda/tlen, podajnik (czasy, test wydajności), zapłon | częściowo: dmuchawa w modulacji z kodu (`0x08063F24`: charakterystyka + `0x2273`), moc cieplna `0x08063ED4`, test/podawanie paliwa i księgowanie zużycia z kodu; OPEN: regulator PID mocy, dozowanie, lambda, przepływomierz |
| 7a. Wyjścia | lista 22 wyjść z PID testu i stanu (pompy CWU/cyrkulacyjna/kotłowa/solarna/CO1–4, podajnik, ruszt, wymiennik, zapalarka, podajnik palnika, magazyn paliwa x2, dmuchawa, wentylator wyciągowy, mieszacze CO1–4 i powrotu): `outputs_test.json` (MEASURED) | lista zamknięta; ramki sterujące OPEN (jw.) |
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

## Uzupełnienie 2026-12-15: co jest już w `analiza_archiwum` (nie rozpisywać od nowa)
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/live_sources.json`: wejścia PDO modułów CAN IO (mapa kanałów → PID, krzywa NTC, przepływomierz `X*1469/65536`, lambda 1:1, reguły odbioru, wartości liczone przez sterownik, kaskada).
- `outputs_test.json`: 22 wyjścia (test-PID, PID stanu); `write_frames.json`: ramki zapisu; `siec_modules.json`; `can_node_names.csv`; `can_tx_boot_no_partners.csv`.
- Raporty `AUTONOMOUS-10-PASS-08` (graf obiektów CAN), `PASS-20` (zapis lokalny → publikacja), `PASS-37` (poller i RX), `PASS-43` (ruch rozruchowy, tablica węzłów), `PASS-62/73/77/78/79/85` (RTC i `0x2165`), `PASS-64/67/95` (źródła live), `PASS-SIEC-CAN-MODULE-DISCOVERY`, `CAN-WRITE-ATTACK-01`.
- **Szacunek postępu 2026-12-16** (tylko wyniki potwierdzone w naszej binarce/pomiarze; `estyma_re` nie wliczane): klienci i bramka ok. 90–95%; **sterownik zastępczy ok. 45%** (warstwy 1–2 100%, 3 ok. 60% (brak ramek wyjść), 4 ok. 65%, 5 ok. 60%, 6 ok. 25%, 7a 30%, 7 ok. 5%, 8 ok. 40%, 9 ok. 40%, 10 0%; średnia równoważona).
- **Szacunek postępu 2026-12-15** (po przeglądzie): klienci i bramka ok. 90–95%; **sterownik zastępczy ok. 35–40%** (wejścia, transport, interfejs, katalog i warunki alarmów, kilka algorytmów rozpisanych; brakuje ramek wyjść, regulacji, hydrauliki i większości przejść stanów palnika).
- **Pomysł na zamknięcie największej luki bez ryzyka:** moduł ESP odbiera wszystkie ramki magistrali (bez filtrów) i może pasywnie zapisywać zawartość okresowych ramek panelu do modułów (`0x2xx..0x5xx` + węzeł 0x56/0x57) w buforze diagnostycznym; porównanie z zachowaniem wyjść (test wyjść w panelu) da dekodowanie komend wyjść bez zapisu do kotła.

## Uzupełnienie 2026-12-15: repozytorium `GieOeRZet/estyma_re` (RE prowadzony przez innego agenta, w toku; czytane tylko do odczytu)
- Zawiera m.in. **mapę wyjść → bity RPDO dla 22 wyjść** (`docs/PROTOKOL_CAN.md` §7c, §5d; surowe dane `docs/outtest_force_on_raw.json`): np. `0x256` (BIG) B0 0x02 pompa CO1, 0x04/0x08 mieszacz CO1, 0x10 pompa CWU1, 0x20 pompa kotła, 0x40 mieszacz CO2; B1 0x04 pompa CO2, 0x10 ruszt, 0x20 zapalarka; dmuchawa = ramka `0x201` (węzeł 1), bajty 2–3 = moc [%] × 36 (LE); wentylator spalin `0x456`; mieszacze/pompy CO3–4 w `0x240/0x340/0x440` (CAN IO 0); reszta w `0x27x`. Semantyka parametrów testowych `… test`: 0 = automatyka, 1 = wymuś WYŁ, 2 = wymuś ZAŁ. **Pewność: tylko emulacja (nie pomiar na magistrali).**
- Dalej: `docs/LOGIKA_PALNIKA.md` (obiekt palnika `0x20020C4C`, flagi, detektor płomienia `0x08020924`, procedura rozpalania `0x080634FE`, BKPSRAM), `docs/STEROWANIE_ZDALNE.md` (specyfikacja dla ESP32: tryb A nakładka, tryb B zastąpienie panelu), `docs/ANALIZA_FUNKCJI.md` (krzywa grzewcza CO), kalibracja NTC (`docs/ntc_cal.json`), `docs/dekompilacja/` i nazwy funkcji.
- **Zgodność wzajemna (sprawdzona):** ich „403 z 655 parametrów zapisywalnych przez sieć” = nasze `checked_write` (403); progi/timery stanu 2 palnika (1800 i 18000 tików, alarm 140) i stan 5 (7200 tików) zgodne z moją dezasemblacją; adresy kodu u nich są adresami runtime (nasze + `0x10000`).
- **Rozbieżność do rozstrzygnięcia:** nazwy stanów palnika. Dokumentacja producenta (`vendor_sdo_scada.json`): 0 OFF, 1 FIRE_UP, 2 INCANDESCING (rozżarzanie), 5 MODULATION, 6 BURNING_OFF, 7 CLEANING, 8 PAUSE, 9 STOP, 10 ALARM. W `LOGIKA_PALNIKA.md` stan 5 bywa nazywany „wygaszaniem”, a 6 „zatrzymany po resecie”.
