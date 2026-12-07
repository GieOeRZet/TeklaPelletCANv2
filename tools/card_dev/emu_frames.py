#!/usr/bin/env python3
"""DEV (audyt classic): kolejne zrzuty przewijanej listy panelu (NASTAW wezla / KONFIGURACJA / STATYSTYKI) z emulatora: wchodzi w wiersz MENU, ewentualnie w liste nastaw (zebatka), potem N razy przeciaga o ~130 px w gore i zapisuje zrzut.
Przygotowanie punktu kontrolnego (2 min): python3 -I analiza/tools/ui_prepare_cfg.py analiza/FW2213TK_kopia.bin DIR LEVEL [0xPID=wartosc ...]
Uzycie: python3 -I tools/card_dev/emu_frames.py DIR OUTPREFIX IDX [settings] [--n=12] [--set=0xPID=wartosc ...]. Nic nie idzie do kotla (tylko emulator)."""
import os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, '..', '..', 'analiza', 'tools'); sys.path.insert(0, TOOLS)
import ui_session as U
from PIL import Image
d, out, idx = sys.argv[1], sys.argv[2], int(sys.argv[3]); sett = 'settings' in sys.argv[4:]
n = next((int(a[4:]) for a in sys.argv if a.startswith('--n=')), 12); sets = [a[6:] for a in sys.argv if a.startswith('--set=')]
FW = os.path.join(TOOLS, '..', 'FW2213TK_kopia.bin'); rows = pickle.load(open(os.path.join(d, 'rows.pkl'), 'rb'))
s = U.UiSession.from_checkpoint(FW, os.path.join(d, 'menu.state'), None); s.wait(60)
for x in sets: k, v = x.split('='); s.set_local(int(k, 16), int(v))
nav = U.ListNav(s); nav.tall = Image.open(os.path.join(d, 'menu_tall.png')); nav.rows = rows
nav.tap_row_from_top(idx); s.wait(700)
if sett: s.tap(400, 245, settle=800); s.wait(700)
s.shot().save(out + '_00.png')
for i in range(1, n + 1):
    prev = s.shot(); s.drag_until_change(240, 235, 240, 235 - 100, attempts=3); cur = s.shot(); cur.save(out + '_%02d.png' % i)
    if s.body_hash(cur) == s.body_hash(prev): break
print('ok', n)
