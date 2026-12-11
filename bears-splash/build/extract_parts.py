#!/usr/bin/env python3
"""
Cut grobe-bears-logo.png into separately animatable parts for the splash scene.

    python3 bears-splash/build/extract_parts.py          (run from the repo root)

Writes bears-splash/parts/*.png (lossless masters), *.webp (what the page loads)
and parts.json / parts.js (position, size, pivot and stacking order of every
part, all in the logo's own 1386x730 pixel space).

The logo was drawn as one flat picture, so a few things have to be invented:
  * the side of each bear's hoodie that the big G / E letters cover,
  * the tops of the G and E that the bears' paws rest on,
  * a little hoodie "under" each arm, so lifting an arm does not open a hole.
The chest text on the brown bear's hoodie is copied from the panda's hoodie.

Every coordinate below was read off the logo by eye. When clean, rig-ready art
for the bears arrives this script is no longer needed: export each part as its
own PNG and update parts.json.

Requires: Pillow, numpy, opencv-python-headless.
"""
import json
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw

SRC = "grobe-bears-logo.png"
OUT = "bears-splash/parts"
DEBUG = os.environ.get("DEBUG_DIR")  # optional: write diagnostic images here

img = np.array(Image.open(SRC).convert("RGBA"))
H, W = img.shape[:2]
rgb = img[..., :3].copy()
R, G, B = (rgb[..., i].astype(np.int32) for i in range(3))
A = img[..., 3].copy()
lum = (R * 299 + G * 587 + B * 114) // 1000
yy, xx = np.mgrid[0:H, 0:W]


def interp_y(points, xs):
    px, py = zip(*points)
    return np.interp(xs, px, py)


def interp_x(points, ys):
    py, px = zip(*points)
    return np.interp(ys, py, px)


def poly_mask(points):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.array(points, np.int32)], 1)
    return m.astype(bool)


def refine_bottom(guess_pts, x0, x1, up=5, down=3):
    """Per column, snap a guessed arm/letter boundary to the bottom of the
    paw's dark outline. Returns an array bottom[x] (first row that is NOT arm)."""
    bottom = np.full(W, -1, np.int32)
    for x in range(x0, x1 + 1):
        g = int(round(interp_y(guess_pts, [x])[0]))
        ys = [y for y in range(g - up, g + down + 1) if lum[y, x] < 60]
        bottom[x] = (max(ys) + 1) if ys else g
    return bottom


# ---------------------------------------------------------------- clean up
# white showing between the legs, and the purple ground shadow baked under the feet
white = (R > 235) & (G > 235) & (B > 235)
leg_gaps = ((xx >= 160) & (xx <= 200) & (yy >= 595) & (yy <= 712)) | \
           ((xx >= 1150) & (xx <= 1215) & (yy >= 605) & (yy <= 712))
A[white & leg_gaps] = 0
pale = leg_gaps & (np.minimum(np.minimum(R, G), B) > 190)
A[pale] = 0
under_feet = (yy >= 690) & ((xx < 360) | (xx > 990))
shadowish = (((B - R) > 12) & (B > 45)) | ((lum > 150) & ((B - R) > -25))
A[under_feet & shadowish] = 0
alpha = A > 0

# ---------------------------------------------------------------- geometry
G_C, G_R = (357, 350), 107.5          # outer circle of the big "G"
g_d2 = (xx - G_C[0]) ** 2 + (yy - G_C[1]) ** 2
in_g = g_d2 <= G_R ** 2
# the G is not a perfect circle: take its lavender rim (and the dark line round it)
# where it bulges a few pixels past the fitted circle
g_rim = alpha & ~in_g & (g_d2 <= (G_R + 7) ** 2) & (xx < G_C[0]) & (yy >= 262) & (yy <= 452) \
    & (B > 190) & (G > 100)
g_rim |= cv2.dilate(g_rim.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool) \
    & alpha & ~in_g & (lum < 70) & (xx < G_C[0]) & (yy >= 262)
in_g |= g_rim

# where the brown bear's paw / cuff stops and the letters start
brown_arm_bottom = refine_bottom(
    [(250, 258), (290, 257), (296, 262), (302, 261), (308, 258), (314, 256), (320, 255), (326, 254),
     (332, 253), (338, 253), (344, 254), (350, 258), (356, 262), (362, 267), (368, 268), (374, 269),
     (380, 268), (386, 267), (392, 266), (398, 267), (404, 268), (410, 262), (416, 261), (422, 259),
     (428, 258), (434, 262), (440, 258), (446, 261), (452, 257), (512, 258), (518, 255), (524, 244),
     (530, 240), (545, 235)], 250, 545)
# where the panda's paw stops and the B / E start
panda_arm_bottom = refine_bottom(
    [(880, 250), (890, 252), (900, 262), (908, 270), (914, 272), (920, 275), (926, 278), (932, 280),
     (938, 281), (944, 278), (950, 265), (956, 264), (962, 271), (968, 274), (974, 275), (980, 276),
     (986, 274), (992, 277), (998, 279), (1004, 280), (1010, 279), (1016, 279), (1022, 278),
     (1028, 275), (1034, 275), (1040, 273), (1046, 270), (1052, 266), (1058, 259), (1064, 263),
     (1068, 262)], 880, 1068)
arm_bottom = np.where(brown_arm_bottom >= 0, brown_arm_bottom, panda_arm_bottom)
below_arms = yy >= np.where(arm_bottom[xx] >= 0, arm_bottom[xx], 0)

# right edge of the big "E" (it covers the panda's left side)
E_EDGE = [(255, 1067), (296, 1067), (297, 1053), (387, 1053), (388, 1066), (427, 1066),
          (428, 1063), (452, 1063)]
e_right = interp_x(E_EDGE, yy)

# the letter zone: everything the GROBE word can occupy
letters_zone = (xx >= 246) & (xx <= 1066) & (yy >= 238) & (yy <= 452) & below_arms
letters_zone &= ~((xx < G_C[0]) & ~in_g)          # left of the G's curve is bear
letters_zone &= ~((xx > 990) & (xx > e_right))     # right of the E is panda
GAMES_BOX = (560, 448, 765, 510)
PILL_BOX = (380, 520, 945, 622)
in_box = lambda b: (xx >= b[0]) & (xx < b[2]) & (yy >= b[1]) & (yy < b[3])
games = alpha & in_box(GAMES_BOX)
pill = alpha & in_box(PILL_BOX)
e_side = alpha & (xx >= 926) & (xx <= 948) & (yy >= 250) & (yy <= 296) & (B > R + 15) & (lum > 40)
letters_zone |= e_side
letters = alpha & letters_zone
brown = alpha & ~letters & ~games & ~pill & (xx < 600)
panda = alpha & ~letters & ~games & ~pill & (xx > 780)

# ---------------------------------------------------------------- arms
gold = (R > 170) & (G > 95) & (B < 110) & (R - B > 90)

# brown bear: the arm lies right of / below the line where cheek fur meets sleeve
BROWN_CHEEK = [(255, 282), (262, 270), (268, 262), (278, 250), (290, 236), (303, 222),
               (318, 207), (335, 192), (350, 180), (365, 168), (372, 160), (380, 148)]
brown_arm_region = poly_mask(BROWN_CHEEK + [(560, 148), (560, 285)])
brown_arm = brown & brown_arm_region & ~(gold & (xx < 320))
# near the cheek line, let colour decide: fur stays with the head, purple goes with the arm
near_cheek = poly_mask([(p[0] - 7, p[1]) for p in BROWN_CHEEK] +
                       [(p[0] + 7, p[1]) for p in reversed(BROWN_CHEEK)])
fur = (R - B > 40) & (lum > 60)
brown_arm &= ~(near_cheek & fur & (xx < 345))
brown_arm |= brown & near_cheek & (B > R + 10) & brown_arm_region

# panda: dark forearm + paw, under the white cheek fur
PANDA_CHEEK = [(995, 168), (1005, 182), (1015, 190), (1022, 200), (1030, 210), (1040, 220),
               (1050, 230), (1058, 240), (1066, 250)]
panda_arm_region = poly_mask([(875, 168)] + PANDA_CHEEK + [(1066, 300), (875, 300)])
white_fur = (lum > 140) & (np.abs(R - B) < 45)
panda_arm = panda & panda_arm_region & ~(white_fur & (xx > 985)) & ~(gold & (xx > 1055))

# ---------------------------------------------------------------- legs
BROWN_HIP, PANDA_HIP = 575, 592
OVERLAP = 26   # legs reach this far up behind the body so a bob never opens a gap
BROWN_SPLIT = [(BROWN_HIP - OVERLAP, 186), (600, 184), (615, 178), (730, 178)]
PANDA_SPLIT = [(PANDA_HIP - OVERLAP, 1186), (615, 1184), (625, 1182), (730, 1182)]
b_split = interp_x(BROWN_SPLIT, yy)
p_split = interp_x(PANDA_SPLIT, yy)
brown_leg_l = brown & (yy >= BROWN_HIP - OVERLAP) & (xx < b_split)
brown_leg_r = brown & (yy >= BROWN_HIP - OVERLAP) & (xx >= b_split)
panda_leg_l = panda & (yy >= PANDA_HIP - OVERLAP) & (xx < p_split)
panda_leg_r = panda & (yy >= PANDA_HIP - OVERLAP) & (xx >= p_split)
brown_body = brown & ~brown_arm & (yy < BROWN_HIP)
panda_body = panda & ~panda_arm & (yy < PANDA_HIP)


# ---------------------------------------------------------------- fills
HOODIE = (112, 32, 188)
NAVY = (24, 6, 56)


def inpaint(work_rgb, mask, radius=6):
    return cv2.inpaint(work_rgb, mask.astype(np.uint8), radius, cv2.INPAINT_TELEA)


def hoodie_fill(fill_mask, extra_mask=None, radius=9):
    """Inpaint a hidden stretch of hoodie. Letters and nearby text, strings and
    dark lines are painted hoodie-purple first so they cannot bleed in."""
    work = rgb.copy()
    work[letters & ~fill_mask] = HOODIE
    ring = cv2.dilate(fill_mask.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
    dark_fur = (lum < 90) & (B < R + 40)
    noisy = ring & ~fill_mask & ((lum < 55) | dark_fur | gold | (lum > 170) | ((R - B > 60) & (lum > 60)))
    m = fill_mask | noisy
    if extra_mask is not None:
        m |= extra_mask
    return inpaint(work, m, radius)


def row_profile_fill(fill_mask, x0, x1, y0, y1, sigma=5):
    """Flat hoodie fill whose colour follows, row by row, the median of the
    clean hoodie pixels in columns x0..x1 (skipping text, strings and fur)."""
    hoodie = (B > R + 30) & (B > 110) & (G < 90) & (lum > 35) & (lum < 125)
    rows = np.full((H, 3), np.nan)
    for y in range(y0, y1 + 1):
        sel = hoodie[y, x0:x1]
        if sel.sum() >= 6:
            rows[y] = np.median(rgb[y, x0:x1][sel], axis=0)
    ys = np.arange(H)
    for c in range(3):
        ok = ~np.isnan(rows[:, c])
        rows[:, c] = np.interp(ys, ys[ok], rows[ok, c])
    k = np.exp(-0.5 * (np.arange(-3 * sigma, 3 * sigma + 1) / sigma) ** 2)
    k /= k.sum()
    for c in range(3):
        rows[:, c] = np.convolve(np.pad(rows[:, c], 3 * sigma, mode="edge"), k, mode="valid")
    out = np.zeros_like(rgb)
    out[:] = rows[:, None, :].astype(np.uint8)
    return out


def draw_outline(canvas, alpha_canvas, pts, width=3.2, color=(14, 3, 30)):
    """Anti-aliased dark contour line, the same weight as the drawing's outlines."""
    S = 4
    layer = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(layer).line([(x * S, y * S) for x, y in pts], fill=255,
                               width=int(width * S), joint="curve")
    cov = np.array(layer.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255.0
    for c in range(3):
        canvas[..., c] = (canvas[..., c] * (1 - cov) + color[c] * cov).astype(np.uint8)
    on = cov > 0.02
    alpha_canvas[on] = np.maximum(alpha_canvas[on], (cov[on] * 255).astype(np.uint8))
    return on


def shade_toward(canvas, region, edge_x, width=16, strength=0.24, right=True):
    """Darken a band inside a body edge so the invented side reads as round."""
    d = (edge_x - xx) if right else (xx - edge_x)
    k = np.clip(1 - d / width, 0, 1) * strength
    k = np.where(region, k, 0)[..., None]
    canvas[:] = (canvas * (1 - k)).astype(np.uint8)


def match_scaled(tpl_box, search_box, cond):
    """Find scale + offset that maps a run of the panda's chest text onto the
    brown bear's (the brown bear's lettering is drawn a little larger)."""
    def binm(box):
        x0, y0, x1, y1 = box
        sub = rgb[y0:y1, x0:x1].astype(np.int32)
        return cond(sub[..., 0], sub[..., 1], sub[..., 2]).astype(np.float32)
    tpl, srch = binm(tpl_box), binm(search_box)
    best = (-1, None, None)
    for s in np.arange(0.98, 1.24, 0.01):
        t = cv2.resize(tpl, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
        if t.shape[0] > srch.shape[0] or t.shape[1] > srch.shape[1]:
            continue
        res = cv2.matchTemplate(srch, t, cv2.TM_CCORR_NORMED)
        _, sc, _, loc = cv2.minMaxLoc(res)
        if sc > best[0]:
            best = (sc, s, loc)
    sc, s, loc = best
    # brown = (panda - tpl_origin) * s + search_origin + loc
    return s, (search_box[0] + loc[0], search_box[1] + loc[1]), sc


def paste_text_row(canvas, tpl_box, src_box, search_box, cond, allowed):
    s, origin, score = match_scaled(tpl_box, search_box, cond)
    sx0, sy0, sx1, sy1 = src_box
    patch = rgb[sy0:sy1, sx0:sx1].astype(np.float32)
    pR, pG, pB = patch[..., 0], patch[..., 1], patch[..., 2]
    plum = 0.299 * pR + 0.587 * pG + 0.114 * pB
    glyph = (plum > 150) | ((pR > 170) & (pG > 120) & (pB < 130))
    near = cv2.dilate(glyph.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    m = (glyph | (near & (plum < 60))).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 0.7)
    patch = cv2.resize(patch, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    m = cv2.resize(m, (patch.shape[1], patch.shape[0]), interpolation=cv2.INTER_LINEAR)
    tx = int(round(origin[0] + (sx0 - tpl_box[0]) * s))
    ty = int(round(origin[1] + (sy0 - tpl_box[1]) * s))
    h, w = m.shape
    reg = canvas[ty:ty + h, tx:tx + w].astype(np.float32)
    ok = allowed[ty:ty + h, tx:tx + w][..., None]
    k = m[..., None] * ok
    canvas[ty:ty + h, tx:tx + w] = (reg * (1 - k) + patch * k).clip(0, 255).astype(np.uint8)
    return s, (tx, ty), score


out_rgb = rgb.copy()
out_a = A.copy()

# --- brown bear: hoodie side hidden by the G
BROWN_EDGE = [(255, 337), (300, 341), (446, 346), (470, 346)]
b_edge = interp_x(BROWN_EDGE, yy)
# round the shoulder off, so a lifted arm reveals a curve rather than a box corner
B_SH = (296, 244, 339, 282)          # shoulder curve from (x0, y0) down to (x1, y1)
brown_shoulder_cut = (xx >= B_SH[0]) & (xx <= 352) & \
    (yy < B_SH[1] + (B_SH[3] - B_SH[1]) * ((xx - B_SH[0]) / (B_SH[2] - B_SH[0])) ** 2)
brown_hidden = in_g & (xx >= 246) & (xx <= b_edge) & below_arms & (yy <= 460) & ~brown_shoulder_cut
chest_text = (xx >= 195) & (xx < 256) & (yy >= 288) & (yy <= 378) & \
             ((lum > 150) | (lum < 60) | gold)
fill = hoodie_fill(brown_hidden, chest_text)
out_rgb[brown_hidden] = fill[brown_hidden]
out_a[brown_hidden] = 255
shade_toward(out_rgb, brown_hidden, b_edge, right=True)
# finish the chest lettering ("GR" -> "GROBE", "GA" -> "GAMES") from the panda's hoodie
is_white = lambda r, g, b: (r > 205) & (g > 205) & (b > 205)
is_yellow = lambda r, g, b: (r > 185) & (g > 135) & (b < 110)
text_info = [
    # template = panda "GR" / "GA"; source = the letters that follow them
    paste_text_row(out_rgb, (1098, 318, 1128, 352), (1127, 318, 1203, 355),
                   (195, 290, 262, 342), is_white, brown_hidden),
    paste_text_row(out_rgb, (1084, 352, 1120, 384), (1120, 350, 1184, 390),
                   (196, 334, 262, 376), is_yellow, brown_hidden),
]
curve = [(x, B_SH[1] + (B_SH[3] - B_SH[1]) * ((x - B_SH[0]) / (B_SH[2] - B_SH[0])) ** 2)
         for x in np.linspace(B_SH[0] + 14, B_SH[2], 12)]
edge_pts = curve + [(float(interp_x(BROWN_EDGE, [y])[0]), y) for y in range(B_SH[3] + 4, 462, 4)]
brown_body |= draw_outline(out_rgb, out_a, edge_pts) & (xx > 300) & (xx < 352)
brown_body |= brown_hidden
brown_body |= (np.abs(xx - b_edge) <= 3) & (yy >= B_SH[3]) & (yy <= 462) & (out_a > 0) & ~games & ~pill

# --- panda: hoodie side hidden by the E
PANDA_EDGE = [(258, 1009), (350, 1004), (452, 1002)]
p_edge = interp_x(PANDA_EDGE, yy)
P_SH = (1066, 236, 1007, 292)
panda_shoulder_cut = (xx >= 996) & (xx <= P_SH[0] + 2) & \
    (yy < P_SH[1] + (P_SH[3] - P_SH[1]) * ((P_SH[0] - xx) / (P_SH[0] - P_SH[2])).clip(0) ** 2)
panda_hidden = (xx >= p_edge) & (xx <= e_right) & (yy >= 250) & (yy <= 452) & below_arms \
    & ~panda_shoulder_cut
fill = row_profile_fill(panda_hidden, 1060, 1235, 250, 455)
out_rgb[panda_hidden] = fill[panda_hidden]
out_a[panda_hidden] = 255
shade_toward(out_rgb, panda_hidden, p_edge, right=False)
curve = [(x, P_SH[1] + (P_SH[3] - P_SH[1]) * ((P_SH[0] - x) / (P_SH[0] - P_SH[2])) ** 2)
         for x in np.linspace(P_SH[0] - 12, P_SH[2], 12)]
edge_pts = curve + [(float(interp_x(PANDA_EDGE, [y])[0]), y) for y in range(P_SH[3] + 4, 456, 4)]
panda_body |= draw_outline(out_rgb, out_a, edge_pts) & (xx > 990) & (xx < 1062)
panda_body |= panda_hidden | ((np.abs(xx - p_edge) <= 3) & (yy >= P_SH[3]) & (yy <= 456) & (out_a > 0))

# --- tidy the arms' lower edges: slivers of letter colour picked up under the paws
letter_tint = ((B > 170) & (G > 90) & (R > 120)) | ((R > 180) & (B > 80) & (G < 140) & (R - B > 40))
lip_slivers = np.zeros((H, W), bool)
for arm, bottom in ((brown_arm, brown_arm_bottom), (panda_arm, panda_arm_bottom)):
    lip = (yy >= np.where(bottom[xx] >= 0, bottom[xx] - 10, H)) & (yy < 300)
    lip_slivers |= arm & lip & letter_tint
    arm &= ~(lip & letter_tint)
brown_body &= ~lip_slivers          # they belong to the letters underneath
panda_body &= ~lip_slivers

# --- hoodie under each arm, shown only when the arm lifts off it
brown_under = brown_arm & (yy >= 244) & (xx <= 345) & ~brown_shoulder_cut
panda_under = panda_arm & (xx >= 1000) & (yy >= 232) & ~panda_shoulder_cut
under_rgb = np.zeros_like(out_rgb)
for under in (brown_under, panda_under):
    fill = hoodie_fill(under, radius=7)
    under_rgb[under] = fill[under]

# --- cheek fur and hood strings that sit in front of each arm
def band(line, side, width):
    pts = [(x + side * width, y) for x, y in line]
    return poly_mask(line + list(reversed(pts)))


brown_cheek = brown_body & band(BROWN_CHEEK, -1, 46) & (yy >= 140) & (yy <= 290)
brown_cheek |= brown_body & gold & (xx >= 278) & (xx <= 315) & (yy >= 228) & (yy <= 270)
panda_cheek = panda_body & band(PANDA_CHEEK, +1, 46) & (yy >= 160) & (yy <= 262)

# --- letter tops hidden under the paws
hidden_letter = np.zeros((H, W), bool)
hidden_letter |= in_g & ~below_arms & (xx >= 300) & (xx <= 447) & alpha
hidden_letter |= ~below_arms & (xx >= 448) & (xx <= 590) & (yy >= 261) & alpha
hidden_letter |= ~below_arms & (xx >= 940) & (xx <= 1064) & (yy >= 259) & alpha
work = rgb.copy()
work[~letters] = NAVY
fill = inpaint(work, hidden_letter, 5)
letter_rgb = rgb.copy()
letter_rgb[hidden_letter] = fill[hidden_letter]
letters_full = letters | hidden_letter | lip_slivers

# ---------------------------------------------------------------- export
os.makedirs(OUT, exist_ok=True)
manifest = {"canvas": [W, H], "parts": []}


def export(name, mask, src_rgb, src_a=None, pivot=None, z=0, group=None):
    if src_a is None:
        src_a = out_a
    ys, xs = np.where(mask)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    sub = mask[y0:y1, x0:x1]
    rgba[..., :3] = src_rgb[y0:y1, x0:x1]
    rgba[..., 3] = np.where(sub, src_a[y0:y1, x0:x1], 0)
    Image.fromarray(rgba).save(f"{OUT}/{name}.png", optimize=True)
    manifest["parts"].append({
        "name": name, "group": group, "z": z,
        "x": int(x0), "y": int(y0), "w": int(x1 - x0), "h": int(y1 - y0),
        "pivot": [int(p) for p in pivot] if pivot else None,
    })


# z: higher is in front.  Bodies sit behind the letters, the paws rest on top of
# them, and a strip of cheek fur stays in front of each arm.
export("brown-leg-l", brown_leg_l, out_rgb, pivot=(100, BROWN_HIP), z=10, group="brown")
export("brown-leg-r", brown_leg_r, out_rgb, pivot=(262, BROWN_HIP), z=11, group="brown")
export("brown-under", brown_under, under_rgb, np.full((H, W), 255, np.uint8), z=12, group="brown")
export("brown-body", brown_body, out_rgb, pivot=(180, 705), z=14, group="brown")
export("brown-arm", brown_arm, rgb, pivot=(272, 266), z=50, group="brown")
export("brown-cheek", brown_cheek, rgb, z=52, group="brown")
export("panda-leg-l", panda_leg_l, out_rgb, pivot=(1090, PANDA_HIP), z=20, group="panda")
export("panda-leg-r", panda_leg_r, out_rgb, pivot=(1282, PANDA_HIP), z=21, group="panda")
export("panda-under", panda_under, under_rgb, np.full((H, W), 255, np.uint8), z=22, group="panda")
export("panda-body", panda_body, out_rgb, pivot=(1185, 705), z=24, group="panda")
export("panda-arm", panda_arm, rgb, pivot=(1062, 262), z=51, group="panda")
export("panda-cheek", panda_cheek, rgb, z=53, group="panda")
SPLITS = [("letter-g", 246, 447), ("letter-r", 447, 591), ("letter-o", 591, 788),
          ("letter-b", 788, 939), ("letter-e", 939, 1067)]
la = A.copy()
la[hidden_letter] = 255
for i, (name, x0, x1) in enumerate(SPLITS):
    m = letters_full & (xx >= x0) & (xx < x1)
    ys, xs = np.where(m)
    export(name, m, letter_rgb, la, pivot=((x0 + x1) // 2, int(ys.max())), z=30 + i, group="word")
export("games", games, rgb, A, pivot=(662, 480), z=40, group="word")
export("pill", pill, rgb, A, pivot=(662, 571), z=41, group="word")

# PNG masters (for game engines / editors) + small WebP copies the web page loads
for part in manifest["parts"]:
    Image.open(f"{OUT}/{part['name']}.png").save(f"{OUT}/{part['name']}.webp", quality=90,
                                                  method=6, alpha_quality=100)
manifest["ext"] = "webp"
with open(f"{OUT}/parts.json", "w") as f:
    json.dump(manifest, f, indent=1)
# the same manifest as a script, so the page also works when opened straight from disk
with open(f"{OUT}/parts.js", "w") as f:
    f.write("window.BEAR_PARTS = " + json.dumps(manifest) + ";\n")
print("chest text rows (scale, origin, match):", text_info)
print(f"wrote {len(manifest['parts'])} parts")

if DEBUG:
    os.makedirs(DEBUG, exist_ok=True)
    lab = np.zeros((H, W, 3), np.uint8)
    for m, c in [(brown_body, (200, 120, 40)), (brown_arm, (255, 60, 60)), (brown_leg_l, (120, 80, 20)),
                 (brown_leg_r, (160, 110, 40)), (panda_body, (90, 90, 90)), (panda_arm, (60, 200, 255)),
                 (panda_leg_l, (40, 40, 40)), (panda_leg_r, (70, 70, 70)), (letters_full, (170, 60, 230)),
                 (games, (240, 200, 40)), (pill, (220, 220, 255))]:
        lab[m] = c
    Image.fromarray(lab).save(f"{DEBUG}/labels.png")
