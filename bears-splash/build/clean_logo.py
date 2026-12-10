#!/usr/bin/env python3
"""
Clean the GROBE letters cut from the logo-with-bears art so the word logo can
stand on its own (the splash shows it under the bears, not behind them).

In that art the bears rest their paws on the G and the E, and the letters were
drawn on white. So the cut-outs carry:
  * leftover paw smudges on top of the G and the E,
  * white background showing through the letter holes (O, R, B, G, E),
  * a few stray specks and hairlines from the bears' outlines.

This rebuilds the hidden top of the E (a plain rectangle: the clean rows of its
top bar are repeated up to the cap height), the hidden top of the G (the O has
the same round outline, so its top-right is moved over and recoloured to the
G's purple), keys the white out of the holes, and drops the specks.

    python3 build/clean_logo.py SRC_DIR OUT_DIR      (SRC_DIR: the original letter-*.png)
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SRC, OUT = sys.argv[1], sys.argv[2]


def load(name):
    return np.array(Image.open(f'{SRC}/{name}.png').convert('RGBA')).astype(np.float64)


def save(name, im):
    a = np.clip(np.round(im), 0, 255).astype(np.uint8)
    a[a[..., 3] == 0, :3] = 0
    img = Image.fromarray(a, 'RGBA')
    img.save(f'{OUT}/{name}.png', optimize=True)
    img.save(f'{OUT}/{name}.webp', lossless=True, quality=100, method=6)


def key_white_holes(im):
    """Turn the white background inside the letter holes transparent, unmixing the
    soft edge against white (colour-to-alpha)."""
    rgb, a = im[..., :3], im[..., 3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    white = (a > 0) & (mn > 214) & (mx - mn < 34)
    lab, n = ndi.label(white)
    if n == 0:
        return im
    sizes = ndi.sum(white, lab, range(1, n + 1))
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 6])
    zone = ndi.binary_dilation(keep, iterations=2) & (a > 0)
    alpha = np.max((255 - rgb) / 255.0, axis=-1)          # 0 for pure white
    alpha = np.clip(alpha / 0.85, 0, 1)                     # near-white counts as white
    out = im.copy()
    al = np.where(zone, alpha, 1.0)
    safe = np.maximum(al, 1e-3)[..., None]
    col = (rgb - 255.0 * (1 - al[..., None])) / safe
    out[..., :3] = np.where(zone[..., None], np.clip(col, 0, 255), rgb)
    out[..., 3] = a * al
    return out


def drop_strays(im, keep_frac=0.02):
    """Keep only the letter itself: connected pieces much smaller than the biggest go."""
    a = im[..., 3]
    solid = a > 24
    lab, n = ndi.label(solid, structure=np.ones((3, 3)))
    if n <= 1:
        return im
    sizes = ndi.sum(solid, lab, range(1, n + 1))
    big = sizes.max()
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= keep_frac * big])
    keep = ndi.binary_dilation(keep, iterations=1)       # keep each piece's soft rim
    out = im.copy()
    out[..., 3] = np.where(keep, a, 0)
    return out


def fix_e(im):
    out = im.copy()
    clean = 32                                     # a clean row of the top bar
    top = clean - 1
    row = im[clean].copy()
    row[124:, 3] = 0                               # the bar ends at x 123 (light rim); beyond is paw
    for y in range(0, top + 1):
        out[y] = row
    out[0, :, 3] *= 0.55                           # soft top edge
    H, W = out.shape[:2]
    ys, xs = np.mgrid[0:H, 0:W]
    # the panda's yellow hoodie letter peeks past the middle arm
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    yellow = (r > 170) & (g > 140) & (b < 120) & (xs > 100) & (ys > 45) & (ys < 75)
    yellow = ndi.binary_dilation(yellow, iterations=2)
    out[..., 3] = np.where(yellow, 0, out[..., 3])
    # the panda's hoodie edge runs down the right side and under the E
    out[..., 3] = np.where(xs >= 124, 0, out[..., 3])
    out[185:, :, 3] = 0
    out[184, :, 3] *= 0.6
    return out


LUM = np.array([0.3, 0.59, 0.11])


def tone_transfer(src, face_src, face_dst, dark=(24.0, 7.0, 58.0)):
    """Recolour src (one letter's colours) into another letter's colours: each pixel is
    read as its letter's face colour lightened toward white (rim highlights) or
    darkened toward the navy outline, and rebuilt the same way on the new face colour."""
    dark = np.array(dark)
    l, lf, ld = src[..., :3] @ LUM, face_src @ LUM, dark @ LUM
    lf = np.broadcast_to(lf, l.shape)
    up = np.clip((l - lf) / np.maximum(255 - lf, 1), 0, 1)[..., None]
    dn = np.clip((lf - l) / np.maximum(lf - ld, 1), 0, 1)[..., None]
    return np.where((l >= lf)[..., None], face_dst + up * (255 - face_dst), face_dst + dn * (dark - face_dst))


def fix_g(g, o):
    """The paw hid the top-right of the G's outline. The O has the same round outline:
    scale and place it so it meets the G's visible outline on both sides of the hidden
    part, then use it (recoloured) for the hidden part."""
    sx, sy, dx, dy = 1.08, 1.09, -4, 8              # fitted to the G's visible outline (build notes)
    H, W = g.shape[:2]
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float64)
    oy, ox = (ys - dy) / sy, (xs - dx) / sx
    warped = np.stack([ndi.map_coordinates(o[..., c], [oy, ox], order=1, mode='constant', cval=0)
                       for c in range(4)], -1)
    # face colours: the O's from its top stroke, the G's from just under the hidden part
    def face_rows(im, y0, y1):
        f = np.zeros((W, 3))
        for x in range(W):
            px = im[y0:y1, x]
            px = px[(px[:, 3] > 250) & (px[:, 2] > 200) & (px[:, :3].max(1) - px[:, :3].min(1) > 120)]
            f[x] = np.median(px[:, :3], 0) if len(px) else np.nan
        good = ~np.isnan(f[:, 0])
        for c in range(3):
            f[:, c] = np.interp(np.arange(W), np.where(good)[0], f[good, c])
        return ndi.uniform_filter1d(f, 9, axis=0)
    yb = np.interp(np.arange(W), [50, 80, 100, 120, 140, 165, 185, 201], [13, 17, 24, 29, 34, 41, 46, 46])
    face_g = face_rows(g, 34, 46)
    face_o = face_rows(warped, 14, 30)
    rec = tone_transfer(warped, face_o[None], face_g[None])
    out = g.copy()
    # A: above the curve, the rebuilt arc (soft 4 px join inside the plain face)
    wa = np.clip((yb[None, :] - ys) / 4 + 0.5, 0, 1) * np.clip((xs - 50) / 6, 0, 1)
    # B: right of the outline down to the terminal's cut, the paw's leftovers go
    zone_b = (xs > 160) & (ys < 69) & (wa < 1)
    a_b = np.minimum(g[..., 3], warped[..., 3])
    out[..., 3] = np.where(zone_b, a_b, out[..., 3])
    edge_b = zone_b & (warped[..., 3] < 250)
    out[..., :3] = np.where(edge_b[..., None], rec, out[..., :3])
    out[..., :3] = out[..., :3] * (1 - wa[..., None]) + rec * wa[..., None]
    out[..., 3] = out[..., 3] * (1 - wa) + warped[..., 3] * wa
    # bits of Papa's outline: a thin line left of the G, and a dark patch and a spike under it
    lum = out[..., :3] @ LUM
    for y in range(40, 110):
        rim = np.where((lum[y] > 120) & (out[y, :, 3] > 200))[0]
        if len(rim) and rim[0] < 20:
            out[y, :max(rim[0] - 2, 0), 3] = 0
    for x in range(30, 125):
        band = np.where(lum[185:, x] > 110)[0]
        if len(band):
            out[185 + band[-1] + 2:, x, 3] = 0
    return out


def main():
    names = ['letter-g', 'letter-r', 'letter-o', 'letter-b', 'letter-e']
    ims = {n: load(n) for n in names}
    ims['letter-e'] = fix_e(ims['letter-e'])
    ims['letter-g'] = fix_g(ims['letter-g'], ims['letter-o'])
    for n in names:
        im = key_white_holes(ims[n])
        im = drop_strays(im)
        save(n, im)
        print(n, im.shape[1], 'x', im.shape[0])
    # GAMES: only the white in its letter holes (the pill stays white: that is the design)
    save('games', key_white_holes(load('games')))
    print('games')


main()
