"""Stage A: background removal + bear separation for waving-hello.jpg.
Writes cut.png (RGBA, both bears) and owner.npy (0 bg, 1 brown, 2 panda)."""
import sys, numpy as np, cv2
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]
im = np.array(Image.open(SRC).convert('RGB')).astype(np.int16)
H, W, _ = im.shape
R, G, B = im[..., 0], im[..., 1], im[..., 2]
mx, mn = im.max(2), im.min(2)
sat = mx - mn
lum = (R * 30 + G * 59 + B * 11) // 100

near_white = (mn > 222) & (sat < 34)
lavender = (B > R + 4) & (B > G + 12) & (lum > 150) & (sat < 95)
bgcol = near_white | lavender
num, lab = cv2.connectedComponents(bgcol.astype(np.uint8), connectivity=4)
border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
bg = np.isin(lab, list(border))
# enclosed background pockets between the legs: big bg-coloured regions under y=930
for i in range(1, num):
    if i in border: continue
    ys, xs = np.where(lab == i)
    if len(ys) > 150 and ys.min() > 900:
        bg[lab == i] = True
fg = ~bg
fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
n2, lab2, st, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), connectivity=8)
big = np.argmax(st[1:, cv2.CC_STAT_AREA]) + 1
fg = lab2 == big
# fill interior holes (eye whites, panda fur are enclosed anyway)
holes = ~fg
n3, lab3 = cv2.connectedComponents(holes.astype(np.uint8), connectivity=4)
bset = set(np.unique(np.concatenate([lab3[0], lab3[-1], lab3[:, 0], lab3[:, -1]]))) - {0}
for i in range(1, n3):
    if i not in bset:
        ys, xs = np.where(lab3 == i)
        if len(ys) < 400: fg[lab3 == i] = True

# soft alpha: 1px feather on the outer edge, and pull edge colour toward the dark outline
alpha = fg.astype(np.float32)
inner = cv2.erode(fg.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
edge = fg & ~inner
a_soft = cv2.GaussianBlur(alpha, (3, 3), 0.6)
alpha = np.where(edge, np.minimum(a_soft, 1.0), alpha)
alpha = np.where(fg, np.maximum(alpha, 0.55), 0)
rgb = im.astype(np.uint8).copy()
# decontaminate edge: replace edge colour by darkest of its 3x3 fg neighbours (outline colour)
dark = cv2.erode(np.where(fg[..., None], rgb, 255).astype(np.uint8), np.ones((3, 3), np.uint8))
rgb[edge] = ((rgb[edge].astype(int) + dark[edge].astype(int) * 2) // 3).astype(np.uint8)

owner = np.zeros((H, W), np.uint8)
xs = np.arange(W)[None, :].repeat(H, 0)
owner[fg & (xs <= 480)] = 1
owner[fg & (xs > 480)] = 2
out = np.dstack([rgb, (alpha * 255).astype(np.uint8)])
Image.fromarray(out, 'RGBA').save(OUT + '/cut.png')
np.save(OUT + '/owner.npy', owner)
print('fg px', int(fg.sum()), 'brown', int((owner == 1).sum()), 'panda', int((owner == 2).sum()))
