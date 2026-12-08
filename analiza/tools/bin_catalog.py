#!/usr/bin/env python3
"""Etap 2: katalog funkcji FW2213TK (granice, graf wywolan, referencje, podsystem, martwy kod, wyjasniona/skatalogowana).
Wejscie: binarka_pelna/_discovery.json (bin_functions.py). Wyjscie: binarka_pelna/functions.json, functions.csv.
python3 -I analiza/tools/bin_catalog.py"""
import csv, json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bin_common import *

CODE_LIMIT_C = 0xA6000
import struct
PERIPH = [  # (od, do, podsystem, nazwa)  STM32F4/F7 (adresy zgodne z mapa pamieci RM0090/RM0385)
 (0x40006400, 0x40006800, "CAN/CANopen", "CAN1"), (0x40006800, 0x40006C00, "CAN/CANopen", "CAN2"), (0x40003400, 0x40003800, "CAN/CANopen", "CAN3?"),
 (0x40002800, 0x40002C00, "RTC", "RTC"), (0x40007000, 0x40007400, "boot/sterowniki", "PWR"), (0x40023800, 0x40023C00, "boot/sterowniki", "RCC"),
 (0x40023C00, 0x40024000, "parametry/NVM", "FLASH iface"), (0x40016800, 0x40016C00, "grafika", "LTDC"), (0x4002B000, 0x4002B400, "grafika", "DMA2D"),
 (0x40005400, 0x40005C00, "sterowniki: dotyk/I2C", "I2C"), (0x40004400, 0x40005000, "sterowniki: UART/USART", "USART"), (0x40011000, 0x40011800, "sterowniki: UART/USART", "USART1/6"),
 (0x40020000, 0x40023000, "boot/sterowniki", "GPIO"), (0x40026000, 0x40026800, "boot/sterowniki", "DMA"), (0x40000000, 0x40003400, "boot/sterowniki", "TIM/LPTIM"),
 (0x40010000, 0x40010400, "boot/sterowniki", "TIM1/8"), (0x40012000, 0x40012400, "boot/sterowniki", "ADC"), (0x40013000, 0x40013400, "boot/sterowniki", "SPI/SYSCFG"),
 (0xA0000000, 0xA0001000, "grafika", "FMC ctrl"), (0xE000E000, 0xE000F000, "boot/sterowniki", "NVIC/SCB/SysTick"), (0x50000000, 0x50060000, "boot/sterowniki", "USB/DCMI/..."),
 (0xC0000000, 0xC1000000, "grafika", "SDRAM FMC (F4)"), (0xD0000000, 0xD1000000, "grafika", "SDRAM FMC (F7)"), (0x60000000, 0x60100000, "grafika", "FMC bank1 (LCD)")]
SKIP_DOC = ("function_coverage", "ram_clusters", "raw_listings", "_discovery", "functions.", "coverage_map", "__pycache__")

def explain_index(starts_rt):
    """Mapa adres_RT_funkcji -> lista (plik, kontekst) z dokumentow RE (md/json/csv semantyczne)."""
    rx = re.compile(r"0[xX](08[0-9a-fA-F]{6})")
    res = collections.defaultdict(list)
    for root in (ANALIZA, os.path.join(ROOT, "docs")):
        for dp, dn, fn in os.walk(root):
            if "__pycache__" in dp or os.sep + "png" in dp or "binarka_pelna" in dp or os.sep + "bin_" in dp: continue
            dn.sort()
            for f in sorted(fn):
                if not f.endswith((".md", ".csv", ".json", ".txt")) or any(s in f or s in dp for s in SKIP_DOC): continue
                if f.startswith("RE_BINARKA_PELNA"): continue
                p = os.path.join(dp, f)
                if os.path.getsize(p) > 20e6: continue
                try: t = open(p, encoding="utf-8", errors="replace").read()
                except OSError: continue
                rel = os.path.relpath(p, ROOT)
                for line in t.splitlines():
                    for m in rx.finditer(line):
                        a = int(m.group(1), 16) & ~1
                        if a in starts_rt and len(res[a]) < 6 and not any(r[0] == rel for r in res[a]):
                            res[a].append((rel, line.strip()[:150]))
    return res

def main():
    d = load()
    disc = json.load(open(os.path.join(OUT, "_discovery.json")))
    F = {int(k, 16): v for k, v in disc["funcs"].items()}
    starts = sorted(F)
    srt = {rt(a) for a in starts}
    expl = explain_index(srt)
    # mapy: kto wywoluje / referencje slow
    callers = collections.defaultdict(set)
    for a, f in F.items():
        for c in f["calls"]:
            if c in F: callers[c].add(a)
    pool_loc = {}
    for a, f in F.items():
        for p in f["pools"]: pool_loc[p] = a
    refs_lit = collections.defaultdict(set); refs_tab = collections.defaultdict(list)
    for k, locs in disc["ptr_refs"].items():
        t = int(k, 16)
        for o in locs:
            if o < 0x1AC: continue
            if o in pool_loc: refs_lit[t].add(pool_loc[o])
            else: refs_tab[t].append(o)
    vec = set()
    for o in range(4, 0x1AC, 4):
        v = u32(d, o)
        if v & 1: vec.add(raw_of(v) & ~1)
    # stale funkcji z literalow movw/movt
    dis = Dis(d)
    consts = {}; 
    for a, f in F.items():
        cs = set()
        for p in f["lits"]:
            if p + 4 <= len(d): cs.add(u32(d, p))
        last = {}
        for x, sz in f["insn"]:
            i = dis.at(x)
            if i is None: continue
            if i.mnemonic in ("movw", "mov.w") and i.operands and len(i.operands) == 2 and i.operands[1].type == CS_OP_IMM and i.mnemonic == "movw":
                last[i.operands[0].reg] = i.operands[1].imm & 0xFFFF
            elif i.mnemonic == "movt" and i.operands[0].reg in last:
                cs.add(last[i.operands[0].reg] | (i.operands[1].imm << 16))
        consts[a] = cs
    # reachability (sprawdza martwy kod): wierzcholki = funkcje; krawedzie = wywolania + literaly funkcji + wskazniki z tablic uzywanych
    edges = collections.defaultdict(set)
    for a, f in F.items():
        for c in f["calls"]:
            if c in F: edges[a].add(c)
    for t, srcs in refs_lit.items():
        if t in F:
            for s in srcs: edges[s].add(t)
    for a in F:
        for c in consts[a]:
            t = raw_of(c) & ~1
            if c & 1 and t in F: edges[a].add(t)
    # tablice wskaznikow: wskaznik w tablicy zywy, gdy jakikolwiek literal funkcji albo slowo spoza tablicy trafia w okolice tablicy
    all_words = collections.Counter()
    for a, f in F.items():
        for c in consts[a]: all_words[c] += 1
    # biegi slow "tablicopodobnych" (wskaznik w obrazie lub liczba < 0x10000); przerwa po 8 zerach z rzedu
    runs = []; i = 0x1AC; n = len(d)
    def tl(o):
        v = u32(d, o); return BASE <= v < BASE + n or v < 0x10000 or 0x20000000 <= v < 0x20030000
    while i + 4 <= n:
        if not tl(i) or i in pool_loc: i += 4; continue
        st = i; z = 0; last_nz = i
        while i + 4 <= n and tl(i) and i not in pool_loc:
            z = z + 1 if u32(d, i) == 0 else 0
            if z >= 8: break
            if u32(d, i) != 0: last_nz = i
            i += 4
        if last_nz > st: runs.append((st, last_nz + 4))
        i += 4
    ptr_words = {}
    for o in range(0, n - 3, 4):
        v = u32(d, o)
        if BASE <= v < BASE + n: ptr_words.setdefault(v - BASE, []).append(o)
    const_hits = sorted(c - BASE for a in F for c in consts[a] if BASE <= c < BASE + n)
    import bisect
    def run_live(s_, e_):
        j = bisect.bisect_left(const_hits, s_)
        if j < len(const_hits) and const_hits[j] < e_: return True
        for tgt in range(s_, e_, 4):
            for src in ptr_words.get(tgt, ()):
                if not (s_ <= src < e_): return True
        return False
    roots = set(vec)
    # wskazniki funkcji w obrazie RAM (rozpakowane dane IAR 0x96114..0x9694E) - wektory/obiekty inicjowane
    from iar_data_extract import iar_lz77
    mem = iar_lz77(d[0x96114:0x9694E]); ram_ptrs = {}
    for o in range(0, len(mem) - 3, 4):
        v = struct.unpack_from("<I", mem, o)[0]
        if v & 1 and BASE <= v < BASE + CODE_LIMIT_C and (raw_of(v) & ~1) in F: roots.add(raw_of(v) & ~1); ram_ptrs[raw_of(v) & ~1] = o
    exec_set = set()
    for fn_, col in (("function_coverage.csv", "func_runtime"), ("function_coverage_static.csv", "func")):
        pp = os.path.join(DATA, fn_)
        if os.path.exists(pp):
            for r in csv.DictReader(open(pp)):
                if r.get("executed") == "1" and (int(r[col], 16) - BASE) & ~1 in F: exec_set.add((int(r[col], 16) - BASE) & ~1)
    roots |= exec_set
    run_of = {}
    for s_, e_ in runs:
        lv = run_live(s_, e_)
        for o in range(s_, e_, 4):
            v = u32(d, o)
            if v & 1 and raw_of(v) & ~1 in F:
                t = raw_of(v) & ~1
                if lv: roots.add(t)
    live = set(); stack = list(roots)
    while stack:
        a = stack.pop()
        if a in live or a not in F: continue
        live.add(a); stack.extend(edges.get(a, ()))
    # podsystemy
    pres = set(); 
    for fn_ in ("presenter_map.csv", "cg_presenter_setter_offsets_full.csv"):
        p = os.path.join(DATA, fn_)
        if os.path.exists(p):
            for r in csv.DictReader(open(p)):
                s = r.get("setter") or ""
                m = re.match(r"0x08[0-9a-fA-F]{6}", s)
                if m: pres.add(int(m.group(0), 16) & ~1)
    alarm_tab = 0x0805098C; bm_tab = 0x08064450; txt_tab = (0x080597B8, 0x0806D598)
    sub = {}; why = {}
    for a, f in F.items():
        cs = consts[a]; votes = collections.Counter(); ev = []
        for c in cs:
            for lo, hi, s, n in PERIPH:
                if lo <= c < hi: votes[s] += 3; ev.append(n)
            if alarm_tab <= c < alarm_tab + 0x120: votes["alarmy"] += 4; ev.append("tab.alarmow")
            if bm_tab <= c < bm_tab + 0xEB0 or 0x080B6000 <= c < 0x08200000: votes["grafika"] += 2; ev.append("bitmapy")
            if 0x080597B8 <= c < 0x0805D598: votes["UI: napisy"] += 2; ev.append("tablica napisow")
            if 0x08052348 <= c < 0x08052348 + 126: votes["UI: menu"] += 3; ev.append("tablica menu")
            if 0x2000_0000 <= c < 0x2003_0000: votes["_ram"] += 1
        if rt(a) in pres: votes["UI: presenter"] += 6; ev.append("presenter_map")
        if votes:
            top = [(v, s) for s, v in votes.items() if s != "_ram"]
            if top: sub[a] = max(top)[1]; why[a] = ",".join(sorted(set(ev)))[:80]
    # nasiona z dokumentacji RE: slowa kluczowe w nazwie pliku/kontekscie
    KW = [("alarm", "alarmy"), ("rtc", "RTC"), ("timestamp", "RTC"), ("zegar", "RTC"), ("canopen", "CAN/CANopen"), ("sdo", "CAN/CANopen"), ("pdo", "CAN/CANopen"), ("can-", "CAN/CANopen"), ("can_", "CAN/CANopen"),
          ("poller", "CAN/CANopen"), ("parameter", "parametry/NVM"), ("param", "parametry/NVM"), ("nvm", "parametry/NVM"), ("pid_", "parametry/NVM"), ("flash", "parametry/NVM"), ("bitmap", "grafika"), ("font", "grafika"),
          ("dma2d", "grafika"), ("ltdc", "grafika"), ("render", "grafika"), ("touch", "sterowniki: dotyk/I2C"), ("boot", "boot/sterowniki"), ("startup", "boot/sterowniki"),
          ("menu", "UI"), ("home", "UI"), ("widget", "UI"), ("presenter", "UI"), ("dialog", "UI"), ("screen", "UI"), ("ekran", "UI"), ("kociol", "UI"), ("palnik", "UI"), ("gate", "UI"), ("pin", "UI"), ("level", "UI"), ("ui", "UI")]
    doc_seed = {}
    for a in F:
        ex = expl.get(rt(a), [])
        if a in sub or not ex: continue
        txt = " ".join((os.path.basename(f) + " " + c).lower() for f, c in ex)
        for kw, lab in KW:
            if kw in txt: doc_seed[a] = lab; break
    for a, lab in doc_seed.items(): sub[a] = lab; why[a] = "slowo kluczowe w dokumentacji"
    prim = dict(sub); prop = {}
    for rnd in range(6):
        add = {}
        for a in F:
            if a in sub: continue
            nb = collections.Counter(sub[x] for x in list(edges.get(a, ())) + list(callers.get(a, ())) if x in sub)
            if nb:
                s_, v = nb.most_common(1)[0]
                if v >= 2 or (v == 1 and len(nb) == 1): add[a] = s_
        if not add: break
        sub.update(add); prop.update(add)
        for a in add: why[a] = "propagacja z sasiadow (runda %d)" % (rnd + 1)
    out = []; cnt = collections.Counter()
    for a in starts:
        f = F[a]; r = rt(a)
        ex = expl.get(r, [])
        called = sorted(callers.get(a, ()))
        nlit = len(refs_lit.get(a, ())); ntab = len(refs_tab.get(a, ()))
        dead = "nie"
        if a not in live:
            dead = "scisle" if (not called and not nlit and not ntab and a not in vec) else "przechodnio"
        s = sub.get(a)
        if s is None:
            if len(callers.get(a, ())) >= 15 and f["n_insn"] <= 60 and not f["pools"]: s = "stdlib/pomocnicze (heurystyka: liczne wywolania, bez puli)"
            elif f["n_insn"] <= 8 and not f["pools"]: s = "male stuby (gettery/settery/thunki, heurystyka)"
            elif a >= 0x8C000: s = "boot/sterowniki (strefa startowa)"
            else: s = "nieokreslone"
        state = "WYJASNIONA" if ex else "TYLKO_SKATALOGOWANA"
        out.append(dict(addr=hex(r), raw=hex(a), size=f["ext"][1] - f["ext"][0], n_insn=f["n_insn"], source=f["src"], subsystem=s, subsystem_evidence=why.get(a, ""),
            state=state, executed_in_emulator=a in exec_set, evidence=[dict(file=x, ctx=y) for x, y in ex[:3]], callers=len(called), lit_refs=nlit, table_refs=ntab, vector=a in vec,
            callees=sorted(hex(rt(c)) for c in f["calls"] if c in F),
            data_refs=sorted(c - BASE for c in consts[a] if BASE <= c < BASE + len(d) and not (c & 1 and (raw_of(c) & ~1) in F)), indirect_calls=f["ind"], decode_errors=f["bad"], dead=dead,
            tables=[(hex(x), hex(y), n, m) for x, y, n, m in f["tables"]]))
        cnt[state] += 1
    json.dump(dict(sha256=SHA, count=len(out), counts=dict(cnt), dead=dict(collections.Counter(o["dead"] for o in out)),
        subsystems=dict(collections.Counter(o["subsystem"] for o in out)), functions=out), open(os.path.join(OUT, "functions.json"), "w"), indent=0)
    with open(os.path.join(OUT, "functions.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["addr_rt", "raw", "size", "n_insn", "source", "subsystem", "state", "dead", "executed", "callers", "lit_refs", "table_refs", "vector", "doc_file", "doc_ctx"])
        for o in out:
            e = o["evidence"][0] if o["evidence"] else {"file": "", "ctx": ""}
            w.writerow([o["addr"], o["raw"], o["size"], o["n_insn"], o["source"], o["subsystem"], o["state"], o["dead"], int(o["executed_in_emulator"]), o["callers"], o["lit_refs"], o["table_refs"], int(o["vector"]), e["file"], e["ctx"]])
    print(json.dumps(dict(count=len(out), states=dict(cnt), dead=dict(collections.Counter(o["dead"] for o in out)), sub=collections.Counter(o["subsystem"] for o in out).most_common(12)), ensure_ascii=False))
if __name__ == "__main__": main()
