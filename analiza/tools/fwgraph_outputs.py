#!/usr/bin/env python3
"""Normalna sciezka wyjsc (G03): obiekt kanalu (klasa vptr 0x080A1CA0, 61 instancji) -> modul -> bufor ramki RPDO.
Kod: kanal.set (vtable slot 2, 0x0801F184) wola modul.vtable[0x18]=0x0801E6D4 (cyfrowe: id 0..0x1A -> bajt danych/bit;
0x08025310 = ustaw/zeruj bit) oraz modul.vtable[0x24]=0x0801E5FC (analogowe: id-0x20 = 0..9 -> 2 bajty LE); potem
0x0801E816 porownuje bufor (modul+0x100, 12 B: id u16, dlc, dane[8]) z poprzednim (+0x10C) i przy zmianie 0x0801E85A
wola nadawce (modul+0xC, vtable[0]) i kopiuje bufor. Wejscie: migawka RAM + outputs_rpdo_map.json (pomiar emulatora).
Wyjscie: docs/graf_funkcjonalny/output_channels_v2.csv; drukuje zgodnosc z pomiarem. Uzycie: python3 -I fwgraph_outputs.py"""
import csv, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fwgraph as g

VP = 0x080A1CA0
F, A, inst, res = g.run_all()
ram = F.ram
w = lambda a: struct.unpack_from('<I', ram, a - 0x20000000)[0]
b = lambda a: ram[a - 0x20000000]
DIG = {}
for c in range(0, 6): DIG[c] = (0, c + 1)
for c in range(6, 11): DIG[c] = (1, c - 5)
for c in range(16, 22): DIG[c] = (2, c - 15)
for c in range(22, 27): DIG[c] = (3, c - 21)
chan = {}
for i in range(0, len(ram) - 3, 4):
    if struct.unpack_from('<I', ram, i)[0] == VP:
        o = 0x20000000 + i
        chan[o] = (w(o + 0x10), b(o + 0x14))

def frame_id(m):
    fid = struct.unpack_from('<H', ram, m + 0x100 - 0x20000000)[0]
    return fid if 0x200 <= fid <= 0x57F and b(m + 0x102) in (1, 2, 3, 4, 5, 6, 7, 8) else None

def pos(m, cid):
    if cid < 0x20:
        return ('D',) + DIG[cid] if cid in DIG else ('D?', None, None)
    return ('A', 2 * (cid - 0x20), None) if cid - 0x20 < 10 else ('A?', None, None)

D = os.path.join(g.HERE, '..', '..', 'docs', 'graf_funkcjonalny')
owners = {}  # kanal -> [(this, offset)]
for r in inst:
    t = int(r['this_runtime'], 16)
    for off in range(0, 0x60, 4):
        c = w(t + off)
        if c in chan:
            owners.setdefault(c, []).append('0x%08X+0x%02X' % (t, off))
with open(os.path.join(D, 'output_channels_v2.csv'), 'w', newline='') as f:
    wr = csv.writer(f)
    wr.writerow('channel_obj,module_obj,channel_id,kind,frame_id,data_byte_or_offset,bit,owners_this+field'.split(','))
    for c, (m, cid) in sorted(chan.items()):
        k, by, bit = pos(m, cid)
        fid = frame_id(m)
        wr.writerow(['0x%08X' % c, '0x%08X' % m, cid, k, ('0x%03X' % fid) if fid else '', by if by is not None else '', bit if bit is not None else '', ' '.join(owners.get(c, []))])
# kanaly wejsciowe (klasa cache 0x0801EBC4, vptr 0x080A1BD8): modul +0x20, selektor +0x24, tryb konwersji +0xE (0 NTC, 1 napiecie, 2/3 inne); wartosc przeliczona w +8 (s16)
CACHE_VP = 0x080A1BD8
ins = {}
for i in range(0, len(ram) - 3, 4):
    if struct.unpack_from('<I', ram, i)[0] == CACHE_VP:
        o = 0x20000000 + i; ins[o] = (w(o + 0x20), b(o + 0x24), b(o + 0xE))
own = {}
for r in inst:
    t = int(r['this_runtime'], 16)
    for off in range(0, 0x120, 4):
        c = w(t + off)
        if c in ins: own.setdefault(c, []).append('0x%08X+0x%02X' % (t, off))
with open(os.path.join(D, 'input_channels_v2.csv'), 'w', newline='') as f:
    wr = csv.writer(f)
    wr.writerow('cache_obj,module_obj,module_node_a,module_node_b,selector,conversion_mode,owners_this+field'.split(','))
    for c, (m, sel, mode) in sorted(ins.items()):
        wr.writerow(['0x%08X' % c, '0x%08X' % m, '0x%02X' % b(m + 8), '0x%02X' % b(m + 9), sel, mode, ' '.join(own.get(c, []))])
print('kanaly wejsciowe:', len(ins), '| z wlascicielem:', sum(1 for c in ins if c in own), '| moduly:', len({m for m, _, _ in ins.values()}))
# zgodnosc z pomiarem (tylko kanaly cyfrowe w modulach z rozpoznana ramka)
meas = json.load(open(os.path.join(g.HERE, '..', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data', 'ui_model', 'outputs_rpdo_map.json')))['outputs']
ok = bad = skip = 0
for name, v in meas.items():
    pid = v['test_pid'].upper().replace('0X', '0x')
    cand = set()
    for k, ev in res.items():
        if any(e[0] in 'RW' and e[1] == pid for e in ev):
            for c in chan:
                if any(s.startswith('0x%08X+' % k[1]) for s in owners.get(c, [])):
                    m, cid = chan[c]; fid = frame_id(m); kd, by, bit = pos(m, cid)
                    if fid and kd == 'D':
                        cand.add((fid, by, bit))
    ch = {}
    for fr, (a, bb) in v['frames_changed'].items():
        fi = int(fr, 16)
        if len(a) == len(bb):
            for i in range(0, len(a), 2):
                x = int(a[i:i + 2], 16) ^ int(bb[i:i + 2], 16)
                for bit in range(8):
                    if x >> bit & 1:
                        ch[(fi, i // 2, bit)] = 1
    if not cand or not ch:
        skip += 1; continue
    hit = cand & set(ch)
    ok += bool(hit); bad += not hit
    print(('OK  ' if hit else 'BRAK'), name, v['test_pid'], 'przewidziane', sorted(cand)[:4], 'zmierzone', sorted(ch)[:4])
print('zgodnosc statyki z pomiarem (kanaly cyfrowe, sa i przewidywania i pomiar): OK=%d BRAK=%d pominiete=%d' % (ok, bad, skip))
