"""Stage B: part masks for both bears (debug overlay only)."""
import sys, json, numpy as np, cv2
from PIL import Image
W_ = sys.argv[1]
cut = np.array(Image.open(W_ + '/cut.png')).astype(np.int16)
owner = np.load(W_ + '/owner.npy')
H, W = owner.shape
R, G, B, A = cut[..., 0], cut[..., 1], cut[..., 2], cut[..., 3]
lum = (R * 30 + G * 59 + B * 11) // 100
YY, XX = np.mgrid[0:H, 0:W]
purple = (B > G + 40) & (R > G + 5)

def polyx(pts, ys):
    """x of a polyline (list of (x,y), y increasing) at each y."""
    px = [p[0] for p in pts]; py = [p[1] for p in pts]
    return np.interp(ys, py, px)

def refine(pts, y0, y1, d=6):
    """snap a guessed vertical-ish line to the darkest pixel per row."""
    out = []
    for y in range(y0, y1 + 1):
        gx = int(round(polyx(pts, y)))
        lo, hi = max(gx - d, 0), min(gx + d, W - 1)
        row = lum[y, lo:hi + 1]
        out.append((lo + int(np.argmin(row)), y))
    xs = np.array([p[0] for p in out], float); ys = np.array([p[1] for p in out], float)
    gx = polyx(pts, ys)
    ok = np.abs(xs - gx) <= d - 1                    # ignore rows that hit the window edge
    co = np.polyfit(ys[ok], xs[ok], 3)
    fit = np.polyval(co, ys)
    return [(float(x), int(y)) for x, y in zip(fit, ys)]

def side_mask(pts, right=True, y0=0, y1=H):
    xs = polyx(pts, np.arange(H))
    m = (XX > xs[:, None]) if right else (XX < xs[:, None])
    m &= (YY >= y0) & (YY <= y1)
    return m

CFG = {
  'brown': dict(id=1, up_box=(0, 490, 160, 765), crease=[(417, 622), (423, 680), (431, 740), (439, 800), (445, 840), (449, 870), (449, 908)],
                crease_right=True, crease_y=(622, 908), head_y=(545, 652), hem_y=900,
                belly=[(225, 900), (240, 922), (270, 938), (303, 946), (335, 940), (365, 925), (380, 900)], split=303),
  'panda': dict(id=2, up_box=(786, 535, W, 778), crease=[(533, 640), (520, 690), (510, 740), (505, 790), (503, 830), (506, 860), (512, 908)],
                crease_right=False, crease_y=(640, 908), head_y=(562, 668), hem_y=905,
                belly=[(560, 905), (575, 925), (610, 940), (652, 947), (690, 940), (720, 925), (735, 905)], split=652),
}
masks = {}
for name, c in CFG.items():
    me = owner == c['id']
    x0, y0, x1, y1 = c['up_box']
    arm_up = me & (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)
    cr = refine(c['crease'], *c['crease_y'])
    arm_dn = me & side_mask(cr, right=c['crease_right'], y0=c['crease_y'][0], y1=c['crease_y'][1])
    hy0, hy1 = c['head_y']
    head = me & ~arm_up & ((YY < hy0) | ((YY < hy1) & ~purple))
    bx = [p[0] for p in c['belly']]; by = [p[1] for p in c['belly']]
    bottom = np.full(W, c['hem_y'], float)
    seg = (np.arange(W) >= bx[0]) & (np.arange(W) <= bx[-1])
    bottom[seg] = np.interp(np.arange(W)[seg], bx, by)
    below = YY > bottom[None, :]
    legs = me & below & ~arm_dn
    legL = legs & (XX < c['split']); legR = legs & (XX >= c['split'])
    torso = me & ~arm_up & ~arm_dn & ~head & ~below
    masks[name] = dict(arm_up=arm_up, arm_dn=arm_dn, head=head, torso=torso, legL=legL, legR=legR, crease=cr, bottom=bottom)
np.save(W_ + '/masks.npy', {k: {kk: vv for kk, vv in v.items()} for k, v in masks.items()}, allow_pickle=True)

# overlay
col = dict(arm_up=(255, 60, 60), arm_dn=(60, 160, 255), head=(255, 230, 0), torso=(0, 220, 120), legL=(255, 120, 255), legR=(140, 80, 255))
ov = cut[..., :3].astype(np.float32).copy()
for name, m in masks.items():
    for k, c in col.items():
        mm = m[k]
        ov[mm] = ov[mm] * 0.55 + np.array(c) * 0.45
ov[A == 0] = (30, 30, 30)
Image.fromarray(ov.clip(0, 255).astype(np.uint8)).save(W_ + '/parts_overlay.png')
for name, m in masks.items():
    tot = sum(m[k].astype(int) for k in col)
    print(name, 'overlap px', int((tot > 1).sum()), 'unassigned', int(((owner == CFG[name]['id']) & (tot == 0)).sum()))
