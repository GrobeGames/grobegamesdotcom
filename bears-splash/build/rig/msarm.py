"""Cut the hanging arm out of each model sheet front view.
usage: msarm.py <model-sheet.jpg> <side:left|right> <out.png>"""
import sys, numpy as np, cv2
from PIL import Image
src, side, out = sys.argv[1], sys.argv[2], sys.argv[3]
im = np.array(Image.open(src).convert('RGB')).astype(np.int16)
H, W, _ = im.shape
mx, mn = im.max(2), im.min(2)
sat = mx - mn
lum = (im[..., 0] * 30 + im[..., 1] * 59 + im[..., 2] * 11) // 100
bgcol = (sat < 18) & (lum > 175)
n, lab = cv2.connectedComponents(bgcol.astype(np.uint8), connectivity=4)
border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
fg = ~np.isin(lab, list(border))
YY, XX = np.mgrid[0:H, 0:W]
if side == 'left':      # papa: viewer-left arm, crease at x~99
    pts = [(101, 286), (100, 330), (99, 400), (98, 455), (91, 470), (91, 560)]
    box = (0, 282, 120, 560)
else:                   # panda: viewer-right arm
    pts = [(301, 292), (304, 350), (308, 400), (313, 440), (319, 458), (319, 530)]
    box = (290, 288, 420, 530)
py = [p[1] for p in pts]; px = [p[0] for p in pts]
cx = np.interp(np.arange(H), py, px)
x0, y0, x1, y1 = box
m = fg & (YY >= y0) & (YY < y1) & (XX >= x0) & (XX < x1)
m &= (XX < cx[:, None]) if side == 'left' else (XX > cx[:, None])
m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
n2, lab2, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
m = lab2 == (np.argmax(st[1:, cv2.CC_STAT_AREA]) + 1)
a = cv2.GaussianBlur(m.astype(np.float32), (3, 3), 0.6)
a = np.where(m, np.maximum(a, 0.6), 0)
rgba = np.dstack([im.astype(np.uint8), (a * 255).astype(np.uint8)])
ys, xs = np.where(m)
crop = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
Image.fromarray(crop, 'RGBA').save(out)
# crease line in crop coords, for the outline drawn at runtime-free bake time
print(dict(origin=(int(xs.min()), int(ys.min())), size=crop.shape[1::-1],
           crease=[(round(x - xs.min(), 1), y - int(ys.min())) for x, y in pts]))
