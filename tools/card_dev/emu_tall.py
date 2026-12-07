#!/usr/bin/env python3
"""DEV (audyt classic): zrzut CALEJ listy panelu (NASTAWY wezla albo KONFIGURACJA) z emulatora jako jeden wysoki obraz - do porownania z lista karty
(separatory poziomu, kolejnosc, etykiety, wartosci). Nic nie wysyla do kotla (tylko emulator FW2213TK).
Przygotowanie punktu kontrolnego (2 min): python3 -I analiza/tools/ui_prepare_cfg.py analiza/FW2213TK_kopia.bin DIR LEVEL [0xPID=wartosc ...]
Uzycie: python3 -I tools/card_dev/emu_tall.py DIR OUT.png IDX [settings]   (IDX = indeks wiersza MENU z DIR/rows.txt; settings = lista nastaw z kafla zebatki)
Wartosci na liscie to stan emulatora (ustawiony przez --set PID=wartosc, jak set_local)."""
import os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, '..', '..', 'analiza', 'tools'); sys.path.insert(0, TOOLS)
import ui_session as U
d, out, idx = sys.argv[1], sys.argv[2], int(sys.argv[3]); sett = 'settings' in sys.argv[4:]
sets = [a[6:] for a in sys.argv if a.startswith('--set=')]
FW = os.path.join(TOOLS, '..', 'FW2213TK_kopia.bin'); rows = pickle.load(open(os.path.join(d, 'rows.pkl'), 'rb'))
s = U.UiSession.from_checkpoint(FW, os.path.join(d, 'menu.state'), None); s.wait(60)
for x in sets: k, v = x.split('='); s.set_local(int(k, 16), int(v))
nav = U.ListNav(s); nav.tall = __import__('PIL.Image', fromlist=['Image']).open(os.path.join(d, 'menu_tall.png')); nav.rows = rows
nav.tap_row_from_top(idx); s.wait(700)
if sett: s.tap(400, 245, settle=800); s.wait(700)
s.shot().save(out.replace('.png', '_first.png'))
nav2 = U.ListNav(s); nav2.build(); nav2.tall.save(out); print('tall', nav2.tall.size, 'wierszy ~', len(nav2.rows))
