// Serwer HTTP + WebSocket (esp_http_server). REST wg docs/ESP_API_V2.md sekcja 8; /ws sekcja 9. NIEKOMPILOWANE w srodowisku agenta - do weryfikacji na sprzecie.
#include <inttypes.h>
#include "web.hpp"
#include "auth.hpp"
#include "bus.hpp"
#include "config.hpp"
#include "ota.hpp"
#include "net.hpp"
#include "device.hpp"
#include "tekla/netcfg.hpp"
#include "tekla/guard.hpp"
#include "tekla/live.hpp"
#include "tekla/keys.hpp"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "cJSON.h"
#include "nvs.h"
#include "lwip/sockets.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "esp_ota_ops.h"
#include "esp_app_desc.h"
#include <cstring>
#include <cstdlib>
using namespace tekla;
static const char* TAG = "web"; static httpd_handle_t g_srv; static void restart_later(void*);
// ---- pomocnicze
static esp_err_t jsend(httpd_req_t* r, const char* status, const char* body) { httpd_resp_set_status(r, status); httpd_resp_set_type(r, "application/json"); httpd_resp_set_hdr(r, "Cache-Control", "no-store"); return httpd_resp_sendstr(r, body); }
static esp_err_t jerr(httpd_req_t* r, const char* status, const char* code) { char b[96]; snprintf(b, sizeof b, "{\"ok\":false,\"code\":\"%s\"}", code); return jsend(r, status, b); }
static cJSON* body_json(httpd_req_t* r) { if (r->content_len == 0 || r->content_len > 1024) return nullptr; char buf[1025]; int n = httpd_req_recv(r, buf, r->content_len); if (n <= 0) return nullptr; buf[n] = 0; return cJSON_Parse(buf); }
static auth::Session* session(httpd_req_t* r) { char v[80] = {}; if (httpd_req_get_hdr_value_str(r, "Authorization", v, sizeof v) != ESP_OK || strncmp(v, "Bearer ", 7)) return nullptr; return auth::find(v + 7); }
static uint32_t peer_ip(httpd_req_t* r) { int fd = httpd_req_to_sockfd(r); struct sockaddr_in6 a; socklen_t l = sizeof a; if (getpeername(fd, (struct sockaddr*)&a, &l) != 0) return 0; uint32_t x; memcpy(&x, &a.sin6_addr.un.u32_addr[3], 4); return x; }
static void jesc(const char* in, char* out, size_t cap) { size_t o = 0; for (; *in && o + 7 < cap; in++) { unsigned char ch = (unsigned char)*in; if (ch == '"' || ch == '\\') { out[o++] = '\\'; out[o++] = (char)ch; } else if (ch >= 32) out[o++] = (char)ch; } out[o] = 0; }   // SSID moze zawierac " i \\ - bez znakow sterujacych
static void urldecode(char* s) { char* o = s; for (; *s; s++) { if (*s == '%' && s[1] && s[2]) { char h[3] = {s[1], s[2], 0}; *o++ = (char)strtol(h, nullptr, 16); s += 2; } else if (*s == '+') *o++ = ' '; else *o++ = *s; } *o = 0; }
static const char* werr(WriteErr e, const char** st) {
  switch (e) { case WriteErr::ReadOnlyMode: *st = "409 Conflict"; return "read_only_mode"; case WriteErr::UnknownPid: *st = "404 Not Found"; return "unknown_pid"; case WriteErr::NotWritable: *st = "409 Conflict"; return "not_writable";
    case WriteErr::Blocked: *st = "403 Forbidden"; return "blocked"; case WriteErr::NoEncoding: *st = "409 Conflict"; return "no_encoding"; case WriteErr::OutOfRange: *st = "400 Bad Request"; return "out_of_range";
    default: *st = "500 Internal Server Error"; return "error"; }
}
// ---- WebSocket
struct Cli { int fd; bool auth; uint8_t mask; int client; }; static Cli C[8];
static uint8_t screen_mask(const char* n) { if (!strcmp(n, "kociol")) return LS_KOCIOL; if (!strcmp(n, "palnik")) return LS_PALNIK; if (n[0] == 'c' && n[1] == 'o' && n[2] >= '1' && n[2] <= '4') return LS_CO; if (!strcmp(n, "cwu")) return LS_CWU; if (!strcmp(n, "bufor")) return LS_BUFOR; if (!strcmp(n, "solary")) return LS_SOLAR; if (!strcmp(n, "magazyn")) return LS_MAGAZYN; return 0; }
static Cli* cli(int fd) { for (auto& c : C) if (c.fd == fd) return &c; for (auto& c : C) if (!c.fd) { c = {fd, false, 0, -1}; return &c; } return nullptr; }
static void update_mask() { uint8_t m = 0; for (auto& c : C) if (c.fd && c.auth) m |= c.mask; bus::set_screen_mask(m); }
static void ws_send(int fd, const char* s) { httpd_ws_frame_t f{}; f.type = HTTPD_WS_TYPE_TEXT; f.payload = (uint8_t*)s; f.len = strlen(s); httpd_ws_send_frame_async(g_srv, fd, &f); }
// ramka {"t":"absent","keys":[...]} = PELNA aktualna lista parametrow nieobecnych w kotle (zastepuje poprzednia); dluzsza lista w kilku ramkach z "more":true (ostatnia bez "more")
static volatile bool g_absent_resend;   // nowy klient WS: zadanie ws wysle pelna liste absent (statyczne bufory ramek uzywa tylko ono)
static void ws_send_absent(int fd, bool even_empty) {
  static uint16_t ab[160]; static char pairs[900], frame[1000]; size_t n = bus::absent_pids(ab, 160, false), off = 0; if (!n && !even_empty) return;
  do { size_t used = 0; size_t l = n ? tekla::json_absent_keys(ab + off, n - off, pairs, sizeof pairs, &used, false) : 0; if (n && !used) break; off += used;
    snprintf(frame, sizeof frame, "{\"t\":\"absent\",\"keys\":[%.*s]%s}", (int)l, pairs, off < n ? ",\"more\":true" : ""); ws_send(fd, frame); } while (off < n);
}
// ramka 'live' w kluczach (jak /api/state, ale klucze zamiast PID-ow): klucze sa dluzsze od PID-ow, wiec zmiany dziela sie na kilka ramek
static void ws_send_live_keys(int fd, const LiveItem* it, size_t n) {
  static char pairs[1100], frame[1200]; size_t off = 0;
  while (off < n) { size_t used = 0; size_t l = tekla::json_keys_pairs(it + off, n - off, pairs, sizeof pairs, &used, false); if (!used) break; off += used; if (!l) continue; snprintf(frame, sizeof frame, "{\"t\":\"live\",\"v\":{%s}}", pairs); ws_send(fd, frame); }
}
static esp_err_t h_ws(httpd_req_t* r) {
  if (r->method == HTTP_GET) { int fd0 = httpd_req_to_sockfd(r); for (auto& c : C) if (c.fd == fd0) c = {}; update_mask(); return ESP_OK; }   // handshake: nowe polaczenie zapomina stan gniazda (fd jest uzywany ponownie - bez tego nowy klient dziedziczylby auth poprzedniego)
  httpd_ws_frame_t f{}; if (httpd_ws_recv_frame(r, &f, 0) != ESP_OK) return ESP_FAIL; if (f.len == 0) return ESP_OK; if (f.len > 512) return ESP_FAIL;   // za duza ramka: zamknij (niewczytany ladunek rozsynchronizowalby strumien)
  uint8_t buf[513]; f.payload = buf; if (httpd_ws_recv_frame(r, &f, f.len) != ESP_OK) return ESP_FAIL; buf[f.len] = 0;
  cJSON* j = cJSON_Parse((char*)buf); if (!j) return ESP_OK; int fd = httpd_req_to_sockfd(r); Cli* c = cli(fd); const cJSON* t = cJSON_GetObjectItem(j, "t");
  if (c && t && cJSON_IsString(t)) {
    if (!strcmp(t->valuestring, "auth")) { const cJSON* tk = cJSON_GetObjectItem(j, "token"); auth::Session* as = (tk && cJSON_IsString(tk)) ? auth::find(tk->valuestring) : nullptr; const cJSON* fm = cJSON_GetObjectItem(j, "fmt"); const bool keys = fm && cJSON_IsString(fm) && !strcmp(fm->valuestring, "keys"); c->auth = as && keys; c->client = c->auth ? as->client : -1;   // WS podaje wylacznie nazwy; klient bez "fmt":"keys" (stary, po numerach) dostaje jawna odmowe zamiast ramek, ktorych nie zrozumie
      ws_send(fd, c->auth ? "{\"t\":\"hello\"}" : as ? "{\"t\":\"err\",\"code\":\"keys_only\"}" : "{\"t\":\"err\"}");
      if (c->auth) { static LiveItem it[96]; size_t n = bus::snapshot(it, 96); if (n) ws_send_live_keys(fd, it, n); g_absent_resend = true; } }
    else if (c->auth && !strcmp(t->valuestring, "sub")) { const cJSON* a = cJSON_GetObjectItem(j, "sets"); uint8_t m = 0; cJSON* e; cJSON_ArrayForEach(e, a) if (cJSON_IsString(e)) m |= screen_mask(e->valuestring); c->mask = m; update_mask(); }
  }
  cJSON_Delete(j); return ESP_OK;
}
static void ws_task(void*) {                                                      // push zmian co 250 ms
  for (;;) { vTaskDelay(pdMS_TO_TICKS(250));
    bool purged = false; for (auto& c : C) if (c.fd && httpd_ws_get_fd_info(g_srv, c.fd) != HTTPD_WS_CLIENT_WEBSOCKET) { c = {}; purged = true; }   // sprzatanie zamknietych gniazd takze bez zmian danych (maska zestawow i auth nie zostaja po rozlaczeniu)
    if (purged) update_mask();
    { static uint32_t seen_av; uint32_t av = bus::absent_version(); if (av != seen_av || g_absent_resend) { seen_av = av; g_absent_resend = false; for (auto& c : C) if (c.fd && c.auth) ws_send_absent(c.fd, true); } }   // zmiana stanu ABSENT: pelna lista do klientow
    static LiveItem it[96]; size_t n = bus::changes(it, 96); if (!n) continue;
    for (auto& c : C) if (c.fd && c.auth) ws_send_live_keys(c.fd, it, n); }
}
// zmiana parametru: {"t":"param","key":..,"v":wartosc przeskalowana}
static void ws_broadcast_param(const KeyEntry* ke, uint32_t raw) { char b[128]; snprintf(b, sizeof b, "{\"t\":\"param\",\"key\":\"%s\",\"v\":%.10g}", ke->key, key_decode(ke, raw)); for (auto& c : C) if (c.fd && c.auth) ws_send(c.fd, b); }
// ---- REST
static esp_err_t h_login(httpd_req_t* r) { cJSON* j = body_json(r); const cJSON* p = j ? cJSON_GetObjectItem(j, "password") : nullptr; if (!p || !cJSON_IsString(p)) { cJSON_Delete(j); return jerr(r, "400 Bad Request", "bad_request"); }
  char tok[48]; int rc = auth::login(p->valuestring, peer_ip(r), tok); cJSON_Delete(j); if (rc == 2) return jerr(r, "429 Too Many Requests", "locked"); if (rc) return jerr(r, "401 Unauthorized", "bad_password");
  char b[140]; snprintf(b, sizeof b, "{\"ok\":true,\"token\":\"%s\",\"write\":false}", tok); return jsend(r, "200 OK", b); }
static esp_err_t h_setup(httpd_req_t* r) { if (auth::configured()) return jerr(r, "409 Conflict", "already_configured"); cJSON* j = body_json(r); if (!j) return jerr(r, "400 Bad Request", "bad_request");
  auto s = [&](const char* k) { const cJSON* x = cJSON_GetObjectItem(j, k); return x && cJSON_IsString(x) ? x->valuestring : ""; };
  if (cJSON_IsTrue(cJSON_GetObjectItem(j, "try"))) {   // z proba polaczenia: wynik i adres w GET /api/setup, zapis dopiero po sukcesie
    const char *sd = s("ssid"), *wp = s("wifi_pass"), *pw = s("password"), *rc = s("recovery"); const size_t pl = strlen(pw), rl = strlen(rc); const bool good = *sd && strlen(sd) <= 32 && strlen(wp) <= 64 && pl >= 8 && pl <= 64 && rl <= 32; const bool started = good && net::setup_try(sd, wp, pw, rc); cJSON_Delete(j);
    if (!good) return jerr(r, "400 Bad Request", "bad_request"); if (!started) return jerr(r, "409 Conflict", "busy"); char b[48]; snprintf(b, sizeof b, "{\"ok\":true,\"try_s\":%d}", net::kSetupTryS); return jsend(r, "200 OK", b); }
  bool ok = auth::setup(s("password")); if (ok && *s("recovery")) auth::recovery_set(s("recovery")); const char* ss = s("ssid"); if (ok && *ss) { nvs_handle_t h; if (nvs_open("wifi", NVS_READWRITE, &h) == ESP_OK) { nvs_set_str(h, "ssid", ss); nvs_set_str(h, "pass", s("wifi_pass")); nvs_commit(h); nvs_close(h); } }
  cJSON_Delete(j); if (ok) { jsend(r, "200 OK", "{\"ok\":true,\"reboot\":true}"); xTaskCreate(restart_later, "rst", 2048, nullptr, 5, nullptr); return ESP_OK; } return jerr(r, "400 Bad Request", "bad_request"); }
static esp_err_t h_setup_state(httpd_req_t* r) {   // bez tokenu: przegladarka w sieci konfiguracyjnej nie jest jeszcze zalogowana; wynik znika razem z AP
  static const char* const N[] = {"idle", "trying", "ok", "failed"}; const char* why = ""; const net::SetupState st = net::setup_state(&why); char ip[16] = "", b[120];
  if (st == net::SETUP_OK && net::connected()) { net::IpCfg cu; net::ip_get(nullptr, &cu, nullptr); format_ipv4(cu.ip, ip, sizeof ip); }
  snprintf(b, sizeof b, "{\"ok\":true,\"state\":\"%s\",\"reason\":\"%s\",\"ip\":\"%s\"}", N[st], st == net::SETUP_FAILED ? why : "", ip); return jsend(r, "200 OK", b); }
#define NEED_SESSION auth::Session* S = session(r); if (!S) return jerr(r, "401 Unauthorized", "unauthorized")
#define NEED_SERVICE if (!auth::service_ok(S)) return jerr(r, "403 Forbidden", "service_locked")
// Numery rejestrow (PID) tylko do diagnozy i tylko do odczytu: /api/state i /api/params wymagaja odblokowania serwisowego (5 min). Klienci pracuja na nazwach: /api/v, /api/p, PUT /api/p/<klucz>
static esp_err_t h_info(httpd_req_t* r) { NEED_SESSION; char b[330]; snprintf(b, sizeof b, "{\"ok\":true,\"id\":\"%s\",\"name\":\"%s\",\"fw\":\"%s\",\"api\":%d,\"node\":%d,\"can\":\"%s\",\"uptime\":%d,\"client\":%s,\"write\":%s}", device::id(), device::name(), cfg::kVersion, cfg::kApiVersion, cfg::kNodeId, bus::can_ok() ? "ok" : "brak odpowiedzi", (int)(esp_timer_get_time() / 1000000), S->client >= 0 ? "true" : "false", S->write ? "true" : "false"); return jsend(r, "200 OK", b); }
static esp_err_t h_state(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; bus::rest_all_sets(20000);   /* komplet danych; odpytywanie tylko gdy ktos pyta */ static LiveItem it[96]; size_t n = bus::snapshot(it, 96); static char out[1800], res[2300]; static uint16_t ab[48];
  const char* v = (n && tekla::json_live(it, n, out, sizeof out)) ? strstr(out, "\"v\":") : nullptr; snprintf(res, sizeof res, "{\"ok\":true,%s", v ? v : "\"v\":{}}");
  size_t na = bus::absent_pids(ab, 48, true), L = strlen(res);   // "absent":[PID z zestawu live nieobecne w kotle] - tylko gdy sa takie (addytywnie)
  if (na && L > 1 && L < sizeof res - 400) { L--; memcpy(res + L, ",\"absent\":[", 11); L += 11; size_t used = 0; L += tekla::json_absent_pids(ab, na, res + L, sizeof res - L - 3, &used, false); res[L++] = ']'; res[L++] = '}'; res[L] = 0; }
  return jsend(r, "200 OK", res); }
// odczyt PID-u dla /api/params: live -> na biezaco z CAN; nastawy -> z pamieci podrecznej (odczyt w tle), a gdy jeszcze nie ma - do 2 odczytow blokujacych na zapytanie
static uint16_t g_abq[128];   // PID-y ABSENT zebrane w biezacym zapytaniu (handlery httpd sa jednowatkowe)
// pole "absent":[...] (dopisywane po "values"): PID-y jak w zapytaniu ("0x3749") albo klucze; nic, gdy lista pusta (kontrakt addytywny)
static void send_absent(httpd_req_t* r, const uint16_t* ab, size_t na, bool keys) {
  if (!na) return; static char buf[900]; size_t off = 0; httpd_resp_sendstr_chunk(r, ",\"absent\":[");
  while (off < na) { size_t used = 0; size_t l = keys ? tekla::json_absent_keys(ab + off, na - off, buf, sizeof buf, &used, off > 0) : tekla::json_absent_pids(ab + off, na - off, buf, sizeof buf, &used, off > 0); if (!used) break; off += used; if (l) httpd_resp_sendstr_chunk(r, buf); }
  httpd_resp_sendstr_chunk(r, "]");
}
static bool read_cached(uint16_t pid, uint32_t* raw, int& blocking) {
  if (bus::pid_absent(pid)) return false;   // nie ma w kotle (ABSENT): bez blokujacych odczytow, ponowne proby robi zadanie w tle (co 120 s)
  const bool can = bus::can_ok();   // kociol milczy (> 5 s bez odpowiedzi): zadnych odczytow blokujacych (do 300 ms kazdy; dluga lista PID-ow wieszala caly serwer - audyt A7); poller i zadanie w tle pytaja dalej same, wiec powrot kotla wykryja bez nas
  if (bus::is_live_pid(pid) || pid == 0x2267) return can && bus::read(pid, raw);   // 0x2267 = licznik podawania paliwa [s] (karta/aplikacja odpytuja co 1 s): zawsze swiezy odczyt z CAN, nie z pamieci podrecznej (ta odswieza sie najwyzej co 3 s)
  if (bus::cache_get(pid, raw)) return true;
  if (bus::cache_unreachable(pid)) return false;   // kociol nie odpowiada na ten PID: bez blokujacych odczytow (300 ms kazdy), ponowienia robi zadanie w tle
  if (can && blocking > 0) { blocking--; if (bus::read(pid, raw)) { bus::cache_put(pid, *raw); return true; } bus::cache_mark_fail(pid); }
  return false;
}
static esp_err_t h_params(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; char q[512] = {}, key[320] = {}; httpd_req_get_url_query_str(r, q, sizeof q); if (httpd_query_key_value(q, "pids", key, sizeof key) == ESP_OK) { urldecode(key); httpd_resp_set_type(r, "application/json"); httpd_resp_sendstr_chunk(r, "{\"ok\":true,\"values\":{"); bool first = true; int blk = 2; size_t na = 0; char* sp = nullptr; for (char* t = strtok_r(key, ",", &sp); t; t = strtok_r(nullptr, ",", &sp)) { unsigned pid = 0; if (sscanf(t, "0x%x", &pid) != 1) continue; uint32_t raw; const PidEntry* e = find_pid((uint16_t)pid); char b[48]; if (e && read_cached((uint16_t)pid, &raw, blk)) { snprintf(b, sizeof b, "%s\"0x%04X\":%.10g", first ? "" : ",", pid, decode_raw(e, raw)); first = false; httpd_resp_sendstr_chunk(r, b); } else if (e && na < 128 && bus::pid_absent((uint16_t)pid)) g_abq[na++] = (uint16_t)pid; } httpd_resp_sendstr_chunk(r, "}"); send_absent(r, g_abq, na, false); httpd_resp_sendstr_chunk(r, "}"); return httpd_resp_sendstr_chunk(r, nullptr); } if (httpd_query_key_value(q, "list", key, sizeof key) != ESP_OK) return jerr(r, "400 Bad Request", "bad_request"); urldecode(key);
  const ListDef* L = nullptr; for (size_t i = 0; i < kListCount; i++) if (!strcmp(kLists[i].key, key)) L = &kLists[i]; if (!L) return jerr(r, "404 Not Found", "unknown_list");
  httpd_resp_set_type(r, "application/json"); httpd_resp_sendstr_chunk(r, "{\"ok\":true,\"values\":{"); int blk = 2; size_t na = 0; for (uint16_t i = 0; i < L->n; i++) { uint32_t raw; const PidEntry* e = find_pid(L->pids[i]); char b[48] = ""; if (e && read_cached(L->pids[i], &raw, blk)) snprintf(b, sizeof b, "%s\"0x%04X\":%.10g", i ? "," : "", L->pids[i], decode_raw(e, raw)); else if (e && na < 128 && bus::pid_absent(L->pids[i])) g_abq[na++] = L->pids[i]; if (*b) httpd_resp_sendstr_chunk(r, b); }
  httpd_resp_sendstr_chunk(r, "}"); send_absent(r, g_abq, na, false); httpd_resp_sendstr_chunk(r, "}"); return httpd_resp_sendstr_chunk(r, nullptr); }
// Zapis parametru (PUT /api/p/<klucz>): straznik plan_write, ramka SDO, odczyt zwrotny; wartosc i odpowiedz w jednostkach inzynierskich klucza
static esp_err_t param_write(httpd_req_t* r, const KeyEntry* ke) { const uint16_t pid = ke->pid;
  cJSON* j = body_json(r); const cJSON* v = j ? cJSON_GetObjectItem(j, "value") : nullptr; if (!v || !cJSON_IsNumber(v)) { cJSON_Delete(j); return jerr(r, "400 Bad Request", "bad_request"); } double dv = v->valuedouble; cJSON_Delete(j);
  WriteResult w = plan_write(Mode::Full, 0, cfg::kBoilerNode, (uint16_t)pid, dv); if (w.err != WriteErr::Ok) { const char* st; const char* c = werr(w.err, &st); return jerr(r, st, c); }
  const PidEntry* e = find_pid((uint16_t)pid); if (!bus::write((uint16_t)pid, w.raw, write_size(e))) return jerr(r, "502 Bad Gateway", "can_timeout");
  uint32_t back = 0; bool okb = false;   // odczyt zwrotny; kociol potrafi zatwierdzic zapis z opoznieniem (do 4 prob co 150 ms)
  auto verify = [&]() { for (int t = 0; t < 4 && !okb; t++) { if (t) vTaskDelay(pdMS_TO_TICKS(150)); if (bus::read((uint16_t)pid, &back)) okb = e->type == TT_U8 ? (back & 0xFF) == (w.raw & 0xFF) : e->type == TT_U32 ? back == w.raw : (back & 0xFFFF) == (w.raw & 0xFFFF); } };
  if (pid == 0x404E) { for (int t = 0; t < 10 && !okb; t++) { vTaskDelay(pdMS_TO_TICKS(150)); if (bus::read((uint16_t)pid, &back)) okb = (back & 0xFF) == 0; } }   // "Wyczysc alarmy" to rozkaz: kociol wykonuje go w ciagu 1 s i sam zeruje rejestr (MEASURED w emulacji), wiec sukces = powrot do 0
  else verify();
  if (!okb && pid != 0x404E && bus::write((uint16_t)pid, w.raw, write_size(e))) verify();   // jedno powtorzenie tej samej wartosci; rozkazu nie wysylamy drugi raz (PID sprawdzany PRZED zapisem)
  if (!okb) { char d[140]; snprintf(d, sizeof d, "{\"ok\":false,\"code\":\"verify_failed\",\"sent\":%u,\"back\":%u,\"std\":true}", (unsigned)w.raw, (unsigned)back); return jsend(r, "502 Bad Gateway", d); }   // sent/back = diagnostyka
  bus::cache_put((uint16_t)pid, back); char b[64]; snprintf(b, sizeof b, "{\"ok\":true,\"v\":%.10g}", key_decode(ke, back)); ws_broadcast_param(ke, back); return jsend(r, "200 OK", b); }
static esp_err_t h_param_put(httpd_req_t* r) { NEED_SESSION; (void)S; return jerr(r, "410 Gone", "keys_only"); }   // zapis po numerze usuniety (takze w trybie serwisowym); trasa zostaje, zeby stary klient dostal czytelny kod
// ---- API kluczy (klucze opisowe zamiast PID-ow; wartosci przeskalowane): GET /api/keys, GET /api/v, GET /api/p?keys=a,b | ?group=g, PUT /api/p/<klucz>. Adresy rejestrow nigdy nie opuszczaja modulu.
static bool key_chars_ok(const char* s, size_t n) { for (size_t i = 0; i < n; i++) { char c = s[i]; if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '.')) return false; } return n > 0; }
static bool key_in_group(const KeyEntry* e, const char* g, size_t gl) { return strncmp(e->key, g, gl) == 0 && e->key[gl] == '.'; }
static esp_err_t h_keys(httpd_req_t* r) { NEED_SESSION; (void)S; char q[96] = {}, g[24] = {}; size_t gl = 0;
  if (httpd_req_get_url_query_str(r, q, sizeof q) == ESP_OK) { esp_err_t qe = httpd_query_key_value(q, "group", g, sizeof g); if (qe == ESP_ERR_HTTPD_RESULT_TRUNC) return jerr(r, "400 Bad Request", "bad_request"); if (qe == ESP_OK) { gl = strlen(g); if (!key_chars_ok(g, gl) || strchr(g, '.')) return jerr(r, "400 Bad Request", "bad_request"); } }
  size_t cnt = 0; for (size_t i = 0; i < kKeyCount; i++) if (!gl || key_in_group(&kKeys[i], g, gl)) cnt++;
  httpd_resp_set_type(r, "application/json"); httpd_resp_set_hdr(r, "Cache-Control", "no-store");
  char buf[1100]; size_t k = snprintf(buf, sizeof buf, "{\"ok\":true,\"schema\":1,\"version\":%d,\"hash\":\"%s\",\"count\":%u,\"keys\":[", kKeyCatalogVersion, kKeyCatalogHash, (unsigned)cnt); bool first = true;
  for (size_t j = 0; j < kKeyCount; j++) { const KeyEntry* e = &kKeys[kKeyOrder[j]]; if (gl && !key_in_group(e, g, gl)) continue; char m[320]; size_t l = key_meta_json(e, m, sizeof m); if (!l) continue;
    if (k + l + 5 > sizeof buf) { if (httpd_resp_send_chunk(r, buf, (ssize_t)k) != ESP_OK) return ESP_FAIL; k = 0; }
    if (!first) buf[k++] = ','; memcpy(buf + k, m, l); k += l; buf[k] = 0; first = false; }
  if (k + 3 > sizeof buf) { if (httpd_resp_send_chunk(r, buf, (ssize_t)k) != ESP_OK) return ESP_FAIL; k = 0; }
  k += snprintf(buf + k, sizeof buf - k, "]}"); if (httpd_resp_send_chunk(r, buf, (ssize_t)k) != ESP_OK) return ESP_FAIL; return httpd_resp_send_chunk(r, nullptr, 0); }
static esp_err_t h_v(httpd_req_t* r) { NEED_SESSION; (void)S; bus::rest_all_sets(20000); static LiveItem it[96]; size_t n = bus::snapshot(it, 96);   // jak /api/state: komplet danych 'na zywo', ale w kluczach
  httpd_resp_set_type(r, "application/json"); httpd_resp_set_hdr(r, "Cache-Control", "no-store"); httpd_resp_sendstr_chunk(r, "{\"ok\":true,\"v\":{");
  static char pairs[1100]; size_t off = 0; bool first = true; while (off < n) { size_t used = 0; size_t l = tekla::json_keys_pairs(it + off, n - off, pairs, sizeof pairs, &used, !first); if (!used) break; off += used; if (l) { httpd_resp_sendstr_chunk(r, pairs); first = false; } }
  httpd_resp_sendstr_chunk(r, "}"); { static uint16_t ab[48]; size_t na = bus::absent_pids(ab, 48, true); send_absent(r, ab, na, true); } httpd_resp_sendstr_chunk(r, "}"); return httpd_resp_sendstr_chunk(r, nullptr); }
static esp_err_t h_p(httpd_req_t* r) { NEED_SESSION; (void)S; static char q[1024], key[960]; q[0] = key[0] = 0;   /* static: oszczednosc stosu httpd (obsluga zapytan jest jednowatkowa) */ if (httpd_req_get_url_query_str(r, q, sizeof q) != ESP_OK) return jerr(r, "400 Bad Request", "bad_request");
  const KeyEntry* sel[128]; size_t ns = 0; char unk[6][48]; size_t nu = 0;   // keys=a,b,c albo group=<grupa> (np. co2); nieznane klucze sa zwracane w polu "unknown", PID-ow nie przyjmujemy
  if (httpd_query_key_value(q, "keys", key, sizeof key) == ESP_OK) { urldecode(key); char* sp = nullptr; for (char* t = strtok_r(key, ",", &sp); t; t = strtok_r(nullptr, ",", &sp)) { size_t tl = strlen(t); const KeyEntry* e = find_key(t, tl); if (!e) { if (nu < 6 && tl < sizeof unk[0] && key_chars_ok(t, tl) && !(tl >= 2 && t[0] == '0' && t[1] == 'x')) {   /* adresy (0x...) nie sa kluczami: ignorowane bez echa */ memcpy(unk[nu], t, tl + 1); nu++; } continue; } if (ns < 128) sel[ns++] = e; } }
  else if (httpd_query_key_value(q, "group", key, sizeof key) == ESP_OK) { size_t gl = strlen(key); if (!key_chars_ok(key, gl) || gl > 20 || strchr(key, '.')) return jerr(r, "400 Bad Request", "bad_request"); for (size_t j = 0; j < kKeyCount && ns < 128; j++) { const KeyEntry* e = &kKeys[kKeyOrder[j]]; if (key_in_group(e, key, gl)) sel[ns++] = e; } }
  else return jerr(r, "400 Bad Request", "bad_request");
  httpd_resp_set_type(r, "application/json"); httpd_resp_set_hdr(r, "Cache-Control", "no-store"); httpd_resp_sendstr_chunk(r, "{\"ok\":true,\"values\":{"); bool first = true; int blk = 2; char buf[600]; size_t k = 0, na = 0;
  for (size_t i = 0; i < ns; i++) { uint32_t raw; if (!read_cached(sel[i]->pid, &raw, blk)) { if (na < 128 && bus::pid_absent(sel[i]->pid)) g_abq[na++] = sel[i]->pid; continue; } char b[100]; int l = snprintf(b, sizeof b, "%s\"%s\":%.10g", first ? "" : ",", sel[i]->key, key_decode(sel[i], raw)); if (l <= 0 || (size_t)l >= sizeof b) continue;
    if (k + (size_t)l >= sizeof buf) { httpd_resp_send_chunk(r, buf, (ssize_t)k); k = 0; } memcpy(buf + k, b, (size_t)l); k += (size_t)l; first = false; }
  if (k) httpd_resp_send_chunk(r, buf, (ssize_t)k); httpd_resp_sendstr_chunk(r, "}"); send_absent(r, g_abq, na, true);
  if (nu) { httpd_resp_sendstr_chunk(r, ",\"unknown\":["); for (size_t i = 0; i < nu; i++) { char b[64]; snprintf(b, sizeof b, "%s\"%.47s\"", i ? "," : "", unk[i]); httpd_resp_sendstr_chunk(r, b); } httpd_resp_sendstr_chunk(r, "]"); }
  httpd_resp_sendstr_chunk(r, "}"); return httpd_resp_sendstr_chunk(r, nullptr); }
static esp_err_t h_p_put(httpd_req_t* r) { NEED_SESSION; if (!S->write) return jerr(r, "403 Forbidden", "read_only_client"); const char* k = r->uri + 7; size_t kl = strcspn(k, "?");   // "/api/p/" = 7 znakow
  const KeyEntry* ke = kl < 64 && key_chars_ok(k, kl) ? find_key(k, kl) : nullptr; if (!ke) return jerr(r, "404 Not Found", "unknown_key"); return param_write(r, ke); }
static esp_err_t h_alarms(httpd_req_t* r) { NEED_SESSION; (void)S;   // pierscien historii: 0x404C = nastepna pozycja (INFERENCE: najnowszy = poprzednia), 0x404D = liczba zapisanych, 0x4010+i = rejestr (bity 0-15 kod, 16 aktywny, 17 NIEPOTWIERDZONY, 18 zadanie potwierdzenia), 0x4024+i = czas
  char q[16] = {}, v[8] = {}; int want = 1; if (httpd_req_get_url_query_str(r, q, sizeof q) == ESP_OK && httpd_query_key_value(q, "n", v, sizeof v) == ESP_OK) want = atoi(v); if (want < 1) want = 1; if (want > 8) want = 8;
  uint32_t pos = 0, cnt = 0; if (!bus::read(0x404C, &pos) || !bus::read(0x404D, &cnt)) return jerr(r, "502 Bad Gateway", "no_can"); pos &= 0xFF; cnt &= 0xFF; int have = cnt > 20 ? 20 : (int)cnt; if (want > have) want = have;
  static char out[1200]; size_t k = snprintf(out, sizeof out, "{\"ok\":true,\"pos\":%u,\"count\":%u,\"alarms\":[", (unsigned)pos, (unsigned)cnt);
  for (int j = 0; j < want; j++) { int i = ((int)(pos % 20) + 19 - j) % 20; uint32_t reg = 0, ts = 0; if (!bus::read((uint16_t)(0x4010 + i), &reg)) break; bus::read((uint16_t)(0x4024 + i), &ts);
    k += snprintf(out + k, sizeof out - k, "%s{\"n\":%d,\"code\":%u,\"active\":%s,\"acked\":%s,\"unconfirmed\":%s,\"ts\":%u}", j ? "," : "", i, (unsigned)(reg & 0xFFFF), (reg >> 16 & 1) ? "true" : "false", (reg >> 17 & 1) ? "false" : "true", (reg >> 17 & 1) ? "true" : "false", (unsigned)ts); }   // RE (MEASURED w emulatorze): bit 17 = NIEPOTWIERDZONY, wiec acked = !bit17
  snprintf(out + k, sizeof out - k, "]}"); return jsend(r, "200 OK", out); }
static esp_err_t h_alarm_ack(httpd_req_t* r) {   // POTWIERDZ alarm jak panel (GUI 0x08047426): ustawia bit 18 (zadanie potwierdzenia) w 0x4010+n; menedzer alarmow kotla (co 0,1 s) sam zeruje bity 17 i 18, a dla kodow z tablicy 0x08025230 takze bit 16 (MEASURED w emulacji). Tylko token z zapisem
  NEED_SESSION; if (!S->write) return jerr(r, "403 Forbidden", "read_only_client");
  cJSON* j = body_json(r); const cJSON* nn = j ? cJSON_GetObjectItem(j, "n") : nullptr; if (!nn || !cJSON_IsNumber(nn)) { cJSON_Delete(j); return jerr(r, "400 Bad Request", "bad_request"); }
  int n = (int)nn->valuedouble; cJSON_Delete(j); if (n < 0 || n > 19) return jerr(r, "422 Unprocessable Entity", "range");
  const uint16_t pid = (uint16_t)(0x4010 + n); uint32_t reg = 0; if (!bus::read(pid, &reg)) return jerr(r, "502 Bad Gateway", "no_can");
  char b[96]; if (!(reg >> 17 & 1)) { snprintf(b, sizeof b, "{\"ok\":true,\"n\":%d,\"already\":true}", n); return jsend(r, "200 OK", b); }
  const uint32_t nv = reg | (1u << 18); WriteResult w = plan_write(Mode::Full, 0, cfg::kBoilerNode, pid, (double)nv); if (w.err != WriteErr::Ok) { const char* st; const char* c = werr(w.err, &st); return jerr(r, st, c); }
  if (!bus::write(pid, w.raw, write_size(find_pid(pid)))) return jerr(r, "502 Bad Gateway", "can_timeout");
  uint32_t back = reg; bool ok = false; for (int t = 0; t < 4 && !ok; t++) { if (t) vTaskDelay(pdMS_TO_TICKS(150)); if (bus::read(pid, &back) && !(back >> 17 & 3)) ok = true; }
  if (!ok) return jerr(r, "502 Bad Gateway", "verify_failed");
  bus::cache_put(pid, back); snprintf(b, sizeof b, "{\"ok\":true,\"n\":%d,\"reg\":%u}", n, (unsigned)back); return jsend(r, "200 OK", b); }
static void logx(const char* m);
static esp_err_t h_time(httpd_req_t* r) {
  NEED_SESSION;
  if (r->method == HTTP_POST) {
    if (!S->write) return jerr(r, "403 Forbidden", "read_only_client");
    cJSON* j = body_json(r);
    const cJSON* e = j ? cJSON_GetObjectItem(j, "epoch") : nullptr;
    if (!e || !cJSON_IsNumber(e)) { cJSON_Delete(j); return jerr(r, "400 Bad Request", "bad_request"); }
    double d = e->valuedouble; cJSON_Delete(j);
    if (d < 1700000000.0 || d > 4102444800.0) return jerr(r, "422 Unprocessable Entity", "range");
    uint32_t epoch = (uint32_t)d, confirmed = 0;
    if (!bus::sync_time(epoch, &confirmed)) return jerr(r, "502 Bad Gateway", "can_timeout");
    char b[160]; snprintf(b, sizeof b, "{\"ok\":true,\"epoch\":%" PRIu32 ",\"boiler_timestamp\":%" PRIu32 ",\"synced\":%s}", epoch, confirmed, (confirmed >= epoch && confirmed - epoch <= 5) ? "true" : "false");   // zegar moze ruszyc przed odczytem zwrotnym
    logx("synchronizacja czasu z telefonu");
    return jsend(r, "200 OK", b);
  }
  uint32_t ts = 0; bool ok = bus::read(0x2165, &ts);
  char b[160]; snprintf(b, sizeof b, "{\"ok\":true,\"boiler_timestamp\":%" PRIu32 ",\"available\":%s}", ts, ok ? "true" : "false");
  return jsend(r, "200 OK", b);
}

// ---- modul: Wi-Fi, haslo, restart, reset, dziennik, siec
static char g_log[64][96]; static int g_logn;
static void logx(const char* m) { snprintf(g_log[g_logn++ % 64], sizeof g_log[0], "%ds %s", (int)(esp_timer_get_time() / 1000000), m); }
static void restart_later(void*) { vTaskDelay(pdMS_TO_TICKS(800)); esp_restart(); }
static const cJSON* jstr(const cJSON* j, const char* k) { const cJSON* x = j ? cJSON_GetObjectItem(j, k) : nullptr; return x && cJSON_IsString(x) ? x : nullptr; }
static esp_err_t h_identity(httpd_req_t* r) { char b[320]; snprintf(b, sizeof b, "{\"ok\":true,\"id\":\"%s\",\"name\":\"%s\",\"model\":\"TeklaPellet\",\"fw\":\"%s\",\"api\":%d,\"node\":%d,\"setup_needed\":%s,\"recovery\":%s,\"keys\":%d}", device::id(), device::name(), cfg::kVersion, cfg::kApiVersion, cfg::kNodeId, auth::configured() ? "false" : "true", auth::recovery_configured() ? "true" : "false", kKeyCatalogVersion); return jsend(r, "200 OK", b); }
static esp_err_t h_pair(httpd_req_t* r) { cJSON* j = body_json(r); const cJSON* p = jstr(j, "password"); const cJSON* n = jstr(j, "name"); if (!p || !n) { cJSON_Delete(j); return jerr(r, "400 Bad Request", "bad_request"); }
  bool wr = cJSON_IsTrue(cJSON_GetObjectItem(j, "write")); char tok[48]; int rc = auth::pair(p->valuestring, n->valuestring, peer_ip(r), tok, wr); cJSON_Delete(j);
  if (rc == 2) return jerr(r, "429 Too Many Requests", "locked"); if (rc == 1) return jerr(r, "401 Unauthorized", "bad_password"); if (rc == 3) return jerr(r, "409 Conflict", "too_many_clients"); if (rc == 4) return jerr(r, "400 Bad Request", "bad_name");
  char b[200]; snprintf(b, sizeof b, "{\"ok\":true,\"token\":\"%s\",\"id\":\"%s\",\"write\":%s}", tok, device::id(), wr ? "true" : "false"); logx(wr ? "sparowano klienta (odczyt+zapis)" : "sparowano klienta (tylko odczyt)"); return jsend(r, "200 OK", b); }
static esp_err_t h_unlock(httpd_req_t* r) { NEED_SESSION; cJSON* j = body_json(r); const cJSON* p = jstr(j, "password"); int rc = p ? auth::service_unlock(S, p->valuestring, peer_ip(r)) : 1; cJSON_Delete(j);
  if (rc == 2) return jerr(r, "429 Too Many Requests", "locked"); if (rc) return jerr(r, "403 Forbidden", "bad_password"); logx("serwis odblokowany"); return jsend(r, "200 OK", "{\"ok\":true,\"valid_s\":300}"); }
static esp_err_t h_clients(httpd_req_t* r) { NEED_SESSION; if (r->method == HTTP_DELETE) { NEED_SERVICE; auth::client_revoke_all(); return jsend(r, "200 OK", "{\"ok\":true}"); }
  static char out[760]; size_t k = snprintf(out, sizeof out, "{\"ok\":true,\"clients\":["); for (int i = 0; i < auth::client_count(); i++) k += snprintf(out + k, sizeof out - k, "%s{\"i\":%d,\"name\":\"%s\",\"write\":%s}", i ? "," : "", i, auth::client_name(i), auth::client_write(i) ? "true" : "false"); snprintf(out + k, sizeof out - k, "]}"); return jsend(r, "200 OK", out); }
static esp_err_t h_client_set(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; int i = -1; if (sscanf(r->uri, "/api/clients/%d", &i) != 1) return jerr(r, "400 Bad Request", "bad_request"); cJSON* j = body_json(r); const cJSON* w = j ? cJSON_GetObjectItem(j, "write") : nullptr; if (!w || !cJSON_IsBool(w)) { cJSON_Delete(j); return jerr(r, "400 Bad Request", "bad_request"); } bool wr = cJSON_IsTrue(w); cJSON_Delete(j);
  if (!auth::client_set_write(i, wr)) return jerr(r, "404 Not Found", "unknown_client"); logx(wr ? "klient: odczyt+zapis" : "klient: tylko odczyt"); return jsend(r, "200 OK", "{\"ok\":true}"); }
static esp_err_t h_client_del(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; int i = -1; if (sscanf(r->uri, "/api/clients/%d", &i) != 1) return jerr(r, "400 Bad Request", "bad_request"); if (!auth::client_revoke(i)) return jerr(r, "404 Not Found", "unknown_client"); logx("odwolano klienta"); return jsend(r, "200 OK", "{\"ok\":true}"); }
static esp_err_t h_device(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; cJSON* j = body_json(r); const cJSON* n = jstr(j, "name"); bool ok = n && device::set_name(n->valuestring); cJSON_Delete(j); if (!ok) return jerr(r, "400 Bad Request", "bad_name"); net::refresh_identity(); return jsend(r, "200 OK", "{\"ok\":true}"); }
static void ip_json(char* b, size_t cap, const net::IpCfg& c) { char a[16], m[16], g[16], d1[16], d2[16]; format_ipv4(c.ip, a, sizeof a); format_ipv4(c.mask, m, sizeof m); format_ipv4(c.gw, g, sizeof g); format_ipv4(c.dns1, d1, sizeof d1); format_ipv4(c.dns2, d2, sizeof d2);
  snprintf(b, cap, "{\"dhcp\":%s,\"ip\":\"%s\",\"mask\":\"%s\",\"gw\":\"%s\",\"dns1\":\"%s\",\"dns2\":\"%s\"}", c.dhcp ? "true" : "false", a, m, g, d1, d2); }
static esp_err_t h_ip(httpd_req_t* r) { NEED_SESSION;
  if (r->method == HTTP_POST) { NEED_SERVICE; cJSON* j = body_json(r); if (!j) return jerr(r, "400 Bad Request", "bad_request"); net::IpCfg c; const cJSON* dh = cJSON_GetObjectItem(j, "dhcp"); c.dhcp = !dh || !cJSON_IsFalse(dh); bool ok = true;
    if (!c.dhcp) { const cJSON *a = jstr(j, "ip"), *m = jstr(j, "mask"), *g = jstr(j, "gw"), *d1 = jstr(j, "dns1"), *d2 = jstr(j, "dns2"); ok = a && m && g && parse_ipv4(a->valuestring, &c.ip) && parse_ipv4(m->valuestring, &c.mask) && parse_ipv4(g->valuestring, &c.gw) && static_ip_ok(c.ip, c.mask, c.gw);
      if (ok && d1 && *d1->valuestring) ok = parse_ipv4(d1->valuestring, &c.dns1); if (ok && d2 && *d2->valuestring) ok = parse_ipv4(d2->valuestring, &c.dns2); }
    cJSON_Delete(j); if (!ok) return jerr(r, "400 Bad Request", "bad_ip"); if (!net::ip_apply(c)) return jerr(r, "409 Conflict", "busy");
    char a[16], b[100]; format_ipv4(c.ip, a, sizeof a); snprintf(b, sizeof b, "{\"ok\":true,\"confirm_within_s\":60,\"new_ip\":\"%s\"}", a); logx("zmiana IP"); return jsend(r, "200 OK", b); }
  net::IpCfg sv, cu; bool pend; net::ip_get(&sv, &cu, &pend); static char b[400]; char s1[160], s2[160]; ip_json(s1, sizeof s1, sv); ip_json(s2, sizeof s2, cu); snprintf(b, sizeof b, "{\"ok\":true,\"saved\":%s,\"current\":%s,\"pending\":%s}", s1, s2, pend ? "true" : "false"); return jsend(r, "200 OK", b); }
static esp_err_t h_net_confirm(httpd_req_t* r) { NEED_SESSION; (void)S; net::ip_confirm(); return jsend(r, "200 OK", "{\"ok\":true}"); }
static esp_err_t h_wifi(httpd_req_t* r) { NEED_SESSION;
  if (r->method == HTTP_POST) { NEED_SERVICE; cJSON* j = body_json(r); const cJSON* a = jstr(j, "ssid"); const cJSON* b = jstr(j, "pass"); bool ok = a && b && net::wifi_apply(a->valuestring, b->valuestring); cJSON_Delete(j); if (ok) logx("Wi-Fi: zmiana sieci"); return ok ? jsend(r, "200 OK", "{\"ok\":true,\"apply_s\":40}") : jerr(r, "400 Bad Request", "bad_request"); }
  char ss0[40], ss[80]; net::current_ssid(ss0, sizeof ss0); jesc(ss0, ss, sizeof ss); char b[160]; snprintf(b, sizeof b, "{\"ok\":true,\"ssid\":\"%s\",\"connected\":%s}", ss, net::connected() ? "true" : "false"); return jsend(r, "200 OK", b); }
// antena Wi-Fi: zmiana tokenem z zapisem (HA nie zna hasla modulu); bezpieczna, bo nieudana proba sama wraca do poprzedniej anteny
static const char* ant_name(bool ext) { return ext ? "external" : "internal"; }
static esp_err_t h_antenna(httpd_req_t* r) { NEED_SESSION;
  if (r->method == HTTP_POST) { if (!S->write) return jerr(r, "403 Forbidden", "read_only_client"); cJSON* j = body_json(r); const cJSON* a = jstr(j, "antenna"); const int w = !a ? -1 : !strcmp(a->valuestring, "external") ? 1 : !strcmp(a->valuestring, "internal") ? 0 : -1; cJSON_Delete(j); if (w < 0) return jerr(r, "400 Bad Request", "bad_request");
    if (!net::antenna_apply(w == 1)) return jerr(r, "409 Conflict", "busy"); logx(w ? "antena: proba zewnetrznej" : "antena: proba wbudowanej"); return jsend(r, "200 OK", "{\"ok\":true,\"apply_s\":45}"); }
  net::AntStatus s; net::antenna_get(&s); wifi_ap_record_t ap{}; const int rssi = esp_wifi_sta_get_ap_info(&ap) == ESP_OK ? ap.rssi : 0;
  char b[230]; snprintf(b, sizeof b, "{\"ok\":true,\"saved\":\"%s\",\"active\":\"%s\",\"trial\":%s,\"fallback\":%s,\"result\":\"%s\",\"rssi\":%d,\"rssi_before\":%d,\"rssi_after\":%d}", ant_name(s.saved), ant_name(s.active), s.trial ? "true" : "false", s.fallback ? "true" : "false", s.result, rssi, s.before, s.after); return jsend(r, "200 OK", b); }
static esp_err_t h_wifi_scan(httpd_req_t* r) { if (auth::configured() && !session(r)) return jerr(r, "401 Unauthorized", "unauthorized");   /* przed pierwsza konfiguracja nie ma jeszcze hasla ani tokenu - lista sieci musi dzialac bez niego */ if (net::setup_state(nullptr) == net::SETUP_TRYING) return jerr(r, "409 Conflict", "busy"); static char out[700]; net::scan_json(out, sizeof out); return jsend(r, "200 OK", out); }
static esp_err_t h_password(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; cJSON* j = body_json(r); const cJSON* n = jstr(j, "new"); bool ok = n && auth::set_password(n->valuestring); cJSON_Delete(j); if (ok) logx("haslo zmienione"); return ok ? jsend(r, "200 OK", "{\"ok\":true}") : jerr(r, "400 Bad Request", "bad_request"); }
static esp_err_t h_recover(httpd_req_t* r) { cJSON* j = body_json(r); const cJSON* c = jstr(j, "code"); const cJSON* n = jstr(j, "new"); int rc = c && n ? auth::recover(c->valuestring, n->valuestring, peer_ip(r)) : 3; cJSON_Delete(j);
  if (rc == 0) { logx("haslo ustawione kodem odzyskiwania"); return jsend(r, "200 OK", "{\"ok\":true}"); } if (rc == 2) return jerr(r, "429 Too Many Requests", "locked"); if (rc == 4) return jerr(r, "409 Conflict", "no_recovery"); if (rc == 3) return jerr(r, "400 Bad Request", "bad_request"); return jerr(r, "403 Forbidden", "bad_code"); }
static esp_err_t h_recovery_set(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; cJSON* j = body_json(r); const cJSON* c = jstr(j, "code"); bool ok = c && auth::recovery_set(c->valuestring); cJSON_Delete(j); if (ok) logx("kod odzyskiwania ustawiony"); return ok ? jsend(r, "200 OK", "{\"ok\":true}") : jerr(r, "400 Bad Request", "bad_request"); }
static esp_err_t h_restart(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; logx("restart"); jsend(r, "200 OK", "{\"ok\":true}"); xTaskCreate(restart_later, "rst", 2048, nullptr, 5, nullptr); return ESP_OK; }
static esp_err_t h_factory(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; cJSON* j = body_json(r); const cJSON* c = jstr(j, "confirm"); bool ok = c && !strcmp(c->valuestring, "RESET"); cJSON_Delete(j); if (!ok) return jerr(r, "400 Bad Request", "confirm_required");
  auth::factory_reset(); jsend(r, "200 OK", "{\"ok\":true}"); xTaskCreate(restart_later, "rst", 2048, nullptr, 5, nullptr); return ESP_OK; }
static esp_err_t h_log(httpd_req_t* r) { NEED_SESSION; (void)S; static char out[7000]; size_t k = snprintf(out, sizeof out, "{\"ok\":true,\"lines\":["); int n = g_logn < 64 ? g_logn : 64; for (int i = 0; i < n; i++) k += snprintf(out + k, sizeof out - k, "%s\"%s\"", i ? "," : "", g_log[(g_logn - n + i) % 64]); snprintf(out + k, sizeof out - k, "]}"); return jsend(r, "200 OK", out); }
static esp_err_t h_log_export(httpd_req_t* r) { NEED_SESSION; httpd_resp_set_type(r, "text/plain; charset=utf-8"); httpd_resp_set_hdr(r, "Content-Disposition", "attachment; filename=teklapellet.log"); int n = g_logn < 64 ? g_logn : 64; for (int i = 0; i < n; i++) { if (httpd_resp_sendstr_chunk(r, g_log[(g_logn - n + i) % 64]) != ESP_OK || httpd_resp_sendstr_chunk(r, "\n") != ESP_OK) return ESP_FAIL; } return httpd_resp_sendstr_chunk(r, nullptr); }
static esp_err_t h_network(httpd_req_t* r) {   // kociol (4), ten modul i wezly widziane pasywnie na magistrali (heartbeat/odpowiedzi SDO; nazwy wg tablicy panelu)
  NEED_SESSION; (void)S; static char b[1800]; size_t n = 0;
  n += snprintf(b + n, sizeof b - n, "{\"ok\":true,\"nodes\":[{\"node\":%d,\"name\":\"Kocioł\",\"state\":\"%s\",\"age_s\":%d},{\"node\":%d,\"name\":\"TeklaPellet (ten moduł)\",\"state\":\"pracuje\"}", cfg::kBoilerNode, bus::can_ok() ? "pracuje" : "brak odpowiedzi", (int)(bus::last_reply_age_ms() / 1000), cfg::kNodeId);
  bus::NodeSeen ns[40]; size_t k = bus::nodes(ns, 40);
  for (size_t i = 0; i < k && n + 120 < sizeof b; i++) { if (ns[i].node == cfg::kBoilerNode) continue; n += snprintf(b + n, sizeof b - n, ",{\"node\":%d,\"name\":\"%s\",\"state\":\"%s\",\"age_s\":%u,\"frames\":%u}", ns[i].node, bus::node_name(ns[i].node), ns[i].age_s <= 30 ? "widziany" : "cisza", (unsigned)ns[i].age_s, (unsigned)ns[i].frames); }
  snprintf(b + n, sizeof b - n, "]}"); return jsend(r, "200 OK", b);
}
#define NEED_DEV if (!auth::dev_ok(S)) return jerr(r, "403 Forbidden", "dev_locked")
static esp_err_t h_dev(httpd_req_t* r) { NEED_SESSION; char url[160]; ota::beta_get_url(url, sizeof url); char b[300]; snprintf(b, sizeof b, "{\"ok\":true,\"configured\":%s,\"unlocked\":%s,\"beta_url\":\"%s\"}", auth::dev_configured() ? "true" : "false", auth::dev_ok(S) ? "true" : "false", auth::dev_ok(S) ? url : ""); return jsend(r, "200 OK", b); }
static esp_err_t h_dev_unlock(httpd_req_t* r) { NEED_SESSION; cJSON* j = body_json(r); const cJSON* p = jstr(j, "password"); int rc = p ? auth::dev_unlock(S, p->valuestring, peer_ip(r)) : 1; cJSON_Delete(j);
  if (rc == 2) return jerr(r, "429 Too Many Requests", "locked"); if (rc) return jerr(r, "403 Forbidden", "bad_password"); logx("DEV odblokowany"); return jsend(r, "200 OK", "{\"ok\":true,\"valid_s\":300}"); }
static esp_err_t h_dev_set(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; if (auth::dev_configured() && !auth::dev_ok(S)) return jerr(r, "403 Forbidden", "dev_locked");
  cJSON* j = body_json(r); const cJSON* p = jstr(j, "password"); bool ok = p && auth::dev_set(p->valuestring); cJSON_Delete(j); if (ok) logx("haslo DEV ustawione"); return ok ? jsend(r, "200 OK", "{\"ok\":true}") : jerr(r, "400 Bad Request", "bad_request"); }
static esp_err_t h_beta(httpd_req_t* r) { NEED_SESSION; NEED_DEV; char v[48] = {}, e[32] = {}; if (!ota::beta_check(v, sizeof v, e, sizeof e)) { char b[96]; snprintf(b, sizeof b, "{\"ok\":false,\"code\":\"%s\"}", e); return jsend(r, "502 Bad Gateway", b); }
  char b[160]; snprintf(b, sizeof b, "{\"ok\":true,\"version\":\"%s\",\"current\":\"%s\"}", v, cfg::kVersion); return jsend(r, "200 OK", b); }
static esp_err_t h_beta_update(httpd_req_t* r) { NEED_SESSION; NEED_DEV; if (!ota::beta_start()) return jerr(r, "409 Conflict", "busy"); logx("OTA BETA start"); return jsend(r, "200 OK", "{\"ok\":true}"); }
static esp_err_t h_beta_status(httpd_req_t* r) { NEED_SESSION; NEED_DEV; ota::BetaStatus st = ota::beta_status(); char b[160]; snprintf(b, sizeof b, "{\"ok\":true,\"state\":%d,\"pct\":%d,\"msg\":\"%s\"}", st.state, st.pct, st.msg); return jsend(r, "200 OK", b); }
static esp_err_t h_beta_url(httpd_req_t* r) { NEED_SESSION; NEED_DEV; cJSON* j = body_json(r); const cJSON* u = jstr(j, "url"); bool ok = u && ota::beta_set_url(u->valuestring); cJSON_Delete(j); return ok ? jsend(r, "200 OK", "{\"ok\":true}") : jerr(r, "400 Bad Request", "bad_url"); }
// ---- aktualizacja ze stabilnego wydania (GitHub releases/latest) + diagnostyka (docs/API_ESP.md sekcje 15-16)
static esp_err_t h_update(httpd_req_t* r) { NEED_SESSION; (void)S; char v[48] = {}, e[32] = {}; int st = ota::update_cached(v, sizeof v, e, sizeof e);   // wynik z kontroli w tle (bez blokowania serwera HTTP)
  if (st == 0) return jerr(r, "503 Service Unavailable", "checking");
  if (st < 0) { char b[96]; snprintf(b, sizeof b, "{\"ok\":false,\"code\":\"%s\"}", e); return jsend(r, "502 Bad Gateway", b); }
  char b[200]; snprintf(b, sizeof b, "{\"ok\":true,\"current\":\"%s\",\"latest\":\"%s\",\"available\":%s}", cfg::kVersion, v, ota::version_newer(v, cfg::kVersion) ? "true" : "false"); return jsend(r, "200 OK", b); }
static esp_err_t h_update_start(httpd_req_t* r) { NEED_SESSION; if (!S->write) return jerr(r, "403 Forbidden", "read_only_client"); if (!ota::beta_start(true)) return jerr(r, "409 Conflict", "busy"); logx("aktualizacja firmware (wydanie stabilne) start"); return jsend(r, "200 OK", "{\"ok\":true}"); }
static esp_err_t h_update_status(httpd_req_t* r) { NEED_SESSION; (void)S; ota::BetaStatus st = ota::beta_status(); char b[160]; snprintf(b, sizeof b, "{\"ok\":true,\"state\":%d,\"pct\":%d,\"msg\":\"%s\"}", st.state, st.pct, st.msg); return jsend(r, "200 OK", b); }
static esp_err_t h_diag(httpd_req_t* r) { NEED_SESSION; (void)S; wifi_ap_record_t ap{}; int rssi = esp_wifi_sta_get_ap_info(&ap) == ESP_OK ? ap.rssi : 0; const esp_partition_t* run = esp_ota_get_running_partition(); const esp_app_desc_t* d = esp_app_get_description(); char ssid0[40] = {}, ssid[80] = {}; net::current_ssid(ssid0, sizeof ssid0); jesc(ssid0, ssid, sizeof ssid);
  char cd[300]; if (!tekla::can_diag_json(bus::can_stats(), cd, sizeof cd)) cd[0] = 0;
  net::AntStatus an; net::antenna_get(&an); char nc[80]; snprintf(nc, sizeof nc, ",\"node_conflict\":%u,\"antenna\":\"%s\"", (unsigned)bus::node_conflicts(), ant_name(an.active));
  char b[1100]; snprintf(b, sizeof b, "{\"ok\":true,\"fw\":\"%s\",\"idf\":\"%s\",\"built\":\"%s %s\",\"slot\":\"%s\",\"reset\":%d,\"uptime\":%d,\"heap_free\":%u,\"heap_min\":%u,\"rssi\":%d,\"ssid\":\"%s\",\"wifi_up_s\":%d,\"can\":%s,\"can_age_ms\":%u,\"api\":%d%s%s}", cfg::kVersion, d ? d->idf_ver : "", d ? d->date : "", d ? d->time : "", run ? run->label : "", (int)esp_reset_reason(), (int)(esp_timer_get_time() / 1000000), (unsigned)esp_get_free_heap_size(), (unsigned)esp_get_minimum_free_heap_size(), rssi, ssid, (int)net::up_s(), bus::can_ok() ? "true" : "false", (unsigned)bus::last_reply_age_ms(), cfg::kApiVersion, cd, nc); return jsend(r, "200 OK", b); }
static esp_err_t h_ota_fw(httpd_req_t* r) { NEED_SESSION; NEED_SERVICE; return ota::handle_fw(r); }
// portal WWW (docs/WWW_LITE.md): gotowy gzip z tools/build_lite.py wkompilowany w obraz, wysylany wprost z flash; bez autoryzacji, bo nie zawiera danych ani sekretow (wszystko idzie przez /api z tokenem)
extern const uint8_t portal_start[] asm("_binary_portal_html_gz_start"); extern const uint8_t portal_end[] asm("_binary_portal_html_gz_end");
static esp_err_t h_page(httpd_req_t* r) { httpd_resp_set_type(r, "text/html; charset=utf-8"); httpd_resp_set_hdr(r, "Content-Encoding", "gzip"); httpd_resp_set_hdr(r, "Cache-Control", "no-cache");
  httpd_resp_set_hdr(r, "Content-Security-Policy", "default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"); return httpd_resp_send(r, (const char*)portal_start, portal_end - portal_start); }
bool web::start() {
  httpd_config_t c = HTTPD_DEFAULT_CONFIG(); c.uri_match_fn = httpd_uri_match_wildcard; c.max_uri_handlers = 56; c.stack_size = 8192; c.lru_purge_enable = true; c.max_open_sockets = 10;
  if (httpd_start(&g_srv, &c) != ESP_OK) return false;
  auto reg = [&](const char* u, httpd_method_t m, esp_err_t (*h)(httpd_req_t*), bool ws = false) { httpd_uri_t x{}; x.uri = u; x.method = m; x.handler = h; x.is_websocket = ws; httpd_register_uri_handler(g_srv, &x); };
  reg("/ws", HTTP_GET, h_ws, true); reg("/api/login", HTTP_POST, h_login); reg("/api/setup", HTTP_POST, h_setup); reg("/api/setup", HTTP_GET, h_setup_state);
  reg("/api/info", HTTP_GET, h_info); reg("/api/time", HTTP_GET, h_time); reg("/api/time", HTTP_POST, h_time); reg("/api/state", HTTP_GET, h_state); reg("/api/params", HTTP_GET, h_params); reg("/api/keys", HTTP_GET, h_keys); reg("/api/v", HTTP_GET, h_v); reg("/api/p", HTTP_GET, h_p); reg("/api/p/*", HTTP_PUT, h_p_put); reg("/api/param/*", HTTP_PUT, h_param_put); reg("/api/alarms", HTTP_GET, h_alarms); reg("/api/alarms/ack", HTTP_POST, h_alarm_ack);
  reg("/api/log/export", HTTP_GET, h_log_export); reg("/api/wifi", HTTP_GET, h_wifi); reg("/api/wifi", HTTP_POST, h_wifi); reg("/api/wifi/scan", HTTP_GET, h_wifi_scan); reg("/api/antenna", HTTP_GET, h_antenna); reg("/api/antenna", HTTP_POST, h_antenna); reg("/api/password", HTTP_POST, h_password); reg("/api/recover", HTTP_POST, h_recover); reg("/api/recovery", HTTP_POST, h_recovery_set); reg("/api/restart", HTTP_POST, h_restart); reg("/api/factory_reset", HTTP_POST, h_factory); reg("/api/log", HTTP_GET, h_log); reg("/api/network", HTTP_GET, h_network);
  reg("/api/ota/fw", HTTP_POST, h_ota_fw); reg("/api/identity", HTTP_GET, h_identity); reg("/api/pair", HTTP_POST, h_pair); reg("/api/service/unlock", HTTP_POST, h_unlock);
  reg("/api/clients", HTTP_GET, h_clients); reg("/api/clients", HTTP_DELETE, h_clients); reg("/api/clients/*", HTTP_DELETE, h_client_del); reg("/api/clients/*", HTTP_POST, h_client_set); reg("/api/device", HTTP_POST, h_device);
  reg("/api/ip", HTTP_GET, h_ip); reg("/api/ip", HTTP_POST, h_ip); reg("/api/net/confirm", HTTP_POST, h_net_confirm); reg("/api/dev", HTTP_GET, h_dev); reg("/api/dev/unlock", HTTP_POST, h_dev_unlock); reg("/api/dev/set", HTTP_POST, h_dev_set); reg("/api/dev/beta", HTTP_GET, h_beta); reg("/api/dev/beta/update", HTTP_POST, h_beta_update); reg("/api/dev/beta/status", HTTP_GET, h_beta_status); reg("/api/dev/beta/url", HTTP_POST, h_beta_url);
  reg("/api/update", HTTP_GET, h_update); reg("/api/update", HTTP_POST, h_update_start); reg("/api/update/status", HTTP_GET, h_update_status); reg("/api/diag", HTTP_GET, h_diag);
  reg("/", HTTP_GET, h_page); reg("/index.html", HTTP_GET, h_page);
  xTaskCreate(ws_task, "ws", 4096, nullptr, 4, nullptr); ESP_LOGI(TAG, "serwer HTTP/WS uruchomiony"); return true;
}
