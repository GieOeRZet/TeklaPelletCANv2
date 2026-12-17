#!/usr/bin/env python3
"""G02: uzycie PID w CALEJ binarce (nie tylko w tickach schedulera): kazda funkcja z katalogu jako korzen (this nieznany, analiza w dol do 2 poziomow);
rejestrujemy dostepy do pamieci parametrow rozwiazane po adresie bezwzglednym (literal/stala), wraz z funkcja i podsystemem z functions.json.
Wynik: docs/graf_funkcjonalny/pid_usage_all_v2.csv (pid, nazwa, czytajace/piszace funkcje, podsystemy, w tickach?). Dostep przez wskaznik this (pola obiektow) wymaga znanego this - to zapewnia analiza z doc 18."""
import csv, collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fwgraph as g
F = g.FW(); A = g.Analyzer(F)
fj = {int(f['addr'], 16): f for f in json.load(open(os.path.join(g.ARCH, 'binarka_pelna', 'functions.json')))['functions']}
saved = g.MAXDEPTH; g.MAXDEPTH = 2
use = collections.defaultdict(lambda: {'R': set(), 'W': set()})
for f in sorted(fj):
    A.memo.clear(); A.busy.clear()
    for e in A.analyze(f, (None, None, None, None), 0):
        if e[0] in ('R', 'W'): use[e[1]][e[0]].add(e[3])
g.MAXDEPTH = saved
G = os.path.join(g.HERE, '..', '..', 'docs', 'graf_funkcjonalny')
ticks = {r['pid']: r['status'] for r in csv.DictReader(open(os.path.join(G, 'pid_readers_writers_v2.csv')))}
sub = lambda a: fj.get(a, {}).get('subsystem', '')
cnt = collections.Counter()
with open(os.path.join(G, 'pid_usage_all_v2.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow('pid,name,tick_status,static_readers,static_writers,subsystems,n_functions'.split(','))
    for k, (nm, *_r) in sorted(F.pidinfo.items()):
        u = use.get(k, {'R': set(), 'W': set()}); fs = u['R'] | u['W']
        st = ticks.get(k, 'NIE_WYSTEPUJE_W_TICKACH')
        any_ = bool(fs) or st != 'NIE_WYSTEPUJE_W_TICKACH'
        cnt['uzyty' if any_ else 'nieuzyty_w_analizie'] += 1
        w.writerow([k, nm, st, ' '.join('0x%08X' % a for a in sorted(u['R']))[:200], ' '.join('0x%08X' % a for a in sorted(u['W']))[:200],
                    ';'.join(sorted({sub(a) for a in fs if sub(a)})), len(fs)])
print(dict(cnt), '| PID bez zdarzen w ticku, ale z dostepem statycznym:', sum(1 for k in F.pidinfo if k in use and ticks.get(k) == 'NIE_WYSTEPUJE_W_TICKACH'))
