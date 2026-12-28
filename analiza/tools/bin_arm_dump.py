#!/usr/bin/env python3
"""Dezasembler Thumb-2 (capstone) z rozwiazaniem literalow i nazwami parametrow (PID).

Uzycie:
  python3 -I bin_arm_dump.py <od> <do> [sciezka_do_bin] [--project] [--this rN=0xADRES ...]

Adresy: domyslnie RUNTIME (adres w urzadzeniu = offset w pliku + 0x08010000; tak jak wektory,
literaly i wskazniki w obrazie). --project: adresy <od>/<do> i wydruk w starej bazie 0x08000000
(= runtime - 0x10000; tak sa podane m.in. adresy w RE_ALARMY_WARUNKI_2026-12-14.md).
--this rN=0xADRES: rejestr rN wskazuje na poczatku zakresu obiekt pod 0xADRES (np. r0=0x20020C4C
dla obiektu palnika). Narzedzie sledzi go liniowo przez mov/add/ldr-literal i nazywa pola, ktore
sa parametrami (mapa adres RAM -> PID z runtime_param_table_655.csv).
Adnotacje pol (znak ~) sa heurystyczne: sledzenie jest liniowe, nie uwzglednia skokow; sprawdzac recznie.
Domyslny plik: ../FW2213TK_kopia.bin obok katalogu tools. NIE nazywac pliku dis.py (koliduje z modulem standardowym).
Wymaga: pip install capstone"""
import csv
import os
import struct
import sys

from capstone import CS_ARCH_ARM, CS_MODE_MCLASS, CS_MODE_THUMB, Cs
from capstone.arm import ARM_OP_IMM, ARM_OP_MEM, ARM_OP_REG

RT_BASE = 0x08010000
HERE = os.path.dirname(os.path.abspath(__file__))
PARAMS = os.path.join(HERE, '..', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data', 'runtime_param_table_655.csv')
# Funkcje nazwane w naszym RE (adresy runtime; RE_ALARMY_WARUNKI_2026-12-14.md podaje je w bazie projektu, -0x10000)
KNOWN = {0x08025198: 'alarm_raise(kod)', 0x08025104: 'alarm_clear(kod)', 0x0802516C: 'alarm_aktywny?(kod)',
         0x08025134: 'alarm_niepotwierdzony?(kod)'}
CALLER_SAVED = ('r0', 'r1', 'r2', 'r3', 'r12', 'lr')


def load_params():
    m = {}
    try:
        for r in csv.DictReader(open(PARAMS)):
            if r['storage'].startswith('0x2'):
                m[int(r['storage'], 16)] = '%s %s %s' % (r['key'], r['type_name'], r['name'])
    except OSError:
        pass
    return m


def ascii_at(data, off):
    s = bytearray()
    while 0 <= off < len(data) and 32 <= data[off] < 127 and len(s) < 48:
        s.append(data[off]); off += 1
    return s.decode() if len(s) >= 4 and (off >= len(data) or data[off] == 0) else None


def main():
    argv = [a for a in sys.argv[1:]]
    if len(argv) < 2:
        sys.exit(__doc__)
    project = '--project' in argv
    regs = {}
    rest = []
    i = 0
    while i < len(argv):
        if argv[i] == '--project':
            pass
        elif argv[i] == '--this':
            r, a = argv[i + 1].split('='); regs[r.lower()] = int(a, 0); i += 1
        else:
            rest.append(argv[i])
        i += 1
    shift = 0x10000 if project else 0
    lo, hi = int(rest[0], 0) + shift, int(rest[1], 0) + shift
    path = rest[2] if len(rest) > 2 else os.path.join(HERE, '..', 'FW2213TK_kopia.bin')
    data = open(path, 'rb').read()
    params = load_params()
    origin = dict(regs)   # baza obiektu dla etykiety BO+off
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
    md.detail = True
    md.skipdata = True

    def name_addr(a):
        if a in params:
            return params[a]
        for r0, b in origin.items():
            if 0 <= a - b < 0x800:
                return '%s+0x%x' % ('this' if len(origin) == 1 else r0, a - b)
        return None

    last_cmp = {}   # rejestr -> stala z ostatniego cmp (granica tabeli tbb/tbh)
    stable = None   # stan rejestrow w chwili tbb/tbh: kazdy cel tabeli zaczyna od niego
    addr = lo
    while addr < hi:
        restart = None
        # dezasemblacja strumieniowa (capstone pamieta blok IT miedzy instrukcjami); przerywana tylko za tabela tbb/tbh
        for ins in md.disasm(data[addr - RT_BASE:hi - RT_BASE], addr):
            # tablica skokow po tbb/tbh: bajty/polslowa offsetow za instrukcja (cel = adres_tbb + 4 + 2*wpis)
            if ins.mnemonic in ('tbb', 'tbh') and ins.id:
                idx = ins.reg_name(ins.operands[0].mem.index)
                n = last_cmp.get(idx)
                print('%08x  %-8s %s%s' % (ins.address - shift, ins.mnemonic, ins.op_str, '   ; tabela %d wpisow' % (n + 1) if n is not None else '   ; granica tabeli nieznana'))
                if n is not None:
                    w = 1 if ins.mnemonic == 'tbb' else 2
                    tab = ins.address + 4
                    for k in range(n + 1):
                        o = tab - RT_BASE + k * w
                        e = data[o] if w == 1 else struct.unpack_from('<H', data, o)[0]
                        print('          %s[%d] -> %08x' % (ins.mnemonic, k, tab + 2 * e - shift))
                    restart = tab + (n + 1) * w
                    stable = dict(regs)
                    restart += restart & 1
                if restart:
                    break  # rejestry bez zmian: wszystkie cele tabeli startuja z tego samego stanu
                continue
            notes = []
            mn, ops = ins.mnemonic, (ins.operands if ins.id else [])
            if mn in ('cmp', 'cmp.w') and len(ops) == 2 and ops[0].type == ARM_OP_REG and ops[1].type == ARM_OP_IMM:
                last_cmp[ins.reg_name(ops[0].reg)] = ops[1].imm
            written = []
            if ins.id:
                try:
                    written = [ins.reg_name(r) for r in ins.regs_access()[1]]
                except Exception:
                    written = []
            new = {}
            # literal pc-relative
            if mn.startswith('ldr') and len(ops) == 2 and ops[1].type == ARM_OP_MEM and ins.reg_name(ops[1].mem.base) == 'pc':
                la = ((ins.address + 4) & ~3) + ops[1].mem.disp
                if 0 <= la - RT_BASE <= len(data) - 4:
                    v = struct.unpack_from('<I', data, la - RT_BASE)[0]
                    t = '=0x%x' % v
                    if v in params:
                        t += ' [%s]' % params[v]
                    elif RT_BASE <= v < RT_BASE + len(data):
                        s = ascii_at(data, v - RT_BASE)
                        if s:
                            t += ' "%s"' % s
                        elif (v & ~1) in KNOWN:
                            t += ' <%s>' % KNOWN[v & ~1]
                    notes.append(t)
                    new[ins.reg_name(ops[0].reg)] = v
            # sledzenie rejestrow: mov rd, rs / add rd, rs, #imm / add rd, #imm
            elif mn in ('mov', 'movs', 'mov.w') and len(ops) == 2 and ops[1].type == ARM_OP_REG:
                s = ins.reg_name(ops[1].reg)
                if s in regs:
                    new[ins.reg_name(ops[0].reg)] = regs[s]
            elif mn in ('mov', 'movs', 'mov.w', 'movw') and len(ops) == 2 and ops[1].type == ARM_OP_IMM:
                new[ins.reg_name(ops[0].reg)] = ops[1].imm          # stala (np. offset pola liczony przez rejestr)
            elif mn in ('add', 'adds', 'add.w', 'addw') and ops and ops[-1].type == ARM_OP_IMM:
                d = ins.reg_name(ops[0].reg)
                s = ins.reg_name(ops[1].reg) if len(ops) == 3 else d
                if s in regs:
                    new[d] = regs[s] + ops[-1].imm
            elif mn in ('add', 'adds', 'add.w') and ops and all(o.type == ARM_OP_REG for o in ops) and len(ops) in (2, 3):
                d = ins.reg_name(ops[0].reg)
                a, b = (d, ins.reg_name(ops[1].reg)) if len(ops) == 2 else (ins.reg_name(ops[1].reg), ins.reg_name(ops[2].reg))
                if a in regs and b in regs:
                    new[d] = regs[a] + regs[b]
            # dostep do pamieci przez sledzony rejestr
            for op in ops:
                if op.type == ARM_OP_MEM and not op.mem.index:
                    b = ins.reg_name(op.mem.base)
                    if b in regs:
                        n = name_addr(regs[b] + op.mem.disp)
                        if n:
                            notes.append('~' + n)
            if mn in ('bl', 'blx') and ops and ops[0].type == ARM_OP_IMM:
                tgt = ops[0].imm & ~1
                if tgt in KNOWN:
                    notes.append('<%s>' % KNOWN[tgt])
                for r in CALLER_SAVED:
                    regs.pop(r, None)
            for r in written:
                regs.pop(r, None)
            regs.update(new)
            print('%08x  %-8s %s%s' % (ins.address - shift, mn, ins.op_str, ('   ; ' + '  '.join(notes)) if notes else ''))
            # koniec bloku bez powrotu do nastepnej instrukcji: kolejny kod to inny cel tabeli -> stan z chwili tbb
            if stable is not None and (mn in ('b', 'b.w', 'bx') or (mn.startswith('pop') and 'pc' in ins.op_str)):
                regs.clear()
                regs.update(stable)
        if restart is None:
            break
        addr = restart


if __name__ == '__main__':
    main()
