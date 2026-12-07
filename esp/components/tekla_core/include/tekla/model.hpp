// tekla_core: tablice modelu (generowane z data/device_model.json). Bez zaleznosci od ESP-IDF.
#pragma once
#include <cstdint>
#include <cstddef>
#include <cmath>
namespace tekla {
enum TypeTag : uint8_t { TT_U8 = 1, TT_U16, TT_S16, TT_U32 };
enum PidMode : uint8_t { PM_SETTING = 1, PM_LIVE, PM_COMMAND, PM_MIRROR };
enum WriteEnc : uint8_t { WE_NONE = 0, WE_PLAIN, WE_SCALED, WE_OPTION_INDEX, WE_SWITCH, WE_OTHER, WE_BLOCKED };
struct PidEntry { uint16_t pid; TypeTag type; PidMode mode; int64_t min, max; WriteEnc enc; float scale; };
struct LevelEntry { uint16_t pid; uint8_t level_min; };
static const PidEntry kPids[] = {
#include "../../gen/model_pids.inc"
};
static const LevelEntry kLevels[] = {
#include "../../gen/model_levels.inc"
};
struct ListDef { const char* key; const uint16_t* pids; uint16_t n; };
#include "../../gen/model_lists.inc"
static const size_t kPidCount = sizeof(kPids) / sizeof(kPids[0]);
static const size_t kLevelCount = sizeof(kLevels) / sizeof(kLevels[0]);
inline const PidEntry* find_pid(uint16_t pid) {          // tablica posortowana rosnaco (generator)
  size_t lo = 0, hi = kPidCount;
  while (lo < hi) { size_t mid = (lo + hi) / 2; if (kPids[mid].pid < pid) lo = mid + 1; else hi = mid; }
  return (lo < kPidCount && kPids[lo].pid == pid) ? &kPids[lo] : nullptr;
}
// Surowa wartosc SDO (4 B) -> wartosc wyswietlana wg typu i kodowania PID (jedno miejsce dla REST). Kazda galaz jawnie jako double: lancuch ?: z (int16_t) i uint32_t
// zamienial liczby ujemne na unsigned (0x3721 = -17 -> 4294967279).
// Odwrotnosc skali jako liczba calkowita (0.1f -> 10; float 0.1f to 0.100000001, wiec v * scale dawalo 21.10000038 zamiast 21.1); 0 = skala nie jest odwrotnoscia calkowita.
inline double scale_inv(const PidEntry* e) { double inv = 1.0 / (double)e->scale, r = std::floor(inv + 0.5); return (r >= 1.0 && std::fabs(inv - r) < 1e-3) ? r : 0.0; }
inline double decode_raw(const PidEntry* e, uint32_t raw) {
  double v = e->type == TT_S16 ? (double)(int16_t)(raw & 0xFFFF) : e->type == TT_U16 ? (double)(raw & 0xFFFF) : e->type == TT_U8 ? (double)(raw & 0xFF) : (double)raw;
  if (e->enc != WE_SCALED) return v;
  double inv = scale_inv(e); return inv > 0.0 ? v / inv : v * (double)e->scale;
}
inline uint8_t level_min(uint16_t pid) {                  // brak wpisu = poziom 3 (najostrozniej)
  for (size_t i = 0; i < kLevelCount; i++) if (kLevels[i].pid == pid) return kLevels[i].level_min;
  return 3;
}
}  // namespace tekla
