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

VP_A, VP_B = 0x0808B7A0, 0x0808B810     # klasa modulu glownego/CO (konstruktor 0x0801E1E8) i modulu rozszerzen (0x0801DE44)
def mclass(m): return 'A' if w(m) == VP_A else ('B' if w(m) == VP_B else '?')
def pos(m, cid):
    """(rodzaj, ramka CAN, bajt danych/poczatek, bit) wg setterow modulu: klasa A cyfrowe 0x0801E6D4 / analogowe 0x0801E5FC; klasa B cyfrowe 0x0801E178 / analogowe 0x0801E152"""
    node = b(m + 8); c = mclass(m)
    if c == 'A':
        if cid < 0x20:
            if cid in DIG: by, bit = DIG[cid]; return ('D', 0x200 + node, by, bit)
            return ('D?', None, None, None)
        i = cid - 0x20
        if i < 4: return ('A', 0x300 + node, 2 * i, None)
        if i < 8: return ('A', 0x400 + node, 2 * (i - 4), None)
        if i < 10: return ('A', 0x500 + node, 2 * (i - 8), None)
        return ('A?', None, None, None)
    if c == 'B':
        if cid in (0, 1): return ('D', 0x200 + node, 0, cid + 1)
        if cid in (0x10, 0x11): return ('D', 0x200 + node, 1, cid - 0x0F)
        if cid == 0x20: return ('A', 0x300 + node, 0, None)
        if cid == 0x24: return ('A', 0x300 + node, 2, None)
        return ('?', None, None, None)
    return ('?', None, None, None)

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
        k, fid, by, bit = pos(m, cid)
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
                if any(x.startswith('0x%08X+' % k[1]) for x in owners.get(c, [])):
                    m, cid = chan[c]; kd, fid, by, bit = pos(m, cid)
                    if fid and kd in ('D', 'A'): cand.add((kd, fid, by, bit))
    ch = {}
    for fr, (a_, bb) in v['frames_changed'].items():
        fi = int(fr, 16)
        if len(a_) == len(bb):
            for i in range(0, len(a_), 2):
                x = int(a_[i:i + 2], 16) ^ int(bb[i:i + 2], 16)
                for bit in range(8):
                    if x >> bit & 1: ch[(fi, i // 2, bit)] = 1
    def hit(c):
        kd, fid, by, bit = c
        return any(f == fid and ((kd == 'D' and bb_ == by and bt == bit) or (kd == 'A' and by <= bb_ < by + 2)) for (f, bb_, bt) in ch)
    if not cand or not ch: skip += 1; continue
    good = [c for c in cand if hit(c)]
    ok += bool(good); bad += not good
    print(('OK  ' if good else 'BRAK'), name, v['test_pid'], 'trafione', sorted(good)[:3] if good else '-', '| zmierzone', sorted(ch)[:4])
print('zgodnosc statyki z pomiarem (kanaly D i A, sa i przewidywania i pomiar): OK=%d BRAK=%d pominiete=%d' % (ok, bad, skip))
