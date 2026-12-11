"""Stage C: bake rig parts for both bears from waving-hello + model-sheet arms.
usage: stageC.py <workdir> <outdir>"""
import sys, json, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
WK, OUT = sys.argv[1], sys.argv[2]
cutI = Image.open(WK + '/cut.png')
cut = np.array(cutI).astype(np.int16)
owner = np.load(WK + '/owner.npy')
M = np.load(WK + '/masks.npy', allow_pickle=True).item()
H, W = owner.shape
RGB = cut[..., :3].astype(np.uint8)
ALPHA = cut[..., 3].astype(np.uint8)
_holes = (ALPHA < 128).astype(np.uint8) * 255
RGB = cv2.inpaint(RGB, _holes, 5, cv2.INPAINT_TELEA)   # bleed edge colours outward (alpha is unchanged)
R, G, B = cut[..., 0], cut[..., 1], cut[..., 2]
lum = (R * 30 + G * 59 + B * 11) // 100
mxc, mnc = cut[..., :3].max(2), cut[..., :3].min(2)
sat = mxc - mnc
purple = (B > G + 40) & (R > G + 5)
YY, XX = np.mgrid[0:H, 0:W]
K = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
dil = lambda m, r: cv2.dilate(m.astype(np.uint8), K(r)).astype(bool)
ero = lambda m, r: cv2.erode(m.astype(np.uint8), K(r)).astype(bool)

def fill_holes(m):
    """The mask plus everything it encloses."""
    inv = (~m).astype(np.uint8)
    _, lab = cv2.connectedComponents(inv, connectivity=4)
    outside = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    return m | ((inv > 0) & ~np.isin(lab, outside))


def telea(rgb, fill, radius=7):
    return cv2.inpaint(rgb, fill.astype(np.uint8) * 255, radius, cv2.INPAINT_TELEA)

def outline(rgb, a, pts, width=3.0, color=(22, 8, 30)):
    S = 4
    layer = Image.new('L', (W * S, H * S), 0)
    ImageDraw.Draw(layer).line([(x * S, y * S) for x, y in pts], fill=255, width=int(width * S), joint='curve')
    cov = np.array(layer.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    for c in range(3):
        rgb[..., c] = (rgb[..., c] * (1 - cov) + color[c] * cov).astype(np.uint8)
    on = cov > 0.03
    a[on] = np.maximum(a[on], (cov[on] * 255).astype(np.uint8))

parts, faces = [], {}
def export(name, rgb, a, pivot, z, group, attach=None, extra=None):
    ys, xs = np.where(a > 0)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    im = Image.fromarray(np.dstack([rgb[y0:y1, x0:x1], a[y0:y1, x0:x1]]), 'RGBA')
    im.save(f'{OUT}/{name}.png')
    im.save(f'{OUT}/{name}.webp', 'WEBP', quality=90, alpha_quality=100, method=6)
    p = dict(name=name, x=int(x0), y=int(y0), w=int(x1 - x0), h=int(y1 - y0), pivot=[float(pivot[0]), float(pivot[1])], z=z, group=group)
    if attach: p['attach'] = attach
    if extra: p.update(extra)
    parts.append(p)

def lin_match(src_px, dst_px):
    """per-channel mean/std transfer coefficients"""
    s_m, s_s = src_px.mean(0), src_px.std(0) + 1e-3
    d_m, d_s = dst_px.mean(0), dst_px.std(0) + 1e-3
    return s_m, s_s, d_m, d_s

CFG = {
  'brown': dict(id=1, pre='b', mirror_c=642, side_outer=-1, leg_piv=[(222, 905), (378, 905)], head_piv=(330, 640),
                torso_piv=(300, 1046), up_piv=(168, 688), dn_in_piv=(447, 640), dn_out_anchor=(163, 590),
                ms='ms-arm-papa.png', ms_scale=1.30, ms_side='left', crease_trim=10, trim_rows=(744, 784),
                up_clip=((144, 618), (156, 666), 615),
                cap_off=-0.5, cap_edge=[(154, 600), (152, 612), (150.5, 620), (148, 627), (149, 633), (150, 640), (151.5, 646), (153.5, 652), (155, 657), (156, 661), (157, 666), (157, 672), (157.5, 678), (158, 684), (157, 690), (156.5, 694)],
                eyes=[(290.5, 482.5, 16.5, 18.5), (375.0, 482.0, 13.5, 18.0)], mouth_win=(272, 536, 404, 612), nose_bottom=548,
                lid_fur_dy=-16, iris_recolor=False),
  'panda': dict(id=2, pre='p', mirror_c=1290, side_outer=1, leg_piv=[(585, 908), (728, 908)], head_piv=(630, 662),
                torso_piv=(660, 1046), up_piv=(783, 700), dn_in_piv=(508, 652), dn_out_anchor=(788, 604),
                ms='ms-arm-panda.png', ms_scale=1.36, ms_side='right',
                cap_edge=[(795, 636), (795, 648), (794, 655), (795, 661), (794, 667), (792.5, 674), (790.5, 680), (789.5, 686), (788.5, 692), (787.5, 698), (787, 702)],
                cap_off=0.5, up_clip_poly=[(791, 656), (791, 660), (792, 666), (790, 672), (787.5, 678), (787, 684), (786.5, 690), (786, 694)],
                eyes=[(577.0, 510.5, 15.5, 17.5), (663.0, 511.0, 19.0, 19.0)], mouth_win=(578, 558, 700, 632), nose_bottom=566,
                lid_fur_dy=0, iris_recolor=False),
}

def make_lowered_arm(c, up):
    """Outer lowered arm from the model sheet, placed on the rig canvas.
    Two versions: 'soft' (at rest: the top of the sleeve melts into the hoodie and the crease
    line only starts at the armpit, so nothing reads as a backpack strap) and 'crisp'
    (outlined all round, drawn on top while the arm swings away from the body)."""
    ms = Image.open(WK + '/' + c['ms'])
    sc = c['ms_scale']
    ms = ms.resize((round(ms.width * sc), round(ms.height * sc)), Image.LANCZOS)
    ms = ms.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    mr = np.array(ms).astype(np.float32)
    mh, mw = mr.shape[:2]
    ma = mr[..., 3]
    # colour match purple + fur to this bear's raised arm
    up_rgb = cut[up & (ALPHA > 200)][:, :3].astype(np.float32)
    def ispurple(px): return (px[:, 2] > px[:, 1] + 40) & (px[:, 0] > px[:, 1] + 5)
    flat = mr[..., :3].reshape(-1, 3); fa = ma.reshape(-1) > 200
    for sel_src, sel_dst in ((ispurple(flat) & fa, ispurple(up_rgb)), (~ispurple(flat) & fa & (flat.mean(1) > 40), ~ispurple(up_rgb) & (up_rgb.mean(1) > 40))):
        sm, ss, dm, ds = lin_match(flat[sel_src], up_rgb[sel_dst])
        k = np.clip(ds / ss, 0.7, 1.4)
        flat[sel_src] = (flat[sel_src] - sm) * k + dm
    mr[..., :3] = flat.reshape(mh, mw, 3).clip(0, 255)
    left = c['ms_side'] == 'left'
    # shoulder cap: cut deeper toward the crease
    yy, xx = np.mgrid[0:mh, 0:mw]
    f = np.clip(xx / (mw - 1), 0, 1) if left else np.clip(1 - xx / (mw - 1), 0, 1)
    cap = 34 * sc * f ** 1.7
    ma = np.where(yy >= cap, ma, 0)
    ax, ay = c['dn_out_anchor']
    ox = int(round(ax - (mw * 0.30 if left else mw * 0.70))); oy = int(round(ay - 6))
    ma0 = ma.copy()
    # optionally slim the straight-cut inner side of the upper sleeve (Papa: so his chest G shows),
    # easing back to full width at the cuff
    trim = c.get('crease_trim', 0)
    if trim:
        y1, y2 = c['trim_rows']
        tr = trim * np.clip((y2 - (oy + yy)) / float(y2 - y1), 0, 1)
        col = np.where((ma > 0).any(0))[0]
        edge0 = col.max() if left else col.min()
        trim_m = (xx > edge0 - tr) if left else (xx < edge0 + tr)
        ma = np.where(trim_m, 0, ma)
    base_rgb = np.zeros((H, W, 3), np.uint8); base_a = np.zeros((H, W), np.uint8)
    base_rgb[oy:oy + mh, ox:ox + mw] = mr[..., :3].astype(np.uint8)
    base_a[oy:oy + mh, ox:ox + mw] = ma.astype(np.uint8)
    pts = [(ox + X, oy + cap[0, X] + 1) for X in range(mw) if ma[:, X].max() > 0]
    if not left: pts = pts[::-1]
    col_has = np.where((ma0 > 0).any(0))[0]
    cx_edge = col_has.max() if left else col_has.min()
    rows = np.where(ma0[:, cx_edge] > 0)[0]
    crease_pts = []
    for y in range(int(cap[0, cx_edge]), int(rows.max()) if len(rows) else mh, 4):
        xs = np.where(ma[y] > 0)[0]
        if len(xs): crease_pts.append((ox + (xs.max() - 0.8 if left else xs.min() + 0.8), oy + y))
    lit = base_a > 0
    # crisp
    crisp_rgb, crisp_a = base_rgb.copy(), base_a.copy()
    outline(crisp_rgb, crisp_a, pts, 3.0); crisp_a[~lit] = 0
    outline(crisp_rgb, crisp_a, crease_pts, 2.6); crisp_a[~lit] = 0
    # soft
    arm_pit = oy + int(0.36 * mh)
    soft_rgb, soft_a = base_rgb.copy(), base_a.copy()
    low = [p for p in crease_pts if p[1] >= arm_pit - 8]
    if len(low) >= 2:
        outline(soft_rgb, soft_a, low, 2.6); soft_a[~lit] = 0
    # distance in from the inner edge, row by row
    has = (base_a > 0).any(1)
    edge_x = np.full(H, np.nan, np.float32)
    for y in np.where(has)[0]:
        xs = np.where(base_a[y] > 0)[0]
        edge_x[y] = xs.max() if left else xs.min()
    edge_x = np.where(np.isnan(edge_x), 0, edge_x)
    d_in = ((edge_x[:, None] - XX) if left else (XX - edge_x[:, None])).astype(np.float32)
    r_in = np.clip(d_in / 16.0, 0, 1)
    r_in = r_in + (1 - r_in) * np.clip((YY - arm_pit) / 26.0, 0, 1)
    capline = np.full(W, -1e4, np.float32)
    capline[ox:ox + mw] = oy + cap[0]
    r_cap = np.clip((YY - capline[None, :]) / 12.0, 0, 1)
    soft_a = (soft_a * np.minimum(r_in, r_cap)).astype(np.uint8)
    # 'full': for an arm lifted well away from the body. The drawn arm tapers to a point at the top (it
    # tucks under the hoodie), which swung out reads as a thin cone. Here the upper arm keeps its full
    # width up to a rounded shoulder (a ball joint), warped row by row from the sleeve's own fabric, and
    # the arm pivots at the centre of that ball.
    rows_a = np.where((base_a > 128).any(1))[0]
    y_top = int(rows_a.min())
    xin = np.full(H, np.nan); xout = np.full(H, np.nan)
    for y in rows_a:
        xs = np.where(base_a[y] > 128)[0]
        if len(xs): xin[y], xout[y] = (xs.max(), xs.min()) if left else (xs.min(), xs.max())
    upper = np.arange(y_top, y_top + int(0.6 * (rows_a.max() - y_top)))
    o_up = xout[upper]
    o_ext = np.nanmin(o_up) if left else np.nanmax(o_up)
    y_b = int(upper[np.nanargmin(o_up) if left else np.nanargmax(o_up)])   # the elbow's widest row: no crease dips below the new edge
    x_t = float(xout[y_b])
    x_i = float(np.nanmedian(xin[y_top + 12:y_b]))
    r = abs(x_i - x_t) / 2; cxb = (x_i + x_t) / 2
    jy = y_top + r - 10
    full_rgb, full_a = base_rgb.copy(), base_a.copy()
    t_top = int(np.floor(jy - r))
    # per row: where the fabric starts inside the drawn outer outline (first non-dark pixel), smoothed
    lum_b = base_rgb.astype(np.float32).mean(2)
    s_out = np.full(H, np.nan)
    for y in rows_a:
        xs = np.where(base_a[y] > 200)[0]
        if not len(xs): continue
        seq = xs[::-1] if not left else xs
        lit_ = [x for x in seq if lum_b[y, x] > 75]
        if lit_: s_out[y] = lit_[0] + (1 if left else -1)
    def smooth(v, k=9):
        ok = ~np.isnan(v); out_ = v.copy()
        idx = np.where(ok)[0]
        out_[idx] = np.convolve(np.pad(v[idx], k // 2, mode='edge'), np.ones(k) / k, mode='valid')
        return out_
    s_out_s, xin_s = smooth(s_out), smooth(xin)
    # sample only from where the sleeve is already fairly wide, so the fabric is not smeared sideways
    wid = np.abs(xin_s - s_out_s)
    y_s0 = int(upper[np.where(wid[upper] >= 0.62 * np.nanmax(wid[upper]))[0][0]])
    for y in range(t_top, y_b + 1):
        if y < jy:
            hw = np.sqrt(max(r * r - (jy - y) ** 2, 0))
            t0, t1 = cxb - hw, cxb + hw
        else:
            t0, t1 = (x_t, xin_s[y]) if left else (xin_s[y], x_t)
        if not (t1 - t0 >= 1): continue
        sy = y_s0 + (y - t_top) * (y_b - y_s0) / float(y_b - t_top)
        y0_ = int(np.floor(sy)); fy = sy - y0_
        xs_t = np.arange(int(np.floor(t0)), int(np.ceil(t1)) + 1)
        acc = np.zeros((len(xs_t), 3), np.float32)
        for yy_, wy in ((y0_, 1 - fy), (min(y0_ + 1, y_b), fy)):
            s0, s1 = (s_out_s[yy_], xin_s[yy_]) if left else (xin_s[yy_], s_out_s[yy_])
            src = np.clip(s0 + (xs_t - t0) * (s1 - s0) / (t1 - t0), min(s0, s1), max(s0, s1))
            x0_ = np.floor(src).astype(int); fx = (src - x0_)[:, None]
            row = base_rgb[yy_].astype(np.float32)
            acc += wy * (row[x0_] * (1 - fx) + row[np.minimum(x0_ + 1, W - 1)] * fx)
        full_a[y] = 0                                   # the drawn wedge's tip must not poke out past the new shape
        full_rgb[y, xs_t] = acc.clip(0, 255).astype(np.uint8)
        cov = np.clip(np.minimum(xs_t - t0 + 0.5, t1 - xs_t + 0.5), 0, 1)
        full_a[y, xs_t] = (255 * cov).astype(np.uint8)
    warped = (YY >= t_top) & (YY < y_b - 4)
    blur = cv2.GaussianBlur(full_rgb, (5, 5), 0)
    full_rgb = np.where(warped[..., None], blur, full_rgb).astype(np.uint8)
    inset = 1.0
    fpts = []
    # outer side: follow the drawn edge up from below the elbow, easing onto the straight new edge
    for y in range(y_b + 22, int(jy), -3):
        xe = x_t if y <= y_b else float(xout[y]) if not np.isnan(xout[y]) else x_t
        e = np.clip((y - y_b) / 22.0, 0, 1)
        xe = x_t + (xe - x_t) * e
        fpts.append((xe + inset if left else xe - inset, y))
    angs = np.linspace(np.pi, 2 * np.pi, 24) if left else np.linspace(0, -np.pi, 24)
    for th in angs:
        fpts.append((cxb + (r - inset) * np.cos(th), jy + (r - inset) * np.sin(th)))
    fpts += [(q[0], q[1]) for q in crease_pts if q[1] > jy + 4]
    fl = full_a > 40
    full_a[~fl] = 0
    outline(full_rgb, full_a, fpts, 3.2); full_a[~fl] = 0
    return dict(soft_rgb=soft_rgb, soft_a=soft_a, crisp_rgb=crisp_rgb, crisp_a=crisp_a,
                full_rgb=full_rgb, full_a=full_a,
                base_a=base_a, left=left, pivot=(float(cxb), float(jy)))


# hips: never wider than the bottom of the hoodie, so the arms (or, with an arm up, the hoodie side)
# stay the outer edge of the bear. Each side runs from the hoodie side at the hem into the top of the leg.
HIP_Y0, HIP_Y1 = 840, 906
HIP_X = {'brown': ((153, 157), (475, 445)), 'panda': ((497, 511), (793, 791))}   # (x at y0, x at y1) left, right
def hip_lines(name):
    (l0, l1), (r0, r1) = HIP_X[name]
    ys = np.arange(HIP_Y0, HIP_Y1 + 1)
    e = ((ys - HIP_Y0) / (HIP_Y1 - HIP_Y0)) ** 2           # stay at hoodie width, then curve into the leg
    return ys, l0 + (l1 - l0) * e, r0 + (r1 - r0) * e
def hip_outside(name):
    ys, lx, rx = hip_lines(name)
    L = np.full(H, -1e4); R = np.full(H, 1e4)
    L[ys] = lx; R[ys] = rx
    return (XX < L[:, None]) | (XX > R[:, None])

for name, c in CFG.items():
    m = M[name]; me = owner == c['id']; pre = c['pre']
    # ---------------- legs ----------------
    bottom = m['bottom']
    for i, (key, piv) in enumerate(zip(('legL', 'legR'), c['leg_piv'])):
        leg = m[key]
        xs = np.where(leg.any(0))[0]
        ext = me & (XX >= xs.min()) & (XX <= xs.max()) & (YY >= bottom[None, :] - 30) & (YY <= bottom[None, :] + 1)
        ext &= ~m['arm_dn'] & ~m['arm_up']
        # split ext between legs at the split column
        split = 303 if name == 'brown' else 652
        ext &= (XX < split) if key == 'legL' else (XX >= split)
        reg = leg | ext
        rgb = RGB.copy()
        bad = reg & (purple | (lum < 45) & ext)        # hoodie pixels in the hidden top
        rgb = telea(rgb, bad & ext, 9)
        a = np.where(reg, ALPHA, 0).astype(np.uint8)
        a[ext] = 255
        a[hip_outside(name)] = 0
        kv = np.ones((3, 1), np.uint8)                 # no one-pixel-high whiskers
        a[~cv2.dilate(cv2.erode((a > 0).astype(np.uint8), kv), kv).astype(bool)] = 0
        export(f'{pre}-leg-{"l" if key == "legL" else "r"}', rgb, a, piv, 10 + i, name)
        legs_a = a.copy() if i == 0 else np.maximum(legs_a, a)

    # ---------------- torso ----------------
    t = m['torso'].copy()
    rgb = RGB.copy(); a = np.where(t, ALPHA, 0).astype(np.uint8)
    # keep the neck/chin fur under the head so small head tilts show fur, not holes
    neck = m['head'] & (YY >= (548 if name == 'brown' else 566))
    a[neck] = ALPHA[neck]
    # (a) outer shoulder seam: purple under the raised arm's root
    seam = m['arm_up'] & dil(t, 16) & (YY > 560)
    rgb = np.where(seam[..., None], telea(rgb, seam, 9), rgb)
    a[seam] = 255
    # (b) outer shoulder silhouette: follow the hood's own outline, then meet the lowered arm
    # sloped shoulder: from under the head, down and out into the top of the lowered arm
    # (the hood's full width made a tall box beside the head that read as a backpack)
    # the silhouette is the lowered arm's own outer edge (2px inside it), carried on up under the head,
    # so at rest no hoodie shows outside the sleeve (that band read as a backpack)
    arm = make_lowered_arm(c, m['arm_up'])
    A = arm['base_a'] > 128
    atop = int(np.where(A.any(1))[0].min())
    # below the shoulder the sleeve flares out past the body: there the side runs straight down to the
    # first clean row of the hoodie's own side (no step where the old cuff was)
    y_end = 760 if name == 'brown' else 778
    rx = np.where(a[y_end] > 128)[0]
    xn = rx.min() if arm['left'] else rx.max()
    ys_ = np.arange(atop + 8, y_end + 1)
    ex = np.array([(np.where(A[y])[0].min() if arm['left'] else np.where(A[y])[0].max()) for y in ys_], np.float32)
    ex += 2 if arm['left'] else -2
    ex = np.maximum(ex, xn) if arm['left'] else np.minimum(ex, xn)
    ex = np.convolve(np.pad(ex, 6, mode='edge'), np.ones(13) / 13, mode='valid')
    slope = np.polyfit(ys_[:30], ex[:30], 1)[0]
    ys_up = np.arange(540, atop + 8)
    x_up = ex[0] + slope * (ys_up - ys_[0])
    sh = [(float(x), int(y)) for x, y in zip(x_up[::6], ys_up[::6])] + [(float(x), int(y)) for x, y in zip(ex[::6], ys_[::6])]
    if sh[-1][1] != y_end: sh.append((float(ex[-1]), int(y_end)))
    vis = [q for q in sh if q[1] >= atop - 22]          # outline only where it can show (between head and arm, and when the arm is up)
    sx = np.interp(np.arange(H), [q[1] for q in sh], [q[0] for q in sh])
    yr = (YY >= sh[0][1]) & (YY <= sh[-1][1])
    dist = (XX - sx[:, None]) * (1 if name == 'brown' else -1)        # >0 inside the body
    # shoulder cap for the raised arm: the art's own hood/shoulder outside the new line (plus a feathered
    # strip inside it, over the outline); drawn only while that arm is up, so the sleeve meets the body as drawn
    cap_rgb = rgb.copy()
    cap_a = np.where(yr, a.astype(np.float32) * np.clip((6.0 - dist) / 3.5, 0, 1), 0).astype(np.uint8)
    # under the raised sleeve's root use the original drawing (not the smeared fill), so the root's
    # soft edge blends into an identical copy of itself: no seam line on the sleeve
    cap_rgb[seam] = RGB[seam]
    cap_a[seam] = 255
    # the seam band can catch a sliver of the drawn paw's outline beside the head: it peeks out when
    # the paw tips during the wave, so keep only the cap's main body
    n_c, lab_c, st_c, _ = cv2.connectedComponentsWithStats((cap_a > 0).astype(np.uint8), connectivity=8)
    if n_c > 2:
        drop = lab_c != 1 + int(np.argmax(st_c[1:, cv2.CC_STAT_AREA]))
        print(name, 'cap strays dropped:', int((drop & (cap_a > 0)).sum()), 'px')
        cap_a[drop] = 0
    outside = yr & (dist < -1.0)
    a[outside] = 0
    shade = yr & (dist >= 0) & (dist < 12) & (a > 0)
    k = 1 - 0.16 * np.clip(1 - dist / 12, 0, 1)
    rgb[shade] = (rgb[shade] * k[shade][:, None]).astype(np.uint8)
    outline(rgb, a, vis, 3.0)
    a[outside & ~dil(~outside, 2)] = 0
    # drop stray slivers left from the raised arm
    n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8), connectivity=8)
    if n > 2:
        big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        a[lab != big] = 0
    # (c) inner side behind the lowered inner arm: mirror the cleaned outer side
    dn = m['arm_dn']
    mc = c['mirror_c']
    src_x = np.clip(mc - XX, 0, W - 1)
    o_rgb, o_a = rgb.copy(), a.copy()
    head_d = dil(m['head'], 3)
    src_ok = (o_a[YY, src_x] > 0) & ~head_d[YY, src_x]
    mir_rgb = o_rgb[YY, src_x]
    # the whole inner side past the old arm crease (eats the crease outline, continues down past the hem)
    crs = m['crease']
    cx_ = np.interp(np.arange(H), [q[1] for q in crs], [q[0] for q in crs])
    beyond = (XX > cx_[:, None] - 15) if name == 'brown' else (XX < cx_[:, None] + 15)
    hy0_ = 545 if name == 'brown' else 562
    head_kept = m['head'] & ((YY <= hy0_) | dil(ero(m['head'] & ~purple, 3), 4))   # what the head part really keeps
    reg = dn | (beyond & (YY >= 548) & (YY <= 1000) & ~head_kept)
    # blend across the seam with the original so the mirrored half doesn't show a hard edge
    tb = np.clip(((XX - (cx_[:, None] - 15)) if name == 'brown' else ((cx_[:, None] + 15) - XX)) / 9.0, 0, 1)
    both = reg & src_ok & (o_a > 0)
    blend = (o_rgb * (1 - tb[..., None]) + mir_rgb * tb[..., None]).astype(np.uint8)
    rgb[reg] = mir_rgb[reg]
    rgb[both] = blend[both]
    a[reg] = np.where(src_ok, o_a[YY, src_x], 0)[reg]
    msx = mc - sx                                           # the outer silhouette, mirrored to the inner side
    inside_m = (XX < msx[:, None] - 1) if name == 'brown' else (XX > msx[:, None] + 1)
    hole = reg & ~src_ok & (YY < 762) & (inside_m | ~yr) & ((o_a > 0) | m['arm_dn'])
    rgb = np.where(hole[..., None], telea(rgb, hole, 9), rgb)
    a[hole] = 255
    # inner shoulder top: fill between the head and the mirrored hood, and outline the mirrored silhouette
    top_y = atop + 2
    gap = reg & inside_m & (YY >= sh[0][1]) & (YY <= top_y) & (a == 0)
    rgb = np.where(gap[..., None], telea(rgb, gap, 9), rgb)
    a[gap] = 255
    outline(rgb, a, [(mc - x, y) for x, y in vis if y <= top_y + 10], 3.0)
    out_m = reg & yr & ~inside_m & ~dil(inside_m, 2)
    a[out_m] = 0
    # thin near-vertical dark cracks (old sleeve edges) inside the mirrored half: paint them out
    L = rgb.astype(np.float32).mean(2)
    crack = (L < np.roll(L, 3, 1) - 35) & (L < np.roll(L, -3, 1) - 35)
    crack &= reg & ero(a > 0, 5) & (YY >= 580) & (YY <= 690)
    crack = dil(crack, 1) & ero(a > 0, 4)
    rgb = np.where(crack[..., None], telea(rgb, crack, 5), rgb)
    out_h = hip_outside(name)
    a[out_h] = 0
    ys, lx, rx = hip_lines(name)
    for xs_ in (lx, rx):
        outline(rgb, a, [(float(x), int(y)) for x, y in zip(xs_[6::4], ys[6::4])], 3.0)
    a[out_h & ~dil(~out_h, 2)] = 0
    # where the torso's bottom edge lies over a leg, fade it into the leg (a lean otherwise shows a straight seam)
    ab = a > 128
    rows = np.arange(H)[:, None]
    yb = np.where(ab.any(0), H - 1 - np.argmax(ab[::-1], 0), -1)          # last opaque row per column
    below_leg = np.zeros(W, bool)
    ok = (yb > 0) & (yb + 4 < H)
    below_leg[ok] = legs_a[(yb + 4)[ok], np.arange(W)[ok]] > 200
    dy = yb[None, :] - rows
    ramp = np.where(below_leg[None, :] & (dy >= 0) & (dy < 10) & (rows > 860), (dy + 1) / 11.0, 1.0)
    a = (a * ramp).astype(np.uint8)
    # drop one-pixel-high whiskers left where the cleaned edge meets the art's own side
    kv = np.ones((3, 1), np.uint8)
    a[~cv2.dilate(cv2.erode((a > 0).astype(np.uint8), kv), kv).astype(bool)] = 0
    export(f'{pre}-torso', rgb, a, c['torso_piv'], 20, name)
    torso_a = a.copy()
    export(f'{pre}-shoulder-up', cap_rgb, cap_a, c['torso_piv'], 44, name)

    # ---------------- raised (outer) arm ----------------
    up = m['arm_up']
    rgb = RGB.copy(); a = np.where(up, ALPHA, 0).astype(np.uint8)
    # a thin strip of hood rim came away with the arm on its body side: open it off
    ab = a > 0
    ys_, xs_ = np.where(ab)
    near_body = (XX > xs_.max() - 30) if name == 'brown' else (XX < xs_.min() + 30)
    thin = ab & ~dil(ero(ab, 5), 5) & near_body & dil(purple, 2)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(thin.astype(np.uint8), connectivity=8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] > 40: a[lab == i] = 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8), connectivity=8)
    if n > 2: a[lab != 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))] = 0
    # a lobe of hood rim sits past the sleeve's own body-side outline at the top of the root: it hides
    # under the shoulder cap when the arm is up, but pokes out above the shoulder mid-raise. Clip it
    # just outside that outline (a line through the outline's centre, +3.5 px keeps the dark stroke).
    if c.get('up_clip'):
        (lx0, ly0), (lx1, ly1), ytop = c['up_clip']
        line_x = lx0 + (YY - ly0) * (lx1 - lx0) / (ly1 - ly0) + 3.5
        keep = np.where(YY >= ytop, np.clip(line_x + 0.5 - XX, 0, 1), 1.0)
        a = (a * keep).astype(np.uint8)
    # (panda) the same: a sliver of hoodie past the sleeve's body-side outline, near the shoulder
    if c.get('up_clip_poly'):
        q = c['up_clip_poly']; qy = np.array([v[1] for v in q]); qx = np.array([v[0] for v in q])
        exq = np.interp(YY[:, 0], qy, qx)[:, None]
        inr = (YY >= qy[0]) & (YY <= qy[-1])
        keep = np.where(inr, np.clip(XX - (exq - 0.5) + 0.5, 0, 1), 1.0)
        a = (a * keep).astype(np.uint8)
    # soften the straight cut where the sleeve root meets the hoodie (only over solid torso)
    cutb = up & dil(m['torso'] & ~up, 2)
    dist = cv2.distanceTransform((~cutb).astype(np.uint8), cv2.DIST_L2, 5)
    fade = np.where((torso_a > 250) | (cap_a > 250), np.clip(dist / 12.0, 0, 1), 1.0)
    a_solid = a.copy()
    # while the raised drawing is swung down: the root part below the shoulder pivot only ever moves
    # into the body, so it keeps its soft edge (a hard edge shows as a straight seam line); above the
    # pivot it moves out over the background, so there it stays solid (no see-through)
    fade_s = np.where(YY >= c['up_piv'][1] - 4, fade, 1.0)
    a_semi = (a_solid * fade_s).astype(np.uint8)
    a = (a * fade).astype(np.uint8)
    # split off the paw so the wave can bend at the wrist: the paw is drawn first and the cuff
    # (with its top outline) laps over the paw's base, which runs on down under the cuff
    ab = a > 0
    cols = np.where(ab.any(0))[0]
    pur_up = ab & purple
    ctop = np.full(W, -1)
    for X in cols:
        r = np.where(pur_up[:, X])[0]
        if len(r): ctop[X] = r.min()
    okc = ctop > 0
    ctop_s = ctop.astype(np.float32)
    xs_ok = np.where(okc)[0]
    ctop_s[xs_ok] = cv2.medianBlur(ctop[xs_ok].astype(np.uint8 if ctop.max() < 256 else np.float32).reshape(1, -1), 5).ravel() if ctop.max() < 256 else ctop[xs_ok]
    ctop_s = np.where(okc, ctop_s, 1e4)
    split = ctop_s[None, :] - 4
    paw_m = ab & (YY < split)
    keep = n_ = cv2.connectedComponentsWithStats(paw_m.astype(np.uint8), connectivity=8)
    n_, lab_, st_, _ = keep
    if n_ > 2: paw_m &= lab_ == 1 + int(np.argmax(st_[1:, cv2.CC_STAT_AREA]))
    pcols = np.where(paw_m.any(0))[0]
    ext = np.zeros_like(ab)
    for X in pcols:
        y0 = int(split[0, X])
        if paw_m[max(0, y0 - 6):y0, X].any():            # only where the paw really meets the cuff
            ext[y0:y0 + 18, X] = True
    ext &= ero(ab, 3) & (a > 250) & dil(pur_up, 3)       # stays hidden under the opaque cuff
    hole = ext | (ab & ~paw_m & (YY >= split) & dil(ext, 6))
    paw_rgb = telea(np.where(paw_m[..., None], rgb, 0).astype(np.uint8), hole | (~paw_m & ~hole & ab), 7)
    paw_a = np.where(paw_m, a, 0).astype(np.uint8)
    paw_a[ext] = 255
    wx = float(pcols.mean()); wy = float(np.median(ctop_s[pcols])) + 6
    export(f'{pre}-paw-up', paw_rgb, paw_a, (wx, wy), 44, name)
    sleeve_a = np.where(paw_m, 0, a).astype(np.uint8)
    export(f'{pre}-arm-up', rgb, sleeve_a, c['up_piv'], 45, name)
    export(f'{pre}-arm-up-s', rgb, np.where(paw_m, 0, a_semi).astype(np.uint8), c['up_piv'], 45, name)
    # trimmed shoulder cap, for while the raised drawing is swung down (the solid sleeve is on then):
    # the full cap ends in a point of hood rim and a straight cut under the sleeve, which show once the
    # sleeve rotates away. Cut it just outside the drawn outline where the sleeve meets the shoulder,
    # so what shows is that drawn shoulder line, joined to the sleeve.
    ce = c['cap_edge']
    cy = np.array([q[1] for q in ce]); cxs = np.array([q[0] for q in ce])
    rows_ce = (YY >= cy[0]) & (YY <= cy[-1])
    ex = np.interp(YY[:, 0], cy, cxs)[:, None]
    off = c['cap_off']
    gone = rows_ce & ((XX < ex + off) if name == 'brown' else (XX > ex + off))
    capt_rgb, capt_a = cap_rgb.copy(), cap_a.copy()
    capt_a[gone] = 0                                     # (the cut runs along the art's own outline, so it keeps that edge)
    # ...plus a rounded joint of sleeve fabric round the shoulder pivot: as the sleeve swings down, a thin
    # V opens between its outline and the shoulder line, which reads as the arm coming away from the
    # body. The joint fills it, its outlined arc taking the shoulder line round into the sleeve.
    R = 27.0
    pxv, pyv = c['up_piv']
    dpv = np.hypot(XX - pxv, YY - pyv)
    disc = gone & (dpv <= R + 0.5)
    capt_rgb[disc] = RGB[disc]
    capt_a = np.where(disc, np.maximum(capt_a, (np.clip(R + 0.5 - dpv, 0, 1) * 255).astype(np.uint8)), capt_a).astype(np.uint8)
    angs = np.linspace(-np.pi / 2, -np.pi, 48) if name == 'brown' else np.linspace(-np.pi / 2, 0, 48)
    arc = [(pxv + (R - 1.2) * np.cos(t), pyv + (R - 1.2) * np.sin(t)) for t in angs]
    arc = [q for q in arc if gone[int(round(q[1])), int(round(q[0]))]]
    if len(arc) >= 2:
        kept2 = capt_a > 0
        outline(capt_rgb, capt_a, arc, 3.0); capt_a[~kept2] = 0
    export(f'{pre}-shoulder-up-t', capt_rgb, capt_a, c['torso_piv'], 44, name)

    export(f'{pre}-arm-out', arm['soft_rgb'], arm['soft_a'], arm['pivot'], 31, name)
    export(f'{pre}-arm-out-x', arm['crisp_rgb'], arm['crisp_a'], arm['pivot'], 31, name)
    export(f'{pre}-arm-out-f', arm['full_rgb'], arm['full_a'], arm['pivot'], 31, name)

    # ---------------- head + face ----------------
    hd = m['head']
    rgb = RGB.copy(); a = np.where(hd, ALPHA, 0).astype(np.uint8)
    # feather the straight cut at the bottom of the head (through chest fur)
    hy1 = (652 if name == 'brown' else 668)
    fe = np.clip((hy1 - YY) / 10.0, 0, 1)
    a = (a * np.where(purple, 1, fe)).astype(np.uint8)
    # below the cap, drop thin strokes (old sleeve outlines) that aren't part of the face/fur mass
    hy0 = 545 if name == 'brown' else 562
    hm = hd & ~purple
    thick = dil(ero(hm, 3), 4)
    a[(YY > hy0) & hd & ~thick] = 0
    face = dict(eyes=[], head=pre + '-head')
    for ei, (ex, ey, rx, ry) in enumerate(c['eyes']):
        opening = ((XX - ex) / rx) ** 2 + ((YY - ey) / ry) ** 2 <= 1.0
        white = opening & (mnc > 150) & (sat < 80) & (lum > 165)
        wm = white
        iris = opening & ~white
        ii = iris.astype(np.uint8)
        cnts, _ = cv2.findContours(ii, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cnts = sorted(cnts, key=cv2.contourArea, reverse=True)[:1]
        disc = np.zeros((H, W), np.uint8)
        cv2.drawContours(disc, cnts, -1, 1, -1); disc = disc.astype(bool) & opening
        ys, xs = np.where(opening)
        ell = ((ex, ey), (2 * rx, 2 * ry), 0.0)
        # eye-white base under the iris: median white with a soft top shadow
        wcol = np.median(RGB[wm & ~dil(disc, 1)], 0)
        top = ys.min(); hgt = ys.max() - top + 1
        sh = np.clip(1 - (YY - top) / (hgt * 0.45), 0, 1) * 0.16
        base = (wcol[None, None, :] * (1 - sh[..., None])).astype(np.uint8)
        under = dil(disc, 1) & opening
        rgb[under] = base[under]
        # iris layer
        irgb = RGB.copy()
        if c['iris_recolor']:
            l = lum.astype(np.float32)
            blue = disc & (B > R + 18)
            hi = np.clip((l - 110) / 90, 0, 1)[..., None]
            br = np.stack([l * 1.18 + 4, l * 0.76, l * 0.44], -1) * (1 - hi) + np.stack([l * 0.98 + 10, l * 0.80, l * 0.60], -1) * hi
            br = br.clip(0, 255)
            irgb[blue] = br[blue].astype(np.uint8)
        ia = np.where(disc, 255, 0).astype(np.uint8)
        iname = f'{pre}-iris-{"l" if ei == 0 else "r"}'
        export(iname, irgb, ia, (ex, ey), 41, name, attach=pre + '-head')
        # eye opening mask image (for clipping the iris + lids at runtime)
        oa = np.where(opening, 255, 0).astype(np.uint8)
        oname = f'{pre}-eye-{"l" if ei == 0 else "r"}'
        export(oname, np.full((H, W, 3), 255, np.uint8), oa, (ex, ey), 40.5, name, attach=pre + '-head', extra=dict(mask=True))
        # lid colour: fur just above the opening (or the panda's eye patch)
        ring = dil(opening, 10) & ~dil(opening, 5) & hd & ~purple
        if name == 'panda':
            lid = np.median(RGB[ring & (lum < 110) & (YY < ey)], 0).tolist()
            lid2 = np.median(RGB[ring & (lum < 110) & (YY > ey)], 0).tolist()
        else:
            fur = ring & (lum > 100) & (sat > 60)
            lid = np.median(RGB[fur & (YY < ey - ry * 0.2)], 0).tolist()
            lid2 = np.median(RGB[fur & (YY > ey + ry * 0.2)], 0).tolist()
        face['eyes'].append(dict(iris=iname, mask=oname, cx=ex, cy=ey, rx=rx, ry=ry, lid2=lid2,
                                 top=int(ys.min()), bottom=int(ys.max()), left=int(xs.min()), right=int(xs.max()), lid=lid))
    # ---- mouth: closed-mouth muzzle patch ----
    x0, y0, x1, y1 = c['mouth_win']
    win = (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)
    redish = (R > G + 35) & (R > B + 10)
    darkm = lum < 95
    mouth = win & (redish | darkm) & (YY > c['nose_bottom']) & ~purple
    n, lab, st, cen = cv2.connectedComponentsWithStats(mouth.astype(np.uint8), connectivity=8)
    big = np.argsort(-st[1:, cv2.CC_STAT_AREA])[:3] + 1
    mouth = np.isin(lab, big[st[big, cv2.CC_STAT_AREA] > 25])
    # the whole opening: the tongue's light highlights fail the colour test, and left out they stayed in as pink
    # sources for the fill (a pink smudge under the closed mouth)
    mouth = fill_holes(dil(mouth, 2) & win) & win & ~purple
    fillm = dil(mouth, 4) & win & hd & ~purple
    patch = rgb.copy()
    src_bad = purple | ~hd                            # never pull hoodie colours into the muzzle
    patch[src_bad] = cv2.blur(patch, (15, 15))[src_bad]
    patch = telea(patch, fillm | (src_bad & dil(fillm, 6)), 13)
    # faint grain so the fill does not look airbrushed flat
    rng = np.random.default_rng(7)
    grain = cv2.GaussianBlur(rng.normal(0, 3.2, (H, W)).astype(np.float32), (3, 3), 0.8)
    patch = np.where(fillm[..., None], (patch.astype(np.float32) + grain[..., None]).clip(0, 255), patch).astype(np.uint8)
    pa = np.where(fillm, 255, 0).astype(np.float32)
    pa = cv2.GaussianBlur(pa, (9, 9), 2.6)
    pa = np.where(dil(fillm, 4) & ~purple, pa, 0).astype(np.uint8)
    export(f'{pre}-mouth-closed', patch, pa, (0, 0), 42, name, attach=pre + '-head')
    ys, xs = np.where(mouth)
    face['mouth'] = dict(patch=f'{pre}-mouth-closed', left=int(xs.min()), right=int(xs.max()), top=int(ys.min()), bottom=int(ys.max()))
    faces[name] = face
    export(f'{pre}-head', rgb, a, c['head_piv'], 40, name)

man = dict(canvas=[W, H], parts=sorted(parts, key=lambda p: p['z']), faces=faces)
json.dump(man, open(OUT + '/rig.json', 'w'), indent=1)
open(OUT + '/rig.js', 'w').write('window.BEAR_RIG = ' + json.dumps(man) + ';\n')
print(len(parts), 'parts')
print(json.dumps(faces, indent=1)[:1500])
