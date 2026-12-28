#pragma once
#include <cstdint>
#include <cstddef>
#include "tekla/live.hpp"
#include "tekla/can_stats.hpp"
namespace bus {
bool start();                                              // MCP2515 + zadanie magistrali (kolejka zlecen + poller)
bool read(uint16_t pid, uint32_t* raw);                    // blokujaco (<= kSdoTimeoutMs), zlecenia maja priorytet nad pollerem
bool write(uint16_t pid, uint32_t raw, uint8_t std_size = 0);   // std_size 0 = ramka jak panel (0x42); 1/2/4 = standardowy SDO download                    // wywolywac TYLKO po tekla::plan_write (straznik)
bool cache_get(uint16_t pid, uint32_t* raw);                // nastawy z pamieci podrecznej (odczyt w tle); false = jeszcze nie ma
void cache_put(uint16_t pid, uint32_t raw);                // po zapisie/odczycie zwrotnym
bool cache_unreachable(uint16_t pid);                      // PID bez odpowiedzi kotla (np. starszy firmware): nie robic blokujacych odczytow, odswieza w tle
void cache_mark_fail(uint16_t pid);                        // nieudany odczyt blokujacy -> stan 'brak odpowiedzi' (rzadkie ponowienia w tle)
bool pid_absent(uint16_t pid);                              // PID nieobecny w kotle (ABSENT, tekla/absent.hpp): ukryty u klientow; nie robic blokujacych odczytow
size_t absent_pids(uint16_t* out, size_t cap, bool live_only);   // lista PID-ow ABSENT (live_only = tylko z zestawu live)
uint32_t absent_version();                                 // licznik zmian stanu ABSENT (do ramki WS)
bool is_live_pid(uint16_t pid);                            // PID z zestawu live (czytany na biezaco)
bool sync_time(uint32_t epoch, uint32_t* confirmed);        // dedykowany tor czasu: 0x372F=1 + PID 0x2165
void rest_all_sets(uint32_t ttl_ms);                   // GET /api/state?all=1: odpytywanie wszystkich zestawow przez ttl_ms (integracje bez WebSocket)
void set_screen_mask(uint8_t mask);                        // zestaw ekranu (tekla::LiveScreen), bity sumowane przez klientow
size_t changes(tekla::LiveItem* out, size_t cap);          // zmiany od ostatniego wywolania (do /ws)
size_t snapshot(tekla::LiveItem* out, size_t cap);         // wszystkie znane wartosci live
tekla::CanStats can_stats();                               // liczniki diagnostyczne CAN/MCP2515 (/api/diag)
bool can_ok(); uint32_t last_reply_age_ms();
struct NodeSeen { uint8_t node; uint32_t age_s; uint32_t frames; };
size_t nodes(NodeSeen* out, size_t cap);                   // wezly widziane na magistrali (heartbeat 0x700+n, odpowiedzi SDO 0x580+n); pasywnie
uint32_t node_conflicts();                                 // C8: ile razy odebrano ramke zarezerwowana dla NASZEGO wezla (0x700+id / 0x580+id) = obcy wezel o tym samym ID; 0 = brak konfliktu
const char* node_name(uint8_t node);                       // nazwa wg tablicy panelu (UNKNOWN gdy brak)
}
