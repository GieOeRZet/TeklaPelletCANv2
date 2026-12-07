// tekla_core: klucze opisowe zamiast PID ("kociol.set_manual_temp"). Tabela klucz <-> PID <-> skala jest TYLKO w firmware (generowana z data/keys.json przez tools/gen_keys.py).
// Klient zna wylacznie klucze i wartosci w jednostkach inzynierskich; PID-y nie opuszczaja modulu. Bez zaleznosci od ESP-IDF.
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include "model.hpp"
#include "guard.hpp"
#include "live.hpp"
#include "absent.hpp"
namespace tekla {
enum KeyDec : uint8_t { KD_TYPED = 0 /*wg typu PID z modelu*/, KD_STATE = 1 /*mlodszy bajt (stany wyjsc: 0x0101 = 1)*/ };
enum KeyFlag : uint8_t { KF_SCALE_UNCONFIRMED = 1, KF_STREAM = 2 };
// pid posortowane rosnaco (jak kPids); kKeyOrder = indeksy w kKeys posortowane po kluczu
struct KeyEntry { const char* key; uint16_t pid; uint16_t div; uint16_t step_raw; uint8_t dec; uint8_t kind; uint8_t unit; uint8_t level; uint8_t flags; };
#include "../../gen/model_keys.inc"
static const size_t kKeyCount = sizeof(kKeys) / sizeof(kKeys[0]);
static_assert(sizeof(kKeyOrder) / sizeof(kKeyOrder[0]) == sizeof(kKeys) / sizeof(kKeys[0]), "kKeyOrder != kKeys");
// klucz (len znakow, bez NUL) -> wpis; nullptr = nieznany. Wyszukiwanie binarne po kluczu.
inline const KeyEntry* find_key(const char* k, size_t len) {
  size_t lo = 0, hi = kKeyCount;
  while (lo < hi) {
    size_t mid = (lo + hi) / 2; const KeyEntry* e = &kKeys[kKeyOrder[mid]];
    int c = strncmp(e->key, k, len); if (c == 0 && e->key[len]) c = 1;   // e->key dluzszy niz k => e > k
    if (c < 0) lo = mid + 1; else hi = mid;
  }
  if (lo >= kKeyCount) return nullptr; const KeyEntry* e = &kKeys[kKeyOrder[lo]];
  return (strncmp(e->key, k, len) == 0 && e->key[len] == 0) ? e : nullptr;
}
inline const KeyEntry* find_key(const char* k) { return find_key(k, strlen(k)); }
inline const KeyEntry* key_for_pid(uint16_t pid) {   // kKeys posortowane po PID
  size_t lo = 0, hi = kKeyCount;
  while (lo < hi) { size_t mid = (lo + hi) / 2; if (kKeys[mid].pid < pid) lo = mid + 1; else hi = mid; }
  return (lo < kKeyCount && kKeys[lo].pid == pid) ? &kKeys[lo] : nullptr;
}
// Surowa wartosc SDO (4 B) -> wartosc w jednostkach inzynierskich: znak i szerokosc wg typu PID (albo mlodszy bajt dla stanow), potem / div (dzielenie, nie mnozenie przez 0.1f: 211/10 = 21.1 dokladnie)
inline double key_decode(const KeyEntry* k, uint32_t raw) {
  const PidEntry* e = find_pid(k->pid); double v;
  if (k->dec == KD_STATE) v = (double)(raw & 0xFF);
  else if (!e) v = (double)(raw & 0xFFFF);
  else v = e->type == TT_S16 ? (double)(int16_t)(raw & 0xFFFF) : e->type == TT_U16 ? (double)(raw & 0xFFFF) : e->type == TT_U8 ? (double)(raw & 0xFF) : (double)raw;
  return k->div > 1 ? v / (double)k->div : v;
}
// czy klucz da sie zapisac (to samo kryterium co plan_write; ostateczna decyzje i tak podejmuje plan_write)
inline bool key_writable(const KeyEntry* k) {
  const PidEntry* e = find_pid(k->pid); if (!e) return false;
  return (e->mode == PM_SETTING || e->mode == PM_COMMAND) && e->enc != WE_NONE && e->enc != WE_OTHER && e->enc != WE_BLOCKED;
}
// Zapis: wartosc w jednostkach inzynierskich -> ten sam straznik co dla PID (zakres z modelu, NoEncoding, Blocked, NotWritable); skala zapisu = div klucza (test_core sprawdza zgodnosc)
inline WriteResult plan_write_key(const KeyEntry* k, uint8_t node, double value) { return plan_write(Mode::Full, 0, node, k->pid, value); }
inline const char* key_type_name(TypeTag t) { return t == TT_U8 ? "u8" : t == TT_U16 ? "u16" : t == TT_S16 ? "s16" : "u32"; }
inline const char* key_mode_name(PidMode m) { return m == PM_SETTING ? "setting" : m == PM_LIVE ? "live" : m == PM_COMMAND ? "command" : "mirror"; }
// Metadane klucza jako obiekt JSON (bez PID). Zwraca dlugosc albo 0 (brak miejsca). Zakres po skalowaniu; krok = surowy krok / div.
inline size_t key_meta_json(const KeyEntry* k, char* out, size_t cap) {
  const PidEntry* e = find_pid(k->pid); if (!e) return 0; const char* u = kUnitNames[k->unit]; char unit[40];
  if (*u) snprintf(unit, sizeof unit, "\"%s\"", u); else snprintf(unit, sizeof unit, "null");
  double d = (double)(k->div ? k->div : 1);
  int n = snprintf(out, cap, "{\"key\":\"%s\",\"type\":\"%s\",\"unit\":%s,\"mode\":\"%s\",\"min\":%.10g,\"max\":%.10g,\"step\":%.10g,\"kind\":\"%s\",\"level_min\":%u,\"writable\":%s,\"stream\":%s,\"scale_unconfirmed\":%s}",
                   k->key, key_type_name(e->type), unit, key_mode_name(e->mode), (double)e->min / d, (double)e->max / d, (double)k->step_raw / d, kKindNames[k->kind], (unsigned)k->level,
                   key_writable(k) ? "true" : "false", (k->flags & KF_STREAM) ? "true" : "false", (k->flags & KF_SCALE_UNCONFIRMED) ? "true" : "false");
  return (n > 0 && (size_t)n < cap) ? (size_t)n : 0;
}
// Pary "klucz":wartosc z listy LiveItem (wartosci juz w jednostkach wyswietlanych, jak w /api/state) do bufora, bez nawiasow klamrowych. Zapisuje tyle pozycji, ile sie zmiesci;
// *used = ile pozycji zuzyto. Pozycje bez klucza sa pomijane (liczone jako zuzyte). comma_first = pierwsza para poprzedzona przecinkiem (kolejna paczka tej samej odpowiedzi).
inline size_t json_keys_pairs(const LiveItem* it, size_t n, char* out, size_t cap, size_t* used, bool comma_first) {
  size_t k = 0, i = 0; bool any = comma_first;
  for (; i < n; i++) {
    const KeyEntry* e = key_for_pid(it[i].pid); if (!e) continue;
    char b[96]; int l = snprintf(b, sizeof b, "%s\"%s\":%.10g", any ? "," : "", e->key, it[i].v); if (l <= 0 || (size_t)l >= sizeof b) continue;
    if (k + (size_t)l + 1 > cap) break; memcpy(out + k, b, (size_t)l); k += (size_t)l; any = true;
  }
  out[k] = 0; *used = i; return k;
}
// Lista kluczy ("a.b","c.d") dla listy PID-ow (pole 'absent' w trybie kluczy); PID-y bez klucza pomijane (liczone jako zuzyte). Reszta jak json_absent_pids.
inline size_t json_absent_keys(const uint16_t* pids, size_t n, char* out, size_t cap, size_t* used, bool comma_first) {
  size_t k = 0, i = 0; bool any = comma_first;
  for (; i < n; i++) {
    const KeyEntry* e = key_for_pid(pids[i]); if (!e) continue;
    char b[80]; int l = snprintf(b, sizeof b, "%s\"%s\"", any ? "," : "", e->key); if (l <= 0 || (size_t)l >= sizeof b) continue;
    if (k + (size_t)l + 1 > cap) break; memcpy(out + k, b, (size_t)l); k += (size_t)l; any = true;
  }
  if (cap) out[k] = 0; *used = i; return k;
}
}  // namespace tekla
