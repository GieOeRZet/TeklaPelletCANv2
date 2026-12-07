// tekla_core: dostepnosc PID-u w kotle - rozroznienie 'nie ma w kotle' (ABSENT) od 'jeszcze nie odczytano' (PENDING) i od chwilowego bledu magistrali.
// Logika czysta (czas podawany z zewnatrz, bez ESP-IDF), testowalna natywnie; uzywa jej esp/main/bus.cpp. Opis kontraktu: docs/PARAMETRY_NIEOBECNE.md.
// Regula: PID jest ABSENT, gdy (a) kociol odpowiedzial SDO abort 'obiekt nie istnieje' (0x06020000, 0x06090011) - od razu, albo
// (b) >= kAbsentFails kolejnych prob odczytu zakonczylo sie brakiem odpowiedzi / innym abortem PRZY ZYWEJ MAGISTRALI (inny PID odpowiedzial w ciagu kBusAliveUs
// i co najmniej jedna taka odpowiedz padla juz PO pierwszej porazce serii). Martwa magistrala zrywa serie porazek (nic nie oznacza ABSENT).
// Powrot: pierwszy udany odczyt kasuje ABSENT. Stan tylko w RAM (reset przy restarcie modulu).
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstdio>
#include <cstring>
namespace tekla {
static const uint8_t kAbsentFails = 3;                // tyle kolejnych porazek (przy zywej magistrali) = ABSENT
static const int64_t kBusAliveUs = 5000000;           // 'zywa magistrala' = odpowiedz innego PID-u w ciagu 5 s
static const int64_t kNever = INT64_MIN / 4;
enum SdoOutcome : uint8_t { SO_OK = 0, SO_TIMEOUT, SO_ABORT_NOOBJ /*0x06020000 / 0x06090011*/, SO_ABORT_OTHER };
inline SdoOutcome sdo_outcome_from_abort(uint32_t code) { return (code == 0x06020000u || code == 0x06090011u) ? SO_ABORT_NOOBJ : SO_ABORT_OTHER; }
// Zywosc magistrali: ostatnie odpowiedzi kotla (dowolny PID, takze abort). Pamietamy tez poprzednia odpowiedz od INNEGO PID-u, aby wlasne odpowiedzi
// PID-u nie swiadczyly o zywej magistrali przy jego kolejnych porazkach.
struct BusLiveness {
  int64_t last_us = kNever, other_us = kNever; uint16_t last_pid = 0;
  void on_reply(uint16_t pid, int64_t now) { if (pid != last_pid) { other_us = last_us; last_pid = pid; } last_us = now; }
  int64_t other_than(uint16_t pid) const { return pid == last_pid ? other_us : last_us; }   // czas ostatniej odpowiedzi od PID-u innego niz 'pid'
  bool alive_for(uint16_t pid, int64_t now) const { return now - other_than(pid) < kBusAliveUs; }
};
struct Availability { uint8_t fails = 0; bool absent = false; int64_t first_fail_us = kNever; };
// Wynik proby odczytu (SO_*) -> aktualizacja stanu; zwraca true, gdy zmienila sie flaga absent (do ramki WS). Wywolac PO zaktualizowaniu 'bl' o ewentualna odpowiedz tego PID-u.
inline bool avail_update(Availability& a, SdoOutcome o, uint16_t pid, const BusLiveness& bl, int64_t now) {
  bool was = a.absent;
  if (o == SO_OK) { a.fails = 0; a.absent = false; a.first_fail_us = kNever; return was; }
  if (o == SO_ABORT_NOOBJ) { a.absent = true; if (a.fails < 255) a.fails++; return !was; }   // kociol sam powiedzial, ze obiektu nie ma
  if (!bl.alive_for(pid, now)) { a.fails = 0; a.first_fail_us = kNever; return false; }       // martwa magistrala: seria zerwana, stan ABSENT bez zmian
  if (a.fails == 0) a.first_fail_us = now;
  if (a.fails < 255) a.fails++;
  if (!a.absent && a.fails >= kAbsentFails && bl.other_than(pid) > a.first_fail_us) a.absent = true;
  return a.absent != was;
}
// Lista PID-ow do JSON: "0x3749","0x372A" (bez nawiasow); comma_first = poprzedza pierwszy element przecinkiem (kolejna paczka). Zapisuje tyle, ile sie zmiesci; *used = zuzyte elementy.
inline size_t json_absent_pids(const uint16_t* pids, size_t n, char* out, size_t cap, size_t* used, bool comma_first) {
  size_t k = 0, i = 0;
  for (; i < n; i++) { char b[16]; int l = snprintf(b, sizeof b, "%s\"0x%04X\"", (i || comma_first) ? "," : "", (unsigned)pids[i]); if (l <= 0 || k + (size_t)l + 1 > cap) break; memcpy(out + k, b, (size_t)l); k += (size_t)l; }
  if (cap) out[k] = 0; *used = i; return k;
}
}  // namespace tekla
