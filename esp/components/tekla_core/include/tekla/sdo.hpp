// tekla_core: ramki SDO do/z sterownika (wezel 4): odczyt 0x604 -> odpowiedz 0x584; zapis = standardowy SDO download (2F/2B/23 idx_lo idx_hi 01 dane LE), odpowiedz 60.
// Uwaga: 42 idx 01 u32 to ramka, ktora panel SAM nadaje na 0x584; wyslana do niego na 0x604 jest dla FW2213TK ODCZYTEM i niczego nie zapisuje (MEASURED w emulacji, docs/AUDYT_3x3_2026-12-28.md NP1).
#pragma once
#include <cstdint>
#include <cstring>
namespace tekla {
struct CanFrame { uint32_t id; uint8_t len; uint8_t data[8]; };
inline CanFrame sdo_read_frame(uint8_t node, uint16_t index, uint8_t sub = 1) {
  CanFrame f{}; f.id = 0x600u + node; f.len = 8; f.data[0] = 0x40; f.data[1] = index & 0xFF; f.data[2] = index >> 8; f.data[3] = sub; return f;
}
inline CanFrame sdo_write_frame(uint8_t node, uint16_t index, uint32_t raw, uint8_t size, uint8_t sub = 1) {   // size = 1/2/4 B wg typu PID
  CanFrame f{}; f.id = 0x600u + node; f.len = 8; f.data[0] = size == 1 ? 0x2F : size == 4 ? 0x23 : 0x2B; f.data[1] = index & 0xFF; f.data[2] = index >> 8; f.data[3] = sub;
  for (uint8_t i = 0; i < size && i < 4; i++) f.data[4 + i] = (raw >> (8 * i)) & 0xFF;
  return f;
}
struct SdoReply { bool ok; uint16_t index; uint8_t sub; uint32_t value; bool abort; bool write_ack; };   // write_ack: odpowiedz na zapis (0x60); jej bajty 4-7 sa przypadkowe, nie sa wartoscia
inline SdoReply sdo_parse_reply(uint8_t node, const CanFrame& f) {
  SdoReply r{}; if (f.id != 0x580u + node || f.len < 8) return r;
  r.index = f.data[1] | (f.data[2] << 8); r.sub = f.data[3];
  r.value = f.data[4] | (f.data[5] << 8) | (f.data[6] << 16) | ((uint32_t)f.data[7] << 24);
  r.abort = (f.data[0] == 0x80); r.write_ack = (f.data[0] == 0x60); r.ok = !r.abort; return r;
}
}  // namespace tekla
