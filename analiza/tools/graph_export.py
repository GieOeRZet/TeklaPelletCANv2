#!/usr/bin/env python3
"""Eksport grafu funkcjonalnego z JEDNEGO zrodla prawdy (functional_graph_v2.json + CSV wyliczone z binarki):
  * functional_graph_v2_full.mmd - pelny diagram Mermaid (wszystkie wezly i krawedzie, klasy wg confidence)
  * STATUS.md - liczby i rejestr luk (generowane; w razie rozbieznosci z innymi raportami obowiazuje STATUS.md)
Uzycie: python3 -I graph_export.py          (zapis)   |   python3 -I graph_export.py --check   (CI: pliki aktualne?)"""
import csv, collections, json, os, re, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'graf_funkcjonalny')
d = json.load(open(os.path.join(G, 'functional_graph_v2.json')))
rd = lambda n: list(csv.DictReader(open(os.path.join(G, n))))

def mmd():
    ly = collections.OrderedDict()
    for n in d['nodes']:
        ly.setdefault(n.get('layer') or 'inne', []).append(n)
    L = ['%% GENEROWANE przez analiza/tools/graph_export.py z functional_graph_v2.json - nie edytowac recznie',
         'flowchart LR']
    esc = lambda s: re.sub(r'["\[\]{}|<>]', ' ', str(s))[:70]
    for layer, ns in ly.items():
        L.append('  subgraph L_%s["%s"]' % (re.sub(r'\W', '_', layer), layer))
        for n in ns:
            L.append('    %s["%s"]' % (n['id'], esc(n.get('label') or n['id'])))
        L.append('  end')
    for e in d['edges']:
        c = e['confidence']
        arrow = '-.->' if c in ('OPEN', 'INFERENCE') else ('==>' if c == 'MEASURED' else '-->')
        L.append('  %s %s|%s %s| %s' % (e['from'], arrow, esc(e['relation']), c[0], e['to']))
    L.append('  classDef open stroke-dasharray: 5 5')
    return '\n'.join(L) + '\n'

EDGE_FIELDS = ['from', 'to', 'relation', 'confidence', 'validation', 'firmware_address', 'ram', 'pid', 'can', 'condition', 'evidence', 'notes']
def edges_csv():
    import io
    b = io.StringIO(newline='')
    w = csv.writer(b); w.writerow(EDGE_FIELDS)
    for e in d['edges']:
        w.writerow(['' if e.get(f) is None else str(e.get(f, '')) for f in EDGE_FIELDS])
    return b.getvalue()

def status():
    ec = collections.Counter(e['confidence'] for e in d['edges'])
    vc = collections.Counter(e['validation'] for e in d['edges'])
    gr = d['gap_register']
    gs = collections.Counter(g['status'] for g in gr)
    roles = collections.Counter(r['role_evidence'] for r in rd('scheduler_class_roles_v2.csv'))
    inst = rd('scheduler_instances_v2.csv'); cls = rd('scheduler_classes_v2.csv')
    pw = collections.Counter(r['status'] for r in rd('pid_readers_writers_v2.csv'))
    ch = rd('output_channels_v2.csv')
    ab = collections.Counter(x.get('address_base') for k in ('nodes', 'edges') for x in d[k] if x.get('firmware_address'))
    docs = sorted(f for f in os.listdir(G) if re.match(r'\d\d_.*\.md$', f))
    o = ['# STATUS grafu funkcjonalnego FW2213TK (GENEROWANY - nie edytowac)', '',
         'Generuje `analiza/tools/graph_export.py` z `functional_graph_v2.json` i CSV. W razie rozbieznosci z innymi raportami **obowiazuje ten plik** (raporty 02-22 sa zapisem historycznym z daty w nazwie).', '',
         '## Model', '- wezly: %d, krawedzie: %d' % (len(d['nodes']), len(d['edges'])),
         '- krawedzie wg confidence: ' + ', '.join('%s=%d' % kv for kv in sorted(ec.items())),
         '- krawedzie wg validation: ' + ', '.join('%s=%d' % kv for kv in sorted(vc.items())),
         '- adresy firmware wg bazy: ' + ', '.join('%s=%d' % kv for kv in sorted(ab.items())), '',
         '## Scheduler (MEASURED, migawka emulatora)', '- instancje: %d, klasy: %d' % (len(inst), len(cls)),
         '- role klas: ' + ', '.join('%s=%d' % kv for kv in sorted(roles.items())), '',
         '## Mapa PID (STATIC, fwgraph.py)', '- PID wg statusu: ' + ', '.join('%s=%d' % kv for kv in sorted(pw.items())),
         '', '## Wyjscia', '- kanaly: %d (cyfrowe %d, analogowe %d)' % (len(ch), sum(1 for c in ch if c['kind'] == 'D'), sum(1 for c in ch if c['kind'] == 'A')), '',
         '## Rejestr luk (%d): ' % len(gr) + ', '.join('%s=%d' % kv for kv in sorted(gs.items())), '',
         '| ID | status | skrot | dokumenty |', '|---|---|---|---|']
    for g in gr:
        o.append('| %s | %s | %s | %s |' % (g['id'], g['status'], re.sub(r'\s+', ' ', g['summary'])[:150].replace('|', '/'), ', '.join(g['docs'])))
    o += ['', '## Dokumenty numerowane: %d (%s .. %s)' % (len(docs), docs[0][:2], docs[-1][:2])]
    return '\n'.join(o) + '\n'

def readme():
    t = open(os.path.join(G, 'README.md'), newline='').read()
    ec = collections.Counter(e['confidence'] for e in d['edges']); vc = collections.Counter(e['validation'] for e in d['edges'])
    order = lambda c, keys: ', '.join('%d %s' % (c[k], k) for k in keys if c[k])
    t = re.sub(r'- \*\*\d+ węzłów, \d+ relacji\.\*\*', '- **%d węzłów, %d relacji.**' % (len(d['nodes']), len(d['edges'])), t)
    t = re.sub(r'- Confidence: \*\*.*?\*\*\.', '- Confidence: **%s**.' % order(ec, ['STRONG', 'MEASURED', 'INFERENCE', 'OPEN']), t)
    t = re.sub(r'- Validation: \*\*.*?\*\*\.', '- Validation: **%s**.' % order(vc, ['STATIC', 'EMULATED', 'REAL_DEVICE']), t)
    return t

out = {'functional_graph_v2_full.mmd': mmd(), 'STATUS.md': status(), 'edges_v2.csv': edges_csv(), 'README.md': readme()}
if '--check' in sys.argv:
    bad = [n for n, t in out.items() if not os.path.exists(os.path.join(G, n)) or open(os.path.join(G, n), newline='').read() != t]
    print('NIEAKTUALNE:' if bad else 'OK: pliki wygenerowane sa aktualne', *bad)
    sys.exit(1 if bad else 0)
for n, t in out.items():
    open(os.path.join(G, n), 'w', newline='').write(t)
print('zapisano', *out)
