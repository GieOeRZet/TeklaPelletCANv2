# DEV: bbox elementow (piksele rozne od tla) w zadanych obszarach: ours vs oryginal. python3 bbox.py <out> <nazwa> x0,y0,x1,y1 [...]
import sys, os, numpy as np
from PIL import Image
out, n = sys.argv[1], sys.argv[2]
R = os.path.join(os.path.dirname(__file__), '..', '..', 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data')
sys.path.insert(0, os.path.dirname(__file__)); import compare_map
o = compare_map.ORIG(R)[n]
def bb(im, r, bg):
    a = np.asarray(im.convert('RGB')).astype(int); x0, y0, x1, y1 = r; s = a[y0:y1, x0:x1]; m = (abs(s - bg).sum(2) > 40)
    ys, xs = np.where(m); return None if len(xs) == 0 else (x0 + xs.min(), y0 + ys.min(), x0 + xs.max(), y0 + ys.max())
ours = Image.open(os.path.join(out, 'ours_' + n + '.png')); orig = Image.open(o).convert('RGB').resize((480, 272))
for r in sys.argv[3:]:
    r = tuple(int(v) for v in r.split(',')); bgo = np.asarray(orig)[r[1] + 1, r[0] + 1].astype(int); bgu = np.asarray(ours.convert('RGB'))[r[1] + 1, r[0] + 1].astype(int)
    print(r, 'ours', bb(ours, r, bgu), 'orig', bb(orig, r, bgo))
