#!/usr/bin/env python3
"""Generuje layout.json dla karty HA (classic) z inwentarzy widgetow oryginalnego panelu (analiza/…/data) + bitmapy panelu -> www/bm/.
Zrodla (MEASURED w emulatorze firmware FW2213TK): widgets_inv_pass61_L0.json (ekrany i listy nastaw), widgets_inv_pass65_home_L0.json (HOME z nakladkami),
typedtext_database.csv (font/wyrownanie tekstow), bitmaps/png (bitmapy). Pozycje bezwzgledne liczone przez lancuch rodzicow; widocznosc efektywna = wszyscy przodkowie widoczni."""
import json, csv, os, shutil, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(ROOT, 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data')
WWW = os.path.join(ROOT, 'custom_components', 'teklapelletcanv2', 'www')

def absolute(ws):
    by = {w['this']: w for w in ws}; out = []
    for w in ws:
        x, y, vis, p, n = w['x'], w['y'], w.get('vis') == 1, by.get(w['parent']), 0
        while p is not None and n < 40:
            x += p['x']; y += p['y']; vis = vis and p.get('vis') in (1, 99); p = by.get(p['parent']); n += 1
        out.append((w, x, y, vis))
    return out

texts = {}
with open(os.path.join(D, 'typedtext_database.csv'), encoding='utf-8') as f:
    for r in csv.DictReader(f):
        texts[int(r['typedtext_id_relative'])] = {'font': int(r['font_index']), 'align': int(r['align(0=left,1=center,2=right)']), 'pl': r['pl_text']}

def screen(ws, hidden=False):
    items, used, dlg = [], set(), []
    cut = False
    for w, x, y, vis in absolute(ws):
        if w.get('bitmap_id') == 112 and (x, y) == (20, 25): cut = True      # od powloki okna (bitmapy 112/114/113) zaczynaja sie widgety okien, nie ekranu
        if w.get('bitmap_id') is None and w.get('text_id') is None: continue
        if not (-1 < x < 480 and -1 < y < 272): continue
        it = {'id': w['this'], 'x': x, 'y': y, 'w': w['w'], 'h': w['h'], 'vis': 1 if vis else 0}
        if w.get('bitmap_id') is not None: it['k'] = 'img'; it['bm'] = w['bitmap_id']; used.add(w['bitmap_id'])
        else: it['k'] = 'txt'; it['tid'] = w['text_id']
        (dlg if cut else items).append(it)
    return (items, dlg), used

L = json.load(open(os.path.join(D, 'widgets_inv_pass61_L0.json'))); H = json.load(open(os.path.join(D, 'widgets_inv_pass65_home_L0.json')))[0]['widgets']
names = {'0_screen': 'KOCIOL', '1_screen': 'PALNIK', '2_screen': 'OGRZEWANIE1', '3_screen': 'OGRZEWANIE2', '4_screen': 'OGRZEWANIE3', '5_screen': 'OGRZEWANIE4', '6_screen': 'CWU', '7_screen': 'SOLARY', '8_screen': 'BUFOR', '9_screen': 'KASKADA', '10_screen': 'MAGAZYN', '11_screen': 'ALARMY'}
layout = {'texts': texts, 'font_px': [12, 20, 26, 36, 64, 92], 'screens': {}, 'dialogs': {}}; allbm = set()
for n in L:
    if n['node'] in names:
        (it, dl), u = screen(n['widgets']); layout['screens'][names[n['node']]] = it; layout['dialogs'][names[n['node']]] = dl; allbm |= u
(it, dl), u = screen(H); layout['screens']['HOME'] = it; layout['dialogs']['HOME'] = dl; allbm |= u
for t in texts.values(): pass
os.makedirs(os.path.join(WWW, 'bm'), exist_ok=True)
src = os.path.join(D, 'bitmaps', 'png')
for fn in sorted(os.listdir(src)):   # komplet 188 bitmap panelu (id = numer pliku)
    if fn.endswith('.png'): shutil.copy(os.path.join(src, fn), os.path.join(WWW, 'bm', '%d.png' % int(fn[:-4])))
json.dump(layout, open(os.path.join(WWW, 'layout.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('ekrany:', {k: (len(v), len(layout['dialogs'][k])) for k, v in layout['screens'].items()}, 'bitmapy:', len(allbm))
