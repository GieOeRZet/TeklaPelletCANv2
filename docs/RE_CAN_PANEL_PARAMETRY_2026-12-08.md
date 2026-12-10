# RE: ustawienia CAN panelu Estyma (FW2213TK) a nasz modul (2026-12-08)

Etykiety dowodow: MEASURED (odczyt bajtow/instrukcji z binarki lub pomiar w emulatorze) / STRONG / INFERENCE / OPEN / REJECTED. Adresy RUNTIME (RAW + 0x08010000). Binarka `analiza/FW2213TK_kopia.bin` (SHA-256 `1d679d68...c5071`). Narzedzie odtwarzajace: `python3 -I analiza/tools/bin_can_params.py [--json]` (asercje na instrukcjach; zapis `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/can_panel_parametry.json`). Nic nie wysylano do kotla. Zrodla przeczytane wg `docs/INDEKS_RE_GDZIE_SPRAWDZAC.md`: PASS 8/37/43, `poll_sequence_655.csv`, `can_tx_boot_no_partners.csv`, `can_node_names.csv`, `vendor_sdo_scada.json`.

## 1. Przepustowosc: bxCAN panelu

### Zegar (SystemInit/SetSysClock, 0x8074518..0x80745FE)
| Pozycja | Wartosc | Dowod |
|---|---|---|
| HSE | 8 MHz (stala `HSE_VALUE` 0x7A1200 @0x8028B1C w RCC_GetClocksFreq; HSI 16 MHz obok) | MEASURED stala; STRONG jako kwarc (PLL: VCO-in <= 2 MHz i SYSCLK <= 180 MHz wymuszaja HSE <= 8 MHz) |
| PLLCFGR = 0x07405A08 | M=8, N=360, P=2, Q=7, zrodlo HSE | MEASURED (literal @0x8074614) |
| SYSCLK | 8/8*360/2 = **180 MHz** (over-drive ODEN+ODSWEN wlaczone, VOS skala 1, Flash 5 WS, ICEN/DCEN/PRFTEN) | MEASURED |
| HPRE / PPRE2 / PPRE1 | /1 / /2 / **/4** (CFGR=0, potem `|=0x8000`, `|=0x1400`) | MEASURED |
| **APB1 (zegar bxCAN)** | **45 MHz** | MEASURED (wyliczone) |
| SysTick | LOAD = SYSCLK*0,001 - 1 (@0x8068064) => tik FreeRTOS 1 ms, zrodlo = rdzen | MEASURED |

### Konfiguracja CAN (funkcja 0x8070B6C, jedyne wywolanie 0x806FDB0 z `movs r0,#0x7d`; inny argument niz 125 kbit/s => zwraca 0 i nie inicjuje)
| Parametr | Wartosc | Dowod |
|---|---|---|
| Uzywany kontroler | **CAN2** (0x40006800), RX=PB12, TX=PB13, AF9 (pull-up, push-pull). CAN1: tylko zegar (APB1ENR bit 25) i banki filtrow; `CAN_Init(CAN1)` nigdzie nie wolany, brak ISR CAN1 | MEASURED (jedyne literaly bazy: CAN1 w CAN_DeInit, CAN2 w init/CanTxTask/ISR) |
| Prescaler | 36 => TQ = 36/45 MHz = **800 ns** | MEASURED |
| BS1 / BS2 / SJW | 5 TQ / 4 TQ / **1 TQ** (SJW=0) => **10 TQ na bit** | MEASURED |
| BTR | **0x00340023** (tryb normalny: nie LBKM, nie SILM) | MEASURED (wg `CAN_Init` 0x8071584) |
| Bitrate | 45 MHz / 36 / 10 = **125 000 bit/s** (bit = 8,000 us) | MEASURED |
| **Punkt probkowania** | (1+5)/10 = **60,0%**, pojedyncze probkowanie (bxCAN nie ma 3x) | MEASURED |
| MCR | TTCM=0, **ABOM=1** (automatyczny powrot z bus-off), AWUM=0, **NART=0** (retransmisja do skutku), RFLM=0 (FIFO nadpisuje najstarsza), TXFP=0 (priorytet wg ID) | MEASURED |
| Tolerancja oscylatorow | min(SJW/(20*NBT), ...) = 0,50% | INFERENCE (wzor CAN 2.0) |
| Przerwania | tylko `CAN_IT_FMP0`, IRQ 64 (CAN2_RX0), priorytet 0x90. **Brak** BOF/ERR/EWG/EPV/FOV/TX | MEASURED |

## 2. Filtry, ID, timeouty, bledy

- **Filtry sprzetowe: brak (przyjmuje wszystko).** Aktywny bank 14 (poczatek CAN2): tryb maski, 16-bit, ID=0, MASKA=0, FIFO0; banki 15..27 wylaczone (MEASURED, 2 petle `CAN_FilterInit` @0x8070C52/0x8070C78). Wszystko (std, ext, RTR) trafia do FIFO0. ISR 0x807F9F8 = `CAN_Receive(FIFO0)` + `xQueueSendFromISR` do kolejki `ReceivedCanMessages` (100 x 20 B, timeout 0 = przy pelnej kolejce ramka ginie). CanRxTask (0x807E94C) blokuje na kolejce i wola dispatcher 0x8073B80, ktory podaje ramke kolejno ~30 obiektom; filtrowanie jest PROGRAMOWE.
- **ID przyjmowane przez obiekty (MEASURED, instrukcje)**: `0x701..0x77F` i `0x581..0x5FF` (tablica obecnosci, 0x801F894); `0x600+node` (serwer SDO panelu, 0x801FF50; wezel z pola obiektu, ctor heartbeat dostaje node=**4** @0x80101DC); `0x584` (poller, 0x8072AB4, wymaga cmd>>5==2, sub 1, walidacja min/max); `0x240..0x257`; `0x180+n`/`0x280+n` (moduly CAN IO, 0x801DFC6); `0x584+n`, `0x1EE+n`, `0x288` (moduly pokojowe/palnika).
- **Heartbeat**: ID `0x700+4`=**0x704**, DLC 1, dana **0x05**, co 10 tikow schedulera (ok. 1 s, 2 ramki w 1000 tikach emulacji: tik 4127 i 5125) (MEASURED w kodzie 0x801DC44/0x801DC6C i w emulacji). Boot-up (dana 0x00) i NMT/SYNC/EMCY: **nie nadawane** w 106 ramkach TX na pustej magistrali (MEASURED w emulacji; w kodzie nie ma innych nadajnikow tych ID).
- **Cykliczne nadawanie panelu** (pusta magistrala): `0x704` hb; `0x605..0x607` (zapis `0x3004:01=0` i odczyt `0x2001:01` dla wezlow 5-7); `0x584` publikacje wartosci lokalnych; PDO-podobne `0x201, 0x240..0x247, 0x250/254/255, 0x26F..0x27F, 0x340.., 0x356, 0x378.., 0x440.., 0x456, 0x540.., 0x556` (co 0,2..5 s) (MEASURED w emulacji; zawartosc OPEN).
- **Odpytywanie `0x604`** (poller 0x80729FC): **jedno zadanie na tik schedulera (ok. 100 ms, INFERENCE z PASS 43)**, kolejnosc `poll_sequence_655.csv` (655 PID, klasy 0..3), po przejsciu listy sam sie zatrzymuje (`+8=0`); bramka `+0x10` ustawiana z menu (nie z wykrycia magistrali). **Brak timeoutu/ponowien klienta SDO** (nie czeka na odpowiedz; okno `+0xC=10` tylko po starcie), ok. 10 ramek/s = ~1% obciazenia 125 kbit/s (MEASURED w kodzie, wartosc obciazenia INFERENCE).
- **Serwer SDO panelu** (0x801FF50): `0x600+node` -> `0x580+node`; upload (cmd 0x40) sub 1..4 (wartosc/typ/min/max zgodnie z `vendor_sdo_scada.json`), download (0x20-0x3F, sub 1 przez setter z walidacja zakresu); abort `0x80` z kodami **0x06020000** (brak obiektu), **0x06010002** (zapis sub 2..6), **0x06090011** (sub >= 7), **0x06090031/0x06090032** (wartosc za duza/mala) (MEASURED). Brak segmentacji i toggle-bit (STRONG: nie ma gałezi segmentow).
- **Tozsamosc/prezencja**: zapytanie `0x600+k` `40 18 10 02` (obiekt 0x1018 sub 2), k=1..127, jedno na wywolanie (0x801F8CA); flaga prezencji wygasa po 0x12C=300 jednostkach ciszy (0x801F92A) = ok. 30 s (INFERENCE: jednostka = tik 100 ms). Wywolujacy skan: OPEN. Nazwa urzadzenia na ekranie Siec wybierana **po node ID** (tablica 0x801F9B2, `can_node_names.csv`), nie po kodzie produktu (STRONG; 0x1018:2 jest tylko odczytywane).
- **Bledy magistrali**: **nie ma obslugi programowej.** Jedyne uzycia bazy CAN2 to init, CanTxTask (0x80754A8) i ISR; nigdzie nie czytane ESR/TEC/REC/MSR/EFLG, brak CAN_GetLastErrorCode; bus-off = tylko sprzetowe ABOM (MEASURED literaly + STRONG brak innych sciezek). TX: `CAN_Transmit` zwraca 4 (brak skrzynki) => `vTaskDelay(2)` (2 ms) i ponowienie **bez limitu** (0x80754F4) – przy braku ACK (puste CAN) 3 skrzynki sie zapelniaja i CanTxTask czeka az ktos potwierdzi (STRONG; w emulacji niewidoczne).

## 3. Porownanie z naszym modulem (MCP2515)

| Wielkosc | Panel | Modul (`config.hpp`, `mcp2515.cpp`) | Ocena |
|---|---|---|---|
| Bitrate | 125 000 | 16 MHz, CNF1=0x03 (BRP 4, SJW 1), CNF2=0xF0, CNF3=0x86 => TQ 0,5 us, 16 TQ => **125 000** | **ZGODNE** (czas bitu 8,000 us oba; vendor `bitrate_kbit=125` zgodne; panel akceptuje tylko 125) |
| TQ / bit | 10 | 16 (SYNC 1, PRSEG 1, PS1 7, PS2 7) | rozne podzialy, ten sam czas bitu: OK |
| Punkt probkowania | 60,0% (4,8 us) | 56,25% (4,5 us), SAM=1 (3 probki), BTLMODE=1 | w normie (50..87,5%); roznica 0,3 us nieistotna |
| SJW | 1 TQ = 0,8 us | 1 TQ = 0,5 us | patrz rekomendacja R2 |
| Tolerancja osc. | 0,50% | 0,3125% (SJW/(20*NBT)) | kwarce +-50 ppm = 0,005%: duzy zapas (INFERENCE) |
| Tryb | normalny, ABOM, NART=0 | normalny; MCP2515 retransmituje do ACK | zgodne |
| Odbior | akceptuj wszystko, FIFO0 + kolejka 100 | RXM=11 (bez filtrow), 2 bufory + rollover, odpytywanie flag, petla 5 ms w bezczynnosci | ryzyko przepelnienia: R3 |

**Zdolnosc przy dluzszym kablu**: suma PRSEG+PS1 to u nas 8 TQ = 4,0 us, u panelu 5 TQ = 4,0 us: **identyczna** odpornosc na opoznienie propagacji. Przy 5 ns/m i petli nadajnik-odbiornik ok. 0,5 us budzet pozwala teoretycznie na > 100 m (INFERENCE; parametry transceivera nieznane). Nasz punkt 56% jest o 0,3 us wczesniejszy niz panelu – to jedyny (minimalny) uszczuplenie marginesu. Nie uznajemy 56% za zrodlo bledow (REJECTED jako przyczyna; brak danych o bledach z pomiarow w repo, stary projekt v1 pracowal na tych samych CNF – wg opisu `archiwum_v1`, bez raportu pomiarowego: STRONG).

**Node ID / heartbeat / okres**: wezel 95 (0x5F) **nie wystepuje** w tablicy panelu (zajete: 4, 5-8, 0x40-0x47, 0x50/51, 0x54-0x57, 0x5A-0x5C, 0x64-0x67, 0x6E-0x75, 0x78-0x7F) – brak kolizji (MEASURED). Domyslne ID ze starego v1 (87 = CAN IO BIG, 90 = VIDE GSM) **kolidowalyby** z nazwami tablicy panelu. Heartbeat 1 s (`kHeartbeatMs`) = okres panelu i << 30 s wygasania prezencji. Panel nazwie nas "UNKNOWN" (po node ID); komentarz w `config.hpp` (`kProduct` – "panel dobiera nazwe po kodzie produktu") jest **niezgodny z binarka** (STRONG; wymaga weryfikacji na ekranie Siec). Nasze 0x604 (odczyty) sa bit-w-bit takie same jak zapytania pollera panelu (`40 idx 01 ...`) i vendor (`0x604/0x584`) – zgodne.

**Timeouty/ruch**: SDO timeout 300 ms (`kSdoTimeoutMs`) – panel nie ma timeoutu, wiec nie ma tu wzorca; 300 ms jest wystarczajace przy odpowiedzi w kilka ms (INFERENCE; brak pomiaru czasu odpowiedzi kotla w repo = OPEN). Zestaw podstawowy ~28 PID, 1-2 Hz => ok. 25-45 zapytan/s (odpowiedz+zapytanie ok. 2 ms) = ok. 5-10% pasma (INFERENCE z `live.hpp`) obok ~1% pollera panelu: bez konfliktu. Efekt uboczny (STRONG): panel przyjmuje KAZDA ramke `0x584` (cmd 0x40..0x5F) do swojego magazynu, takze odpowiedzi na nasze zapytania, jesli jego poller jest aktywny; wartosci poprawne i walidowane zakresem – bez szkody. Nasze `transact` dopasowuje po indeksie, wiec odpowiedz na zapytanie pollera panelu o ten sam PID tez je zamknie (poprawna wartosc).

### Rekomendacje dla modulu (NIE wdrozone)
- **R1 (bez zmian, MEASURED)**: bitrate/CNF zostaja (125 kbit/s zgodne). Nie dotykac `kNodeId=95`.
- **R2 (opcjonalne, niski priorytet, INFERENCE)**: CNF1 0x03 -> 0x43 (SJW 2 TQ) lub 0xC3 (SJW 4): tolerancja resynchronizacji 0,31% -> 0,63%/1,25% bez zmiany czasu bitu i punktu probkowania. Zmiana niepotrzebna, jesli brak bledow na kablu; wymaga testu na kotle.
- **R3 (srednie, INFERENCE)**: panel generuje serie 8 ramek `0x240..0x247/0x340../0x440../0x540..` w ~10 ms i inne cykliczne; modul ma 2 bufory RX i odpytuje flage co 5 ms w bezczynnosci -> mozliwe `RX0OVR` (utrata ramek, w tym `0x584`, jesli trafi w serie). Ustawic **filtry sprzetowe MCP2515**: RXM=00, maska 0x7FF, RXF0=0x584 (0x580+kBoilerNode), RXF1=0x600+kNodeId (zapytania tozsamosci), ew. RXF2=0x700+4 (prezencja kotla, jesli kiedys potrzebna); lub skrocic petle (np. 1 ms) / uzyc pinu INT. Wazne tylko jesli klienci nie potrzebuja podgladu calego ruchu (jesli tak: zostawic RXM=11 i skrocic opoznienie).
- **R4 (diagnostyka, STRONG)**: czytac `EFLG` (RX0OVR/RX1OVR, TXBO/TXEP/RXEP) i `TEC/REC` (rejestry 0x1C/0x1D) i udostepnic w diagnostyce; panel tego nie robi, wiec bledy magistrali sa u niego niewidoczne – lepszy podglad niz oryginal.
- **R5 (STRONG)**: po timeoucie `send` (50/20 ms) ramka zostaje w TXB0 (MCP2515 powtarza do ACK). Rozwazyc `ABAT` (CANCTRL bit 4) + wyczyszczenie TXREQ, aby nie wysylac spoznionych zapytan, gdy kociol w koncu wstanie. Nie zmienia protokolu.
- **R6**: usunac/sprawdzic komentarz o `kProduct` (panel nazywa po node ID) – tylko dokumentacja.
- **R7 (SOF)**: CNF3=0x86 ma bit SOF=1; przy CLKEN=0 (CANCTRL=0x00) CLKOUT wylaczony, wiec nieszkodliwe; bez zmian (INFERENCE z datasheetu).

## 4. Okresowe ramki panelu a nasz modul; wykrywanie konfliktu wezla (C8)

- Panel nadaje okresowo: `0x704` hb (1 s), `0x605..0x607` (1 s), `0x584` (publikacje), PDO-podobne rodziny (patrz wyzej). **Modul nadaje tylko** boot-up `0x75F` 00 + hb `0x75F` 05 co 1 s oraz odpowiedzi SDO `0x580+95`=**0x5DF** na zapytania `0x65F`. Roznica: panel **nie nadaje boot-upu**, my tak (bezpieczne: panel traktuje kazda ramke 0x7xx jako zywa). Panel nie nadaje SYNC/NMT-start/EMCY, wiec modul nie musi ich odbierac (MEASURED w emulacji).
- Panel **nie wykrywa konfliktu ID**: handler obecnosci 0x801F894 tylko ustawia flage `[node]=1` przy `0x7xx/0x58x`, bez porownania z wlasnym node (4) – obcy hb `0x704` po prostu oznacza "wezel 4 zywy"; brak LSS, brak "node guarding" i brak sprawdzenia unikalnosci w kodzie (STRONG: pelna lista uzyc ID 0x700/0x600/0x580 w funkcjach CAN). Wynik: **C8 musi byc po naszej stronie.**
- Rekomendowany algorytm C8 (nie wdrozony, INFERENCE oparty o to, co robi panel – aktywny skan `0x600+k: 40 18 10 02` = standardowy probe obecnosci):
  1. Po starcie MCP2515 w trybie **listen-only** (CANCTRL REQOP=0x60; nie wysyla ACK i nie zaklóca) przez >= 2,5 s (2 okresy hb panelu 1 s + zapas).
  2. Jesli w tym czasie jakakolwiek ramka `0x700+kNodeId`, `0x580+kNodeId` lub `0x600+kNodeId` (nie nasza) – **konflikt**.
  3. Aktywny probe: wyslac `0x600+kNodeId` `40 18 10 02 ...`; odpowiedz `0x580+kNodeId` w 300 ms = konflikt (panel robi to samo dla k=1..127, wiec obcy wezel odpowiada).
  4. Brak konfliktu: dopiero wtedy tryb normalny, boot-up + hb. Przy konflikcie: nie nadawac, wybrac inne wolne ID z tablicy panelu (np. 93..99, 104..109, 9..63) i zglosic w diagnostyce.

## 5. Zgodnosc z dokumentem producenta (`vendor_sdo_scada.json`, STRONG, zrodlo zewnetrzne)
| Pozycja | Dokument | Binarka | Wynik |
|---|---|---|---|
| bitrate | 125 kbit/s | 125 000 (BTR 0x340023, argument 0x7d) | **zgodne** |
| wezel igneoTouch | 0x04 | ctor hb node=4, hb 0x704 | **zgodne** |
| SDO request / answer | 0x604 / 0x584 | `0x600+node` (serwer), poller 0x604, RX 0x584 | **zgodne** |
| sub-indeksy 1..4 (wartosc/typ/min/max) | tak | upload sub 1..4 w serwerze, download tylko sub 1 | zgodne (STRONG) |
| ID 11-bit standard | domyslnie | ramki StdId (PASS 37: rekord `StdId 0x0604`, IDE=0) | zgodne |

Brak sprzecznosci (przy sprzecznosci wygrywa binarka). **Czego brakuje w `vendor_sdo_scada.json`** (wniosek z tego, co jest w pliku; samego PDF nie ma, wiec czy PDF to zawiera – OPEN): warstwa fizyczna i okablowanie (CAN-H/CAN-L/GND, zlacze/pinout, zasilanie), terminacja 120 Ω i dlugosc/typ kabla, punkt probkowania/BTR i tolerancja, format ramki (DLC, kolejnosc bajtow), kody komend SDO i abort (0x42/0x4F/0x60/0x80 i kody 0x0602.../0x0609...), heartbeat/NMT (0x704, 1 s), limity czasu SDO i zalecany okres odpytywania, lista nadajnikow ID zajetych (tablica wezlow), zasady unikalnosci node ID i dolaczania wlasnego wezla (zakresy wolne), zachowanie zapisu (walidacja min/max, odczyt zwrotny).

## OPEN
1. Kto odpowiada na zapytania `0x604` panelu (panel jest tez serwerem SDO wezla 4 – STRONG – wiec rola "kociol = wezel 4" vs "panel = wezel 4" wymaga pomiaru na magistrali).
2. Okres pollera i wywolujacy skan tozsamosci `0x801F8CA` (jedyne dane: emulacja, PASS 43).
3. Rzeczywisty kwarc HSE (8 MHz wg stalej; nie sprawdzono na plytce) i rzeczywiste opoznienie transceivera.
4. Pomiar na prawdziwej magistrali: czas odpowiedzi kotla, `EFLG`/`REC` naszego MCP2515, `RX0OVR` w seriach panelu.

## Uzupelnienie 2026-12-10: rola panelu i modulu "BIG" (pomiar przez HA na kotle wlasciciela)
- Konfiguracja kotla wlasciciela: `0x3500` ("Glowny modul IO") = **0 = BIG**, `0x3501` (Autokonfiguracja) = 0, `0x350A` (czujnik powrotu) = 1, `0x3606` = 0; `0x3502` (modul rozszerzajacy CO) i `0x372A`/`0x372F`/`0x3747` nie sa zwracane (starszy firmware). Temperatura powrotu `0x4000` jest dostarczana z kanalu 5 wezla **0x56 (CAN IO BIG)** przez PDO (RE `live_sources.json`) - BIG to osobny wezel czujnikowo-wykonawczy; logike (menu, nastawy, alarmy 50/51, presety modeli) trzyma panel z FW2213TK (wezel 4), czyli binarka, ktora mamy. Wlasciciel: panel = glowny sterownik, BIG = IO (zgodne z RE).
- **Korekta (pomiar w emulatorze, ten sam dzien):** `0x3729` (Is summer time) liczy sam panel z 0x3721 i 0x372A (regula w RE_UZUPELNIENIA_EDYTORY_PROGI), nie nadawca z CAN; brak bezposrednich odwolan w kodzie wynika z dostepu przez ogolne API rekordow. Wlasciciel mial racje (panel = glowny sterownik). Nieustalone nadal: pochodzenie `0x3628`/`0x3333` ("z zewnatrz"). `/api/network` modulu pokazuje dzis tylko "Kociol (4)" i modul ESP - lista widzianych wezlow (hb 0x7xx) wymagalaby rozszerzenia firmware modulu.
