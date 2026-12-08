#!/usr/bin/env python3
"""re_model_names_dump.py [FW [OUT.json]]   (RE uzupelnienia 2026-12-08; emulacja startupu, bez zapisu na magistrali)
Odczytuje po rozruchu (tools/emu_startup.boot) tabele nazw modeli kotla uzywana przez ekran INFO linia 2: tablica 23 wskaznikow RAM 0x20008C50 (+ wpis 24 = pusty lancuch),
rekord (16 B, od 0x20008AE0): +8 u16 = numer zestawu parametrow (PID 0x0004 'Parameters set Number'), +0xC wskaznik na nazwe ASCII we flash (RAW 0x14540..0x146FF).
Funkcja wyszukujaca: RUNTIME 0x080244E4 (RAW 0x144E4): porownuje u16 z argumentu z polem +8 rekordow, zwraca [rekord+0xC]; brak dopasowania -> pusty lancuch (RUNTIME 0x080A6112)."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emu_startup as E, paths
fw = sys.argv[1] if len(sys.argv) > 1 else str(paths.FIRMWARE)
mu, raw = E.boot(fw)
rd = lambda a, n: bytes(mu.mem_read(a, n))
u32 = lambda a: struct.unpack("<I", rd(a, 4))[0]
u16 = lambda a: struct.unpack("<H", rd(a, 2))[0]
def cs(a):
    s = b""
    while len(s) < 80:
        c = rd(a, 1)
        if c == b"\0": break
        s += c; a += 1
    return s.decode("latin1")
out = []
for i in range(23):
    p = u32(0x20008C50 + 4 * i)
    out.append(dict(index=i, record="0x%08X" % p, param_set_number=u16(p + 8), name=cs(u32(p + 0xC)), name_ptr="0x%08X" % u32(p + 0xC)))
txt = json.dumps(out, ensure_ascii=False, indent=1)
if len(sys.argv) > 2: open(sys.argv[2], "w", encoding="utf-8").write(txt)
else: print(txt)   # uwaga: emu_startup.boot() drukuje wlasna linie diagnostyczna na stdout - do pliku uzyj OUT.json
