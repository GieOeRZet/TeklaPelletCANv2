#!/usr/bin/env python3
"""Wspolne funkcje analizy pelnej binarki FW2213TK (RE_BINARKA_PELNA).
Adresy: RAW = offset w pliku; RT (runtime) = RAW + 0x08010000. Wlasciciel: watek A3."""
import hashlib, heapq, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ANALIZA = os.path.join(ROOT, "analiza")
BIN = os.path.join(ANALIZA, "FW2213TK_kopia.bin")
ARCH = os.path.join(ANALIZA, "analiza_archiwum", "FW2213TK-2026-11-22")
DATA = os.path.join(ARCH, "data")
OUT = os.path.join(ARCH, "binarka_pelna")
BASE = 0x08010000
SHA = "1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071"

def load():
    d = open(BIN, "rb").read()
    h = hashlib.sha256(d).hexdigest()
    if h != SHA:
        sys.exit("SHA binarki inne niz w manifescie: " + h)
    return d

def rt(raw): return raw + BASE
def raw_of(a): return a - BASE
def u32(d, o): return struct.unpack_from("<I", d, o)[0]
def u16(d, o): return struct.unpack_from("<H", d, o)[0]

try:
    from capstone import (Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS, CS_OP_IMM, CS_OP_REG, CS_OP_MEM)
    from capstone import arm_const as AC
except ImportError:
    sys.exit("brak capstone (pip install capstone==5.0.7)")

_md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
_md.detail = True

class Dis:
    def __init__(self, d):
        self.d = d; self.cache = {}
    def at(self, raw):
        """Dekoduje jedna instrukcje pod RAW (adres runtime w capstone). None gdy niepoprawna."""
        if raw in self.cache: return self.cache[raw]
        r = None
        if 0 <= raw < len(self.d) - 1:
            for i in _md.disasm(self.d[raw:raw + 4], raw + BASE, 1):
                r = i
        self.cache[raw] = r
        return r

def is_ret(i):
    if i.mnemonic.startswith("pop") and any(o.type == CS_OP_REG and o.reg == AC.ARM_REG_PC for o in i.operands): return True
    if i.mnemonic == "bx" and i.operands and i.operands[0].reg == AC.ARM_REG_LR: return True
    if i.mnemonic.startswith("ldr") and i.operands and i.operands[0].type == CS_OP_REG and i.operands[0].reg == AC.ARM_REG_PC: return True
    if i.mnemonic.startswith("mov") and i.operands and i.operands[0].type == CS_OP_REG and i.operands[0].reg == AC.ARM_REG_PC: return True
    return False

def analyze_function(dis, d, start, pool_known, claimed_fn, limit):
    """Zejscie rekurencyjne od 'start' (RAW). Zwraca dict: insns(set adresow), pools(set), tables(list), calls, ind."""
    insns = {}; pools = set(); tables = []; calls = set(); lits = set(); ind = 0; bad = 0
    heap = [start]; seen = set()
    while heap:
        a = heapq.heappop(heap)
        while True:
            if a in seen or a in pools or a in pool_known or a < 0 or a >= limit: break
            i = dis.at(a)
            if i is None or i.id == 0:
                bad += 1; break
            seen.add(a); insns[a] = i.size
            m = i.mnemonic
            nxt = a + i.size
            # literal pool
            if m.startswith("ldr") or m.startswith("adr") or m.startswith("vldr"):
                for o in i.operands:
                    if o.type == CS_OP_MEM and o.mem.base == AC.ARM_REG_PC:
                        t = ((a + 4) & ~3) + o.mem.disp
                        pools.add(t); 
                        if m != "vldr" and not m.startswith("ldrd"): lits.add(t)
                        if m.startswith("ldrd") or m == "vldr": pools.add(t + 4)
            if m.startswith("adr"):
                pass
            if i.id in (AC.ARM_INS_B,):
                tgt = i.operands[0].imm - BASE if i.operands and i.operands[0].type == CS_OP_IMM else None
                if tgt is not None:
                    if i.cc == AC.ARM_CC_AL or i.cc == 0:
                        if start <= tgt < start + 0x4000 or tgt in claimed_fn: 
                            if tgt in claimed_fn and tgt != start: calls.add(tgt)   # tail call
                            else: heapq.heappush(heap, tgt)
                        else: calls.add(tgt)
                        break
                    else:
                        heapq.heappush(heap, tgt)
                else: ind += 1
                a = nxt; continue
            if m in ("cbz", "cbnz"):
                heapq.heappush(heap, i.operands[-1].imm - BASE); a = nxt; continue
            if m in ("tbb", "tbh"):
                # liczba przypadkow: szukaj cmp rX,#N w 8 poprzednich instrukcjach
                n = None; p = a - 2
                for _ in range(10):
                    pi = dis.at(p - 2) if dis.at(p - 2) and dis.at(p - 2).size == 2 else dis.at(p - 4)
                    if pi is None: break
                    if pi.mnemonic.startswith("cmp") and pi.operands[-1].type == CS_OP_IMM:
                        n = pi.operands[-1].imm + 1; break
                    p = pi.address - BASE
                if n is None or n > 300 or n < 1: n = 0
                esz = 1 if m == "tbb" else 2
                tstart = nxt
                for k in range(n):
                    v = d[tstart + k] if esz == 1 else u16(d, tstart + 2 * k)
                    heapq.heappush(heap, nxt + 2 * v)
                tend = tstart + n * esz; tend = (tend + 1) & ~1
                tables.append((tstart, tend, n, m))
                for q in range(tstart, tend): pools.add(q)  # dane, nie kod
                # po tabeli kod moze kontynuowac (np. default) - wejdz po tabeli
                a = tend; continue
            if i.id == AC.ARM_INS_BL:
                if i.operands and i.operands[0].type == CS_OP_IMM: calls.add(i.operands[0].imm - BASE)
                a = nxt; continue
            if i.id == AC.ARM_INS_BLX:
                if i.operands and i.operands[0].type == CS_OP_IMM: calls.add(i.operands[0].imm - BASE)
                else: ind += 1
                a = nxt; continue
            if is_ret(i):
                if m.startswith("pop") and i.cc not in (AC.ARM_CC_AL, 0): a = nxt; continue
                if m.startswith("bx") and i.cc not in (AC.ARM_CC_AL, 0): a = nxt; continue
                break
            if m == "bx" or (m.startswith("mov") and False):
                ind += 1; break
            a = nxt
    return dict(insns=insns, pools=pools, lits=lits, tables=tables, calls=calls, ind=ind, bad=bad)
