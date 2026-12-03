#!/usr/bin/env python3
"""DEV: porownanie DOM karty (coverage.js) z inwentarzem widgetow RE (www/layout.json + parent z widgets_inv_*): jest / brak / rozbiezny.
Uzycie: python3 coverage.py <katalog_z_coverage.js> [--md plik.md]. Nic nie zgaduje: wynik to mechaniczne porownanie bitmap (id + polozenie +-2 px) i tekstow (polozenie).
Werdykty: JEST | JEST(warunkowo: widoczny w scenariuszu 'warunki') | BRAK | ROZBIEZNY (karta rysuje cos, czego oryginal nie rysuje: osierocony widget lub ukryty w stanie zerowym) | OK(nie rysowany: osierocony) | LUKA(warunkowy, karta nie rysuje)."""
import json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
WWW = os.path.join(ROOT, 'custom_components', 'teklapelletcanv2', 'www')
D = os.path.join(ROOT, 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data')
cov = sys.argv[1]; L = json.load(open(os.path.join(WWW, 'layout.json'))); R = json.load(open(os.path.join(WWW, 'rules.json')))['screens']
INV = {}
ROOT_OF = {}
for f, key in (('widgets_inv_pass61_L0.json', 'L0'), ('widgets_inv_pass65_cascade_fuelstore_L0.json', 'CF'), ('widgets_inv_pass65_home_L0.json', 'HM')):
    for n in json.load(open(os.path.join(D, f), encoding='utf-8')): INV[(key, n['node'])] = {w['this']: w for w in n['widgets']}; ROOT_OF[(key, n['node'])] = n['widgets'][0]['this'] if n['widgets'] else None
NODE = {'KOCIOL': ('L0', '0_screen'), 'PALNIK': ('L0', '1_screen'), 'OGRZEWANIE1': ('L0', '2_screen'), 'OGRZEWANIE2': ('L0', '3_screen'), 'OGRZEWANIE3': ('L0', '4_screen'), 'OGRZEWANIE4': ('L0', '5_screen'), 'CWU': ('L0', '6_screen'), 'SOLARY': ('L0', '7_screen'), 'BUFOR': ('L0', '8_screen'), 'HOME': ('HM', 'home'), 'KASKADA': ('CF', '9_screen'), 'MAGAZYN': ('CF', '10_screen')}
def load(k, t):
    p = os.path.join(cov, 'dom_%s_%s.json' % (k, t)); return json.load(open(p)) if os.path.exists(p) else {'imgs': [], 'texts': []}
def has_img(dom, it):   # dokladnie (bm + polozenie +-2 px) albo tylko polozenie i rozmiar (animacje/stany podmieniaja bitmape w tym samym miejscu)
    for i in dom['imgs']:
        if abs(i['x'] - it['x']) <= 2 and abs(i['y'] - it['y']) <= 2 and i['bm'] == str(it['bm']): return 'exact'
    for i in dom['imgs']:
        if abs(i['x'] - it['x']) <= 3 and abs(i['y'] - it['y']) <= 3 and abs(i['w'] - it['w']) <= 3 and abs(i['h'] - it['h']) <= 3: return 'pos'
    return None
def has_txt(dom, it):   # kotwica tekstu wg wyrownania z layout.json (0 lewo / 1 srodek / 2 prawo) kontra szkielet glifow w DOM (Range), oba z tolerancja 5 px
    al = L['texts'].get(str(it.get('tid')), {}).get('align', 0); ax = it['x'] + (0 if al == 0 else it['w'] / 2 if al == 1 else it['w'])
    return any(abs((t['gx'] + (0 if al == 0 else t['gw'] / 2 if al == 1 else t['gw'])) - ax) <= 5 and it['y'] - 6 <= t['gy'] <= it['y'] + it['h'] for t in dom['texts'])
rows = {}; summ = {}
for key in ['HOME', 'KOCIOL', 'PALNIK', 'OGRZEWANIE1', 'OGRZEWANIE2', 'OGRZEWANIE3', 'OGRZEWANIE4', 'CWU', 'SOLARY', 'BUFOR', 'KASKADA', 'MAGAZYN']:
    z, w = load(key, 'zero'), load(key, 'warunki'); inv = INV.get(NODE.get(key), {}); out = []; used_i, used_t = set(), set()
    for it in L['screens'][key]:
        iw = inv.get(it['id']); evis = it['vis']; q = iw; top = iw
        for _ in range(12):   # efektywna widocznosc domyslna: wszyscy przodkowie w inwentarzu musza byc vis=1; najwyzszy przodek != korzen ekranu = widget niepodpiety do drzewa (osierocony)
            q = inv.get(q['parent']) if q else None
            if q is None: break
            top = q
            if q['vis'] != 1: evis = 0
        iw = inv.get(it['id']); orphan = bool(iw) and iw['role'] in ('text', 'image') and (iw['parent'] == '0x0' or (top is not None and top['this'] != ROOT_OF[NODE[key]]))
        if it['w'] <= 0 or it['h'] <= 0 or it['x'] > 480 or it['y'] > 272: continue
        fn = has_img if it['k'] == 'img' else has_txt; inz, inw = fn(z, it), fn(w, it)
        ruled = it['id'] in R.get(key, {}).get('w', {})
        if orphan: v = 'ROZBIEZNY' if (inz or inw) else 'OK(nie rysowany: osierocony)'
        elif evis == 1: v = ('JEST' if inz == 'exact' or inz is True else 'JEST(bm inna: animacja/stan)') if inz else ('JEST(warunkowo)' if inw else 'BRAK')
        else: v = 'ROZBIEZNY' if inz else ('JEST(warunkowo)' if inw else ('LUKA(warunkowy)' if True else ''))
        out.append((it['id'], it['k'], it['x'], it['y'], it.get('bm', it.get('tid')), evis, 'tak' if orphan else '', 'tak' if ruled else '', v))
    rows[key] = out
    c = {}
    for r in out: c[r[-1].split('(')[0]] = c.get(r[-1].split('(')[0], 0) + 1
    summ[key] = c
if '--md' in sys.argv:
    with open(sys.argv[sys.argv.index('--md') + 1], 'w', encoding='utf-8') as f:
        for key, out in rows.items():
            f.write('\n### %s (%s)\n\n| widget | rodz. | x,y | bm/tid | vis wg inwentarza | osierocony | regula | werdykt |\n|---|---|---|---|---|---|---|---|\n' % (key, ', '.join('%s=%d' % kv for kv in summ[key].items())))
            for r in out:
                if r[-1].startswith('JEST') and r[-1] == 'JEST' and r[1] == 'img' and r[2] == 0 and r[3] in (0, 226): continue
                f.write('| %s | %s | %d,%d | %s | %s | %s | %s | %s |\n' % r)
else:
    for k, c in summ.items(): print(k, c)
    for key, out in rows.items():
        for r in out:
            if r[-1] in ('BRAK', 'ROZBIEZNY') or r[-1].startswith('LUKA'): print(key, r)
