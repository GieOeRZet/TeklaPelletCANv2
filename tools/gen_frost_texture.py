#!/usr/bin/env python3
"""Generuje tekstury 'mrozonego szkla' (bump map oswietlona z boku) dla Androida:
 res/drawable-nodpi/frost_bump.png (neutralna, kafle nieaktywne) i frost_bump_active.png (mocniejsze, niebieskawe refleksy, kafle aktywne).
Relief: wijace sie grzbiety i doliny (grzbiet = wokol linii zerowej wygladzonego szumu), tileable (FFT); normalne z gradientu,
swiatlo kierunkowe z gory-lewej pod niskim katem (Lambert + polysk Blinn) -> nakladka RGBA: jasne strony wypuklosci i ciemne doliny."""
import numpy as np
from PIL import Image
import pathlib
N = 512
R = pathlib.Path(__file__).resolve().parent.parent / 'android/app/src/main/res/drawable-nodpi'
fx, fy = np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N))
def blur(a, sigma):
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * np.pi**2 * sigma**2 * (fx**2 + fy**2))))
def noise(seed, sigma):
    g = blur(np.random.default_rng(seed).standard_normal((N, N)), sigma); return (g - g.mean()) / g.std()
# grzbiety: waska 'rura' wzdluz linii zerowej szumu (jak wijace sie kanaly na wzorcu), plus drugi, drobniejszy rzad
h = np.exp(-(noise(5, 44) / 0.75)**2) + 0.45 * np.exp(-(noise(6, 28) / 0.8)**2) + 0.35 * noise(7, 70)
h = blur(h, 8.0); h = (h - h.mean()) / h.std()
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
k = 2.3; n = np.dstack([-k * dx, -k * dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
L = np.array([-0.6, -0.55, 0.58]); L /= np.linalg.norm(L)
diff = n @ L; half = (L + np.array([0, 0, 1.0])); half /= np.linalg.norm(half); spec = np.clip(n @ half, 0, 1) ** 10
d = diff - diff.mean(); d /= np.percentile(np.abs(d), 96); d = np.clip(d, -1.1, 1.1)
e = d + 0.5 * spec        # sygnal ciagly: znak = jasny/ciemny, bez progow
lit = np.clip(0.52 + 0.30 * e, 0, 1)            # pelne oswietlenie w szarosci (podglad do porownania z wzorcem)
def make(a_hi, a_lo, hi_rgb, name):
    hi = np.clip(e, 0, 1.2); lo = np.clip(-e, 0, 1.2)
    rgb = np.where((e > 0)[..., None], np.array(hi_rgb, float), 0.0)
    alpha = np.where(e > 0, hi * a_hi, lo * a_lo)
    img = np.dstack([rgb, np.clip(alpha, 0, 1) * 255]).clip(0, 255).astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(R / name, optimize=True); print(name, (R / name).stat().st_size // 1024, 'kB')
make(0.17, 0.20, (255, 255, 255), 'frost_bump.png')
make(0.30, 0.17, (175, 218, 245), 'frost_bump_active.png')
if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1: Image.fromarray((lit * 255).astype(np.uint8), 'L').save(sys.argv[1])
