// tekla_core: jedyne miejsce, ktore zamienia zadanie zapisu na ramke SDO.
// Zapis jest dwustronny: model -> kodowanie -> CAN -> odczyt zwrotny w warstwie web.
// Brak poziomow PIN: dostep do zapisu wynika z autoryzacji klienta, a ograniczenia wynikaja
// wyłącznie z modelu PID (panel_write, typ/mode, zakres i kodowanie).
#pragma once
#include <cmath>
#include "model.hpp"
#include "sdo.hpp"
namespace tekla {
enum class Mode : uint8_t { ReadOnly = 0, Full = 1 };
enum class WriteErr : uint8_t { Ok = 0, ReadOnlyMode, UnknownPid, NotWritable, Blocked, NoEncoding, OutOfRange, LevelTooLow };
struct WriteResult { WriteErr err; uint32_t raw; CanFrame frame; };
inline uint8_t write_size(const PidEntry* e) { return e->type == TT_U8 ? 1 : e->type == TT_U32 ? 4 : 2; }   // liczba bajtow danych zapisu SDO wg typu z modelu
inline WriteResult plan_write(Mode /*mode*/, uint8_t /*session_level*/, uint8_t node, uint16_t pid, double display_value) {
  WriteResult r{WriteErr::Ok, 0, {}};
  const PidEntry* e = find_pid(pid);
  if (!e) { r.err = WriteErr::UnknownPid; return r; }
  if (e->enc == WE_BLOCKED) { r.err = WriteErr::Blocked; return r; }
  if (e->mode != PM_SETTING && e->mode != PM_COMMAND) { r.err = WriteErr::NotWritable; return r; }
  if (e->enc == WE_NONE || e->enc == WE_OTHER) { r.err = WriteErr::NoEncoding; return r; }
  if (!std::isfinite(display_value)) { r.err = WriteErr::OutOfRange; return r; }   // NaN/Inf (np. 1e999 z JSON) nie moze przejsc porownan zakresu
  double inv = e->enc == WE_SCALED ? scale_inv(e) : 0.0;
  double raw = (e->enc == WE_SCALED) ? std::floor((inv > 0.0 ? display_value * inv : display_value / (double)e->scale) + 0.5) : std::floor(display_value + 0.5);
  if (!(raw >= (double)e->min && raw <= (double)e->max)) { r.err = WriteErr::OutOfRange; return r; }
  r.raw = (uint32_t)(int64_t)raw; r.frame = sdo_write_frame(node, pid, r.raw, write_size(e)); return r;
}
}  // namespace tekla
