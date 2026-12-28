# Graf funkcjonalny firmware Estyma FW2213TK — integracja warstw (2026-12-17)

> **Uwaga o aktualności (2026-12-17):** ten dokument jest zapisem z chwili sporządzenia. Bieżące liczby, statusy luk i krawędzi: `docs/graf_funkcjonalny/STATUS.md` (generowany; obowiązuje w razie rozbieżności).

Status: **WORK IN PROGRESS — NIE ZAMYKAĆ GRAFU**. Ten dokument scala wyłącznie krawędzie, dla których istnieje dowód w binarce, emulatorze lub pomiarze kotła. Brak krawędzi w grafie nie oznacza braku zależności w firmware. Nie utożsamiać kolejności sekcji z kolejnością wykonania.

Firmware: `analiza/FW2213TK_kopia.bin`, SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`, 2 031 616 B, RAW 0 -> runtime 0x08010000. Adresy poniżej są runtime, chyba że jawnie oznaczono inaczej.

## 1. Legenda dowodowa

- **HARD/STATIC** — instrukcje binarki dowodzą relacji lub zapisu/odczytu.
- **MEASURED/EMULATOR** — relacja obserwowana w emulatorze.
- **MEASURED/BOILER** — relacja potwierdzona odczytem lub rejestracją na kotle.
- **STRONG** — logika odczytana z kodu, ale nie wszystkie połączenia wykonawcze/instancje są jeszcze wykazane.
- **INFERENCE** — wniosek wymagający dodatkowego potwierdzenia.
- **OPEN** — brak dowodu na daną krawędź/semantykę.
- **REJECTED** — wcześniejsza interpretacja wycofana; nie wolno jej używać jako krawędzi.

## 2. Graf wysokiego poziomu — aktualnie udowodnione fragmenty

```mermaid
flowchart TD
  SCHED["Global scheduler 0x200246E8 / 0x080147C8"] --> MGR["Parameter manager 0x20008D84: slot0 0x08010FCE"]
  SCHED --> CO1TICK["CO1 slot0/tick 0x0806E3C4"]
  CO1TICK --> CH["Obieg CO1"]
  CANRX["CAN2 RX / FIFO0 / kolejka"] --> RXTASK["CanRxTask"]
  RXTASK --> DISPATCH["Dispatcher 0x08073B80"]
  DISPATCH --> MODS["Obiekty odbiorcze CAN (~30)"]
  MODS --> PARAMS["Rekordy / wartości PID w RAM"]

  WEATHER["Czujnik zewnętrzny"] --> SEASON["Obiekt temp. zewn. 0x20024630"]
  SEASON --> SUMMER["0x3721 + 0x372A -> 0x3729"]
  SUMMER --> CH["Obieg CO1 0x0806E3C4"]
  PARAMS --> CH

  CH --> CHREC["Rekord odbiornika CO1: aktywny/temp/moc"]
  DHW["CWU 0x08071D38"] --> DHWREC["Rekord odbiornika: 0x2111"]
  BUFFER["Bufor 0x080264F4"] --> BUFREC["Rekord odbiornika: 0x2211"]
  CHREC --> AGG["Agregator 0x08020CD2"]
  DHWREC --> AGG
  BUFREC --> AGG
  AGG --> BOILERSP["Zadana kotła 0x2004"]
  PARAMS --> BOILERSP
  BOILERSP --> MODE["Decyzja trybu kotła 0x08068EE0.."]
  MODE --> BURNER["Tryb BO+0xF2"]
  BURNER --> SELECT["Selektor stanów 0x08063240"]
  SELECT --> BSTATE["Maszyna stanów palnika"]
  BSTATE --> POWER["SetPower 0x08063E48"]
  PID["Regulator mocy 0x0806926C"] --> POWER
  POWER --> BLOWER["Tor mocy/dmuchawy/dozowania"]
  BSTATE --> PUMPS["Pompy / mieszacze / inne wyjścia"]
  CH --> PUMPS
  DHW --> PUMPS
  BUFFER --> PUMPS
  SOLAR["Solar 0x08073798"] --> PUMPS
  PUMPS --> CHANNEL["Abstrakcyjny kanał wyjściowy"]
  CHANNEL --> VSET["vtable slot 2: virtual setter"]
  VSET -. "dalszy caller/implementacja OPEN" .-> RPDO["Ramki RPDO"]
  TEST["Test 22 wyjść"] -. "20/22 różnice MEASURED" .-> RPDO
```

**Uwaga:** linia od wirtualnego settera kanału do konkretnych ramek RPDO jest celowo przerywana. Znamy abstrakcyjny interfejs i osobno mamy pomiar testowy ramek; nie mamy jeszcze dowodu łączącego konkretną instancję kanału, jej vtable slot 2 i kod składający normalne RPDO. Nie wolno scalać tych dwóch źródeł w jedną krawędź HARD.

## 3. Scheduler obiektów — domknięty mechanizm, otwarty nadrzędny caller

- Base constructor `FUN_08014824` ustawia bazowy vptr, pola okresu/licznika `object+0x04/+0x05`, inicjalizuje scheduler state i rejestruje obiekt przez `FUN_0801478C`. **HARD/STATIC**.
- `FUN_0801478C` wstawia obiekt do dynamicznej listy schedulera (helpery `FUN_08017DCE`, `FUN_08017DD8`, `FUN_08017DE8`). Scheduler state: `0x200246E8`, pola listy +0x04/+0x08/+0x0C. **HARD/STATIC**.
- `FUN_080147C8` iteruje listę, dekrementuje licznik obiektu, a po osiągnięciu zera pobiera `object->vptr[0]` i wykonuje `BLX`; następnie odnawia licznik z `object+0x04`. **HARD/STATIC**. Dla parameter managera slot0 = `FUN_08010FCE`; dla CO1 slot0 = `0x0806E3C4`.
- Potwierdzone przykłady instancji: (a) parameter manager `0x20008D84` powstaje przez startup `0x0800DDC0`, wywołuje base scheduler constructor `0x08014824`, rejestruje się w `0x200246E8`, a vtable `0x080A44F0` slot 0 wskazuje `FUN_08010FCE`; (b) konstruktor CO1 `0x080802DC` wywołuje base scheduler constructor `0x08014824` z `r1=30`, a slot 0 jego vtable wskazuje tick CO1 `0x0806E3C4`; subobiekty pompy i mieszacza mają własne schedulowane konstruktory. **HARD/STATIC** dla konstruktorów, rejestracji i vptr.
- **OPEN:** kto/który task wywołuje `FUN_080147C8`, z jaką częstotliwością, i pełna lista aktywnych obiektów z ich okresami. Nie wolno przeliczać `r1=30` na sekundy bez potwierdzenia częstotliwości nadrzędnego dispatchera.

## 4. CAN i warstwa danych

### 4.1 Odbiór

1. **CAN2**: 125 kbit/s, PB12/PB13, bxCAN, FIFO0. Filtry sprzętowe skonfigurowane jako maska zero — przyjmują wszystkie ramki. **MEASURED/STATIC**.
2. ISR RX0 odbiera ramkę i wysyła do kolejki `ReceivedCanMessages` (100 × 20 B; timeout 0, więc pełna kolejka może zgubić ramkę). **HARD/STATIC**.
3. `CanRxTask` odbiera z kolejki i przekazuje do dispatchera `0x08073B80`. **HARD/STATIC**.
4. Dispatcher przekazuje ramkę kolejno do około 30 obiektów odbiorczych; filtracja jest programowa. **HARD/STATIC**.
5. Obiekty aktualizują dane/rekordy RAM; kompletne przypisanie każdego identyfikatora CAN do odbiorcy i każdego odbiorcy do PID pozostaje **OPEN** poza zmapowanymi przypadkami.

### 4.2 SDO/publikacja

- Panel jest węzłem CANopen 4; heartbeat `0x704`, dane `0x05`, około 1 s. **MEASURED/EMULATOR + HARD/STATIC**.
- Odczyt SDO panelu: `0x604`, command `0x40`; publikacja lokalnych zmian: `0x584`, command `0x42`. **HARD/STATIC**.
- Lokalny zapis parametru: `FUN_08011812` waliduje i zapisuje wartość rekordu; `FUN_0801117C` wykrywa różnicę local/shadow i buduje publikację `0x0584`; +0x7180 prowadzi do sink `0x20008D60`, slot 0 sinka do `FUN_0806E59C`; TX queue/CAN2. **HARD/STATIC — zamknięty most maszynowy**.
- To jest ścieżka zapisu parametru/publikacji, a nie dowód na tor wyjść fizycznych (RPDO). Tych dwóch mechanizmów nie łączyć.

## 5. Zapotrzebowanie cieplne — główny tor sterowania kotłem

### 5.1 Obieg CO1

- Tick klasy CO1: `0x0806E3C4`; obiekt wskazany w analizie: `0x200208EC`. **STRONG**.
- Konstruktor CO1: runtime `0x080802DC`, vptr `0x080A4460`, slot 0 -> `0x0806E3C4`; konstruuje subobiekt pompy pod `this+0x30` i mieszacza pod `this+0x48`. **HARD/STATIC**.
- Obliczenie zadanej obiegu: ręczna `0x2146` lub pogodowa interpolacja punktów `0x22C5`, `0x400C`, `0x22C9`, `0x22CD`; wynik bazowy `0x22AD`. Korekty pokojowe, obniżenie, lato, oszczędzanie i limity modyfikują wynik.
- Rekord odbiornika CO1 `0x22F5 = calc + 0x22B1`; rekord zawiera aktywność, temperaturę i moc. Gdy nieaktywny, po dobiegu temp. zadana = 7.
- Potwierdzenie kotła: `0x22C9=28`, `0x22CD=25`, temperatura zewn. 19 dC -> `0x22AD=27`; `0x22B1=5` -> `0x22F5=32`; agregacja/program podnosi `0x2004` do 60. **MEASURED/BOILER**.
- Dokładna semantyka flagi obiektu +0x9E i pełna bramka aktywności rekordu nadal **OPEN**.

### 5.2 CWU

- Tick CWU `0x08071D38`; obiekt `0x20022148`. **STRONG**.
- Łańcuch wewnętrzny: kontrola czujnika/alarm 30 -> wynikowa temperatura `0x201A` -> ładowanie/zapotrzebowanie `0x2111` -> pompa -> cyrkulacja. Antylegionella wywoływana co 10 ticków, gdy `0x2297 != 0`.
- `0x2111=7` oznacza brak zapotrzebowania; podczas ładowania `0x2111 = W + 0x2216`. Histereza startu/końca wg `0x2212`.
- Backup 2026-12-10: `0x201A=55`, `0x2110=535`, `0x2212=5`, `0x2216=5` -> `0x2111=60`. **MEASURED/BACKUP**.
- Źródło temperatury źródła i flaga gotowości pompy (`this+0x10`, `this+0xC)) nadal **OPEN**.

### 5.3 Bufor

- Tick bufora `0x080264F4`; obiekt `0x20022090`. **STRONG**.
- Czujniki -> alarmy 31/32 -> energia `0x3174` -> ładowanie i zapotrzebowanie `0x2211` -> pompa ładowania / zezwolenie odbiorników.
- `0x2211=7`, gdy bufor nie skonfigurowany lub czujniki góra/dół nieważne; podczas ładowania `0x2211=0x2115+0x299B`.
- `0x3174` = energia 0..100% z uśrednienia poprawnych czujników (minimum dwa).
- U właściciela bufor jest wyłączony (`0x2107=0)); logika dynamiczna nie ma potwierdzenia live na tym kotle. **STRONG, bez MEASURED/BOILER dynamiki**.
- Źródło S i flagi nadpisujące pompę pozostają **OPEN**.

### 5.4 Agregator i zadana kotła

- Agregator `0x08020CD2(wynik, lista)`: rekord = {aktywny, temperatura @+2, moc @+5}; aktywny = OR, temperatura = maksimum aktywnych, moc = suma ograniczona do 100. **STRONG**.
- Kocioł używa listy pod `kocioł+8`; wynik programu `0x2002`:
  - 3 -> `0x2003`;
  - 1 -> `0x2003`, gdy harmonogram kotła aktywny, inaczej 7;
  - 2 -> wynik agregatora, 7 jeśli brak aktywnych;
  - 0 -> jak 2, lecz tylko podczas aktywnego harmonogramu.
- `0x2005=0` lub `0x2006=0` wymusza 7. Wynik ≠7 jest ograniczany przez dolny/górny limit obiektu. Dokładne znaczenie pól limitów jest **INFERENCE**.
- Korekta istotna: brak odbiorników = 7, nie 60. 60 może wynikać z dolnego limitu dla aktywnego żądania o niższej temperaturze.

## 6. Kocioł i palnik

### 6.1 Decyzja trybu

- Kocioł tick `0x08068A68`, obiekt `0x20020ED4`; wskaźnik palnika w polu +0x8C. **STRONG**.
- Decyzja `0x08068EE0..0x08068FAE` zapisuje tryb BO+0xF2; alarmy 2/5/53, tryb kominiarza, progi temperatury względem `0x2004`, ON/OFF `0x2005`, zezwolenie `0x2006` i ochrona przeciwzamrożeniowa 7 °C mają określoną kolejność; ostatni zapis wygrywa.
- `0x2007` jest kopią stanu BO+0x11C zapisywaną przez kocioł. **STRONG**, zgodne z rejestracją kotła.

### 6.2 Maszyna stanów palnika

- Obiekt palnika BO `0x20020C4C`; tablica metod `0x080A1BB0`; tick `0x08062B0C`; SetPower `0x08063E48`; wyjścia `0x08063F88`. **STRONG**.
- Selektor `0x08063240` wybiera handler na podstawie mode BO+0xF2 i stanu BO+0x11C. Stany rozpoznane: 0 postój, 1 rozpalanie, 2 rozżarzanie, 5 modulacja, 6 wygaszanie, 7 czyszczenie, 8 pauza, 10 alarm. 3/4/9 bez handlera w tej tablicy.
- Zmierzone przejścia: 0->7->1; 1->2; 2->5; 5->6 (przez 8, zależnie od pauzy); 6->0; brak płomienia w modulacji może prowadzić do ponownego rozpalania lub stanu alarmowego. **MEASURED/BOILER** dla opisanych cykli.
- Alarmy 139 (nieudane rozpalenie), 140 (brak ognia/opału), 131 (błąd wygaszania) są powiązane z handlerami; pełna analiza funkcji alarmowej 20 KB i wszystkie gałęzie nadal wymagają osobnego zamknięcia.

### 6.3 Regulator mocy i tor spalania

- Regulator `0x0806926C` wykonuje krok co 600 globalnych ticków (~60 s), gdy aktywny; rampa zadanej o 1 °C/krok; uchyb `e=10*Zr-T`, ograniczony ±100; wybór dwóch zestawów PID i przyrostowy wzór; wynik `0x4006`.
- `0x4006` -> SetPower `0x08063E48` -> BO+0x276 (zadana moc, ograniczana). Moc wygładzona `0x4005` to inna wielkość, nie wyjście PID.
- Tor dmuchawy w modulacji: krzywa `0x2261..0x2265` od mocy BO+0xF0 + korekta `0x2273` + korekta tlenu BO+0x156, clamp 1..100; zapis BO+0x4E. Pomiar cyklu zgodny z wyliczeniem.
- Kto dokładnie wywołuje krok regulatora w cyklu schedulerowym i źródło zadanej `[PID object+0x1C]` nadal **OPEN**.

## 7. Pompy, mieszacze, solar i kaskada

### 7.1 Sterowniki generyczne

- Pompa `0x0806967C`: tryb ręczny OFF/ON, test, automatyczne żądanie, ćwiczenie okresowe; kanał wyjściowy przez obiekt wskazywany przez +8.
- Mieszacz `0x08069428` / krok `0x08069460`: tryb automatyczny, ręczny, test; sterowanie impulsowe względem zadanej i pomiaru, martwa strefa ±1 °C.
- Konstruktor CO1 tworzy pompę i mieszacz; konstruktor CWU/solar ma potwierdzone subobiekty pompy. Powiązanie wszystkich instancji kotła/bufora/CO2..4 do konkretnych kanałów jest niekompletne.
- Pompa zapisuje wartość do kanału przez `channel->vtable[2]` (slot +0x08), argumenty `r0=channel`, `r1=value`. **HARD/STATIC** dla wirtualnego interfejsu; konkretna implementacja i dalszy tor RPDO **OPEN**.

### 7.2 Solar

- Tick `0x08073798`; warunek konfiguracji `0x2108 != 0`; temperatury T1/T2/T3 -> status/pompa `0x3120`/`0x311C`; moc `0x2101`; alarmy 40–42. **STRONG**.
- Solar właściciela jest nieskonfigurowany, więc dynamika nie jest potwierdzona pomiarem live.

### 7.3 Kaskada

- Dispatcher `0x080204A4`, krok `0x08020530`, co 10 globalnych przebiegów (~1 s), gdy `0x350C=1`.
- Energia bufora `0x3174` i temperatura góry/ustawienie `0x2112/0x2280` decydują o zwiększaniu/zmniejszaniu poziomu po czasie `0x3517/0x3518`.
- Wyjście poziomu wybiera żądanie `0x2211` bufora dla master/slave lub 7. CANopen SDO do slave node 5/6/7 jest zmierzone w emulatorze; dokładna korelacja wartości poziomu z wartością zapisywaną do `0x3004:01` pozostaje **OPEN**.
- U właściciela kaskada wyłączona; brak live potwierdzenia dynamiki.

## 8. Alarmy — sprzężenie z logiką

- API alarmowe: raise `FUN_08015198(obiekt,kod)`, clear `FUN_08015104(obiekt,kod)`, active bit 16 `FUN_0801516C`, unacknowledged bit 17 `FUN_08015134`. Poprzednie pomylenie active/unacknowledged jest **REJECTED**.
- Alarmy są wyzwalane w podsystemach źródłowych (np. kocioł, palnik, CWU, bufor, solar, paliwo, magazyn) i część z nich wpływa z powrotem na decyzję trybu palnika.
- Przykłady HARD: alarm 2 kocioł >90 °C / clear <88 °C; alarm 5 wejście STB; alarmy 4/6 czujnik/przegrzanie palnika; 30 CWU; 31/32 bufor; 40–42 solar; 50/51 progi paliwa; 139/140/131 cykl palnika.
- Nie ma jeszcze pełnej macierzy: alarm -> wszystkie callsite'y -> wpływ na obiekt nadrzędny -> zachowanie palnika/wyjść. Nie zamykać całej warstwy alarmów.

## 9. Wyjścia fizyczne — rozdzielenie dwóch dowodów

1. **Normalny tor automatyki:** pompa/mieszacz -> kanał wyjściowy -> virtual setter slot 2. Dalsza implementacja kanału, dispatcher i serializacja normalnych RPDO **OPEN**.
2. **Tor testu wyjść:** pomiar emulatora wymusił 22 PID testowe; 20 pozycji spowodowało obserwowalną różnicę w 28 ramkach, dwie (pompa kotła `0x2286`, pompa CO1 `0x229D`) nie miały różnicy, bo bity były już aktywne w bazie. To **MEASURED/EMULATOR**, nie pełne 22/22 niezależne mapowania.
3. Mapa testowa nie jest dowodem, że normalna automatyka używa dokładnie tego samego call path, choć wynikowe kanały mogą być wspólne.

## 10. Główne luki blokujące zamknięcie grafu

| ID | Luka | Dlaczego blokuje | Następny dowód wymagany |
|---|---|---|---|
| G01 | Nadrzędny caller `FUN_080147C8`, częstotliwość dispatchu i komplet instancji schedulera | Mechanizm listy i slot0 jest znany, ale nie znamy zegara nadrzędnego ani pełnego runtime membership | znaleźć caller `FUN_080147C8`, jego task/timer i odtworzyć listę obiektów z okresami |
| G02 | Wyjściowy kanał: vtable slot2 implementacje | Nie znamy krawędzi automatyka -> konkretne RPDO | odzyskać wszystkie vtable kanałów, konstruktorów i BLX targetów |
| G03 | Mapowanie instancji pomp/mieszaczy na kanały i PID | Nie da się połączyć logiki CO/CWU/bufora z fizycznym wyjściem | śledzenie konstruktorów i wskaźników dla każdej instancji |
| G04 | CAN RX -> konkretne rekordy PID dla wszystkich węzłów/ramek | Niepełna ścieżka wejść do regulatorów | mapa dispatcher->handler->offset->PID dla wszystkich obiektów |
| G05 | Kocioł: źródła + pola warunków +0x84/+0x86/+0x88 | Niepełna interpretacja warunków trybu | pełny data-flow writers/constructors |
| G06 | PID regulatora: caller kroku i źródło zadanej +0x1C | Niepełny cykl regulatora | scheduler caller + constructor/setter źródła setpoint |
| G07 | Agregator: pełne listy odbiorników i aktywacja rekordów | Nie wiadomo, czy wszystkie odbiorniki i warianty są uwzględnione | konstruktor listy kotła i wszystkich rekordów, w tym CWU/bufor |
| G08 | Pompa/mieszacz: wszystkie konkretne vtable kanałów | Normalne wyjścia niepowiązane z ramkami | class/vtable mapping + dataflow do CAN TX |
| G09 | Kaskada: poziom -> SDO 0x3004:01 | Wartość wysyłana nie została skorelowana z poziomem | emulator A/B dla poziomów 0..max + diff ramek |
| G10 | Alarmy: pełny wpływ i pozostałe dynamiczne kody | Część alarmów ma nieznane callsite'y i skutki | kompletna macierz raise/clear, odbiorcy, zależności |
| G11 | Obiekty bufora i źródła ciepła CWU | Źródła S i flagi ready niezamknięte | śledzenie writerów wskaźników/pól w konstruktorach i tickach |
| G12 | CO2..CO4 i wszystkie warianty kotła | CO1 nie dowodzi identyczności wszystkich instancji | konstruktory, parametry i mapowanie slotów dla każdej instancji |

## 11. Priorytet dalszej analizy (kolejność prac)

1. **G01 + G02 + G03** — znaleźć nadrzędny caller schedulera i domknąć virtual dispatch kanału wyjściowego; to klucz do grafu wykonawczego end-to-end.
2. **G06** — zamknąć caller PID i źródło setpoint.
3. **G04 + G07** — pełne wejścia CAN i wszystkie rekordy agregatora.
4. **G05 + G11 + G12** — pola warunków kotła, źródła ciepła, instancje CO2..4.
5. **G09** — korelacja kaskady i SDO.
6. **G10** — domknięcie alarmów i ich wpływu.

## 12. Źródła szczegółowe

- `docs/RE_CAN_PANEL_PARAMETRY_2026-12-08.md`
- `docs/RE_PALNIK_Z_KODU_2026-12-16.md`
- `docs/RE_OBIEG_CO_Z_KODU_2026-12-16.md`
- `docs/RE_CWU_Z_KODU_2026-12-16.md`
- `docs/RE_BUFOR_Z_KODU_2026-12-16.md`
- `docs/RE_REGULATOR_MOCY_Z_KODU_2026-12-16.md`
- `docs/RE_POMPY_MIESZACZE_Z_KODU_2026-12-16.md`
- `docs/RE_SOLAR_Z_KODU_2026-12-16.md`
- `docs/RE_KASKADA_Z_KODU_2026-12-16.md`
- `docs/RE_SEZON_I_TEMP_ZEWN_Z_KODU_2026-12-16.md`
- `docs/RE_ALARMY_WARUNKI_2026-12-14.md`
- `docs/RE_WYJSCIA_RPDO_2026-12-17.md`
- `docs/RE_BINARKA_PELNA_PODSUMOWANIE.md`

## 13. Kryterium zamknięcia

Graf można oznaczyć jako **CLOSED** dopiero po:
- odzyskaniu nadrzędnego call path do schedulera oraz listy aktywnych instancji -> slot0/tick z ich rzeczywistymi okresami;
- odzyskaniu virtual dispatch kanałów i połączeniu go z konkretnymi ramkami RPDO;
- przypisaniu wszystkich istotnych wejść CAN i rekordów PID;
- zamknięciu źródeł zadanych/temperatur i list odbiorników;
- oddzieleniu ścieżek statycznych, emulowanych i zmierzonych na kotle;
- rozwiązaniu lub jawnej kwarantannie każdej luki G01–G12;
- uruchomieniu testu regresyjnego spójności grafu z adresami/offsetami w dokumentach źródłowych.

Do czasu spełnienia tych kryteriów status pozostaje **WORK IN PROGRESS**.


## Addendum 2026-12-17 — runtime scheduler inventory (branch ccr-be8a1bcb-5t76j0)

A deterministic emulator RAM snapshot now closes the instance-count gap for one startup configuration:
- 228 unique object pointers in the scheduler vector;
- 54 vptr classes and 51 unique slot0 targets;
- 146 instances with a known role/class label, 82 without a role assignment;
- all 228 objects have reload=1; snapshot countdown distribution is 227×1 and 1×208.

The vector address is grounded in the scheduler implementation: scheduler state 0x200246E8, vector at +8 (0x200246F0), begin/end at 0x200246F4/0x200246F8. FUN_08014764 initializes the vector, FUN_0801478C inserts, and FUN_080147C8 iterates and dispatches slot0. The pass period remains measured on the real boiler at 0.1 s; the outer caller of FUN_080147C8 remains OPEN.

The snapshot confirms runtime scheduler membership for the burner at 0x20020C4C (vptr 0x080A1BB0, slot0 0x08062B0C), boiler at 0x20020ED4, alarm manager, cascade, external-temperature/season object, and the previously catalogued manager/RTC/CAN poller/CO/CWU/buffer/solar/pump/mixer/power-PID/fuel-monitor classes. Burner registration is therefore no longer OPEN for this snapshot; its exact constructor/registration path remains OPEN.

Four CO-class instances share vptr 0x080A4460. Only 0x200208EC is currently named CO1; the other three are not assigned CO2–CO4 without configuration evidence. Their embedded pump (+0x30) and mixer (+0x48) addresses exactly match four of eight generic-pump instances and four of five generic-mixer instances. Boiler (+0xD0 pump, +0xE8 mixer, +0x118 power PID), CWU (+0x24/+0x3C pumps), and solar (+0x24 pump) account for the remaining instances. This closes the live parent/child RAM composition for the captured state, not the output-channel mapping.

The measured vptr set has 54 classes; 48 intersect the 64 unique vptrs in the 69-row static candidate scan. Six measured vptrs are absent from that static scan (0x0808B810, 0x0808B7A0, 0x080A440C, 0x080A1BB0, 0x080A1BC4, 0x08099488); 16 static candidates are not instantiated in this snapshot. These differences are explicit analysis targets, not automatic errors.

Largest unresolved classes:
- vptr 0x080A1CA0: 61 instances, slot0 0x0800DABA; constructor FUN_0800F150 sets this vptr, provider pointer +0x10 and selector +0x14. Tick is a timed state/value writer; slot1/slot2 call provider virtual methods. Exact selector/PID mapping remains OPEN.
- vptr 0x080A1BD8: 48 instances, slot0 FUN_0800EBC4; constructor FUN_0800EB68 sets provider pointer +0x20, selector +0x24 and conversion mode +0x0E. Tick reads and converts provider values; slot1/slot2 expose cached values/status. Exact selector/PID mapping remains OPEN.
- vptr 0x080A1C78: one instance at 0x200111E0; constructor FUN_0800F1DC, tick FUN_0800F224, callback dispatched every 10 scheduler ticks.
- vptr 0x080A1BC4: one instance at 0x2002110C; slot0 FUN_0800F3DC and shared parameter-cache interface entries in vtable slots 5–7; semantic role remains OPEN.
- vptr 0x0808B810: seven alarm state/counter monitors, slot0 FUN_0800DE44; alarm subsystem classification is confirmed, exact alarm-ID mapping remains OPEN.
- vptr 0x0808B7A0: nine CAN module watchdogs, slot0 FUN_0800E878; watchdog counter +0x168 (u16), threshold 300, offline flag +0x0A; module/node mapping remains OPEN.
- vptr 0x080A1C00: five CAN input value trackers, constructor FUN_0800EFEC and tick FUN_0800F06A; source pointers +0x38/+0x3C and cached values +0x08/+0x0C; exact input mapping remains OPEN.

The machine graph now represents the measured snapshot as a distinct evidence node and upgrades runtime membership edges to MEASURED/EMULATED. It does not convert emulator evidence into REAL_DEVICE validation and does not infer missing semantic labels.
