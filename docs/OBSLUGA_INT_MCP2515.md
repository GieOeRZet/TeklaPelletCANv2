# Obsluga przerwania INT i diagnostyki MCP2515 (firmware ESP)

Dotyczy: `esp/components/mcp2515`, `esp/main/bus.cpp`, `esp/main/config.hpp`, `esp/components/tekla_core/include/tekla/can_stats.hpp`. Zrodlo problemu: `docs/RE_CAN_PANEL_PARAMETRY_2026-12-08.md` (R3, R4, R5), plan: `docs/PLAN_GLOWNY_2026-12-08.md` (watek E). Protokol CAN, predkosc (125 kbit/s) i CNF bez zmian.

## Sprzet i piny
XIAO ESP32-C6 + nakladka Seeed CAN Bus Breakout (MCP2515, transceiver SN65HVD230, kwarc 16 MHz):

| Sygnal | GPIO (XIAO) |
|---|---|
| SCK | 19 (D8) |
| MISO | 20 (D9) |
| MOSI | 18 (D10) |
| CS | 17 (D7) |
| **!INT** | **16 (D6)** (nakladka laczy juz !INT z D6; wyjscie MCP2515 aktywnie niskie) |

W `config.hpp`: `kPinInt = 16`, `kUseIntPin = true`, `kHwFilters = false`. Pin skonfigurowany jako wejscie z pull-upem (gdy nakladki brak/zlacze nie styka, linia stoi wysoko i dziala fallback) i przerwaniem na zboczu opadajacym.

## Odbior: jak dziala
1. MCP2515 ma `CANINTE = RX0IE|RX1IE` (0x03). Ramka w buforze => !INT nisko => zbocze opadajace => ISR (`IRAM_ATTR`, tylko licznik + `vTaskNotifyGiveFromISR`, bez SPI/logowania/malloc).
2. Zadanie magistrali czeka w `mcp::wait_rx()` na powiadomienie z **timeoutem** (min. 1 tick; przy `CONFIG_FREERTOS_HZ=100` = 10 ms) zamiast dawnego odpytywania. Po obudzeniu zawsze odczytuje `CANINTF` (`mcp::recv`) i opróznia oba bufory w petli (w `service()` limit 32 ramek na przebieg; w `transact` petla ograniczona czasem 300 ms).
3. Poziom linii INT jest sprawdzany jako zabezpieczenie przed utracona krawedzia: gdy linia jest nisko, `wait_rx` wraca od razu. **Straznik** (`tekla::IntLevelGuard`): po 8 kolejnych takich powrotach bez znalezionej ramki (linia zwarta do masy / przerwanie utkniete) ignoruje poziom i czeka z timeoutem = zachowanie jak odpytywanie.
4. **Fallback**: gdy `use_int=false`, brak pinu albo nieudana konfiguracja GPIO/ISR - `wait_rx` to zwykle `vTaskDelay(ticks)` jak przed zmiana (CANINTE=0, odpytywanie flag). Gdy INT jest zalogowane, ale nic nie przychodzi (odlaczony przewod), zadanie budzi sie z timeoutu i czyta `CANINTF` - nie gorzej niz dawniej; widac to w `can_poll_timeouts` przy `can_int` = 0.
5. **BUKT**: `RXB0CTRL.BUKT=1` (RXB0 przelewa do RXB1) byl juz ustawiony w sterowniku (`0x64`: RXM=11 + BUKT); zachowany. Bufory: 2 sprzetowe, wiec seria ~8 ramek w ~10 ms panelu jest bezpieczna dopiero przy szybkiej obsludze - stad INT.

## Wylaczenie INT
- Stala: `cfg::kUseIntPin = false` (przebudowa firmware).
- NVS: przestrzen `can`, klucz `int` (u8; 0 = wylaczone, nadpisuje stala), klucz `flt` (u8; 1 = filtry). Brak API/UI do ustawienia - tylko obraz NVS/narzedzie serwisowe. Zerowanie NVS (`factory_reset`) tych kluczy nie dotyka.

## Filtry sprzetowe (opcja, domyslnie WYLACZONA)
`kHwFilters=true`: RXM=00, maska 0x7FF (tylko ramki standardowe), BUKT=1. ID wykorzystywane przez modul (przeglad `bus.cpp`, `sdo.hpp`, `identity.hpp`):
- **0x584** = `0x580 + kBoilerNode` - odpowiedzi SDO kotla (RXF0),
- **0x65F** = `0x600 + kNodeId (95)` - zapytania tozsamosci od panelu (RXF1),
- nadawane przez modul (nie wymagaja filtra): 0x604 (SDO do kotla), 0x5DF (odpowiedzi tozsamosci), 0x75F (boot-up/heartbeat NMT).
- NIE uzywane: 0x704 (heartbeat kotla), NMT 0x000, EMCY, ramki PDO panelu 0x240.. itd. Moduly klientow nie maja dzis podgladu calego ruchu (sniffer); gdyby go dodano, filtry trzeba zostawic wylaczone.
Niewykorzystane filtry powielaja 0x584/0x65F (domyslnie rejestry filtrow = 0 = ID 0, czyli NMT). Wlaczac tylko, gdy `can_rx0ovr/can_rx1ovr` rosna mimo INT.

## R5: przerwanie oczekujacej ramki
`mcp::abort_tx()`: gdy po timeoucie odpowiedzi SDO (`transact`) albo oczekiwania na wolny TXB0 (`send`) ramka nadal czeka (TXREQ), ustawia ABAT w `CANCTRL`, zeruje TXREQ i zdejmuje ABAT. Dzieki temu MCP2515 nie powtarza zapytania do skutku (do ACK), gdy kociol wstanie pozniej. Nie dotyka ramek wyslanych poprawnie; licznik `can_tx_abort`.

## Diagnostyka (`GET /api/diag`, pola addytywne)
`can_eflg`, `can_tec`, `can_rec` (odczyt co ~200 ms), `can_rx0ovr`, `can_rx1ovr` (zdarzenia przepelnienia; flaga EFLG jest kasowana przez firmware po odczycie - sprzet kasuje ja tylko zapisem MCU; liczba to liczba zaobserwowanych flag co 200 ms, nie dokladna liczba zgubionych ramek), `can_int`, `can_rx_frames`, `can_poll_timeouts`, `can_tx_abort`, `can_int_en`. Opis: `docs/API_ESP.md`. Logika liczenia jest w `tekla_core` (`can_stats.hpp`) i testowana natywnie (`sh esp/components/tekla_core/test/run.sh`).

## Konsola i GPIO16/17
GPIO16 = domyslny TX, GPIO17 = RX UART0 konsoli ESP32-C6. Konsola przelaczona na **USB Serial/JTAG** (`CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y` w `esp/sdkconfig.defaults`), wiec po starcie UART0 nie jest uzywany i nie koliduje ani z INT (GPIO16), ani z CS (GPIO17); w kodzie nie ma sterownika UART. Ryzyko: ROM bootloadera chipa moze w pierwszych milisekundach po resecie wypisac tekst na UART0 (GPIO16) - krótki przebieg na linii INT, zanim MCP2515 jest skonfigurowany (CANINTE=0) i zanim wlaczylismy ISR; nie powoduje bledow (flagi i tak czyscimy w `init`). Podglad logow: port USB-C XIAO (CDC), nie piny UART.

## Weryfikacja po OTA (wykonuje koordynator, `GET /api/diag`)
- `can_int_en = true`, `can_int` rosnie (rzedu setek/min przy podlaczonym panelu i kotle),
- `can_poll_timeouts` nie rosnie szybciej niz `can_int`/uptime (przy sprawnym INT to glownie ciche chwile),
- `can_rx0ovr`/`can_rx1ovr` = 0 lub niewiele; `can_tec`/`can_rec` male,
- brak nowych `can_timeout` w dzienniku, `can_age_ms` jak dawniej.
Jesli `can_int` stoi na 0 przy `can_rx_frames` > 0 - INT nie dziala (przewod/pin), a odbior jedzie na fallbacku.

## Ryzyka / nieweryfikowane
Brak ESP-IDF lokalnie - kompilacja i test na sprzecie dopiero w CI (`idf-build`) i u wlasciciela. ISR z flaga IRAM i `portYIELD_FROM_ISR`; zadanie magistrali ma 4096 B stosu (nowy kod nie dodaje duzych zmiennych lokalnych). Przy 100 Hz tick najkrotszy timeout to 10 ms (sama obsluga ramek jest zdarzeniowa). Wylaczenie: patrz wyzej.
