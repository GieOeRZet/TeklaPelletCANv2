# Sterowniki generyczne: pompa i mieszacz — odczyt z kodu FW2213TK (2026-12-16)

Źródło: binarka, `analiza/tools/bin_arm_dump.py`: pompa `0x0806967C` (+ `0x080696C6` ustaw żądanie, `0x080696CA` odczyt stanu, `0x080696D6` ćwiczenie), mieszacz `0x08069428` (tick) i krok `0x08069460`, `0x0806955E` zapis polecenia. Etykieta: **STRONG** (kod); jednostki czasu i przypisanie bitów RPDO oznaczone osobno. Konstruktorzy potwierdzają subobiekty pompy w CWU i solarze oraz pompę+mieszacz w CO1; użycie przez kocioł i bufor wymaga osobnego śladu instancji.

## 1. Pompa (`0x0806967C`)
Pola: +6 stan, +8 kanał wyjściowy (obiekt wyjścia z trybem testu), +0xC tryb, +0xD żądanie automatyki (ustawiane `0x080696C6`), +0x10 licznik postoju, +0x14 licznik ćwiczenia, +0x15 flaga ćwiczenia.
- Brak kanału wyjściowego (+8 = 0): stan := 0.
- Tryb (+0xC) = **1** → stan 0 (wymuszone OFF); = **2** → stan 2 (wymuszone ON, zapisywane do kanału jako 2); inaczej: flaga ćwiczenia (+0x15) = 1 → stan 1, w przeciwnym razie stan = żądanie automatyki (+0xD).
- Kanał wyjściowy (`[+8]+8` = tryb testu z PID „… test”): **1 → wyjście 0, 2 → wyjście 1**, inaczej wyjście = stan; wartość zapisywana do wyjścia metodą wirtualną (`[vtable+8]`) i do ramki RPDO przez warstwę wyjść.
- **Ćwiczenie pompy** (`0x080696D6`): przy stanie 0 licznik postoju (+0x10) rośnie o 1 na wywołanie; po osiągnięciu `0x69781` = **432001** wywołań flaga ćwiczenia := 1; licznik ćwiczenia (+0x14) rośnie, po **51** wywołaniach flaga := 0. Przy stanie ≠ 0 licznik postoju zerowany. Tick pompy jest osobną pozycją schedulera (8 instancji, co przebieg = 0,1 s), więc pompa rusza **po 12 h nieprzerwanego postoju na ok. 5 s** (432001 i 50 przebiegów) [MEASURED w emulacji funkcji; okres z `graf_funkcjonalny/32`; poprawione 2026-12-28, dawniej błędnie „co 5 dni przez 51 s”].

## 2. Mieszacz 3-drogowy (`0x08069428`, krok `0x08069460`)
Tick: licznik +0x23 rośnie, co 10 wywołań wołany jest krok regulacji; licznik +0x24 cyklicznie do 600. Pola kroku (baza = obiekt+0x18): +0 zadana [°C] (calc obiegu), +4 wskaźnik na pomiar zasilania [dC], +0xA tryb testu (1/2 = wymuszenie), +0xE licznik kroków, +0x10 pozostały czas impulsu, +0x12 czas pełnego otwarcia [s], +0x14 tryb (1 = automat, 2/3 = ręczne pełne otwarcie/zamknięcie na czas +0x12, 0 = wyłączony), +0x15 poprzedni tryb, +0x16 **kierunek wyjścia** (0 stop, 1/2 = kierunek).
- Automat (tryb 1): co **31** kroków (licznik +0xE ≥ `0x1F`) porównanie pomiaru M [dC] z zadaną Z [°C]:
  - M > 10·(Z + 1) → kierunek **1**, czas impulsu = (M − 10·Z)·czas_pełny / 1000, obcięty do czasu pełnego;
  - M < 10·(Z − 1) → kierunek **2**, czas = (10·Z − M)·czas_pełny / 1000, obcięty do czasu pełnego;
  - w paśmie ±1 °C: kierunek 0 (martwa strefa).
  Licznik kroków zerowany; w każdym kroku pozostały czas impulsu (+0x10) maleje o 1, a wyjście kierunku trwa, dopóki > 0.
- Tryby ręczne 2/3: kierunek 1 (3) lub 2 (2) przez czas pełnego otwarcia (+0x12), po czym 0; zmiana trybu zeruje licznik impulsu.
- Tryb testu (+0xA) 1 lub 2 nadpisuje kierunek i zeruje impuls.
- **Jednostka czasu impulsu [INFERENCE]:** krok co 10 wywołań; przy 10 Hz = 1 s, więc „31 kroków” = 31 s (zgodne z dotychczasowym opisem „co 31 s”), czas impulsu w sekundach.
- Przypisanie kierunków 1/2 do bitów RPDO (np. `0x256` B0 0x04/0x08 dla CO1) wykonuje warstwa wyjść — nie odczytane w tym przebiegu **[OPEN]**.

## 3. Weryfikacja na danych kotła
Kocioł właściciela: `0x22B5` (czas otwarcia mieszacza CO1) = 120 s, `0x22A5` = 1 (CO1 z czujnikiem zasilania), `0x2277` (stan pompy kotła) = 1, `0x2299` (stan pompy CO1) = 1, `0x2278` (pompa CWU) = 0 — zgodne z logiką (pompa kotła i CO1 pracują przy grzaniu, CWU nie ładuje). Dynamika mieszacza nie jest odczytywalna z pojedynczych odczytów.

## 4. Otwarte
- Obiekty wyjść: kiedy `[kanał+8]` (tryb testu) jest ustawiany — powiązanie z PID „… test” (22 wyjścia, `outputs_test.json`).
- Przypisanie kierunków mieszacza do bitów ramek RPDO.


## 3. Pump → kanał wyjściowy: dokładny virtual setter (odczyt statyczny 2026-12-17)

Dodatkowy odczyt instrukcji `FUN_0806967C` (RUNTIME; PROJECT `0x0805967C`) domyka interfejs wywołania z obiektu pompy do obiektu kanału:

- `[this+0x08]` jest wskaźnikiem na obiekt kanału; NULL kończy metodę bez wywołania.
- Kanał ma bajt trybu testowego pod `channel+0x08`.
- Metoda oblicza wartość kanału, zapisuje pole 16-bitowe pod `channel+0x0A` i pole pomocnicze pod `channel+0x06`.
- Następnie ładuje `channel->vptr`, pobiera metodę z `vtable+0x08` (slot 2) i wykonuje `BLX r2` pod `0x080696B6`.
- Wywołanie dostaje `r0=channel`, `r1=wartość`; konkretna implementacja slotu 2 zależy od vtable obiektu kanału.

To jest **STRONG/STATIC** dla relacji pompa → abstrakcyjny kanał → virtual setter. Nie jest to dowód zapisu do RPDO: konkretna vtable kanału, metoda slot 2, dalszy dispatcher i bajty RPDO nadal wymagają osobnego trace'u. Nie utożsamiam testowych PID-ów wyjść z normalną automatyką.


## 5. Kompozycja obiektu CO1 (odczyt konstruktora 2026-12-17)

W kodzie konstruktora CO1 (RUNTIME `0x080802DC`, PROJECT `0x080702DC`; w `functions.json` to funkcja 72 B z `executed_in_emulator=false`) odtworzono następujący układ:

- wywołanie base scheduler constructor `0x08014824` z `r1=30` (callsite RUNTIME `0x080802EA`);
- ustawienie vptr `0x080A4460`; slot0 = RUNTIME `0x0806E3C4` (tick CO1);
- generic pump constructor RUNTIME `0x080257A0` z `r0=this+0x30` (callsite `0x080802F6`);
- generic mixer constructor RUNTIME `0x080257B8` z `r0=this+0x48` oraz `r1=this+0x2A` (callsite `0x08080302`); drugi argument jest przekazywany do pola/konfiguracji pomiaru mieszacza.

Oba konstruktory generyczne wywołują base scheduler constructor `0x08014824` z `r1=30`, ustawiają własny vptr i mają slot0 odpowiednio `0x0806967C` (pompa) oraz `0x08069428` (mieszacz). Base scheduler zapisuje reload=1 i initial countdown=30.

**Granica dowodu:** relatywne offsety subobiektów są STRONG/STATIC. Konstruktor nie ma bezpośredniego BL, ale jego adres (`0x080802DD`) jest słowem w puli literałów funkcji `0x08010E34` (pod `0x080119BC`) — wywołanie pośrednie przez wskaźnik; nie przypisuję bezwarunkowo `this` konstruktora do live RAM `0x200208EC`. **Errata 2026-12-17 (audyt):** wcześniejsza wersja tego akapitu opierała „executed=true” na funkcji spod adresu `0x080702CC` w `functions.json`, czyli innej funkcji (baza projektu użyta jako runtime); prawdziwy konstruktor nie jest oznaczony jako wykonany w emulatorze. Powiązanie konkretnego obiektu CO1 z absolutnymi adresami subobiektów pozostaje OPEN, choć układ klasy jest odtworzony.
