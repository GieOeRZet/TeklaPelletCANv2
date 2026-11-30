#!/usr/bin/env python3
"""Tla aplikacji: baza (tools/bg_base/*.webp: ciemne z motywu HA "Frosted Glass", jasne wyprowadzone z ciemnego) + logo ERGIE wtopione po przekatnej,
mocno rozmyte i prawie niewidoczne (kolory lekko przebijaja). Wynik: android/app/src/main/res/raw/bg_dark_ha.webp i bg_light_ha.webp.
Uzycie: python3 tools/gen_app_background.py   (parametry ponizej)"""
import sys
from PIL import Image, ImageFilter, ImageChops
import numpy as np
ROOT = __file__.rsplit('/tools/', 1)[0]
LOGO = ROOT + '/android/app/src/main/res/drawable-nodpi/ergie_logo.png'
ANGLE = 38          # stopni w lewo (przekatna z lewego-dolnego do prawego-gornego rogu)
WIDTH = 1250        # szerokosc logo w px (obraz 720x1600; wieksze niz tlo = logo przecina caly ekran)
BLUR = 26           # px, silne rozmycie (mgla)
DARK_ALPHA = 0.20   # sila w ciemnym (screen)
LIGHT_ALPHA = 0.30  # sila w jasnym (normalny blend)
CENTER = (0.50, 0.50)

def logo_layer(size, blur, angle):
    lg = Image.open(LOGO).convert('RGBA')
    h = int(lg.height * WIDTH / lg.width)
    lg = lg.resize((WIDTH, h), Image.LANCZOS).rotate(angle, expand=True, resample=Image.BICUBIC)
    layer = Image.new('RGBA', size, (0, 0, 0, 0))
    layer.alpha_composite(lg, (int(size[0] * CENTER[0] - lg.width / 2), int(size[1] * CENTER[1] - lg.height / 2)))
    return layer.filter(ImageFilter.GaussianBlur(blur))

def blend(base, mode, alpha):
    layer = logo_layer(base.size, BLUR, ANGLE)
    la = np.asarray(layer).astype(float) / 255.0
    b = np.asarray(base.convert('RGB')).astype(float) / 255.0
    a = la[..., 3:4] * alpha
    if mode == 'screen':
        res = 1 - (1 - b) * (1 - la[..., :3] * a)
    else:
        res = b * (1 - a) + la[..., :3] * a
    return Image.fromarray((np.clip(res, 0, 1) * 255).astype('uint8'))

if __name__ == '__main__':
    out = ROOT + '/android/app/src/main/res/raw/'
    blend(Image.open(ROOT + '/tools/bg_base/bg_dark_base.webp'), 'screen', DARK_ALPHA).save(out + 'bg_dark_ha.webp', 'WEBP', quality=86)
    blend(Image.open(ROOT + '/tools/bg_base/bg_light_base.webp'), 'normal', LIGHT_ALPHA).save(out + 'bg_light_ha.webp', 'WEBP', quality=88)
    print('ok')
