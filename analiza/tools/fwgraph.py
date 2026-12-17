#!/usr/bin/env python3
"""fwgraph.py - statyczny analizator odczytow/zapisow PID dla funkcji tick schedulera FW2213TK.

Dla kazdej z 228 instancji schedulera (scheduler_instances_v2.csv; this = adres obiektu w RAM) wykonuje
interpretacje abstrakcyjna kodu Thumb-2 od funkcji tick (vtable[0]) w dol grafu wywolan:
  * wartosci rejestrow: stala (int) albo None (nieznana); scalanie w punktach zbiegu = zachowaj tylko rowne;
  * znane `this`/literaly/wskazniki: pola obiektow, wskazniki w RAM i vtable rozwiazywane z migawki RAM (po starcie);
  * wywolania bl/blx/b.w (ogon) analizowane z konkretnymi argumentami r0..r3 (memo po (funkcja,args));
  * kazdy dostep do adresu z pamieci parametrow (runtime_param_table_655.csv: storage+rozmiar) = zdarzenie PID R/W;
  * wywolania zapisane z argumentami stalymi (alarm raise/clear, settery po kluczu) oraz niezlokalizowane wywolania posrednie.
Ograniczenia (patrz docs/graf_funkcjonalny/18_*): nie sledzi flag (oba warianty skokow warunkowych sa brane),
wartosc zwracana z wywolan = nieznana, petle scalane, dostep przez wskaznik nieznany pomijany (liczony w `unresolved`).
To analiza NADZBIOROWA wzgledem ruchu w czasie wykonania w ramach rozwiazanych adresow; potwierdza ja test prawdy
(analiza/tools/test_fwgraph.py) wzgledem recznie odczytanych zbiorow z RE.
Adresy: RUNTIME (0x08010000 + offset). Uzycie: python3 -I fwgraph.py [--out DIR]
"""
import csv, gzip, json, os, struct, sys, collections
from capstone import CS_ARCH_ARM, CS_MODE_MCLASS, CS_MODE_THUMB, Cs
from capstone.arm import ARM_OP_IMM, ARM_OP_MEM, ARM_OP_REG

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.join(HERE, '..', 'analiza_archiwum', 'FW2213TK-2026-11-22')
FB = 0x08010000
RAM0 = 0x20000000
MAXDEPTH = 12
REGN = {'ip': 'r12', 'sb': 'r9', 'sl': 'r10', 'fp': 'r11'}
CC = {1: 'eq', 2: 'ne', 3: 'hs', 4: 'lo', 5: 'mi', 6: 'pl', 7: 'vs', 8: 'vc', 9: 'hi', 10: 'ls', 11: 'ge', 12: 'lt', 13: 'gt', 14: 'le'}
CCN = set(CC.values()) | {'cs', 'cc'}
SAVED = ('r4', 'r5', 'r6', 'r7', 'r8', 'r9', 'r10', 'r11')
CLOB = ('r0', 'r1', 'r2', 'r3', 'r12', 'lr')
M32 = 0xFFFFFFFF


class FW:
    def __init__(self):
        self.fw = open(os.path.join(HERE, '..', 'FW2213TK_kopia.bin'), 'rb').read()
        self.ram = gzip.open(os.path.join(ARCH, 'data', 'ui_model', 'graf', 'ram_after_boot.bin.gz')).read()
        fj = json.load(open(os.path.join(ARCH, 'binarka_pelna', 'functions.json')))['functions']
        self.starts = sorted(int(f['addr'], 16) for f in fj)
        self.pid = {}      # adres bajtu -> klucz
        self.pidinfo = {}  # klucz -> (name, storage, size)
        sz = {'u8': 1, 's8': 1, 'u16': 2, 's16': 2, 'u32': 4, 's32': 4, 'bool': 1}
        for r in csv.DictReader(open(os.path.join(ARCH, 'data', 'runtime_param_table_655.csv'))):
            a = int(r['storage'], 16)
            s = sz.get(r['type_name'], 1)
            self.pidinfo[r['key']] = (r['name'], a, s, r['type_name'])
            for i in range(s):
                self.pid.setdefault(a + i, r['key'])
        self.md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        self.md.detail = True
        self.dcache = {}

    def rd32(self, a):
        if FB <= a < FB + len(self.fw) - 3:
            return struct.unpack_from('<I', self.fw, a - FB)[0]
        if RAM0 <= a < RAM0 + len(self.ram) - 3:
            return struct.unpack_from('<I', self.ram, a - RAM0)[0]
        return None

    def rd(self, a, size):
        if size == 4:
            return self.rd32(a)
        if FB <= a < FB + len(self.fw) - 3:
            return int.from_bytes(self.fw[a - FB:a - FB + size], 'little')
        return None  # RAM: tylko slowa-wskazniki

    def decode(self, a):
        if a in self.dcache:
            return self.dcache[a]
        off = a - FB
        r = None
        if 0 <= off < len(self.fw) - 4:
            for i in self.md.disasm(self.fw[off:off + 4], a, 1):
                r = i
        self.dcache[a] = r
        return r

    def fend(self, f):
        import bisect
        i = bisect.bisect_right(self.starts, f)
        return self.starts[i] if i < len(self.starts) else FB + len(self.fw)


def ptr_like(v):
    return v is not None and (0x08010000 <= v < 0x08210000 or 0x20000000 <= v < 0x20040000)


def join(a, b):
    if a is None or b is None:
        return None
    r = {k: (a['r'].get(k) if a['r'].get(k) == b['r'].get(k) else None) for k in set(a['r']) | set(b['r'])}
    s = {k: v for k, v in a['s'].items() if b['s'].get(k) == v}
    return {'r': r, 'sp': a['sp'] if a['sp'] == b['sp'] else 0, 's': s}


def cp(st):
    return {'r': dict(st['r']), 'sp': st['sp'], 's': dict(st['s'])}


class Analyzer:
    def __init__(self, fw):
        self.F = fw
        self.memo = {}
        self.busy = set()
        self.leaders = {}
        self.stats = collections.Counter()

    # ---- pass 1: liderzy (cele skokow) ----
    def find_leaders(self, f):
        if f in self.leaders:
            return self.leaders[f]
        F = self.F
        end = F.fend(f)
        lead = set()
        seen = set()
        work = [f]
        while work:
            a = work.pop()
            while a not in seen and f <= a < end:
                seen.add(a)
                i = F.decode(a)
                if i is None:
                    break
                m, cc = self.norm(i)
                nxt = a + i.size
                if m == 'b' or m.startswith('b') and m[1:] in CCN:
                    t = i.operands[0].imm
                    if f <= t < end:
                        lead.add(t); work.append(t)
                    if m == 'b' and cc in (None, 15):
                        break
                    lead.add(nxt)
                elif m in ('cbz', 'cbnz'):
                    t = i.operands[1].imm
                    lead.add(t); work.append(t); lead.add(nxt)
                elif m in ('tbb', 'tbh'):
                    for t in self.table_targets(a, i, m, end):
                        lead.add(t); work.append(t)
                    break
                elif m == 'bx' or (m == 'pop' and any(o.type == ARM_OP_REG and i.reg_name(o.reg) == 'pc' for o in i.operands)) and cc in (None, 15):
                    break
                a = nxt
        self.leaders[f] = lead
        return lead

    def norm(self, i):
        m = i.mnemonic.split('.')[0]
        cc = getattr(i, 'cc', None)
        if cc in CC and m.endswith(CC[cc]) and len(m) > len(CC[cc]):
            m = m[:-2]
        elif cc in (3, 4) and (m.endswith('cs') or m.endswith('cc')) and len(m) > 2:
            m = m[:-2]
        return m, cc

    def table_targets(self, a, i, m, end):
        F = self.F
        n = None
        b = a
        for _ in range(8):  # cmp rX,#N tuz przed
            b -= 2
            p = F.decode(b)
            if p and p.mnemonic.split('.')[0] == 'cmp' and p.operands[1].type == ARM_OP_IMM:
                n = p.operands[1].imm + 1
                break
        if n is None or n > 200:
            self.stats['tbb_unbounded'] += 1
            return []
        base = a + 4
        out = []
        for k in range(n):
            if m == 'tbb':
                e = F.fw[base - FB + k]
            else:
                e = struct.unpack_from('<H', F.fw, base - FB + 2 * k)[0]
            out.append(base + 2 * e)
        return out

    # ---- pass 2 ----
    def analyze(self, f, args, depth):
        f &= ~1
        key = (f, args)
        if key in self.memo:
            return self.memo[key]
        if key in self.busy or depth > MAXDEPTH:
            self.stats['rekurencja/glebokosc'] += 1
            return frozenset()
        self.busy.add(key)
        ev = set()
        F = self.F
        end = F.fend(f)
        lead = self.find_leaders(f)
        regs = {'r%d' % k: v for k, v in enumerate(args)}
        st0 = {'r': regs, 'sp': 0, 's': {}}
        instate = {}
        work = [(f, st0)]
        steps = 0
        while work and steps < 200000:
            a, st = work.pop()
            while True:
                steps += 1
                if a in lead:
                    old = instate.get(a)
                    if old is not None:
                        mg = join(old, st)
                        if mg == old:
                            break
                        st = mg
                    instate[a] = cp(st)
                if not (f <= a < end):
                    # ogon do obcej funkcji
                    ev |= self.analyze(a, tuple(st['r'].get('r%d' % k) for k in range(13)), depth + 1)
                    break
                i = F.decode(a)
                if i is None:
                    self.stats['decode_fail'] += 1
                    break
                res = self.step(f, a, i, st, ev, depth, work, end)
                if res == 'stop':
                    break
                a += i.size
        self.busy.discard(key)
        out = frozenset(ev)
        self.memo[key] = out
        return out

    def regname(self, i, r):
        n = i.reg_name(r)
        return REGN.get(n, n)

    def ev_val(self, i, o, st):
        if o.type == ARM_OP_IMM:
            return o.imm & M32
        if o.type == ARM_OP_REG:
            n = self.regname(i, o.reg)
            if n == 'pc':
                return (i.address + 4) & M32
            if n == 'sp':
                return None
            v = st['r'].get(n)
            return v
        return None

    def mem_addr(self, i, o, st):
        mem = o.mem
        base = self.regname(i, mem.base) if mem.base else None
        if base == 'pc':
            return (((i.address + 4) & ~3) + mem.disp) & M32, None
        if base == 'sp':
            return None, st['sp'] + mem.disp
        bv = st['r'].get(base) if base else 0
        if bv is None:
            return None, None
        if mem.index:
            iv = st['r'].get(self.regname(i, mem.index))
            if iv is None:
                return None, None
            sh = getattr(mem, 'lshift', 0)
            d = (iv << sh) * (-1 if getattr(o, 'subtracted', False) else 1)
            return (bv + d) & M32, None
        return (bv + mem.disp) & M32, None

    def access(self, f, pc, kind, addr, size, ev):
        k = self.F.pid.get(addr)
        if k is not None:
            ev.add((kind, k, pc, f))
        elif 0x40000000 <= addr < 0x60000000 or 0xE0000000 <= addr:
            ev.add(('P' + kind, '0x%08X' % addr, pc, f))

    def step(self, f, a, i, st, ev, depth, work, end):
        m, cc = self.norm(i)
        ops = i.operands
        cond = cc not in (None, 0, 15)
        R = st['r']
        F = self.F
        # --- sterowanie ---
        if m == 'b' or (m.startswith('b') and m[1:] in CCN):
            t = ops[0].imm
            if f <= t < end:
                work.append((t, cp(st)))
            else:
                ev |= self.analyze(t, tuple(R.get('r%d' % k) for k in range(13)), depth + 1)
            return 'stop' if (m == 'b' and not cond) else None
        if m in ('cbz', 'cbnz'):
            work.append((ops[1].imm, cp(st)))
            return None
        if m in ('tbb', 'tbh'):
            for t in self.table_targets(a, i, m, end):
                work.append((t, cp(st)))
            return 'stop'
        if m in ('bl', 'blx', 'bx'):
            if m == 'bx' and self.regname(i, ops[0].reg) == 'lr':
                return 'stop' if not cond else None
            args = tuple(R.get('r%d' % k) for k in range(4))
            if ops[0].type == ARM_OP_IMM:
                tgt = ops[0].imm
            else:
                tgt = self.ev_val(i, ops[0], st)
            if tgt is None or not (FB <= tgt < FB + len(F.fw)):
                ev.add(('I', a, f))
                self.stats['indirect_unresolved'] += 1
            else:
                ev.add(('C', tgt & ~1, args, a, f))
                ev |= self.analyze(tgt & ~1, args, depth + 1)
            if m == 'bx':
                return 'stop'
            for r in CLOB:
                R[r] = None
            return None
        if m in ('pop', 'ldm', 'ldmia') and any(o.type == ARM_OP_REG and self.regname(i, o.reg) == 'pc' for o in ops):
            return 'stop' if not cond else None
        # --- IT: zachowawczo — instrukcje warunkowe wykonywane na kopii i scalane ---
        snap = cp(st) if cond else None
        self.exec(f, a, i, m, st, ev)
        if cond:
            mg = join(snap, st)
            st['r'], st['sp'], st['s'] = mg['r'], mg['sp'], mg['s']
        return None

    def exec(self, f, a, i, m, st, ev):
        newv = self._exec(f, a, i, m, st, ev)
        for w, v in newv.items():
            st['r'][w] = v

    def _exec(self, f, a, i, m, st, ev):
        ops = i.operands
        R = st['r']
        n = len(ops)
        old = dict(R)
        # domyslnie: zapisywane rejestry = nieznane (nadpisze model)
        try:
            _, wr = i.regs_access()
            written = [x for x in (self.regname(i, r) for r in wr) if x == 'lr' or (x[0] == 'r' and x[1:].isdigit())]
        except Exception:
            written = []
        newv = {}
        rd = self.regname(i, ops[0].reg) if n and ops[0].type == ARM_OP_REG else None
        def ev_(o): return self.ev_val(i, o, st)
        def put(v):
            if rd:
                newv[rd] = None if v is None else v & M32
        if m in ('mov', 'movs', 'movw') and n == 2 and rd != 'sp':
            put(ev_(ops[1]))
        elif m == 'movt' and n == 2:
            o_ = old.get(rd)
            put(None if o_ is None or ev_(ops[1]) is None else (o_ & 0xFFFF) | (ev_(ops[1]) << 16))
        elif m in ('add', 'adds', 'addw', 'sub', 'subs', 'subw') and n >= 2:
            sgn = -1 if m.startswith('sub') else 1
            if rd == 'sp':
                imm = ops[-1].imm if ops[-1].type == ARM_OP_IMM else 0
                st['sp'] += -imm if sgn == 1 else imm
                return self._fin(newv, written)
            if n == 3:
                x, y = ev_(ops[1]), ev_(ops[2])
            else:
                x, y = old.get(rd), ev_(ops[1])
            if ops[-1].type == ARM_OP_REG and getattr(ops[-1], 'shift', None) and ops[-1].shift.type:
                y = None
            put(None if x is None or y is None else x + sgn * y)
        elif m in ('lsl', 'lsls', 'lsr', 'lsrs', 'and', 'ands', 'orr', 'orrs', 'uxtb', 'uxth', 'sxtb', 'sxth') and n >= 2:
            if m in ('uxtb', 'uxth', 'sxtb', 'sxth'):
                x = ev_(ops[1])
                if x is not None:
                    put({'uxtb': x & 0xFF, 'uxth': x & 0xFFFF}.get(m))
                return self._fin(newv, written)
            x, y = (ev_(ops[1]), ev_(ops[2])) if n == 3 else (old.get(rd), ev_(ops[1]))
            if x is not None and y is not None:
                b = {'lsls': 'lsl', 'lsrs': 'lsr', 'ands': 'and', 'orrs': 'orr'}.get(m, m)
                put({'lsl': (x << y) if y < 32 else 0, 'lsr': x >> y if y < 32 else 0, 'and': x & y, 'orr': x | y}[b])
        elif m in ('ldr', 'ldrh', 'ldrb', 'ldrsh', 'ldrsb', 'ldrd') and ops and ops[1].type == ARM_OP_MEM:
            size = {'ldr': 4, 'ldrh': 2, 'ldrb': 1, 'ldrsh': 2, 'ldrsb': 1, 'ldrd': 4}[m]
            addr, slot = self.mem_addr(i, ops[1], st)
            if slot is not None:
                v = st['s'].get(slot) if m == 'ldr' else None
                put(v)
            elif addr is not None:
                F = self.F
                self.access(f, a, 'R', addr, size, ev)
                if addr in F.pid:
                    put(None)
                elif FB <= addr < FB + len(F.fw):
                    put(F.rd(addr, size) if m in ('ldr', 'ldrh', 'ldrb') else None)
                elif m == 'ldr':
                    v = F.rd32(addr)
                    put(v if ptr_like(v) else None)
                else:
                    put(None)
            else:
                self.stats['ld_unknown_base'] += 1
        elif m in ('str', 'strh', 'strb', 'strd') and n >= 2 and ops[1].type == ARM_OP_MEM:
            size = {'str': 4, 'strh': 2, 'strb': 1, 'strd': 4}[m]
            addr, slot = self.mem_addr(i, ops[1], st)
            if slot is not None:
                st['s'][slot] = self.ev_val(i, ops[0], st) if m == 'str' else None
            elif addr is not None:
                self.access(f, a, 'W', addr, size, ev)
            else:
                self.stats['st_unknown_base'] += 1
        elif m == 'push':
            st['sp'] -= 4 * len(ops)
        elif m == 'pop':
            st['sp'] += 4 * len(ops)
        # writeback bazy (ldr rX,[rN],#k / [rN,#k]!): nieznane
        if getattr(i, 'writeback', False) and ops and ops[-1].type == ARM_OP_MEM or (m in ('ldr', 'str', 'ldrb', 'strb', 'ldrh', 'strh') and getattr(i, 'writeback', False)):
            for o in ops:
                if o.type == ARM_OP_MEM and o.mem.base:
                    b = self.regname(i, o.mem.base)
                    if b not in ('sp', 'pc'):
                        newv[b] = None
        return self._fin(newv, written)

    @staticmethod
    def _fin(newv, written):
        for w in written:
            newv.setdefault(w, None)
        return newv


def run_all(out_dir=None):
    F = FW()
    A = Analyzer(F)
    inst = list(csv.DictReader(open(os.path.join(HERE, '..', '..', 'docs', 'graf_funkcjonalny', 'scheduler_instances_v2.csv'))))
    res = {}
    for r in inst:
        this = int(r['this_runtime'], 16)
        tick = int(r['tick_runtime'], 16)
        ev = A.analyze(tick, (this, None, None, None), 0)
        res[(int(r['idx']), this, tick)] = ev
    return F, A, inst, res


def export(F, A, inst, res, out):
    """CSV: (klasa -> PID, R/W, miejsca) oraz (PID -> czytajacy/piszacy). Klasa = vptr; suma po instancjach."""
    cls = {}
    for r in inst:
        cls.setdefault(r['vptr_runtime'], []).append(r)
    rows = []
    pidmap = collections.defaultdict(lambda: {'R': set(), 'W': set()})
    for vp, lst in cls.items():
        acc = collections.defaultdict(set)
        for r in lst:
            ev = res[(int(r['idx']), int(r['this_runtime'], 16), int(r['tick_runtime'], 16))]
            for e in ev:
                if e[0] in ('R', 'W'):
                    acc[(e[1], e[0])].add((e[2], e[3]))
        for (k, rw), sites in sorted(acc.items()):
            nm = F.pidinfo.get(k, ('?',))[0]
            rows.append([vp, lst[0]['tick_runtime'], len(lst), lst[0]['known_role'], k, nm, rw, len(sites),
                         ';'.join('0x%08X' % p for p, _ in sorted(sites)[:6])])
            pidmap[k][rw].add(vp)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'pid_rw_by_class_v2.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow('vptr_runtime,tick_runtime,instances,known_role,pid,pid_name,access,sites,first_sites_pc_runtime'.split(','))
        w.writerows(rows)
    with open(os.path.join(out, 'pid_readers_writers_v2.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow('pid,pid_name,writer_classes,reader_classes,status'.split(','))
        for k, (nm, *_r) in sorted(F.pidinfo.items()):
            d = pidmap.get(k)
            if d:
                st = 'WRITER+READER' if d['W'] and d['R'] else ('WRITER_ONLY' if d['W'] else 'READER_ONLY')
            else:
                st = 'NIE_WYSTEPUJE_W_TICKACH'
            w.writerow([k, nm, ';'.join(sorted(d['W'])) if d else '', ';'.join(sorted(d['R'])) if d else '', st])
    c = collections.Counter()
    for k in F.pidinfo:
        d = pidmap.get(k)
        c['WRITER+READER' if d and d['W'] and d['R'] else 'WRITER_ONLY' if d and d['W'] else 'READER_ONLY' if d else 'BRAK'] += 1
    return c


if __name__ == '__main__':
    F, A, inst, res = run_all()
    print('instancje:', len(res), 'statystyki:', dict(A.stats))
    out = os.path.join(HERE, '..', '..', 'docs', 'graf_funkcjonalny')
    if '--out' in sys.argv:
        out = sys.argv[sys.argv.index('--out') + 1]
    print('PID wg statusu:', dict(export(F, A, inst, res, out)))
