#!/usr/bin/env python3
"""Generuje layout.json dla karty HA (classic) z inwentarzy widgetow oryginalnego panelu (analiza/…/data) + bitmapy panelu -> www/bm/.
Zrodla (MEASURED w emulatorze firmware FW2213TK): widgets_inv_pass61_L0.json (ekrany i listy nastaw), widgets_inv_pass65_home_L0.json (HOME z nakladkami),
typedtext_database.csv (font/wyrownanie tekstow), bitmaps/png (bitmapy). Pozycje bezwzgledne liczone przez lancuch rodzicow; widocznosc efektywna = wszyscy przodkowie widoczni."""
import json, csv, os, shutil, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(ROOT, 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data')
WWW = os.path.join(ROOT, 'custom_components', 'pelletcan', 'www')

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
    """Podzial na 'ekran' i 'dialog' wg RODZICOW (nie wg kolejnosci): dialog = potomek kontenera-hosta okien (widget 480x272 / 470x280 / 1000x1000 podpiety do korzenia lub '0x0', poza tlem 0x20016080).
    Widgety ekranu ze znacznikiem 'g' (id rodzica-kontenera) maja widocznosc zalezna od kontenera (reguly: www/rules.json)."""
    items, used, dlg = [], set(), []
    by = {w['this']: w for w in ws}; root = ws[0]['this']
    hosts = {w['this'] for w in ws if w['this'] != root and w['this'] != '0x20016080' and w['role'] == 'other' and w['w'] >= 400 and w['h'] >= 250 and w['parent'] in (root, '0x0') and w['ax'] > -100}
    def in_host(w):
        p, n = w, 0
        while p is not None and n < 40:
            if p['this'] in hosts: return True
            p = by.get(p['parent']); n += 1
        return False
    for w, x, y, vis in absolute(ws):
        if w.get('bitmap_id') is None and w.get('text_id') is None: continue
        if not (-1 < x < 480 and -1 < y < 272): continue
        it = {'id': w['this'], 'x': x, 'y': y, 'w': w['w'], 'h': w['h'], 'vis': 1 if vis else 0}
        par = by.get(w['parent'])
        if par is not None and par['this'] not in (root, '0x20016080') and par['this'] not in hosts: it['g'] = par['this']
        if w.get('bitmap_id') is not None: it['k'] = 'img'; it['bm'] = w['bitmap_id']; used.add(w['bitmap_id'])
        else: it['k'] = 'txt'; it['tid'] = w['text_id']
        (dlg if in_host(w) else items).append(it)
    return (items, dlg), used

L = json.load(open(os.path.join(D, 'widgets_inv_pass61_L0.json'))); H = json.load(open(os.path.join(D, 'widgets_inv_pass65_home_L0.json')))[0]['widgets']
CF = json.load(open(os.path.join(D, 'widgets_inv_pass65_cascade_fuelstore_L0.json')))   # prawdziwe ekrany Kaskada (9_screen) i Magazyn paliwa (10_screen); w pass61 wezly 9/10/11 to Historia alarmow / Info / Konfiguracja
names = {'0_screen': 'KOCIOL', '1_screen': 'PALNIK', '2_screen': 'OGRZEWANIE1', '3_screen': 'OGRZEWANIE2', '4_screen': 'OGRZEWANIE3', '5_screen': 'OGRZEWANIE4', '6_screen': 'CWU', '7_screen': 'SOLARY', '8_screen': 'BUFOR', '9_screen': 'ALARMY', '10_screen': 'INFO', '11_screen': 'KONFIGURACJA'}
layout = {'texts': texts, 'font_px': [12, 20, 26, 36, 64, 92], 'screens': {}, 'dialogs': {}}; allbm = set()
for src, nm in ((L, names), (CF, {'9_screen': 'KASKADA', '10_screen': 'MAGAZYN'})):
    for n in src:
        if n['node'] in nm:
            (it, dl), u = screen(n['widgets']); layout['screens'][nm[n['node']]] = it; layout['dialogs'][nm[n['node']]] = dl; allbm |= u
(it, dl), u = screen(H); layout['screens']['HOME'] = it; layout['dialogs']['HOME'] = dl; allbm |= u
# RE 2026-12-08 (ui_model/model_uzupelnienia_re.json: info): INFO - linie 2 i 3 maja w inwentarzu szerokosc 148/125 i wyrownanie do prawej z tabeli TypedText 492, a panel rysuje je od x=40 w lewo
# (zrzuty info_L1_*.png): pola widgetu 'w' (szerokosc) i 'al' (nadpisanie wyrownania: 0 = lewo) - stare karty ich nie znaja i je ignoruja. Linia 3 (videRoom PIN) ma 'skip': 1 (decyzja produktu).
# Widget daty serwisu (tid 84, 40,232) nie wystepuje w inwentarzu (domyslnie niewidoczny) - dopisany jako 'info_service' (vis 0; regula widocznosci: rules.json INFO).
URE = json.load(open(os.path.join(D, 'ui_model', 'model_uzupelnienia_re.json'), encoding='utf-8'))
_info = {it['id']: it for it in layout['screens']['INFO']}
for ln in URE['info']['lines']:
    if ln['widget'] == 'info_service':
        layout['screens']['INFO'].append({'id': 'info_service', 'x': ln['xy'][0], 'y': ln['xy'][1], 'w': 300, 'h': 25, 'vis': 0, 'k': 'txt', 'tid': ln['tid']})
    elif ln['id'] in ('model', 'pin'):
        it = _info[ln['widget']]; it['w'] = 440; it['al'] = 0
        if ln.get('skip'): it['skip'] = 1
os.makedirs(os.path.join(WWW, 'bm'), exist_ok=True)
src = os.path.join(D, 'bitmaps', 'png')
for fn in sorted(os.listdir(src)):   # komplet 188 bitmap panelu (id = numer pliku)
    if fn.endswith('.png'): shutil.copy(os.path.join(src, fn), os.path.join(WWW, 'bm', '%d.png' % int(fn[:-4])))
json.dump(layout, open(os.path.join(WWW, 'layout.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('ekrany:', {k: (len(v), len(layout['dialogs'][k])) for k, v in layout['screens'].items()}, 'bitmapy:', len(allbm))
