"""re_probe_screen.py STATEDIR ROW OUT.json [OPCJE ...] [--shot X.png]   (RE uzupelnienia 2026-12-08, tylko emulator)
Z punktu kontrolnego menu (ui_prepare_cfg.py FW STATEDIR LEVEL [0xPID=wart ...]) wchodzi w wiersz ROW menu i zapisuje inwentarz widgetow ekranu
(klasa, ukryty?, tekst, polozenie, bitmapa) + zrzut. OPCJE ustawiaja stan PRZED lub PO wejsciu:
  0xPID=wart   set_local (zapis wprost do storage; dobre dla nastaw, np. 0x0004 = numer zestawu parametrow)
  i:0xPID=wart inject_param przed wejsciem (ramka 0x584 do RX handlera; dla PID-ow live)
  o:0xPID=wart inject_param po wejsciu
  w:0xADDR=wart:N zapis N bajtow do RAM przed wejsciem (np. w:0x2002232E=1234:2)
  L:0xPID=stC  LiveSim (modul CAN IO 0x45/0x56, PDO) przed wejsciem, stopnie C; M:... po wejsciu (>= 8 rund, ~1200 tikow)
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/re_probe_screen.py /tmp/L1 8 out.json --shot out.png L:0x3171=55.1 L:0x2112=60
Numer wiersza: rows.txt punktu kontrolnego (nazwy w rows.txt sa dla stanu domyslnego; z 0x350C=1/0x3525=1 Kaskada=9, Magazyn=10, Info=12; bez nich Bufor=8, Info=10)."""
import json, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, ui_session as U, ctor_trace as C, ui_extras as X, ui_nav
from PIL import Image
d, idx, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
sets = {}; inj = {}; late = {}; raw_w = []; sim_pre = {}; sim_late = {}; shot = None; args = sys.argv[4:]
i = 0
while i < len(args):
    if args[i] == '--shot': shot = args[i+1]; i += 2; continue
    if args[i].startswith('w:'):
        a, rest = args[i][2:].split('='); v, n = rest.split(':'); raw_w.append((int(a, 16), int(v, 0), int(n))); i += 1; continue
    if args[i].startswith('L:') or args[i].startswith('M:'):
        k, v = args[i][2:].split('='); (sim_pre if args[i][0]=='L' else sim_late)[int(k, 16)] = float(v); i += 1; continue
    if args[i].startswith('i:') or args[i].startswith('o:'):
        k, v = args[i][2:].split('='); (inj if args[i][0]=='i' else late)[int(k, 16)] = int(v, 0); i += 1; continue
    k, v = args[i].split('='); sets[int(k, 16)] = int(v, 0); i += 1
s = U.UiSession.from_checkpoint(str(paths.FIRMWARE), os.path.join(d, 'menu.state'), None); s.wait(120)
nav = U.ListNav(s); nav.tall = Image.open(os.path.join(d, 'menu_tall.png')); nav.rows = pickle.load(open(os.path.join(d, 'rows.pkl'), 'rb')); t = C.Tracer(s); t.log.clear()
for pid, v in sets.items(): s.set_local(pid, v)
for a, v, n in raw_w: s.b.wr(a, v, n)
if sim_pre or sim_late:
    import live_sim
    sim = live_sim.LiveSim(s)
if sim_pre:
    for pid, v in sim_pre.items(): sim.set(pid, v)
    sim.run(1200)
for pid, v in inj.items(): print('inj', hex(pid), v, '->', s.inject_param(pid, v))
ok = ui_nav.tap_incremental(s, nav, idx) or ui_nav.tap_tail(s, nav, idx, 19); s.wait(1500)
if sim_late:
    for pid, v in sim_late.items(): sim.set(pid, v)
    sim.run(1200); s.wait(300)
for pid, v in late.items(): print('late', hex(pid), v, '->', s.inject_param(pid, v)); s.wait(300)
view = hex(s.b.rd(s.b.rd(0x20024818)))
ws = C.widget_table(s, t); ex = X.extract(s, ws)
rows = []
for w in ws:
    e = ex.get(w['this'])
    if not e: continue
    rows.append(dict(this=hex(w['this']) if isinstance(w['this'], int) else w['this'], ax=w.get('ax'), ay=w.get('ay'), w=w.get('w'), h=w.get('h'), cls=e.get('cls'), hidden=e.get('hidden'), text=e.get('text'), bmp=e.get('bmp') if 'bmp' in e else e.get('bitmap')))
json.dump(dict(view=view, ok=ok, sets={hex(k): v for k, v in sets.items()}, inj={hex(k): v for k, v in inj.items()}, late={hex(k): v for k, v in late.items()}, widgets=rows), open(out, 'w'), ensure_ascii=False, indent=1)
if shot: s.shot('x').save(shot)
print('view', view, 'widgets', len(rows))
for r in rows:
    if r['cls'] == 'text' and (r['text'] or '').strip(): print(r['ay'], r['ax'], 'HIDDEN' if r['hidden'] else 'vis', repr(r['text']))
