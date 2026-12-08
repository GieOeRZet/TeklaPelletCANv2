// Diagnostyka magistrali CAN (MCP2515) bez sprzetu: liczniki, rozliczanie EFLG, straznik poziomu INT i JSON pol diag (docs/OBSLUGA_INT_MCP2515.md).
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstdio>
namespace tekla {
constexpr uint8_t kEflgRx1Ovr = 0x80, kEflgRx0Ovr = 0x40;    // rejestr EFLG MCP2515: przepelnienie RXB1 / RXB0 (czyszczone tylko przez MCU)
struct CanStats {
  uint32_t int_cnt = 0, rx_frames = 0, poll_timeouts = 0, rx0ovr = 0, rx1ovr = 0, tx_abort = 0;
  uint8_t eflg = 0, tec = 0, rec = 0; bool int_en = false;
};
// Rozlicza odczytany EFLG: zwiekszanie licznikow przepelnien (jedno zdarzenie na odczyt flagi); zwraca maske bitow do skasowania w EFLG (BIT MODIFY)
inline uint8_t eflg_account(CanStats& s, uint8_t eflg) {
  s.eflg = eflg; uint8_t clr = (uint8_t)(eflg & (kEflgRx1Ovr | kEflgRx0Ovr));
  if (clr & kEflgRx0Ovr) s.rx0ovr++; if (clr & kEflgRx1Ovr) s.rx1ovr++; return clr;
}
// Straznik poziomu INT: gdy linia jest nisko, a ramki brak (zwarcie do masy, utkniete przerwanie), nie wolno wracac natychmiast w kolko - po kMax kolejnych 'pustych' natychmiastowych powrotach przechodzimy na odpytywanie z timeoutem
struct IntLevelGuard {
  static constexpr uint8_t kMax = 8; uint8_t streak = 0;
  bool immediate(bool int_low) { if (!int_low) { streak = 0; return false; } if (streak >= kMax) return false; streak++; return true; }
  void on_frame() { streak = 0; }
};
// Fragment JSON (z poczatkowym przecinkiem) do doklejenia do /api/diag; 0 = nie zmiescilo sie
inline size_t can_diag_json(const CanStats& s, char* out, size_t cap) {
  int n = snprintf(out, cap, ",\"can_eflg\":%u,\"can_tec\":%u,\"can_rec\":%u,\"can_rx0ovr\":%u,\"can_rx1ovr\":%u,\"can_int\":%u,\"can_rx_frames\":%u,\"can_poll_timeouts\":%u,\"can_tx_abort\":%u,\"can_int_en\":%s",
    (unsigned)s.eflg, (unsigned)s.tec, (unsigned)s.rec, (unsigned)s.rx0ovr, (unsigned)s.rx1ovr, (unsigned)s.int_cnt, (unsigned)s.rx_frames, (unsigned)s.poll_timeouts, (unsigned)s.tx_abort, s.int_en ? "true" : "false");
  return n > 0 && (size_t)n < cap ? (size_t)n : 0;
}
}  // namespace tekla
