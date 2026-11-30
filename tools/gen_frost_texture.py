#!/usr/bin/env python3
"""Generuje tekstury 'mrozonego szkla' (bump map oswietlona z boku) dla Androida:
 res/drawable-nodpi/frost_bump.png (neutralna, kafle nieaktywne) i frost_bump_active.png (mocniejsze, niebieskawe refleksy, kafle aktywne).
Pole wysokosci = nieregularne 'mazniecia' (anizotropowe rozmycie szumu pod katem + szersze plamy + drobna struktura), tileable (FFT).
Normalne z gradientu, swiatlo kierunkowe z gory-lewej pod niskim kątem; wynik = nakladka: jasne strony wypuklosci (biale/niebieskawe) i ciemne (czarne)."""
import numpy as np
from PIL import Image
import sys, pathlib
N = 512
R = pathlib.Path(__file__).resolve().parent.parent / 'android/app/src/main/res/drawable-nodpi'
fx, fy = np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N))
def field(seed, su, sv, theta):
    rng = np.random.default_rng(seed); F = np.fft.fft2(rng.standard_normal((N, N)))
    c, s = np.cos(theta), np.sin(theta); u = fx * c + fy * s; v = -fx * s + fy * c
    g = np.exp(-2 * np.pi**2 * ((su * u)**2 + (sv * v)**2)); h = np.real(np.fft.ifft2(F * g)); return (h - h.mean()) / h.std()
h = (1.0 * field(1, 95, 34, 0.62) + 0.8 * field(2, 62, 26, -0.35) + 0.6 * field(3, 40, 40, 0))   # szerokie, miekkie maznieciia (bez drobnej struktury)
h = (h - h.mean()) / h.std()
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
k = 14.0; n = np.dstack([-k * dx, -k * dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
L = np.array([-0.65, -0.5, 0.58]); L /= np.linalg.norm(L)
I = n @ L; d = I - I.mean(); d /= np.percentile(np.abs(d), 96)
def make(a_hi, a_lo, hi_rgb, name):
    hi = np.clip(d, 0, 1); lo = np.clip(-d, 0, 1)
    rgb = np.where((d > 0)[..., None], np.array(hi_rgb, float), 0.0)
    alpha = np.where(d > 0, hi * a_hi, lo * a_lo)
    img = np.dstack([rgb, alpha * 255]).clip(0, 255).astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(R / name, optimize=True); print(name, (R / name).stat().st_size // 1024, 'kB')
make(0.085, 0.10, (255, 255, 255), 'frost_bump.png')
make(0.18, 0.09, (175, 218, 245), 'frost_bump_active.png')
