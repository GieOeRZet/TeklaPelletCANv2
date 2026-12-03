# DEV: sklada [karta | oryginal | roznica] z zrzutow karty (compare.js) i zrzutow oryginalnego panelu z analiza/. uzycie: python3 compare.py <out>
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import compare_map
from PIL import Image, ImageChops, ImageDraw
out = sys.argv[1]; R = os.path.join(os.path.dirname(__file__), '..', '..', 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data')
U, AT, DS = R + '/ui_model/atlas/', R + '/atlas/', R + '/ui_model/dialog_shots/'
ORIG = {'home': U + 'H_home.png', 'menu': AT + 'menu_top.png', 'menu_l1': AT + 'menu_pelna_konfiguracja_gora.png', 'kociol': U + 'L0_0_screen.png', 'palnik': U + 'L0_1_screen.png', 'co1': U + 'L0_2_screen.png', 'co2': U + 'L0_3_screen.png', 'cwu': U + 'L0_6_screen.png',
        'solary': U + 'L0_7_screen.png', 'bufor': U + 'L0_8_screen.png', 'kaskada': U + 'LC_9_screen.png', 'magazyn': U + 'LC_10_screen.png', 'kociol_set': U + 'L0_0_settings.png', 'co1_set': U + 'L0_2_settings.png', 'cwu_set': U + 'L0_6_settings.png', 'palnik_set': U + 'L0_1_settings.png',
        'cfg': AT + 'konfiguracja.png', 'pin': AT + 'dialog_pin.png', 'fuel': DS + 'home_dlg_paliwo.png', 'power': U + 'zasilanie.png', 'auto': DS + 'home_dlg_auto.png', 'test': U + 'L1_15_screen.png', 'stat': U + 'L1_16_screen.png', 'siec': U + 'L1_17_screen.png', 'inet': U + 'L1_18_screen.png', 'program': U + 'prog_kociol.png', 'dzien': DS + 'program_day_dialog.png', 'num': DS + 'list_number_dialogs_sheet.png', 'radio': DS + 'list_enum_text_dialogs_sheet.png', 'czas': DS + 'home_dlg_czas.png', 'data': DS + 'home_dlg_data.png'}
rows = []
for n, o in ORIG.items():
    f = os.path.join(out, 'ours_' + n + '.png')
    if not os.path.exists(f) or not os.path.exists(o): continue
    a, b = Image.open(f).convert('RGB'), compare_map.ref(n, o); d = ImageChops.difference(a, b).convert('L').point(lambda v: min(255, v * 3))
    row = Image.new('RGB', (1440, 272)); row.paste(a, (0, 0)); row.paste(b, (480, 0)); row.paste(d.convert('RGB'), (960, 0)); ImageDraw.Draw(row).text((4, 258), n, fill=(255, 255, 0)); rows.append(row); row.save(os.path.join(out, 'cmp_' + n + '.png'))
for i in range(0, len(rows), 4):
    sh = Image.new('RGB', (1440, 272 * len(rows[i:i + 4])))
    for j, r in enumerate(rows[i:i + 4]): sh.paste(r, (0, j * 272))
    sh.save(os.path.join(out, 'sheet_%d.png' % (i // 4)))
print(len(rows), 'par')
