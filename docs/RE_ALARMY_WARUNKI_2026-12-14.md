# RE: warunki wyzwalania alarmów (z kodu binarki FW2213TK)

Źródło: `analiza/firmware/FW2213TK-ghidra/decompiled.c` (dekompilacja Ghidry) i `analiza/FW2213TK_kopia.bin`. Zamyka część punktu „predykaty alarmów OPEN” z `AUTONOMOUS-PASS-100-ALARM-CATALOG-SITES-2026-11-23.md`. Etykiety: HARD = odczytane wprost z kodu, MEASURED = potwierdzone w emulatorze lub na kotle, INFERENCE = wniosek z kodu, OPEN = nierozstrzygnięte.

## Klucz do adresów (ważne, bo to myli)
- Adresy `site_runtime` w `analiza_archiwum/FW2213TK-2026-11-22/data/alarm_raise_clear_sites.csv` są adresami runtime = adres w `decompiled.c` + `0x10000`. Przykład: miejsce alarmu 50 `0x8064186` leży w funkcji `FUN_08054162`.
- `FUN_08015198(obiekt, kod)` = zgłoś alarm (raise), `FUN_08015104(obiekt, kod)` = skasuj (clear), `FUN_0801516c` = czy aktywny (bit 16), `FUN_08015134` = czy niepotwierdzony (bit 17) — poprawka 2026-12-17: wcześniej te dwie funkcje były zamienione (odczyt kodu `0x08025134`: test bitu 17, `0x0802516C`: test bitu 16).
- Narzędzia (bez Ghidry, sam capstone): `analiza/tools/bin_alarm_sites.py` (wszystkie wywołania raise/clear z kodem alarmu, 67 wywołań, 30 kodów; zgodne z CSV po poprawce `+0x10000`) i `analiza/tools/bin_arm_dump.py` (dezasembler z rozwiązywaniem literałów).
- `functions.txt` z Ghidry ma błędne rozmiary funkcji (np. `FUN_08065dd6` = 32 B, a miejsca alarmów rozciągają się na kilka KB) i pomija ok. 520 KB między funkcjami; nie używać go do oceny pokrycia kodu. Kod bez funkcji można dezasemblować przez `capstone` (Thumb-2, `CS_MODE_THUMB|CS_MODE_MCLASS`, offset pliku = adres − `0x8000000`).

## Alarmy paliwa (wcześniej OPEN: „progi alarmów paliwa 0x32/0x33”) — HARD
Funkcja `FUN_08054162`, wywoływana okresowo:
```
flaga22 = (paliwo[+0x12] <  prog1[+0x1e])   // młodszy bajt rejestru 0x3602
flaga23 = (paliwo[+0x12] <  prog2[+0x20])   // starszy bajt rejestru 0x3602
flaga22 == 0 ? skasuj alarm 0x32 (50)  : zgłoś alarm 0x32 (50)   // „Rezerwa paliwa”
flaga23 == 0 ? skasuj alarm 0x33 (51)  : zgłoś alarm 0x33 (51)   // „Brak paliwa”
```
- Porównania są ścisłe i bez znaku (16 bit): `<`, nie `<=`. Przy progu 0 alarm nigdy się nie włącza.
- Pola odpowiadają PID-om: paliwo `0x3601` (+0x12), próg rezerwy `0x3603` (+0x1e), próg „brak paliwa” `0x3604` (+0x20); flagi `0x3602` (+0x22/+0x23). Mapowanie pól na PID: zgodne z pomiarem w emulatorze (flaga `0x3602` = `0x3601 < 0x3603`, bajt wysoki `< 0x3604`) i potwierdzone przez właściciela na kotle: ikona „E” i alarm włączają się, gdy poziom spada poniżej ustawionej wartości.
- Alarm jest poziomowy (zależy od aktualnych flag, bez histerezy): skasowany od razu, gdy paliwo ≥ próg.

## Alarmy czujników palnika/podajnika — `FUN_08052e76` (HARD, pola struktury INFERENCE)
- Alarm 4 (uszkodzenie czujnika palnika/podajnika): zgłaszany, gdy odczyt czujnika zwraca status 1 lub 2; kasowany, gdy status 0 albo brak czujnika.
- Alarm 6 (przegrzanie palnika/podajnika): zgłaszany, gdy temperatura (w dziesiątych °C, `short` w +0x112) `> limit*10 + 700`, czyli limit + 70 °C; kasowany, gdy `< limit*10 + 0x2a8` (= limit + 68 °C). Histereza 2 °C. `limit` to bajt konfiguracji (+0x284).
- Gdy ustawiona jest flaga obejścia (+0x17d = 1 i +0x1c4 ≠ 0): kasowane alarmy 6, 4 i 7 (przerwanie obwodu bezpieczeństwa).

## Alarm 52 „Zalecany coroczny przegląd” — `FUN_08018768` (HARD, znaczenie pól INFERENCE)
- Zgłaszany, gdy zapisany termin serwisu (+0x24, ≠ 0) jest mniejszy od bieżącego licznika czasu i bieżący czas przekroczył punkt odniesienia (+0x28) o `0x127500` s (= 14 dni). Termin 0 kasuje alarm. Odniesienie jest ograniczane do bieżącego czasu. Pola: +0x24 = `0x3718` (termin), +0x28 = `0x3719` (data potwierdzenia, ustawiana na bieżący czas po potwierdzeniu alarmu); ponowne zgłoszenie po 14 dniach od potwierdzenia, jeśli termin nadal minął [STRONG, audyt 2026-12-28].

## Alarm 36 „Uszkodzenie czujnika temp. zewnętrznej” i 250 „Słaba bateria w czujniku zewnętrznym” — `FUN_080186ae` (HARD, szczegóły INFERENCE)
- Sprawdzane co 1 s (`0x080286AE`) [STRONG, audyt 2026-12-28]. **36:** czujnik przewodowy (typ 1) ze statusem 1 lub 2 albo radiowy (typ 2) ze statusem innym niż 0 i 4, po 10 kolejnych sprawdzeniach (ok. 10 s). **250:** tylko typ 2 przy sprawnym odczycie, bateria < 2500 mV przez 10800 sprawdzeń (3 h).

## Alarmy magazynu paliwa 150/151 — `FUN_0806423c` (HARD)
- 151 „Rezerwa paliwa” (magazyn zewnętrzny): przy włączonym wejściu (+0x38 = 1) wejście cyfrowe (+0x4a) = 0 zgłasza alarm 0x97 (151), = 1 kasuje.
- 150 „Brak paliwa/czujnik max”: zgłaszany po wykonaniu zadanej liczby cykli silnika magazynu (licznik +0x20 ≥ +0x4b) bez zadziałania czujnika max.

## Pozostałe stałe kody w kodzie (niezanalizowane)
31/32 (czujniki bufora góra/dół) w `FUN_080166b8`; 131, 139, 140 (błąd wygaszania, nieudane rozpalanie, brak ognia) w `FUN_08053240` (20 KB, największa funkcja), `FUN_08053690` i `FUN_08053026`; 201 (dmuchawa) w `FUN_08052b0c`; 203 (poziom tlenu) w `FUN_08052db2`. Kody 0–3, 5, 7, 30, 40–43, 53, 110, 115, 123, 160, 161 są zgłaszane przez kod z tabelą (kod nie jest stałą w wywołaniu) — do wyśledzenia przez dezasemblację.

## Dezasemblacja (bez Ghidry): kolejne alarmy — HARD z kodu, nazwy pól i PID INFERENCE
- **Alarm 2 „Przegrzanie kotła”** (`0x8058e4a`..): temperatura kotła (dziesiąte °C, `short`) `> 0x384` = 90,0 °C zgłasza, `< 0x370` = 88,0 °C kasuje (histereza 2 °C). Progi są stałymi w kodzie, nie ustawieniem.
- **Alarmy 1, 3 „Uszkodzenie czujnika kotła/powrotu”** (`0x8058fe0`..): odczyt obiektu czujnika zwraca status; 0 = kasuj alarm, 1 lub 2 = zgłoś. Alarm 3 działa tylko, gdy czujnik powrotu jest włączony w konfiguracji (bajt +0x15 ≠ 0), inaczej jest kasowany.
- **Alarm 5 „STB”**: zgłaszany, gdy wejście STB (bajt +6 obiektu wejścia) ≠ 0 i obejście (+7) = 0; w przeciwnym razie kasowany.
- **Alarm 53 „Ciśnienie kotła”** (`0x8058e6e`..): działa, gdy czujnik ciśnienia jest włączony. Ciśnienie (mbar) poza zakresem `min*100`..`max*100` (min/max = bajty konfiguracji, w 0,1 bar: kandydaci `0x3129`/`0x312A`) zwiększa licznik; po **300** kolejnych przebiegach alarm zostaje zgłoszony. Powrót do zakresu zawężonego o 2 (`min+2`..`max-2`, tj. 0,2 bar histerezy) zeruje licznik i kasuje alarm. Przebieg = 0,1 s, czyli **30 s** [STRONG].
- **Alarmy 160 „Wyczyść wymiennik” i 161 „Wyczyść palnik”** (`0x8058ac0`..): liczone po masie spalonego paliwa: gdy włączone i `suma_paliwa >= ostatnie_czyszczenie + okres`, zapamiętuje bieżącą sumę i zgłasza alarm. Okresy to wartości z ustawień „Clean exchanger/burner monit period [kg]” (`0x3128` = 1500 kg dla wymiennika, `0x3127` = 300 kg dla palnika na kotle właściciela; zgodność wartości i nazw: INFERENCE).

## Alarmy rozpalania i wygaszania (maszyna stanów palnika, `0x8053240`..`0x8054160`) — HARD z kodu, jednostki i PID INFERENCE/OPEN
Dezasemblacja (`analiza/tools/bin_arm_dump.py 0x8053240 0x8054160`). Stan palnika jest bajtem `+0x11c` obiektu sterownika (np. `0xa` = jeden ze stanów rozpalania/wygaszania); funkcje wejścia do stanów zerują liczniki (np. `0x80536a8` zeruje licznik nieudanych prób `+0x268`).
- **Alarm 139 „Nieudane rozpalanie”** (`0x80532e0`): zgłaszany, gdy opcja jest włączona (bajt konfiguracji `+0x1db` = 1) i licznik nieudanych prób rozpalenia `+0x268` ≥ **3**. Gdzie licznik jest zwiększany: OPEN (nie znaleziono zapisu w tym zakresie).
- **Alarm 131 „Błąd wygaszania”** (`0x80537ee`): w stanie wygaszania zgłaszany, gdy licznik czasu `u16` osiągnie `0x8ca1` = **36001** tików. Tik = 0,1 s, czyli **1 h** [STRONG].
- **Alarm 140 „Brak ognia/opału”** (`0x8053acc`, drugie miejsce `0x800f77e`): w stanie z licznikiem `u16` (`+0xc`) zwiększanym co przebieg, po osiągnięciu `0xbb9` = **3001** tików i przy zerowym bajcie `+8` jest zgłaszany. Tik = 0,1 s, czyli **5 min** bez ognia w stanie 5; drewno, stan 2: 18000 = 30 min [STRONG].
- Maszyna stanów ma jeszcze dalsze przejścia (np. temperatura `0x384` = 90,0 °C w tej samej funkcji); pełna tablica stanów i warunków przejść: do rozpisania.

## Stan palnika w kodzie i alarmy dmuchawy/tlenu (dezasemblacja, HARD; mapowanie pól INFERENCE)
- Bajt `+0x11c` obiektu sterownika palnika to stan z `0x2007` (tabela: 0 Wyłączony, 1 Rozpalanie, 2 Rozżarzanie, 3 Moc 1, 4 Moc 2, 5 Modulacja, 6 Wygaszanie, 7 Czyszczenie, 8 Podtrzymanie, 9 Postój, 10 Alarm; `real_panel_screens.json`). Funkcje wejścia do stanu ustawiają go `movs r1,#N; strb r1,[r0]` (np. `0x8053804` i `0x8053840` ustawiają **10 = Alarm**, zerując liczniki).
- **Alarm 201 „Uszkodzenie dmuchawy palnika”** (`FUN_08052b0c`, `0x8052b54`): co przebieg odzwierciedla flagę błędu sterownika dmuchawy (bajt `+0x60` obiektu): flaga ≠ 0 zgłasza alarm, 0 kasuje. Brak własnych progów w tej funkcji. Flagę ustawia `0x08025A0A` (MEASURED w emulacji funkcji), tylko gdy `0x299D` „HALL Activated” = 1 i jest wejście obrotów (wskaźnik +0x1C ≠ 0): przez 600 kolejnych przebiegów (60 s) dmuchawa włączona i obroty `0x299C` ≤ `0x300E`·100 (domyślnie 500 obr./min) albo wyłączona i obroty powyżej tego progu. Powrót do zgodności zeruje licznik, ale nie flagę; flagę zdejmuje dopiero potwierdzenie alarmu (`0x08062B66..0x08062B7A` → `0x08025A46`) albo `0x299D` = 0. Przy `0x299D` = 0 (domyślnie) alarmu 201 nie ma.
- **Alarm 203 „Poziom tlenu bardzo niski”** (`0x08062DB2`) [MEASURED w emulacji funkcji; poprawione 2026-12-28]: moduł lambda obecny i pomiar ważny (pola +0xA i +0xB obiektu lambdy), stan 5 i tlen < 5,0 % nieprzerwanie przez 9001 przebiegów po 0,1 s (**15 min**). Przerwanie któregokolwiek warunku kasuje alarm i zeruje licznik. Flaga „tlen poniżej celu − 2,0 %” (BO+0x280) **nie jest warunkiem alarmu**; to osobny sygnał, podtrzymywany 10 przebiegów. Przy celu `0x371D` ≥ 7,0 % wynik jest taki sam jak w dawnym opisie.

## Maszyna stanów palnika: pierwszy rozpisany stan (`FUN_08053026`, dezasemblacja; narzędzie `analiza/tools/bin_burner_states.py`)
Funkcje stanów są małymi funkcjami wywoływanymi co tik schedulera (ok. 100 ms; heartbeat 10 tików = 1 s, wg `RE_CAN_PANEL_PARAMETRY`). Bajt stanu `+0x11c` obiektu sterownika, bajty `+0x11d`/`+0x11e` to podstany/flagi. Handler stanu **2** (`0x8053026`, HARD z kodu; nazwa stanu i długość tiku INFERENCE):
- **Wejście do stanu** (gdy stan ≠ 2 albo podstan `+0x11d` = 1): ustawia stan = 2, zeruje licznik czasu stanu `u16` (`+0x1ec`), flagę płomienia `+0x1ee` i `+0x15a`, `+0x11e` = 1, `+0x11d` = 0, woła `0x8053cca`.
- **Co tik:** licznik czasu stanu rośnie o 1. Moc dmuchawy w stanie = wartość z konfiguracji (`+0x1c8`), ograniczona do 100 (zapis do obiektu dmuchawy `+6` albo do `+0x4e`).
- **Wykrywanie płomienia:** po przekroczeniu licznika 0x708 = **1800** tików (ok. 3 min) co tik odpytuje obiekt czujnika płomienia/spalin (wywołanie wirtualne); wynik 1 ustawia flagę płomienia `+0x1ee` = 1.
- **Limit czasu:** gdy licznik ≥ 0x4650 = **18000** tików (ok. 30 min), a czujnik nie potwierdza płomienia → ustawia `+0x15a` = 1 i zgłasza alarm **140 „Brak ognia/opału”**; jeśli potwierdza → flaga płomienia = 1.
- Stałe czasowe w kolejnych handlerach (`bin_burner_states.py`): `1800`, `7200` (`0x80530d4`), `900` (`0x805391c`, zgłasza alarm 140 po 0x384...). Pozostałe stany i przejścia: do rozpisania; wywołanie handlerów w głównej pętli (`FUN_08052b0c`).

## Pętla nadzorcza palnika i które alarmy zatrzymują palnik (`FUN_08052b0c`, dezasemblacja; HARD z kodu, znaczenie pól INFERENCE)
- **Rejestr alarmów** (adres obiektu + `0xc`): 20 wpisów po 12 bajtów (krok `0x18` w kodzie to dwa wpisy na iterację); pierwsze słowo wpisu = kod alarmu w bitach 0..15, **bit 16 = aktywny**, **bit 17 = oczekuje na potwierdzenie** (producent nazywa go „alarm potwierdzony”, `vendor_sdo_scada.json`; **zachowanie z kodu i pomiaru**: `raise` ustawia bity 16 i 17 jednocześnie, `0x080251E8..0x08025200`; potwierdzenie na panelu zeruje bit 17, rejestr `0x00030069` → `0x00010069`, MEASURED w module; poprawka 2026-12-17 — wcześniejsza wersja tego zdania z 2026-12-16 mówiła „potwierdzony” i była błędna; bit 18 = żądanie potwierdzenia, obsługiwane przez menedżera `0x08024E6C`; samo wyzerowanie bitu 17 zostawia alarm aktywny, a `raise` (`0x080251A0..0x080251C8`) pomija kod już aktywny, więc następne wystąpienie nie da nowego wpisu). Wpis ma też czas zgłoszenia (+4, od początku obiektu +0x10) i czas potwierdzenia (+8, od początku obiektu +0x14; zerowany przy raise). `FUN_08015198` zgłasza (ustawia bity), `FUN_08015104` kasuje (zeruje bit 16), `FUN_0801516c(obiekt, kod)` = „czy alarm aktywny” (bit 16), `FUN_08015134` = „czy oczekuje na potwierdzenie” (bit 17).
- Pętla nadzorcza (co tik; co 10. tik, czyli ok. 1 s, wykonuje część kontrolną) sprawdza aktywność alarmów **4** (czujnik palnika/podajnika), **6** (przegrzanie palnika/podajnika), **201** (dmuchawa), **51** (brak paliwa) i **200**. **Jeśli którykolwiek z nich jest aktywny, wywołuje `FUN_08053840`, które przełącza sterownik w stan 10 („Alarm” z tabeli `0x2007`) i zeruje liczniki**, czyli palnik się zatrzymuje. Alarm 50 „Rezerwa paliwa” sam nie zatrzymuje palnika (tylko ostrzega).
- Rodzaj spalania (bajt `+0x1c4` = parametr `0x299F` „Burning type”, zakres 0–2): 0 = pellet (gałąź z handlerem `0x8053240`, tu leżą alarmy 139/140), 1 = drewno, 2 = drewno→pellet; tryb 2 przy ustawieniu konfiguracji `+0x1a` = 1 jest zerowany. **Korekta 2026-12-16:** wcześniejszy opis „0 = wyłączony, 1/2 = włączony” był błędny. Dowody: `0x299F` ma zakres 0–2 (`device_model.json`); teksty UI 367–369 = pellet / drewno / drewno->pellet (`typedtext_database.csv`); żywy kocioł pracuje w stanie 5 (Modulacja) przy `0x299F`=0 i `0x4008`=0 (odczyt 2026-12-15, tylko odczyt); instrukcje `0x08062B88..B9C` (zerowanie typu 2 i pól +1/+2). Niezależnie zgodne z `estyma_re` (audyt r.89). Po sprawdzeniach pętla woła m.in. `0x801649c`, `0x80540de` (obliczenie mocy), `0x8052db2` (alarm tlenu 203), `0x8052e36` (czujniki palnika 4/6).
- Kod **200 = ALARM_GRATE** (rusztu) wg dokumentacji producenta (`vendor_sdo_scada.json`, STRONG); tekst „Uszkodzenie czujnika buffora góra” przy kodzie 200 w `alarms.json` to prawdopodobnie błędne przypisanie tekstu. Alarmy zatrzymujące palnik: 4, 6, 51 (brak paliwa), 200 (ruszt), 201 (dmuchawa).

## Podajnik i paliwo w pętli (dezasemblacja `0x80540de`, `0x8054104`; HARD z kodu, nazwy pól INFERENCE)
- `FUN_080540de` liczy **wypełnienie podajnika w promilach**: `1000 * czas_pracy / (czas_pracy + czas_pauzy)` (pola `u16` `+0xa` i `+0xe`; 0, gdy suma < 1); zwraca 0, gdy podajnik jest wyłączony (`+0x1a` = 0 i `+7` = 0). Wynik trafia do obliczenia przepływu paliwa w pętli nadzorczej (mnożenie przez stałą `0x83126e98`, przesunięcie o 9 bitów).
- `FUN_08054104` (obiekt paliwa) działa co tik, a co 10. wywołanie (ok. 1 s) wykonuje porównania rezerwy paliwa `FUN_08054162` (alarmy 50/51) oraz `0x80541ac`; to znaczy, że flagi rezerwy `0x3602` są przeliczane **co ok. 1 s**, nie na bieżąco.

## Flaga „palnik gorący/aktywny” (`FUN_0801649c`, dezasemblacja; HARD z kodu, znaczenie INFERENCE)
- Gdy bajt stanu (`+0x11c`) ∈ {1, 2, 5, 6, 7, 8}: ustawia bajt `+0xb` obiektu odbiorcy (`[+0x78]`) = 1 i zeruje licznik `u16` `+0x1cc`. W pozostałych stanach (0, 3, 4, 9, 10) licznik rośnie co tik do `0xe10` = **3600** tików (ok. 6 min), po czym flaga jest zerowana. Czyli flaga „aktywny” utrzymuje się ok. 6 min po zakończeniu pracy w tych stanach (np. dla pompy/wybiegu). Którą funkcję realizuje obiekt `[+0x78]`: OPEN.


## Kody bez zgłoszenia w FW2213TK (sprawdzone 2026-12-16 naszym `alarm_raise_clear_sites.csv`)
- Tylko kasowanie, brak zgłoszenia stałym kodem: **7** (obwód bezpieczeństwa), **43** (solar T4).
- **Alarm 115 (brak modułu lambda)** — `0x08073D38` [STRONG]: gdy moduł lambda jest włączony (`0x2123` „Lambda module presence” = 1, bajt +0x13 obiektu `0x20021FA0`) i przez 100 przebiegów (ok. 10 s) nie ma jego ramek → zgłoszenie (`0x08073D68`); kasowany po powrocie ramek albo przy `0x2123` = 0.
- Brak miejsc zgłoszenia i kasowania stałym kodem: **8** (czujnik spalin), **124** (przepływomierz 1), **130** (błąd czyszczenia), **200** (ruszt; jest tylko w teście blokady pętli palnika), **202** (drzwi).
- Zastrzeżenie: 5 miejsc zgłaszania ma kod liczony w rejestrze (np. 100 + nr modułu), więc dla kodów modułów (124) „brak zgłoszenia” nie jest pewny [INFERENCE].
- Zgodne z tabelą zbiorczą `estyma_re` (ALARMY.md, runda 82). Kody ze zgłoszeniem, ale bez opisu warunków u nas: 30, 110, 123, 150, 151 — do opisania z kodu.
