// Sterownik MCP2515 (SPI) dla ESP-IDF 5.x: CAN 125 kbit/s, ramki standardowe 11-bit. NIEKOMPILOWANE w srodowisku agenta (brak toolchaina) - do weryfikacji na sprzecie.
#pragma once
#include <cstdint>
#include "tekla/sdo.hpp"
#include "tekla/can_stats.hpp"
namespace mcp {
struct Pins { int sck, miso, mosi, cs, irq, spi_hz; };
enum class Osc : uint8_t { MHz8, MHz16 };
struct Options { bool use_int = true; bool hw_filters = false; uint16_t filter_id[2] = {0x584, 0x65F}; };   // use_int: przerwanie INT (RX0IE|RX1IE) + zadanie czeka na powiadomienie, z fallbackiem na odpytywanie; hw_filters: RXM=00, maska 0x7FF, filter_id[] (reszta filtrow powielona)
bool init(const Pins& p, Osc osc, const Options& o = Options{});   // reset, konfiguracja 125 kbit/s, domyslnie bez filtrow (przyjmuje wszystko), BUKT, tryb normalny
bool send(const tekla::CanFrame& f, uint32_t timeout_ms);
bool recv(tekla::CanFrame* f);                     // bez blokowania; false = brak ramki
bool wait_rx(uint32_t ticks);                      // czeka na ramke: z INT = powiadomienie z ISR albo timeout (min. 1 tick), bez INT = zwykle vTaskDelay(ticks) jak dawniej; true = obudzone przez INT / niski poziom INT
void poll_errors();                                // co ~200 ms: EFLG (liczniki przepelnien RX0OVR/RX1OVR + kasowanie flag), TEC, REC; tylko z zadania magistrali
void abort_tx();                                   // przerywa oczekujaca ramke w TXB0 (ABAT) - po timeoucie, zeby nie byla powtarzana do ACK; tylko z zadania magistrali
tekla::CanStats stats();                           // migawka licznikow diagnostycznych (/api/diag)
uint32_t tx_count(); uint32_t rx_count(); uint32_t err_count();
}
