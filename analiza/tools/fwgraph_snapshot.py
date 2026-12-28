#!/usr/bin/env python3
"""Migawka RAM po rozruchu panelu (emulator UiSession) potrzebna do statycznego R/W grafu (fwgraph.py).
Rozruch 700 tikow + 8x500 tikow z heartbeatem modulow BIG (0x56/0x57); zapis 256 KB RAM 0x20000000.. do pliku (gzip).
Uzycie: python3 -I analiza/tools/fwgraph_snapshot.py [wyjscie.bin.gz]   (ok. 40 s; tylko emulator)."""
import gzip, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ui_session as U
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data', 'ui_model', 'graf', 'ram_after_boot.bin.gz')
s = U.UiSession(os.path.join(ROOT, 'analiza', 'FW2213TK_kopia.bin')); s.boot(700)
for _ in range(8):
    for node in (0x56, 0x57): s.can(0x700 + node, b'\x05')
    s.wait(500)
ram = bytes(s.b.mu.mem_read(0x20000000, 0x40000))
with open(OUT, 'wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=9, mtime=0) as f: f.write(ram)   # mtime=0: wynik deterministyczny
print('zapisano', OUT, len(ram))
