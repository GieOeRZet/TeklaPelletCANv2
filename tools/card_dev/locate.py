# DEV: znajduje polozenie bitmapy (ic/<id>.png lub img/<plik>) w zrzucie oryginalnego panelu (dopasowanie SSD z maska alfa, FFT).
# uzycie: python3 locate.py <klucz z compare_map> <id|plik> [...]   -> "id x y score"
import sys, os, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__)); import compare_map
R = os.path.join(os.path.dirname(__file__), '..', '..', 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data'); WWW = os.path.join(os.path.dirname(__file__), '..', '..', 'custom_components', 'teklapelletcanv2', 'www')
def load(a):
    f = os.path.join(WWW, 'ic', a + '.png') if a.isdigit() else os.path.join(WWW, 'img', a); return Image.open(f).convert('RGBA')
def locate(img, t):
    I = np.asarray(img.convert('RGB')).astype(float); T = np.asarray(t).astype(float); h, w = T.shape[:2]; H, W = I.shape[:2]
    if h > H or w > W: return None
    M = (T[:, :, 3] > 200).astype(float); n = M.sum(); 
    if n < 20: return None
    best = None; sh = (H + h, W + w); res = np.zeros((H - h + 1, W - w + 1))
    F = lambda a: np.fft.rfft2(a, sh)
    Mf = F(M); 
    for c in range(3):
        Ic = I[:, :, c]; Tc = T[:, :, c] * M
        corr = np.fft.irfft2(F(Ic) * np.conj(F(Tc)), sh)[:H - h + 1, :W - w + 1]
        i2 = np.fft.irfft2(F(Ic ** 2) * np.conj(Mf), sh)[:H - h + 1, :W - w + 1]
        res += i2 - 2 * corr + (Tc ** 2).sum()
    res /= n * 3; y, x = np.unravel_index(res.argmin(), res.shape); return int(x), int(y), float(res.min() ** .5)
if __name__ == '__main__':
    o = compare_map.ORIG(R)[sys.argv[1]]; img = Image.open(o).convert('RGB').resize((480, 272))
    for a in sys.argv[2:]:
        r = locate(img, load(a)); print(a, r)
