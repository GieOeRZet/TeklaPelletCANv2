#include <cassert>
#include <cstdio>
#include <cstring>
#include "tekla/guard.hpp"
#include "tekla/rules.hpp"
#include "tekla/live.hpp"
#include "tekla/b64.hpp"
#include "tekla/netcfg.hpp"
#include "tekla/ecdsa_der.hpp"
#include "tekla/identity.hpp"
#include "tekla/keys.hpp"
#include "tekla/absent.hpp"
#include "tekla/can_stats.hpp"
#include "tekla/antenna.hpp"
#include "tekla/setup_try.hpp"
#include <vector>
#include <fstream>
#include <iterator>
using namespace tekla;
static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)
int main() {
  // ramka odczytu 0x604: 40 idx_lo idx_hi 01 ...
  CanFrame r = sdo_read_frame(4, 0x3601); CHECK(r.id == 0x604 && r.data[0] == 0x40 && r.data[1] == 0x01 && r.data[2] == 0x36 && r.data[3] == 1);
  // odpowiedz 0x584 (przyklad z HA: 0x2277 = 257)
  CanFrame a{0x584, 8, {0x43, 0x77, 0x22, 0x01, 0x01, 0x01, 0, 0}}; SdoReply rp = sdo_parse_reply(4, a);
  CHECK(rp.ok && rp.index == 0x2277 && rp.value == 257 && output_state(rp.value) == 1);
  CHECK(!sdo_parse_reply(5, a).ok);
  // zapis = standardowy SDO download wg typu PID (MEASURED w emulacji FW2213TK 2026-12-28: 2F/2B/23 zapisuja, 42 jest odczytem)
  { auto fr = [](uint16_t pid, double v) { return plan_write(Mode::Full, 0, 4, pid, v).frame; };
    const uint8_t e2[8] = {0x2B, 0x03, 0x20, 0x01, 0x42, 0, 0, 0}, e1[8] = {0x2F, 0x4E, 0x40, 0x01, 1, 0, 0, 0}, e4[8] = {0x23, 0x12, 0x40, 0x01, 0x69, 0, 0x07, 0};
    CanFrame w = fr(0x2003, 66); CHECK(w.id == 0x604 && w.len == 8 && memcmp(w.data, e2, 8) == 0); w = fr(0x404E, 1); CHECK(memcmp(w.data, e1, 8) == 0); w = fr(0x4012, (double)0x00070069u); CHECK(memcmp(w.data, e4, 8) == 0);
    CHECK(write_size(find_pid(0x372F)) == 1 && write_size(find_pid(0x2165)) == 4); }
  { CanFrame k{0x584, 8, {0x60, 0x2F, 0x37, 0x01, 0xFF, 0x03, 0x16, 0x02}}; SdoReply s = sdo_parse_reply(4, k); CHECK(s.ok && s.write_ack); CHECK(!rp.write_ack); }   // potwierdzenie zapisu niesie przypadkowe bajty: nie jest odczytem
  // model: liczba PID i wyszukiwanie
  CHECK(kPidCount == 655); CHECK(find_pid(0x2003) && find_pid(0x2003)->min == 60 && find_pid(0x2003)->max == 80); CHECK(!find_pid(0x1234));
  // zapis nie zalezy od poziomu PIN ani trybu; ograniczenia wynikaja z modelu PID
  WriteResult ok = plan_write(Mode::ReadOnly, 0, 4, 0x2003, 66); CHECK(ok.err == WriteErr::Ok && ok.raw == 66 && ok.frame.data[4] == 66);
  CHECK(plan_write(Mode::Full, 3, 4, 0x2003, 90).err == WriteErr::OutOfRange);
  // decyzja wlasciciela 2026-12-02: brak blokady parametrow spoza list panelu (kominiarz 0x3750, drewno 0x3000, typ paliwa 0x299F, ruszt 0x2151, tryb CWU 0x2014, CO1 0x2064)
  for (uint16_t pid : {0x3750, 0x3000, 0x299F, 0x2151, 0x2014, 0x2064}) CHECK(plan_write(Mode::Full, 3, 4, pid, (double)find_pid(pid)->min).err == WriteErr::Ok);
  CHECK(plan_write(Mode::Full, 0, 4, 0x2014, 2).err == WriteErr::Ok); CHECK(plan_write(Mode::Full, 0, 4, 0x2064, 1).err == WriteErr::Ok);
  // testy wyjsc, tryb i zasilanie kotla musza byc zapisywalne; reset fabryczny 0x0005 nie
  for (uint16_t pid : {0x2296, 0x2279, 0x214A, 0x2002, 0x2005}) CHECK(plan_write(Mode::Full, 0, 4, pid, (double)find_pid(pid)->min).err == WriteErr::Ok);
  { auto p = plan_write(Mode::Full, 0, 4, 0x2321, 1111638594.0); CHECK(p.err == WriteErr::Ok); }   // nazwa obwodu CO: tekst w u32 (0x42444444 itp.) zapisywany wprost, nie jako indeks opcji
  CHECK(plan_write(Mode::Full, 0, 4, 0x2288, 50).err == WriteErr::Ok); CHECK(plan_write(Mode::Full, 0, 4, 0x0005, 1).err == WriteErr::NoEncoding);
  // potwierdzenie alarmu: zapis rejestru 0x4012 z ustawionym bitem 18 (zadanie potwierdzenia)
  { WriteResult a = plan_write(Mode::Full, 0, 4, 0x4012, (double)0x00070069u); CHECK(a.err == WriteErr::Ok && a.raw == 0x00070069u); }
  { WriteResult a = plan_write(Mode::Full, 0, 4, 0x2034, 21.0); CHECK(a.err == WriteErr::Ok && a.raw == 210); WriteResult b = plan_write(Mode::Full, 0, 4, 0x2032, 21.0); CHECK(b.err == WriteErr::Ok && b.raw == 210); }   // CO3 (0x2034) skaluje jak CO1 (0x2032): 21.0 C -> raw 210
  // AUDYT 2026-12-07: NaN/Inf nie moze ominac zakresu (porownania z NaN sa fałszywe), skala 0.1 bez szumu float, dekodowanie ze znakiem
  CHECK(plan_write(Mode::Full, 0, 4, 0x2003, std::nan("")).err == WriteErr::OutOfRange); CHECK(plan_write(Mode::Full, 0, 4, 0x2003, INFINITY).err == WriteErr::OutOfRange); CHECK(plan_write(Mode::Full, 0, 4, 0x2032, -INFINITY).err == WriteErr::OutOfRange);
  CHECK(plan_write(Mode::Full, 0, 4, 0x2032, 14.9).err == WriteErr::OutOfRange && plan_write(Mode::Full, 0, 4, 0x2032, 15.0).raw == 150 && plan_write(Mode::Full, 0, 4, 0x2032, 30.0).raw == 300 && plan_write(Mode::Full, 0, 4, 0x2032, 30.1).err == WriteErr::OutOfRange);
  CHECK(plan_write(Mode::Full, 0, 4, 0x2032, 21.1).raw == 211 && plan_write(Mode::Full, 0, 4, 0x2032, 21.04).raw == 210);   // zaokraglenie do najblizszej 0.1 bez szumu float
  { WriteResult n = plan_write(Mode::Full, 0, 4, 0x22C1, -2.5); CHECK(n.err == WriteErr::Ok && n.raw == (uint32_t)(int32_t)-25 && (int16_t)(n.raw & 0xFFFF) == -25); CHECK(plan_write(Mode::Full, 0, 4, 0x22C1, -3.1).err == WriteErr::OutOfRange); }   // s16 ze znakiem: skala 0.1, ramka u32 LE rozszerzona znakiem
  { const PidEntry* e = find_pid(0x2032); CHECK(decode_raw(e, 211) == 21.1 && decode_raw(e, 150) == 15.0); const PidEntry* e3 = find_pid(0x2034); CHECK(e3->enc == WE_SCALED && decode_raw(e3, 210) == 21.0);   // CO3: ta sama skala co CO1
    const PidEntry* sc = find_pid(0x22C1); CHECK(decode_raw(sc, 0xFFFFFFFFu) == -0.1 && decode_raw(sc, 0xFFE7) == -2.5);
    const PidEntry* t = find_pid(0x3721); CHECK(t->type == TT_S16 && decode_raw(t, 0xFFEF) == -17.0);                  // wczesniej lancuch ?: dawal 4294967279
    const PidEntry* u8 = find_pid(0x2105); CHECK(decode_raw(u8, 0x0101) == 1.0);                                       // starszy bajt 0x01 przy u8
    const PidEntry* u32 = find_pid(0x2165); CHECK(decode_raw(u32, 0xFFFFFFFFu) == 4294967295.0); }
  // spojnosc calego modelu: zakresy, skale (kazda skala <1 to odwrotnosc calkowita), brak zapisywalnego PID bez kodowania poza 0x0004/0x0005
  { int scaled = 0; for (size_t i = 0; i < kPidCount; i++) { const PidEntry& e = kPids[i]; CHECK(e.min <= e.max); CHECK(e.scale > 0.0f);
      if (e.enc == WE_SCALED) { scaled++; CHECK(scale_inv(&e) >= 1.0); CHECK(e.mode == PM_SETTING || e.mode == PM_COMMAND); }
      else CHECK(e.scale == 1.0f);
      if ((e.mode == PM_SETTING || e.mode == PM_COMMAND) && (e.enc == WE_NONE || e.enc == WE_OTHER || e.enc == WE_BLOCKED)) CHECK(e.pid == 0x0004 || e.pid == 0x0005);
      if (e.enc != WE_NONE && e.mode != PM_SETTING && e.mode != PM_COMMAND) CHECK(false);   // kodowanie zapisu tylko dla PID-ow zapisywalnych
      if (e.enc == WE_SCALED && e.type == TT_U8) CHECK(e.max <= 255); if (e.type == TT_U16) CHECK(e.max <= 65535); }
    CHECK(scaled == 36);   /* 27 z RE + 9 z konwencji nazw: 0x2166-2169, 0x2305-2308, 0x371B */ for (uint16_t pid : {0x2032, 0x2033, 0x2034, 0x2035, 0x2048, 0x2049, 0x204A, 0x204B, 0x22BD, 0x22BE, 0x22BF, 0x22C0, 0x22C1, 0x22C2, 0x22C3, 0x22C4, 0x3747}) CHECK(find_pid(pid)->enc == WE_SCALED); }   // wszystkie 4 obwody CO i kalibracja czujnika zewnetrznego
  // rejestry alarmow 0x4010+n (n=0..19) musza przechodzic plan_write (potwierdzenie alarmu), a znacznik czasu 0x4024 nie
  for (int n = 0; n < 20; n++) CHECK(plan_write(Mode::Full, 0, 4, (uint16_t)(0x4010 + n), (double)0x00010069u).err == WriteErr::Ok); CHECK(plan_write(Mode::Full, 0, 4, 0x4024, 1).err == WriteErr::NotWritable);
  // PID tylko do odczytu (live) i nieznany
  CHECK(plan_write(Mode::Full, 3, 4, 0x2001, 20).err == WriteErr::NotWritable);
  CHECK(plan_write(Mode::Full, 3, 4, 0x1234, 1).err == WriteErr::UnknownPid);
  // licznik paliwa 0x3601 (jedyny dotychczasowy zapis na zywym kotle): plain kg
  const PidEntry* fe = find_pid(0x3601); CHECK(fe != nullptr && fe->enc == WE_PLAIN);
  CHECK(plan_write(Mode::Full, 3, 4, 0x3601, 100).err == WriteErr::Ok && plan_write(Mode::Full, 3, 4, 0x3601, 70000).err == WriteErr::OutOfRange);
  // reguly ikon
  CHECK(mixer_icon(0x100) == MIX_NONE && mixer_icon(0x101) == MIX_CLOSE_BLUE_106 && mixer_icon(0x102) == MIX_OPEN_RED_107);
  CHECK(!burner_led_on(0) && burner_led_on(1) && burner_led_on(8) && !burner_led_on(9) && !burner_led_on(10));
  CHECK(!strcmp(burner_state_name(5), "Modulacja") && !strcmp(solar_state_name(2), "Przeplukiwanie") && !strcmp(ch_status_name(8), "Zrodlo blokuje"));
  // kropki paliwa (pojemnosc 135, rezerwa 0): 0-10 kg 0, 11-33 -> 2, 34-51 -> 5, 52-76 -> 9, 77-99 -> 14, 100-117 -> 19, 118+ -> 24
  CHECK(fuel_icon(10, 135, 0).dots == 0 && fuel_icon(11, 135, 0).dots == 2 && fuel_icon(33, 135, 0).dots == 2 && fuel_icon(34, 135, 0).dots == 5);
  CHECK(fuel_icon(52, 135, 0).dots == 9 && fuel_icon(77, 135, 0).dots == 14 && fuel_icon(100, 135, 0).dots == 19 && fuel_icon(118, 135, 0).dots == 24);
  CHECK(fuel_icon(9, 135, 10).empty_E && !fuel_icon(11, 135, 10).empty_E);
  char b[16]; format_hmm(180, b, 16); CHECK(!strcmp(b, "3:00")); format_hmm(75, b, 16); CHECK(!strcmp(b, "1:15"));
  CHECK(kListCount == 13); for (size_t i = 0; i < kListCount; i++) for (uint16_t j = 0; j < kLists[i].n; j++) CHECK(find_pid(kLists[i].pids[j]) != nullptr);
  // konwersje live
  CHECK(live_value(LK_DC, 0x0270) == 62.4); CHECK(live_value(LK_DC, 0xFFEC) == -2.0); CHECK(live_value(LK_STATE, 0x0101) == 1.0); CHECK(live_value(LK_STATE, 0x013C) == 60.0); CHECK(live_value(LK_D10, 21) == 2.1);
  CHECK(kLiveCount > 40); for (size_t i = 0; i < kLiveCount; i++) CHECK(find_pid(kLive[i].pid) != nullptr);   // kazdy PID zestawu live istnieje w modelu
  LiveItem li[3] = {{0x2001, 62.4}, {0x2277, 1}, {0x215F, -3.5}}; char jb[160]; size_t jn = json_live(li, 3, jb, sizeof jb);
  CHECK(jn > 0 && !strcmp(jb, "{\"t\":\"live\",\"v\":{\"0x2001\":62.4,\"0x2277\":1.0,\"0x215F\":-3.5}}")); char small[16]; CHECK(json_live(li, 3, small, sizeof small) == 0);
  // token base64url
  uint8_t tk[3] = {0xFB, 0xEF, 0xBE}; char tb[16]; CHECK(b64url(tk, 3, tb, sizeof tb) == 4 && !strcmp(tb, "----")); uint8_t t2[2] = {0xFF, 0xFF}; CHECK(b64url(t2, 2, tb, sizeof tb) == 3 && !strcmp(tb, "__8"));
  // tozsamosc wezla 95 (jak PelletCAN): heartbeat, SDO 0x1000/0x1018, napis segmentowy 0x1008
  { CanFrame b = nmt_bootup_frame(95), h = nmt_heartbeat_frame(95); CHECK(b.id == 0x75F && b.len == 1 && b.data[0] == 0 && h.id == 0x75F && h.data[0] == 5);
    IdentityResponder id(95, "TeklaPellet", "v0.1", 1); CanFrame out;
    CanFrame q{0x65F, 8, {0x40, 0x00, 0x10, 0, 0, 0, 0, 0}}; CHECK(id.handle(q, &out) && out.id == 0x5DF && out.data[0] == 0x43 && out.data[1] == 0 && out.data[2] == 0x10);
    CanFrame q2{0x65F, 8, {0x40, 0x18, 0x10, 2, 0, 0, 0, 0}}; CHECK(id.handle(q2, &out) && out.data[0] == 0x43 && out.data[4] == 1);
    CanFrame q3{0x65F, 8, {0x40, 0x18, 0x10, 0, 0, 0, 0, 0}}; CHECK(id.handle(q3, &out) && out.data[0] == 0x4F && out.data[4] == 4);
    CanFrame qn{0x65F, 8, {0x40, 0x08, 0x10, 0, 0, 0, 0, 0}}; CHECK(id.handle(qn, &out) && out.data[0] == 0x41 && out.data[4] == 11);        // rozmiar napisu "TeklaPellet" = 11
    CanFrame sg{0x65F, 8, {0x60, 0, 0, 0, 0, 0, 0, 0}}; CHECK(id.handle(sg, &out) && out.data[0] == 0x00 && !memcmp(out.data + 1, "TeklaPe", 7));    // 1. segment (toggle 0, 7 B)
    CanFrame sg2{0x65F, 8, {0x70, 0, 0, 0, 0, 0, 0, 0}}; CHECK(id.handle(sg2, &out) && out.data[0] == (0x10 | (3 << 1) | 1) && !memcmp(out.data + 1, "llet", 4));  // ostatni segment: 4 B, c=1
    CanFrame qa{0x65F, 8, {0x40, 0x34, 0x12, 1, 0, 0, 0, 0}}; CHECK(id.handle(qa, &out) && out.data[0] == 0x80 && out.data[6] == 0x02 && out.data[7] == 0x06);
    CanFrame other{0x604, 8, {0x40, 0, 0x10, 1, 0, 0, 0, 0}}; CHECK(!id.handle(other, &out));                                               // zapytanie do innego wezla - ignorowane
    CanFrame sh{0x65F, 8, {0x40, 0x0A, 0x10, 0, 0, 0, 0, 0}}; CHECK(id.handle(sh, &out) && out.data[0] == 0x43 && !memcmp(out.data + 4, "v0.1", 4));   // "v0.1" = 4 znaki -> odpowiedz expedited (<=4 B)
  }
  // podpis ECDSA: surowe r||s -> DER (wektory z biblioteki cryptography)
  { const uint8_t rs[64] = {0x82,0x42,0xba,0x83,0x4a,0xad,0x09,0xfc,0x17,0x25,0x7d,0x5c,0xd3,0xf1,0xdb,0x5d,0x09,0x85,0xe7,0x54,0x51,0x40,0xac,0xb9,0x6a,0x3c,0x5f,0xf5,0xf4,0x6b,0xe3,0xc7,0x80,0x89,0x54,0xdc,0x79,0x42,0xd1,0x6d,0x6c,0xd2,0xb4,0x23,0xf6,0x57,0xfa,0x54,0x76,0x8d,0x25,0x5b,0x5f,0x90,0xc1,0xb8,0x67,0xd6,0xc8,0xe2,0x04,0x55,0x27,0x77}; const uint8_t ex[] = {0x30,0x46,0x02,0x21,0x00,0x82,0x42,0xba,0x83,0x4a,0xad,0x09,0xfc,0x17,0x25,0x7d,0x5c,0xd3,0xf1,0xdb,0x5d,0x09,0x85,0xe7,0x54,0x51,0x40,0xac,0xb9,0x6a,0x3c,0x5f,0xf5,0xf4,0x6b,0xe3,0xc7,0x02,0x21,0x00,0x80,0x89,0x54,0xdc,0x79,0x42,0xd1,0x6d,0x6c,0xd2,0xb4,0x23,0xf6,0x57,0xfa,0x54,0x76,0x8d,0x25,0x5b,0x5f,0x90,0xc1,0xb8,0x67,0xd6,0xc8,0xe2,0x04,0x55,0x27,0x77}; uint8_t o[80]; size_t n = sig_rs_to_der(rs, o, sizeof o); CHECK(n == sizeof ex && !memcmp(o, ex, n)); }
  { const uint8_t rs[64] = {0xc3,0x8a,0x56,0xf6,0x34,0x93,0x17,0x49,0xdb,0x20,0x97,0x1e,0x29,0x06,0x36,0x7b,0xc2,0xe8,0xe9,0xb8,0x75,0x65,0xea,0x99,0xa9,0x49,0xa1,0x11,0xa1,0x30,0x55,0xee,0xa7,0x04,0x64,0xac,0x21,0x98,0xc9,0xb3,0xfc,0x5a,0x17,0xa6,0xb4,0xf7,0xb3,0x60,0x11,0xc1,0x41,0xf6,0x76,0x9b,0x87,0x44,0xec,0x07,0x21,0xc5,0x51,0x2f,0x1c,0x38}; const uint8_t ex[] = {0x30,0x46,0x02,0x21,0x00,0xc3,0x8a,0x56,0xf6,0x34,0x93,0x17,0x49,0xdb,0x20,0x97,0x1e,0x29,0x06,0x36,0x7b,0xc2,0xe8,0xe9,0xb8,0x75,0x65,0xea,0x99,0xa9,0x49,0xa1,0x11,0xa1,0x30,0x55,0xee,0x02,0x21,0x00,0xa7,0x04,0x64,0xac,0x21,0x98,0xc9,0xb3,0xfc,0x5a,0x17,0xa6,0xb4,0xf7,0xb3,0x60,0x11,0xc1,0x41,0xf6,0x76,0x9b,0x87,0x44,0xec,0x07,0x21,0xc5,0x51,0x2f,0x1c,0x38}; uint8_t o[80]; size_t n = sig_rs_to_der(rs, o, sizeof o); CHECK(n == sizeof ex && !memcmp(o, ex, n)); }
  { uint8_t z[64] = {}; z[63] = 1; uint8_t o[80]; size_t n = sig_rs_to_der(z, o, sizeof o); CHECK(n == 8 && o[0] == 0x30 && o[1] == 6 && o[2] == 2 && o[3] == 1 && o[4] == 0 && o[5] == 2 && o[6] == 1 && o[7] == 1); }   // r=0 -> jeden bajt 0
  // ustawienia sieci i identyfikator
  { uint32_t v; CHECK(parse_ipv4("192.168.1.50", &v) && v == 0xC0A80132u); CHECK(!parse_ipv4("192.168.1", &v) && !parse_ipv4("300.1.1.1", &v) && !parse_ipv4("1.2.3.4x", &v) && !parse_ipv4(nullptr, &v));
    char b[20]; format_ipv4(0xC0A80132u, b, sizeof b); CHECK(!strcmp(b, "192.168.1.50"));
    CHECK(mask_ok(0xFFFFFF00u) && mask_ok(0xFFFFFFFCu) && mask_ok(0xFF000000u) && !mask_ok(0xFFFFFFFEu) && !mask_ok(0xFF00FF00u) && !mask_ok(0));
    uint32_t ip = 0xC0A80132u, m = 0xFFFFFF00u, gw = 0xC0A80101u;
    CHECK(static_ip_ok(ip, m, gw)); CHECK(!static_ip_ok(ip, m, 0xC0A90101u));                    // brama poza podsiecia
    CHECK(!static_ip_ok(0xC0A80100u, m, gw) && !static_ip_ok(0xC0A801FFu, m, gw));               // adres sieci / rozgloszeniowy
    CHECK(!static_ip_ok(ip, m, ip) && !static_ip_ok(0x7F000001u, 0xFF000000u, 0x7F000002u) && !static_ip_ok(ip, 0xFF00FF00u, gw));
    const uint8_t mac[6] = {0x34, 0x85, 0x18, 0xAB, 0xCD, 0xEF}; char id[24], h[24]; device_id(mac, id, sizeof id); device_host(mac, h, sizeof h); CHECK(!strcmp(id, "tp-348518abcdef") && !strcmp(h, "teklapellet-abcdef"));
    CHECK(name_ok("Kociol dom") && name_ok("Zażółć") && !name_ok("") && !name_ok("a\"b") && !name_ok("a\\b") && !name_ok("123456789012345678901234") && !name_ok(nullptr)); }
  // ---- klucze opisowe zamiast PID (keys.hpp): tlumaczenie klucz <-> PID, skale, zapis w jednostkach inzynierskich, brak adresow w metadanych
  {
    CHECK(kKeyCount == kPidCount);                                                                  // kazdy PID modelu ma klucz (1:1)
    for (size_t i = 0; i < kKeyCount; i++) {
      const KeyEntry& k = kKeys[i]; CHECK(find_pid(k.pid) != nullptr); CHECK(i == 0 || kKeys[i - 1].pid < k.pid); CHECK(find_key(k.key) == &k); CHECK(key_for_pid(k.pid) == &k);   // spojnosc tabel i obu wyszukiwan
      size_t L = strlen(k.key); CHECK(L >= 3 && L <= 63 && strchr(k.key, '.') && strchr(k.key, '.') == strrchr(k.key, '.'));
      for (size_t j = 0; j < L; j++) { char c = k.key[j]; CHECK((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '.'); }
      CHECK(!(strstr(k.key, "0x")) && k.div >= 1 && k.unit < sizeof kUnitNames / sizeof kUnitNames[0] && k.kind < sizeof kKindNames / sizeof kKindNames[0]);
      char meta[320]; size_t ml = key_meta_json(&k, meta, sizeof meta); CHECK(ml > 0);                // metadane mieszcza sie w buforze i nie zawieraja adresu rejestru
      for (size_t j = 0; j + 5 < ml; j++) if (meta[j] == '0' && (meta[j + 1] == 'x' || meta[j + 1] == 'X')) { bool hex = true; for (int h = 2; h < 6; h++) { char c = meta[j + h]; if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F'))) hex = false; } CHECK(!hex); }
      if (key_writable(&k)) {                                                                       // skala zapisu = skala odczytu: wartosc min/div i max/div wraca jako surowe min/max (round-trip)
        const PidEntry* e = find_pid(k.pid); WriteResult wmin = plan_write_key(&k, 4, (double)e->min / k.div), wmax = plan_write_key(&k, 4, (double)e->max / k.div);
        CHECK(wmin.err == WriteErr::Ok && wmax.err == WriteErr::Ok && (int64_t)(int32_t)wmin.raw == e->min && wmax.raw == (uint32_t)e->max);
      }
    }
    for (size_t i = 0; i < kLiveCount; i++) { const KeyEntry* k = key_for_pid(kLive[i].pid); CHECK(k && (k->flags & KF_STREAM)); }   // kazdy PID zestawu 'na zywo' ma klucz i flage stream
    CHECK(!find_key("") && !find_key("kociol") && !find_key("kociol.") && !find_key("kociol.temp_") && !find_key("kociol.tem") && !find_key("zzz.zzz") && !find_key("0x2001"));
    CHECK(find_key("kociol.temp", 11) == find_key("kociol.temp") && find_key("kociol.temp", 11)->pid == 0x2001 && !find_key("kociol.temp", 10));
    // odczyt: temperatura kotla 669 (s16, dC) -> 66.9; znak s16: 0xFFEB -> -2.1; stan wyjscia 0x0101 -> 1
    { const KeyEntry* k = find_key("kociol.temp"); CHECK(k && k->div == 10 && key_decode(k, 669) == 66.9);
      k = key_for_pid(0x3721); CHECK(k && k->div == 10 && key_decode(k, 0xFFEB) == -2.1 && key_decode(k, 0x0000FFEB) < 0);                   // outside temp averaged: ujemna z poprawnym znakiem
      k = key_for_pid(0x2277); CHECK(k && k->dec == KD_STATE && key_decode(k, 0x0101) == 1 && key_decode(k, 0x0100) == 0 && k->div == 1);
      k = key_for_pid(0x2257); CHECK(k && k->div == 10 && key_decode(k, 211) == 21.1 && key_decode(k, 300) == 30.0); }
    // zapis przez klucz: wartosc w jednostkach inzynierskich -> surowa (21.1 degC -> 211), zakres, brak kodowania, niezapisywalne
    { const KeyEntry* k = find_key("co1.comf_temp_set"); CHECK(k && k->pid == 0x2032 && k->div == 10); WriteResult w1 = plan_write_key(k, 4, 21.1); CHECK(w1.err == WriteErr::Ok && w1.raw == 211 && w1.frame.data[4] == 211);
      k = find_key("co3.comf_temp_set"); CHECK(k && k->pid == 0x2034); WriteResult w3 = plan_write_key(k, 4, 15.0); CHECK(w3.err == WriteErr::Ok && w3.raw == 150); CHECK(plan_write_key(k, 4, 14.9).err == WriteErr::OutOfRange && plan_write_key(k, 4, 30.1).err == WriteErr::OutOfRange);
      k = find_key("kociol.set_manual_temp"); CHECK(k && k->pid == 0x2003 && plan_write_key(k, 4, 66).raw == 66 && plan_write_key(k, 4, 90).err == WriteErr::OutOfRange && plan_write_key(k, 4, 66.4).raw == 66);
      CHECK(plan_write_key(find_key("kociol.temp"), 4, 20).err == WriteErr::NotWritable);                                   // live
      CHECK(plan_write_key(find_key("system.default_settings_request"), 4, 1).err == WriteErr::NoEncoding && plan_write_key(find_key("system.parameters_set_number"), 4, 1).err == WriteErr::NoEncoding);   // 0x0005 / 0x0004 bez zapisu
      CHECK(!key_writable(find_key("system.default_settings_request")) && !key_writable(find_key("system.parameters_set_number")) && key_writable(find_key("kociol.set_manual_temp")));
      CHECK(plan_write_key(find_key("kociol.set_manual_temp"), 4, 1.0 / 0.0).err == WriteErr::OutOfRange);                  // inf/NaN
      k = find_key("palnik.max_feeding"); CHECK(k && k->pid == 0x2257 && plan_write_key(k, 4, 2.5).raw == 25 && plan_write_key(k, 4, 0.5).err == WriteErr::OutOfRange); }
    // Skale dziesietne z konwencji nazw producenta ([dC], [d%], [dm/s], [0.1%]; STRONG): div 10, bez flagi 'niepotwierdzona'; zapis x10 (round-trip)
    for (uint16_t pid : {0x2166, 0x2169, 0x2305, 0x2308, 0x371B, 0x371C, 0x371D, 0x200A, 0x200C}) { const KeyEntry* k = key_for_pid(pid); CHECK(k && k->div == 10 && !(k->flags & KF_SCALE_UNCONFIRMED)); }
    { const KeyEntry* k = key_for_pid(0x2166); WriteResult w = plan_write_key(k, 4, 30.0); CHECK(w.err == WriteErr::Ok && w.raw == 300 && key_decode(k, 300) == 30.0 && plan_write_key(k, 4, 50.1).err == WriteErr::OutOfRange);   // domyslnie 300 = 30,0 (zakres 0..500 = 0..50,0)
      k = key_for_pid(0x2305); w = plan_write_key(k, 4, -11.0); CHECK(w.err == WriteErr::Ok && (int16_t)(w.raw & 0xFFFF) == -110 && key_decode(k, w.raw) == -11.0 && plan_write_key(k, 4, 4.1).err == WriteErr::OutOfRange && plan_write_key(k, 4, -11.1).err == WriteErr::OutOfRange);
      k = key_for_pid(0x371B); w = plan_write_key(k, 4, 2.0); CHECK(w.err == WriteErr::Ok && w.raw == 20 && key_decode(k, 20) == 2.0);
      const PidEntry* pe = find_pid(0x2166); CHECK(pe->enc == WE_SCALED && decode_raw(pe, 300) == 30.0);                       // sciezka PID (/api/param/0x2166) tez w jednostkach inzynierskich
      pe = find_pid(0x200A); CHECK(pe->mode == PM_LIVE && pe->enc != WE_SCALED);                                              // PID live bez zapisu: kodowanie bez zmian (skala tylko w kluczu)
      CHECK(key_decode(key_for_pid(0x200A), 215) == 21.5 && key_decode(key_for_pid(0x200A), 19990) == 1999.0);                // 19990 = brak czujnika (v1), >= 1500 w dC nie jest odczytem
      // brak regresu skal PID z zestawu live (PM_LIVE): klucz /10 jak dotad (602 -> 60.2), sciezka PID (/api/params) nadal surowa; zadnego podwojnego /10
      { struct { uint16_t pid; uint32_t raw; double key_v; } L[] = {{0x2001, 602, 60.2}, {0x4000, 525, 52.5}, {0x226C, 363, 36.3}, {0x2110, 408, 40.8}, {0x215F, 0xFFD7u, -4.1}, {0x2001, 601, 60.1}};
        for (auto& x : L) { const KeyEntry* kk = key_for_pid(x.pid); const PidEntry* pp = find_pid(x.pid); CHECK(kk && kk->div == 10 && key_decode(kk, x.raw) == x.key_v && pp->enc != WE_SCALED && decode_raw(pp, x.raw) == (pp->type == TT_S16 ? (double)(int16_t)x.raw : (double)x.raw)); }
        CHECK(live_value(LK_DC, 601) == 60.1 && live_value(LK_DC, 602) == 60.2); }                                          // /api/state i /ws: raz /10 (live_value), niezalezne od tabeli PID
      // skale udowodnione 2026-12-28 (key_formats): tylko klucz jest przeliczony, sciezka PID nadal surowa
      { struct { uint16_t pid; uint32_t raw; double key_v; } N[] = {{0x2016, 234, 23.4}, {0x2019, 0xFFCEu, -5.0}, {0x2102, 552, 55.2}, {0x2120, 1187, 11.87}, {0x371F, 118, 11.8}, {0x3613, 127, 12.7}, {0x372E, 100000, 100.0}};
        for (auto& x : N) { const KeyEntry* u = key_for_pid(x.pid); CHECK(u && !(u->flags & KF_SCALE_UNCONFIRMED) && key_decode(u, x.raw) == x.key_v && find_pid(x.pid)->enc != WE_SCALED); } }
      for (size_t i = 0; i < kKeyCount; i++) CHECK(!(kKeys[i].flags & KF_SCALE_UNCONFIRMED));                                // slownik v2: zadnej niepotwierdzonej skali
      // Bufor T1-T3 (0x3171-3): format "%d.%d" i jednostka dC - MEASURED w RE (docs/RE_UZUPELNIENIA_KASKADA_MAGAZYN_INFO_BUFOR_2026-12-08.md)
      for (uint16_t pid : {0x3171, 0x3172, 0x3173}) { const KeyEntry* u = key_for_pid(pid); CHECK(u && u->div == 10 && !(u->flags & KF_SCALE_UNCONFIRMED)); } }
    // Test porownawczy "numer czy nazwa" dla WSZYSTKICH kluczy: ta sama wartosc surowa -> ta sama wartosc, a zapis po numerze i po nazwie -> identyczna ramka CAN albo identyczna odmowa
    { size_t writable = 0, live = 0; const uint32_t probe[] = {0, 1, 7, 100, 211, 255, 0x0101u, 0x7FFFu, 0xFFD7u, 100000u};
      for (size_t i = 0; i < kKeyCount; i++) { const KeyEntry* k = &kKeys[i]; const PidEntry* e = find_pid(k->pid); CHECK(e); if (!e) continue;
        const bool wr = key_writable(k); const LiveDef* ld = nullptr; for (size_t j = 0; j < kLiveCount; j++) if (kLive[j].pid == k->pid) ld = &kLive[j];
        const double d = k->div; const uint32_t edge[] = {(uint32_t)e->min, (uint32_t)e->max, (uint32_t)((e->min + e->max) / 2), (uint32_t)(e->min - 1), (uint32_t)(e->max + 1)};
        auto twin = [&](uint32_t raw) {
          const double by_key = key_decode(k, raw), by_pid = decode_raw(e, raw);
          if (wr) CHECK(by_key == by_pid);                                                                                  // nastawy i rozkazy: obie sciezki w tych samych jednostkach
          else if (k->dec == KD_TYPED) CHECK(by_key == (e->enc == WE_SCALED ? by_pid : by_pid / d));                          // tylko odczyt: po numerze surowa, w kluczu podzielona przez div
          if (ld && ld->kind != LK_PLAIN && !(ld->kind == LK_D10 && e->type == TT_U16 && (raw & 0xFFFF) > 0x7FFF)) CHECK(live_value(ld->kind, raw) == by_key);   // /api/state i /ws == /api/p; wyjatek: LK_D10 czyta u16 ze znakiem, rozni sie dopiero > 3276.7 (moc, spalanie, czas: nieosiagalne)
          if (ld && ld->kind == LK_PLAIN) CHECK(d == 1 && k->dec == KD_TYPED);                                              // LK_PLAIN dekoduje wg typu PID, bez skali
        };
        for (uint32_t raw : probe) twin(raw); for (uint32_t raw : edge) twin(raw); if (ld) live++;
        const KeyEntry* back = find_key(k->key); CHECK(back == k);                                                          // nazwa wskazuje dokladnie ten sam rejestr
        for (int64_t raw : {e->min, e->max, (e->min + e->max) / 2, e->min - 1, e->max + 1}) { const double v = (double)raw / d;
          const WriteResult a = plan_write(Mode::Full, 0, 4, k->pid, v), b = plan_write_key(back, 4, v);
          CHECK(a.err == b.err && a.raw == b.raw && a.frame.id == b.frame.id && a.frame.len == b.frame.len && !memcmp(a.frame.data, b.frame.data, sizeof a.frame.data));
          CHECK((b.err == WriteErr::Ok) == (wr && raw >= e->min && raw <= e->max)); if (b.err == WriteErr::Ok) CHECK(b.raw == (uint32_t)raw); }
        if (wr) writable++; }
      printf("numer i nazwa zgodne: %u kluczy, w tym %u zapisywalnych i %u na zywo\n", (unsigned)kKeyCount, (unsigned)writable, (unsigned)live); CHECK(writable > 300 && live == kLiveCount); }
    // dostepnosc PID-u: ABSENT / PENDING / powrot (absent.hpp)
    { BusLiveness bl; Availability a; int64_t t = 10000000; const uint16_t P = 0x400C, Q = 0x2001;
      // martwa magistrala (nikt nie odpowiada): porazki nie licza sie, nigdy ABSENT
      for (int i = 0; i < 20; i++) { t += 1000000; CHECK(!avail_update(a, SO_TIMEOUT, P, bl, t)); } CHECK(!a.absent && a.fails == 0);
      // zywa magistrala (Q odpowiada) + P milczy: ABSENT dopiero po 3 kolejnych porazkach
      bl.on_reply(Q, t += 100000); CHECK(!avail_update(a, SO_TIMEOUT, P, bl, t += 300000) && !a.absent && a.fails == 1);
      bl.on_reply(Q, t += 100000); CHECK(!avail_update(a, SO_TIMEOUT, P, bl, t += 300000) && !a.absent && a.fails == 2);
      bl.on_reply(Q, t += 100000); CHECK(avail_update(a, SO_TIMEOUT, P, bl, t += 300000) && a.absent);                          // 3. porazka: zmiana stanu
      bl.on_reply(Q, t += 100000); CHECK(!avail_update(a, SO_TIMEOUT, P, bl, t += 300000) && a.absent);                        // kolejna porazka nie zmienia stanu
      // powrot po pierwszym udanym odczycie (np. po aktualizacji firmware kotla)
      bl.on_reply(P, t += 100000); CHECK(avail_update(a, SO_OK, P, bl, t) && !a.absent && a.fails == 0);
      CHECK(!avail_update(a, SO_OK, P, bl, t += 1000000));
      // przerwana seria: sukces w srodku zeruje licznik
      Availability b; bl.on_reply(Q, t += 100000); avail_update(b, SO_TIMEOUT, P, bl, t += 300000); bl.on_reply(Q, t += 100000); avail_update(b, SO_TIMEOUT, P, bl, t += 300000);
      bl.on_reply(P, t += 100000); avail_update(b, SO_OK, P, bl, t); bl.on_reply(Q, t += 100000); avail_update(b, SO_TIMEOUT, P, bl, t += 300000); CHECK(!b.absent && b.fails == 1);
      // magistrala umiera w trakcie serii: 2 porazki przy zywej, potem cisza > 5 s -> seria zerwana, 3. porazka nie daje ABSENT
      Availability c; bl.on_reply(Q, t += 100000); avail_update(c, SO_TIMEOUT, P, bl, t += 300000); bl.on_reply(Q, t += 100000); avail_update(c, SO_TIMEOUT, P, bl, t += 300000);
      t += 6000000; CHECK(!avail_update(c, SO_TIMEOUT, P, bl, t) && !c.absent && c.fails == 0);
      // wlasna odpowiedz PID-u nie swiadczy o zywej magistrali: P odpowiedzial i zamilkl, nikt inny nie mowi -> bez ABSENT
      Availability d; BusLiveness b2; b2.on_reply(P, t += 100000); for (int i = 0; i < 5; i++) { t += 400000; avail_update(d, SO_TIMEOUT, P, b2, t); } CHECK(!d.absent);
      // dowod zywej magistrali musi byc PO pierwszej porazce serii (inaczej kociol mogl umrzec po ostatniej odpowiedzi Q)
      Availability e; BusLiveness b3; b3.on_reply(Q, t += 100000); for (int i = 0; i < 4; i++) { t += 300000; avail_update(e, SO_TIMEOUT, P, b3, t); } CHECK(!e.absent && e.fails == 4);
      b3.on_reply(Q, t += 100000); CHECK(avail_update(e, SO_TIMEOUT, P, b3, t += 300000) && e.absent);
      // SDO abort 'obiekt nie istnieje' = natychmiastowy ABSENT (nawet bez wczesniejszej zywej magistrali); inny abort liczy sie jak porazka
      CHECK(sdo_outcome_from_abort(0x06020000u) == SO_ABORT_NOOBJ && sdo_outcome_from_abort(0x06090011u) == SO_ABORT_NOOBJ && sdo_outcome_from_abort(0x06010000u) == SO_ABORT_OTHER && sdo_outcome_from_abort(0x08000000u) == SO_ABORT_OTHER);
      Availability f; BusLiveness b4; b4.on_reply(P, t += 1000); CHECK(avail_update(f, SO_ABORT_NOOBJ, P, b4, t) && f.absent); CHECK(avail_update(f, SO_OK, P, b4, t += 1000) && !f.absent);
      // JSON listy: PID-y i klucze, paczki
      uint16_t ab[3] = {0x372A, 0x3749, 0x1234}; char o[100]; size_t used = 0; size_t n = json_absent_pids(ab, 3, o, sizeof o, &used, false); CHECK(used == 3 && !strcmp(o, "\"0x372A\",\"0x3749\",\"0x1234\"") && n == strlen(o));
      n = json_absent_pids(ab, 1, o, sizeof o, &used, true); CHECK(o[0] == ',' && used == 1); n = json_absent_pids(ab, 3, o, 20, &used, false); CHECK(used == 2 && o[n] == 0);
      n = json_absent_keys(ab, 3, o, sizeof o, &used, false); CHECK(used == 3 && strstr(o, "\"") == o && strchr(o, '.') && !strstr(o, "0x")); }
    // JSON: metadane i para klucz:wartosc (live), bez PID
    { char b[400]; size_t l = key_meta_json(find_key("co1.comf_temp_set"), b, sizeof b); CHECK(l && strstr(b, "\"key\":\"co1.comf_temp_set\"") && strstr(b, "\"unit\":\"°C\"") && strstr(b, "\"min\":15") && strstr(b, "\"max\":30") && strstr(b, "\"step\":0.1") && strstr(b, "\"writable\":true") && strstr(b, "\"mode\":\"setting\""));
      CHECK(key_meta_json(find_key("co1.comf_temp_set"), b, 40) == 0);                                                      // za maly bufor
      LiveItem it[3] = {{0x2001, 66.9}, {0x1234, 1}, {0x3721, -2.9}}; char o[200]; size_t used = 0; size_t n = json_keys_pairs(it, 3, o, sizeof o, &used, false);
      CHECK(used == 3 && n > 0 && !strcmp(o, "\"kociol.temp\":66.9,\"konfiguracja.outside_temperature_averaged\":-2.9")); n = json_keys_pairs(it, 1, o, sizeof o, &used, true); CHECK(o[0] == ',' && used == 1);
      char tiny[8]; n = json_keys_pairs(it, 3, tiny, sizeof tiny, &used, false); CHECK(n == 0 && used == 0); }                // nic sie nie miesci: used = 0 (wywolujacy musi to wykryc)
    // diagnostyka CAN: EFLG, straznik poziomu INT, JSON diag
    { CanStats s; CHECK(eflg_account(s, 0x00) == 0 && s.rx0ovr == 0 && s.rx1ovr == 0); CHECK(eflg_account(s, 0x40 | 0x04) == 0x40 && s.rx0ovr == 1 && s.rx1ovr == 0 && s.eflg == 0x44);
      CHECK(eflg_account(s, 0xC0) == 0xC0 && s.rx0ovr == 2 && s.rx1ovr == 1); CHECK(eflg_account(s, 0x38) == 0 && s.rx0ovr == 2 && s.rx1ovr == 1);   // TXBO/TXEP/RXEP nie sa przepelnieniami
      IntLevelGuard g; for (int i = 0; i < IntLevelGuard::kMax; i++) CHECK(g.immediate(true)); CHECK(!g.immediate(true) && !g.immediate(true));   // linia utknela nisko: po kMax przechodzi na timeout
      g.on_frame(); CHECK(g.immediate(true)); CHECK(!g.immediate(false)); CHECK(g.streak == 0);   // wysoki poziom zeruje serie
      s.int_cnt = 7; s.rx_frames = 4000000000u; s.poll_timeouts = 3; s.tec = 1; s.rec = 2; s.tx_abort = 5; s.int_en = true; char o[300]; size_t n = can_diag_json(s, o, sizeof o);
      CHECK(n && o[0] == ',' && strstr(o, "\"can_int\":7") && strstr(o, "\"can_rx_frames\":4000000000") && strstr(o, "\"can_poll_timeouts\":3") && strstr(o, "\"can_tx_abort\":5") && strstr(o, "\"can_int_en\":true") && strstr(o, "\"can_eflg\":56") && strstr(o, "\"can_rx1ovr\":1") && n == strlen(o));
      CHECK(can_diag_json(s, o, 20) == 0); }
  }
  // antena: proba, powrot, zapas przy braku sieci
  { auto run = [](AntennaCtl& c, int s, bool up, int rssi) { int sets = 0, saves = 0; for (int i = 0; i < s; i++) { AntAction a = c.tick(up, rssi); sets += a.set; saves += a.save; } return sets * 100 + saves; };
    { AntennaCtl c; c.begin(false); CHECK(run(c, 5000, false, 0) == 0 && !c.active()); }                                       // wbudowana: bez sieci nic nie przelacza
    { AntennaCtl c; c.begin(false); run(c, 60, true, -77); CHECK(c.request(true)); CHECK(run(c, 1, true, -77) == 100 && c.trial() && c.active() && !c.saved()); CHECK(!c.request(false));
      CHECK(run(c, 6, true, -77) == 0 && run(c, 5, false, 0) == 0); CHECK(run(c, 40, true, -60) == 1); CHECK(c.saved() && c.active() && !c.trial() && c.result() == ANT_OK && c.before() == -77 && c.after() == -60); }   // zanik w trakcie proby jest dozwolony
    { AntennaCtl c; c.begin(false); run(c, 60, true, -77); c.request(true); CHECK(run(c, 60, true, -90) == 200 && !c.active() && !c.saved() && c.result() == ANT_WEAKER && c.after() == -90); }   // nic nie podpiete: slabiej -> powrot, bez zapisu
    { AntennaCtl c; c.begin(false); run(c, 60, true, -77); c.request(true); CHECK(run(c, 45, false, 0) == 100 && c.trial()); CHECK(run(c, 1, false, 0) == 100 && !c.active() && !c.saved() && c.result() == ANT_NO_LINK); CHECK(run(c, 600, false, 0) == 0); }
    { AntennaCtl c; c.begin(true); run(c, 60, true, -60); c.request(false); CHECK(run(c, 60, true, -80) == 101 && !c.saved() && !c.active()); }   // powrot na wbudowana na zyczenie: slabszy sygnal nie blokuje
    { AntennaCtl c; c.begin(true); CHECK(run(c, 119, false, 0) == 0); CHECK(run(c, 1, false, 0) == 100 && !c.active() && c.saved() && c.fallback()); CHECK(run(c, 60, false, 0) == 100 && c.active());   // brak sieci: na zmiane
      run(c, 120, false, 0); CHECK(!c.active()); CHECK(run(c, 299, true, -80) == 0); CHECK(run(c, 1, true, -80) == 100 && c.trial()); CHECK(run(c, 60, false, 0) == 100 && c.fallback()); CHECK(run(c, 5000, true, -80) == 0 && c.saved()); }   // jedna ponowna proba, potem spokoj; wybor zostaje zapisany
    { AntennaCtl c; c.begin(true); run(c, 120, false, 0); run(c, 300, true, -80); CHECK(run(c, 60, true, -62) == 0 && c.active() && !c.fallback()); }   // antena wrocila
    { AntennaCtl c; c.begin(false); c.request(true); CHECK(run(c, 60, true, -90) == 101 && c.saved()); } }                      // sygnal przed proba nieznany (< 1 s po starcie): decyduje lacznosc
  // pierwsza konfiguracja: powod nieudanej proby Wi-Fi
  { SetupWatch w; w.begin(); auto why = [&](const char* x) { return std::string(w.reason()) == x; }; CHECK(why("no_link") && !w.give_up());
    w.on_disconnect(201); CHECK(why("no_network")); w.on_disconnect(15); w.on_disconnect(204); CHECK(why("password") && !w.give_up()); w.on_disconnect(201); w.on_disconnect(202); CHECK(!w.give_up());   // tylko kolejne odrzucenia
    w.on_disconnect(15); w.on_disconnect(15); CHECK(w.give_up()); w.begin(); CHECK(!w.give_up() && why("no_link")); w.on_linked(); w.on_disconnect(8); CHECK(why("no_ip")); }
  printf(fails ? "TESTY: %d BLEDOW\n" : "TESTY OK\n", fails); return fails ? 1 : 0;
}
