#include "bus.hpp"
#include "config.hpp"
#include "mcp2515.hpp"
#include "tekla/model.hpp"
#include "tekla/identity.hpp"
#include "tekla/absent.hpp"
#include "driver/gpio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "nvs.h"
using namespace tekla;
namespace bus {
static const char* TAG = "bus";
struct Req { bool write; uint16_t pid; uint32_t raw; uint32_t* out; bool* ok; SemaphoreHandle_t done; uint8_t ws; };   // ws: 0 = zapis jak panel (0x42), 1/2/4 = standardowy SDO download (0x2F/0x2B/0x23, jak stary TeklaPelletCAN v1)
static QueueHandle_t q; static tekla::IdentityResponder g_ident(cfg::kNodeId, cfg::kName, cfg::kVersion, cfg::kProduct); static bool g_booted; static int64_t g_hb_us;
static bool g_can_ok; static int64_t g_last_reply_us; static volatile uint8_t g_mask = LS_BASE;
static volatile int64_t g_rest_until; static uint8_t eff_mask(int64_t now) { return g_mask | (now < g_rest_until ? 0xFE : 0); }
static double g_val[kLiveCount]; static bool g_known[kLiveCount], g_dirty[kLiveCount]; static int64_t g_next_us[kLiveCount]; static uint8_t g_fail[kLiveCount]; static SemaphoreHandle_t g_mu;   // g_fail: kolejne nieudane odczyty PID-u przy zywej magistrali (backoff)
static tekla::BusLiveness g_bl; static tekla::Availability g_av[kLiveCount]; static volatile uint32_t g_av_ver; static tekla::SdoOutcome g_out; static bool g_out_valid;   // dostepnosc PID-ow (ABSENT/PENDING, tekla/absent.hpp); g_bl/g_out/g_out_valid tylko w zadaniu magistrali; g_av i CEnt::av pod g_mu
// Widziane wezly CAN (pasywnie, bez nadawania): heartbeat 0x700+n i odpowiedzi SDO 0x580+n kazdego odebranego pakietu; tylko zadanie magistrali zapisuje, /api/network czyta (liczby 32-bit, odczyt atomowy)
static uint32_t g_node_ms[128], g_node_n[128], g_conflicts;
static void note_node(const CanFrame& f) {
  uint32_t id = f.id; int n = -1; if (id >= 0x701u && id <= 0x77Fu) n = (int)(id - 0x700u); else if (id >= 0x581u && id <= 0x5FFu) n = (int)(id - 0x580u);
  if (n == cfg::kNodeId) { g_conflicts++; return; }   // C8: nasze wlasne ramki nie wracaja do odbiornika MCP2515, wiec heartbeat 0x700+n / odpowiedz SDO 0x580+n naszego wezla oznacza OBCY wezel o tym samym ID (bez nadawania; do diagnostyki)
  if (n <= 0) return; g_node_ms[n] = (uint32_t)(esp_timer_get_time() / 1000) | 1u; g_node_n[n]++;
}
static bool transact(const CanFrame& tx, uint16_t pid, uint32_t* raw) {                // wyslij, czekaj na 0x580+node z tym samym indeksem; wynik rozrozniony w g_out (OK / brak odpowiedzi / SDO abort)
  g_out_valid = false; if (!mcp::send(tx, 50)) return false; int64_t end = esp_timer_get_time() + (int64_t)cfg::kSdoTimeoutMs * 1000;
  while (esp_timer_get_time() < end) { CanFrame f; if (mcp::recv(&f)) { note_node(f); if (f.id == 0x600u + cfg::kNodeId) { CanFrame o; if (g_ident.handle(f, &o)) mcp::send(o, 20); continue; } SdoReply r = sdo_parse_reply(cfg::kBoilerNode, f); if (r.ok && r.index == pid) { g_last_reply_us = esp_timer_get_time(); g_can_ok = true; g_bl.on_reply(pid, g_last_reply_us); g_out = SO_OK; g_out_valid = true; if (raw) *raw = r.value; return true; } if (r.abort && r.index == pid) { g_last_reply_us = esp_timer_get_time(); g_can_ok = true; g_bl.on_reply(pid, g_last_reply_us); g_out = sdo_outcome_from_abort(r.value); g_out_valid = true; return false; } } else mcp::wait_rx(1); }   // z INT: budzi ramka (min. 1 tick); bez INT: vTaskDelay(1) jak dawniej
  mcp::abort_tx();   // timeout: niech MCP2515 nie powtarza zapytania do ACK (R5)
  g_can_ok = esp_timer_get_time() - g_last_reply_us < 5000000; g_out = SO_TIMEOUT; g_out_valid = true; return false;
}
// Wartosci LK_PLAIN dekodowane wg typu PID z modelu panelu: SDO zwraca 4 B, a starszy bajt przy parametrach 8-bitowych bywa 0x01 (np. 0x2105 = 257 zamiast 1).
static double plain_value(uint16_t pid, uint32_t raw) {
  const PidEntry* e = find_pid(pid); if (!e) return (double)(raw & 0xFFFF);
  switch (e->type) { case TT_U8: return (double)(raw & 0xFF); case TT_S16: return (double)(int16_t)(raw & 0xFFFF); case TT_U32: return (double)raw; default: return (double)(raw & 0xFFFF); }
}
static CanFrame std_write_frame(uint16_t pid, uint32_t raw, uint8_t size) {   // standardowy zapis SDO (expedited download), sub=1
  CanFrame f{}; f.id = 0x600u + cfg::kBoilerNode; f.len = 8; f.data[0] = size == 1 ? 0x2F : size == 4 ? 0x23 : 0x2B; f.data[1] = pid & 0xFF; f.data[2] = pid >> 8; f.data[3] = 1;
  for (uint8_t i = 0; i < size; i++) f.data[4 + i] = (raw >> (8 * i)) & 0xFF; return f;
}
static void service() {                                      // tozsamosc wezla: odpowiedzi SDO na zapytania panelu + boot-up/heartbeat NMT
  CanFrame f, o; for (int i = 0; i < 32 && mcp::recv(&f); i++) { note_node(f); if (f.id == 0x600u + cfg::kNodeId && g_ident.handle(f, &o)) mcp::send(o, 20); }   // limit iteracji: serie ramek panelu nie zablokuja watku
  mcp::poll_errors();
  int64_t now = esp_timer_get_time(); if (now - g_hb_us >= (int64_t)cfg::kHeartbeatMs * 1000) { g_hb_us = now; mcp::send(g_booted ? tekla::nmt_heartbeat_frame(cfg::kNodeId) : tekla::nmt_bootup_frame(cfg::kNodeId), 20); g_booted = true; }
}
// ---- pamiec podreczna nastaw (PID-y spoza zestawu live): odczyt w tle, aby ekrany/klienci dostawali wartosci od razu
struct CEnt { uint16_t pid; uint8_t state; uint8_t fails; uint32_t raw; int64_t last_us, want_us; tekla::Availability av; };   // state: 0 nieznany, 1 ok, 2 brak odpowiedzi
static CEnt g_c[320]; static size_t g_cn;
static CEnt* c_find(uint16_t pid, bool add) {
  for (size_t i = 0; i < g_cn; i++) if (g_c[i].pid == pid) return &g_c[i];
  if (!add || g_cn >= sizeof g_c / sizeof g_c[0]) return nullptr; g_c[g_cn] = {pid, 0, 0, 0, 0, 0, tekla::Availability{}}; return &g_c[g_cn++];
}
static bool is_live(uint16_t pid) { for (size_t i = 0; i < kLiveCount; i++) if (kLive[i].pid == pid) return true; return false; }
// Wynik odczytu (g_out z ostatniej transakcji) -> dostepnosc PID-u (watek magistrali). li = indeks w kLive albo -1 (wtedy szukamy go, a potem w cache). ABSENT = nie ma w kotle (docs/PARAMETRY_NIEOBECNE.md)
static void av_note(uint16_t pid, int li) {
  if (!g_out_valid) return; int64_t now = esp_timer_get_time(); bool ch = false;
  if (li < 0) for (size_t i = 0; i < kLiveCount; i++) if (kLive[i].pid == pid) { li = (int)i; break; }
  xSemaphoreTake(g_mu, portMAX_DELAY);
  if (li >= 0) { ch = tekla::avail_update(g_av[li], g_out, pid, g_bl, now); if (g_av[li].absent) g_known[li] = false; }
  else { CEnt* e = c_find(pid, false); if (e) { ch = tekla::avail_update(e->av, g_out, pid, g_bl, now); if (e->av.absent) e->state = 2; } }
  if (ch) g_av_ver++;
  xSemaphoreGive(g_mu);
}
static bool cache_step(int64_t now) {   // jeden odczyt w tle (gdy poller live nie ma nic do roboty); priorytet: chciane przez klienta > nieznane > odswiezanie
  xSemaphoreTake(g_mu, portMAX_DELAY); CEnt* best = nullptr; int bp = 9;
  for (size_t i = 0; i < g_cn; i++) { CEnt& e = g_c[i]; int p = 9; bool wanted = e.want_us > now; int64_t age = now - e.last_us;
    if (e.av.absent) { if (age >= 120000000) p = 4; }   // nieobecny w kotle: tylko ponowna proba w tle co 120 s (powrot po aktualizacji firmware kotla)
    else if (wanted && e.state == 1 && age >= 3000000) p = 0; else if (wanted && e.state == 0) p = 0;
    else if (e.state == 2 && e.av.fails > 0 && e.av.fails < tekla::kAbsentFails && age >= (wanted ? 1500000 : 10000000)) p = wanted ? 1 : 3;   // seria potwierdzajaca (3 kolejne proby przy zywej magistrali -> ABSENT)
    else if (wanted && e.state == 2 && age >= 20000000) p = 1;
    else if (e.state == 0) p = 2; else if (e.state == 1 && age >= 30000000) p = 3; else if (e.state == 2 && age >= 120000000) p = 4;
    if (p < bp || (p == bp && best && e.last_us < best->last_us)) { bp = p; best = &e; } }
  uint16_t pid = best && bp < 9 ? best->pid : 0; xSemaphoreGive(g_mu); if (!pid) return false;
  uint32_t raw = 0; bool ok = transact(sdo_read_frame(cfg::kBoilerNode, pid), pid, &raw); av_note(pid, -1);
  xSemaphoreTake(g_mu, portMAX_DELAY); CEnt* e = c_find(pid, false); if (e) { e->last_us = esp_timer_get_time(); if (ok) { e->raw = raw; e->state = 1; e->fails = 0; } else if (e->state == 1 && ++e->fails < 2) {} else { e->state = 2; } } xSemaphoreGive(g_mu); return true;
}
static void task(void*) {
  for (;;) {
    service();
    Req r; if (xQueueReceive(q, &r, 0) == pdTRUE) {
      uint32_t v = 0; bool ok = r.write ? transact(r.ws ? std_write_frame(r.pid, r.raw, r.ws) : sdo_write_frame(cfg::kBoilerNode, r.pid, r.raw), r.pid, &v) : transact(sdo_read_frame(cfg::kBoilerNode, r.pid), r.pid, &v);
      if (!r.write) av_note(r.pid, -1);
      if (r.out) *r.out = v; if (r.ok) *r.ok = ok; xSemaphoreGive(r.done); continue;
    }
    int64_t now = esp_timer_get_time(); bool did = false;
    for (size_t i = 0; i < kLiveCount && !did; i++) {
      const LiveDef& d = kLive[i]; if (!((d.sets & LS_BASE) || (d.sets & eff_mask(now))) || now < g_next_us[i]) continue;
      uint32_t raw, per = d.period_ms; did = true;
      bool rok = transact(sdo_read_frame(cfg::kBoilerNode, d.pid), d.pid, &raw); av_note(d.pid, (int)i);
      if (rok) { g_fail[i] = 0; double v = d.kind == LK_PLAIN ? plain_value(d.pid, raw) : live_value(d.kind, raw); xSemaphoreTake(g_mu, portMAX_DELAY); if (!g_known[i] || g_val[i] != v) { g_val[i] = v; g_dirty[i] = true; } g_known[i] = true; xSemaphoreGive(g_mu); }
      else if (g_can_ok) {   // magistrala zyje, a ten PID milczy (np. starszy firmware kotla): rzadziej pytamy (3 porazki -> 30 s, 10 -> 120 s), wartosc starsza niz kilka prob jest uznana za nieznana (nie wisi zamrozona)
        if (g_fail[i] < 255) g_fail[i]++;
        if (g_fail[i] >= 3 && per < 30000) per = 30000; if (g_fail[i] >= 10 && per < 120000) per = 120000;
        if (g_fail[i] >= 5) { xSemaphoreTake(g_mu, portMAX_DELAY); g_known[i] = false; xSemaphoreGive(g_mu); }
      }
      if (g_av[i].absent && per < 120000) per = 120000;   // nieobecny w kotle: ponowna proba co 120 s
      g_next_us[i] = esp_timer_get_time() + (int64_t)per * 1000;
    }
    if (!did && !cache_step(now)) mcp::wait_rx(pdMS_TO_TICKS(5));   // z INT: czeka na ramke (min. 1 tick); bez INT: vTaskDelay jak dawniej
  }
}
bool start() {
  if (cfg::kExternalAntenna) { gpio_config_t g{}; g.pin_bit_mask = (1ULL << cfg::kPinRfSwitch) | (1ULL << cfg::kPinRfAntenna); g.mode = GPIO_MODE_OUTPUT; gpio_config(&g); gpio_set_level((gpio_num_t)cfg::kPinRfSwitch, 0); gpio_set_level((gpio_num_t)cfg::kPinRfAntenna, 1); }   // jak PelletCAN (external_antenna)
  mcp::Pins p{cfg::kPinSck, cfg::kPinMiso, cfg::kPinMosi, cfg::kPinCs, cfg::kPinInt, cfg::kSpiHz};
  mcp::Options mo; mo.use_int = cfg::kUseIntPin; mo.hw_filters = cfg::kHwFilters; mo.filter_id[0] = 0x580u + cfg::kBoilerNode; mo.filter_id[1] = 0x600u + cfg::kNodeId;
  { nvs_handle_t h; uint8_t v; if (nvs_open("can", NVS_READONLY, &h) == ESP_OK) { if (nvs_get_u8(h, "int", &v) == ESP_OK) mo.use_int = v != 0; if (nvs_get_u8(h, "flt", &v) == ESP_OK) mo.hw_filters = v != 0; nvs_close(h); } }
  if (!mcp::init(p, cfg::kOsc16MHz ? mcp::Osc::MHz16 : mcp::Osc::MHz8, mo)) { ESP_LOGE(TAG, "MCP2515 init nieudany"); return false; }
  q = xQueueCreate(16, sizeof(Req)); g_mu = xSemaphoreCreateMutex(); for (size_t l = 0; l < kListCount; l++) for (uint16_t i = 0; i < kLists[l].n; i++) if (!is_live(kLists[l].pids[i])) c_find(kLists[l].pids[i], true); xTaskCreate(task, "bus", 4096, nullptr, 5, nullptr); return true;
}
static bool submit(bool wr, uint16_t pid, uint32_t raw, uint32_t* out, uint8_t ws = 0) {
  Req r{wr, pid, raw, out, nullptr, xSemaphoreCreateBinary(), ws}; bool ok = false; r.ok = &ok;
  if (xQueueSend(q, &r, pdMS_TO_TICKS(200)) != pdTRUE) { vSemaphoreDelete(r.done); return false; }
  xSemaphoreTake(r.done, portMAX_DELAY); vSemaphoreDelete(r.done); return ok;     // zadanie magistrali ZAWSZE oddaje semafor (timeout transakcji = ok=false), wskazniki na stos pozostaja wazne
}
// Wartosc z pamieci podrecznej: true = jest (raw); false = jeszcze nie ma (PID zarejestrowany i oznaczony jako chciany - zostanie odczytany w tle)
bool cache_get(uint16_t pid, uint32_t* raw) {
  xSemaphoreTake(g_mu, portMAX_DELAY); CEnt* e = c_find(pid, true); bool ok = false; if (e) { e->want_us = esp_timer_get_time() + 20000000; if (e->state == 1) { *raw = e->raw; ok = true; } } xSemaphoreGive(g_mu); return ok;
}
void cache_put(uint16_t pid, uint32_t raw) { xSemaphoreTake(g_mu, portMAX_DELAY); CEnt* e = c_find(pid, true); if (e) { e->raw = raw; e->state = 1; e->fails = 0; e->last_us = esp_timer_get_time(); } xSemaphoreGive(g_mu); }
bool cache_unreachable(uint16_t pid) { xSemaphoreTake(g_mu, portMAX_DELAY); CEnt* e = c_find(pid, false); bool r = e && e->state == 2; xSemaphoreGive(g_mu); return r; }
void cache_mark_fail(uint16_t pid) { xSemaphoreTake(g_mu, portMAX_DELAY); CEnt* e = c_find(pid, true); if (e && e->state != 1) { e->state = 2; e->last_us = esp_timer_get_time(); } xSemaphoreGive(g_mu); }
bool is_live_pid(uint16_t pid) { return is_live(pid); }
bool pid_absent(uint16_t pid) {
  xSemaphoreTake(g_mu, portMAX_DELAY); bool r = false;
  for (size_t i = 0; i < kLiveCount; i++) if (kLive[i].pid == pid) { r = g_av[i].absent; xSemaphoreGive(g_mu); return r; }
  CEnt* e = c_find(pid, false); r = e && e->av.absent; xSemaphoreGive(g_mu); return r;
}
size_t absent_pids(uint16_t* out, size_t cap, bool live_only) {
  size_t n = 0; xSemaphoreTake(g_mu, portMAX_DELAY);
  for (size_t i = 0; i < kLiveCount && n < cap; i++) if (g_av[i].absent) out[n++] = kLive[i].pid;
  if (!live_only) for (size_t i = 0; i < g_cn && n < cap; i++) if (g_c[i].av.absent) out[n++] = g_c[i].pid;
  xSemaphoreGive(g_mu); return n;
}
uint32_t absent_version() { return g_av_ver; }
bool read(uint16_t pid, uint32_t* raw) { return submit(false, pid, 0, raw); }
bool write(uint16_t pid, uint32_t raw, uint8_t std_size) { return submit(true, pid, raw, nullptr, std_size); }
bool sync_time(uint32_t epoch, uint32_t* confirmed) {
  // Estyma: 0x372F włącza automatyczną synchronizację RTC z Compatibility timestamp 0x2165.
  // 0x2165 jest komendą u32, więc nie przechodzi przez zwykły guard WE_*.
  if (!submit(true, 0x372F, 1, nullptr)) return false;
  uint32_t rb = 0;
  if (!submit(true, 0x2165, epoch, &rb)) return false;   // brak potwierdzenia zapisu (ack SDO) = blad; sama wartosc w ack moze nie byc zwracana przez kociol
  uint32_t back = 0; if (submit(false, 0x2165, 0, &back)) rb = back;   // potwierdzenie wartosci: odczyt zwrotny (gdy kociol go nie zwroci, zostaje wartosc z ack)
  if (confirmed) *confirmed = rb;
  return true;
}
void set_screen_mask(uint8_t m) { g_mask = m | LS_BASE; }
void rest_all_sets(uint32_t ttl_ms) { g_rest_until = esp_timer_get_time() + (int64_t)ttl_ms * 1000; }
size_t changes(LiveItem* out, size_t cap) { size_t n = 0; xSemaphoreTake(g_mu, portMAX_DELAY); for (size_t i = 0; i < kLiveCount && n < cap; i++) if (g_dirty[i]) { out[n++] = {kLive[i].pid, g_val[i]}; g_dirty[i] = false; } xSemaphoreGive(g_mu); return n; }
size_t snapshot(LiveItem* out, size_t cap) { size_t n = 0; xSemaphoreTake(g_mu, portMAX_DELAY); for (size_t i = 0; i < kLiveCount && n < cap; i++) if (g_known[i]) out[n++] = {kLive[i].pid, g_val[i]}; xSemaphoreGive(g_mu); return n; }
tekla::CanStats can_stats() { return mcp::stats(); }
uint32_t node_conflicts() { return g_conflicts; }
size_t nodes(NodeSeen* out, size_t cap) {
  size_t k = 0; uint32_t now = (uint32_t)(esp_timer_get_time() / 1000);
  for (int n = 1; n < 128 && k < cap; n++) if (g_node_ms[n]) { out[k].node = (uint8_t)n; out[k].age_s = (now - g_node_ms[n]) / 1000u; out[k].frames = g_node_n[n]; k++; }
  return k;
}
const char* node_name(uint8_t n) {   // nazwy wg tablicy panelu (can_node_names.csv, FW2213TK): wezel -> nazwa na ekranie Siec
  static const char* const io[] = {"CAN IO 0", "CAN IO 1", "CAN IO 2", "CAN IO 3", "CAN IO 4", "CAN IO 5", "CAN IO 6", "CAN IO 7"};
  static const char* const vr[] = {"VIDE ROOM 1", "VIDE ROOM 2", "VIDE ROOM 3", "VIDE ROOM 4"};
  static const char* const gw[] = {"CAN GATEWAY 0", "CAN GATEWAY 1", "CAN GATEWAY 2", "CAN GATEWAY 3", "CAN GATEWAY 4", "CAN GATEWAY 5", "CAN GATEWAY 6", "CAN GATEWAY 7"};
  static const char* const mi[] = {"CAN IO MINI 0", "CAN IO MINI 1", "CAN IO MINI 2", "CAN IO MINI 3", "CAN IO MINI 4", "CAN IO MINI 5", "CAN IO MINI 6", "CAN IO MINI 7"};
  if (n >= 5 && n <= 7) return n == 5 ? "SLAVE 1" : n == 6 ? "SLAVE 2" : "SLAVE 3";
  if (n == 8) return "RADIO GATEWAY"; if (n == 0x56 || n == 0x57) return "CAN IO BIG"; if (n >= 0x40 && n <= 0x47) return io[n - 0x40];
  if (n == 0x50) return "MODUL LAMBDA"; if (n == 0x51) return "IO BOARD PRO"; if (n == 0x54) return "FLOWMETER 1"; if (n == 0x55) return "FLOWMETER 2";
  if (n == 0x5A) return "VIDE GSM"; if (n == 0x5B) return "VIDE NET WIFI"; if (n == 0x5C) return "VIDE NET"; if (n >= 0x64 && n <= 0x67) return vr[n - 0x64];
  if (n >= 0x6E && n <= 0x75) return gw[n - 0x6E]; if (n >= 0x78 && n <= 0x7F) return mi[n - 0x78];
  return "UNKNOWN";
}
bool can_ok() { return g_can_ok; } uint32_t last_reply_age_ms() { return g_last_reply_us ? (uint32_t)((esp_timer_get_time() - g_last_reply_us) / 1000) : 0xFFFFFFFFu; }
}  // namespace bus
