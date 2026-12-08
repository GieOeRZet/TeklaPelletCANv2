#!/usr/bin/env python3
"""Etap 2 analizy pelnej binarki: odkrywanie funkcji (Thumb-2, capstone), graf wywolan, referencje z tablic.
Wynik: binarka_pelna/_discovery.json (surowy, deterministyczny). Uzycie: python3 -I bin_functions.py"""
import json, os, re, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bin_common import *

CODE_LIMIT = 0xA6000   # przed tablica bitmap/danymi obrazow (wyznaczone w etapie 1; patrz coverage_map)

def seeds_from_existing():
    s = set()
    for fn, col in (("function_coverage.csv", "func_runtime"), ("function_coverage_static.csv", "func")):
        p = os.path.join(DATA, fn)
        if os.path.exists(p):
            for r in csv.DictReader(open(p)):
                a = int(r[col], 16) - BASE
                if 0 <= a < CODE_LIMIT: s.add(a & ~1)
    return s

def discover(d, extra=()):
    dis = Dis(d)
    funcs = {}; work = []
    def add(a, src):
        a &= ~1
        if 0 <= a < CODE_LIMIT and a not in funcs and a not in queued:
            queued[a] = src; heapq.heappush(work, a)
    queued = {}
    vec = [u32(d, o) for o in range(0, 0x400, 4)]
    for k, v in enumerate(vec[1:], 1):
        if v & 1 and BASE <= v < BASE + CODE_LIMIT: add(raw_of(v), "vector")
    for a in seeds_from_existing(): add(a, "emul/doc")
    for a, src in extra: add(a, src)
    pool_all = set()
    while work:
        a = heapq.heappop(work)
        if a in funcs: continue
        f = analyze_function(dis, d, a, pool_all, funcs, CODE_LIMIT)
        f["src"] = queued.get(a, "?")
        funcs[a] = f
        pool_all |= f["pools"]
        for c in f["calls"]: add(c, "bl")
    return dis, funcs, pool_all

def is_prologue(d, a):
    h = u16(d, a)
    if (h & 0xFF00) == 0xB500: return True               # push {..., lr}
    if h == 0xE92D and (u16(d, a + 2) & 0x4000): return True   # push.w {..., lr}
    if h == 0xB4F0 or (h & 0xFF00) == 0xB400: return False
    return False

def main():
    d = load()
    ptr_refs = {}
    for o in range(0, len(d) - 3, 4):
        v = u32(d, o)
        if v & 1 and BASE <= v < BASE + CODE_LIMIT:
            ptr_refs.setdefault(raw_of(v) & ~1, []).append(o)
    extra = []
    for rnd in range(8):   # punkt staly: wskazniki z tablic, potem prologi-sieroty
        dis, funcs, pools = discover(d, extra)
        claimed = bytearray(len(d))
        for a, f in funcs.items():
            for x, sz in f["insns"].items(): claimed[x:x+sz] = b"\x01" * sz
        have = {a for a, _ in extra}
        new_ptr = [(t, "ptr") for t in sorted(ptr_refs) if t not in funcs and t not in have and is_prologue(d, t) and not claimed[t]]
        new_orph = []
        if not new_ptr:
            new_orph = [(a, "orphan") for a in range(0, CODE_LIMIT - 2, 2) if not claimed[a] and a not in funcs and a not in have and is_prologue(d, a)]
        if not new_ptr and not new_orph: break
        extra += new_ptr + new_orph
    # gapfill: kod bezposrednio za koncem znanego kodu/puli (funkcje liscie, stuby), bez tekstow ASCII
    text = bytearray(len(d))
    for m in re.finditer(rb"[\x20-\x7e]{4,}\x00", d): text[m.start():m.end()] = b"\x01" * (m.end() - m.start())
    for gr in range(10):
        dis, funcs, pools = discover(d, extra)
        claimed = bytearray(len(d))
        for a, f in funcs.items():
            for x, sz in f["insns"].items(): claimed[x:x+sz] = b"\x01" * sz
            for p_ in f["pools"]:
                if p_ < len(d): claimed[p_] |= 1
        have = {a for a, _ in extra}; new = []
        a = 0x1AC
        while a < 0x95B40:
            if claimed[a] and not claimed[a + 1 if a + 1 < len(d) else a]: pass
            if not claimed[a] and a % 2 == 0 and a > 0 and claimed[a - 1]:
                # skip wyrownanie 00 bf / 00 00
                st_ = a
                while st_ + 1 < len(d) and not claimed[st_] and d[st_:st_ + 2] in (b"\x00\xbf", b"\x00\x00") and st_ - a < 8: st_ += 2
                if st_ not in have and not claimed[st_] and not text[st_]:
                    f = analyze_function(dis, d, st_, pools, funcs, 0x95B40)
                    nin = len(f["insns"]); ends = False
                    if nin >= 2 and f["bad"] == 0 and not any(claimed[x] for x in f["insns"]) and not any(text[x] for x in f["insns"]):
                        # funkcja musi zawierac powrot/skok koncowy
                        for x in f["insns"]:
                            i_ = dis.at(x)
                            if i_ is not None and (is_ret(i_) or i_.mnemonic in ("b", "b.w", "bx")): ends = True
                        if ends and max(f["insns"]) - st_ < 3000: new.append((st_, "gapfill"))
            a += 1 if claimed[a] else 2
        if not new: break
        new = sorted(set(new))
        # akceptuj tylko nienakladajace sie
        extra += new
    new_from_ptr = [a for a, s in extra if s == "ptr"]; orph = [a for a, s in extra if s in ("orphan",)]; gapf = [a for a, s in extra if s == "gapfill"]
    print("gapfill:", len(gapf), "funkcje:", len(funcs), "ptr->nowe:", len(new_from_ptr), "orphan prologi w lukach:", len(orph), file=sys.stderr)
    out = dict(sha256=SHA, code_limit=CODE_LIMIT,
        funcs={hex(a): dict(src=f["src"], n_insn=len(f["insns"]), size=(max(f["insns"]) + f["insns"][max(f["insns"])] - a) if f["insns"] else 0,
               ext=[min(f["insns"]), max(f["insns"]) + f["insns"][max(f["insns"])]] if f["insns"] else [a, a],
               bytes_insn=sum(f["insns"].values()), pools=sorted(f["pools"]), lits=sorted(f["lits"]),
               tables=f["tables"], calls=sorted(f["calls"]), ind=f["ind"], bad=f["bad"],
               insn=sorted(f["insns"].items())) for a, f in sorted(funcs.items())},
        ptr_refs={hex(k): v for k, v in sorted(ptr_refs.items())}, new_from_ptr=sorted(new_from_ptr), orphans=orph)
    json.dump(out, open(os.path.join(OUT, "_discovery.json"), "w"), separators=(",", ":"))
main() if __name__ == "__main__" else None
