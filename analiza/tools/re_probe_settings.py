"""re_probe_settings.py STATEDIR ROW OUT.json [0xPID=wart ...] [--lvl N]   (RE uzupelnienia 2026-12-08, tylko emulator)
Wchodzi w ekran ROW (punkt kontrolny jak w re_probe_screen.py), stuka NASTAWY (359,249), zapisuje inwentarz tekstow listy (takze wiersze poza ekranem; ukryte = H)
+ zrzuty OUT_top.png i OUT_scrolled.png. --lvl N ustawia poziom dostepu po wczytaniu punktu kontrolnego (0..3).
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/re_probe_settings.py /tmp/LC 9 out.json 0x351A=3"""
import json, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, ui_session as U, ctor_trace as C, ui_extras as X, ui_nav
from PIL import Image
d, idx, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
sets = {}; lvl = None; args = sys.argv[4:]; i = 0
while i < len(args):
    if args[i] == '--lvl': lvl = int(args[i+1]); i += 2; continue
    k, v = args[i].split('='); sets[int(k, 16)] = int(v, 0); i += 1
s = U.UiSession.from_checkpoint(str(paths.FIRMWARE), os.path.join(d, 'menu.state'), None); s.wait(120)
nav = U.ListNav(s); nav.tall = Image.open(os.path.join(d, 'menu_tall.png')); nav.rows = pickle.load(open(os.path.join(d, 'rows.pkl'), 'rb')); t = C.Tracer(s); t.log.clear()
for pid, v in sets.items(): s.set_local(pid, v)
if lvl is not None: s.set_access(lvl)
ok = ui_nav.tap_incremental(s, nav, idx) or ui_nav.tap_tail(s, nav, idx, 21); s.wait(1500)
v1 = hex(s.b.rd(s.b.rd(0x20024818)))
s.tap(359, 249, settle=1200); s.wait(800)
v2 = hex(s.b.rd(s.b.rd(0x20024818)))
base = os.path.splitext(out)[0]
s.shot('x').save(base + '_top.png')
ws = C.widget_table(s, t); ex = X.extract(s, ws)
rows = []
for w in ws:
    e = ex.get(w['this'])
    if not e or e.get('cls') != 'text': continue
    rows.append(dict(ay=w.get('ay'), ax=w.get('ax'), hidden=e.get('hidden'), text=e.get('text')))
rows.sort(key=lambda r: (r['ay'], r['ax']))
s.swipe(240, 220, 240, 90, ticks=240, steps=12, pause_end=200); s.wait(600)
s.shot('x').save(base + '_scrolled.png')
json.dump(dict(view_screen=v1, view_settings=v2, sets={hex(k): v for k, v in sets.items()}, lvl=lvl, texts=rows), open(out, 'w'), ensure_ascii=False, indent=1)
print('views', v1, v2, 'texts', len(rows))
for r in rows:
    if (r['text'] or '').strip(): print(r['ay'], r['ax'], 'H' if r['hidden'] else 'v', repr(r['text']))
