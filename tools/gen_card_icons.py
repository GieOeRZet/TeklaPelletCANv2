#!/usr/bin/env python3
"""Ikony wskaznikow z nieprzezroczystym ciemnym tlem (bitmapy panelu) -> przezroczyste biale ksztalty (jasnosc -> alfa) dla kart HA: ha/.../www/ic_t/N.png"""
import os, sys
from PIL import Image
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, DST = R + '/ui/assets/ic/', R + '/ha/custom_components/teklapelletcanv2/www/ic_t/'
os.makedirs(DST, exist_ok=True)
for n in [105, 59, 8, 9, 10, 34, 35, 36, 37, 38, 40, 41, 42, 65, 66, 67]:
    f = SRC + f'{n}.png'
    if not os.path.exists(f): continue
    a = np.asarray(Image.open(f).convert('RGBA')).astype(float)
    lum = a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11
    al = np.clip((lum - 70) * 255 / 185, 0, 255) * (a[..., 3] / 255)
    out = np.dstack([np.full(lum.shape, 255.0)] * 3 + [al]).astype('uint8')
    Image.fromarray(out, 'RGBA').save(DST + f'{n}.png')
print('ok')
