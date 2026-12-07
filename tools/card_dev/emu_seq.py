#!/usr/bin/env python3
"""DEV (audyt classic): sekwencja operacji na emulatorze panelu z punktu kontrolnego menu (nic nie idzie do kotla).
Uzycie: python3 -I tools/card_dev/emu_seq.py DIR OUTPREFIX OP [OP ...]
OP: row:IDX (stuknij wiersz MENU) | gear (kafel zebatki 400,245) | tap:X,Y | swipe:Y0,Y1 (przeciagniecie pionowe w x=240) | drag:N (N razy drag_until_change o 100 px w gore) | wait:N | shot:NAZWA | set:0xPID=wartosc (set_local) | inj:0xPID=wartosc (inject_param) | dump:0xPID,.. (odczyt storage)"""
import os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, '..', '..', 'analiza', 'tools'); sys.path.insert(0, TOOLS)
import ui_session as U, action_probe as AP
from PIL import Image
d, out = sys.argv[1], sys.argv[2]
FW = os.path.join(TOOLS, '..', 'FW2213TK_kopia.bin'); rows = pickle.load(open(os.path.join(d, 'rows.pkl'), 'rb'))
s = U.UiSession.from_checkpoint(FW, os.path.join(d, 'menu.state'), None); s.wait(60)
nav = U.ListNav(s); nav.tall = Image.open(os.path.join(d, 'menu_tall.png')); nav.rows = rows
for op in sys.argv[3:]:
    k, _, v = op.partition(':')
    if k == 'row': nav.tap_row_from_top(int(v)); s.wait(700)
    elif k == 'gear': s.tap(400, 245, settle=800); s.wait(700)
    elif k == 'tap': x, y = v.split(','); s.tap(int(x), int(y), settle=500); s.wait(400)
    elif k == 'swipe': a, b = v.split(','); s.swipe(240, int(a), 240, int(b), ticks=240, steps=12, pause_end=200); s.wait(200)
    elif k == 'drag':
        for _ in range(int(v)): s.drag_until_change(240, 235, 240, 135, attempts=3)
        s.wait(200)
    elif k == 'wait': s.wait(int(v))
    elif k == 'shot': s.shot().save('%s_%s.png' % (out, v))
    elif k == 'set': p, x = v.split('='); s.set_local(int(p, 16), int(x))
    elif k == 'inj': p, x = v.split('='); print('inj', p, s.inject_param(int(p, 16), int(x)))
    elif k == 'dump':
        recs = AP.pid_records(s); snap = AP.pid_snap(s, recs); print({p: snap.get(int(p, 16)) for p in v.split(',')} if False else [(hex(p), snap[p]) for p in snap if hex(p) in [x.lower() for x in v.split(',')]])
print('ok')
