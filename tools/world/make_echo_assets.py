"""
Cuts the Grave Echo art out of the painted mockup (assets/reference/grave_echo_mockup_original.png, 1254x1254):

  assets/ui/echo_pedestal.png      stone pedestal (cap, column, two base slabs, red gem, cross)
  assets/ui/echo_crystal.png       the big violet diamond crystal
  assets/ui/nameplate_left.png     ornate name plate: left skull cap with red streamer
  assets/ui/nameplate_right.png    ... right skull cap
  assets/ui/nameplate_band.png     ... plain strip that is stretched to fit any name
  assets/ui/nameplate_notch.png    ... bottom centre point with red gem (drawn over the band)
  assets/ui/eplate.png             small ornate "[E]" prompt plate (text is drawn by the game)

Run from the project root:   python3 tools/world/make_echo_assets.py
Needs: numpy, scipy, opencv-python, Pillow.
"""
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi

SRC = "assets/reference/grave_echo_mockup_original.png"
M = np.array(Image.open(SRC).convert("RGB")).astype(int)
H, W, _ = M.shape
R, G, B = M[..., 0], M[..., 1], M[..., 2]
lum = 0.3 * R + 0.59 * G + 0.11 * B
S = np.ones((3, 3), bool)
SCALE_PLATE = 0.15      # name plate / [E] plate
SCALE_OBJ = 0.16        # pedestal / crystal


def save(arr_rgb, mask, box, scale, path, feather=0.6):
    x0, y0, x1, y1 = box
    a = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), feather)
    rgba = np.dstack([arr_rgb, (np.clip(a, 0, 1) * 255)]).astype(np.uint8)[y0:y1, x0:x1]
    # premultiply before the area-average resize so edges do not pick up background colour
    f = rgba.astype(np.float32)
    f[..., :3] *= f[..., 3:] / 255.0
    w, h = max(1, round((x1 - x0) * scale)), max(1, round((y1 - y0) * scale))
    f = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
    al = f[..., 3:]
    f[..., :3] = np.where(al > 0.5, f[..., :3] * 255.0 / np.maximum(al, 1), 0)
    Image.fromarray(np.clip(f, 0, 255).astype(np.uint8), "RGBA").save(path)
    print(path, (w, h))


# ------------------------------------------------------------------ name plate + [E] plate
BX, BY = 200, 90                 # banner-crop origin in the mockup
def bbox(x0, y0, x1, y1):        # banner-crop coords -> mockup coords
    return (BX + x0, BY + y0, BX + x1, BY + y1)

nb = ((R >= 0.85 * B) & (lum > 12)) | (lum > 90) | ((R > 40) & (R > 1.3 * B)) | (lum < 10)
zone = np.zeros((H, W), bool)
x0, y0, x1, y1 = bbox(12, 196, 845, 462)
zone[y0:y1, x0:x1] = True
m = nb & zone
m = ndi.binary_closing(m, S, iterations=2)
m = ndi.binary_fill_holes(m)
m = ndi.binary_opening(m, S, iterations=1)
lab, n = ndi.label(m)
plate_mask = lab == lab[BY + 270, BX + 400]            # the plate body (inside the dark plate, left of the notch)

# erase the lettering "Grave Echo" (bright silver pixels on the dark plate)
tx0, ty0, tx1, ty1 = bbox(205, 232, 655, 308)
tb = np.zeros((H, W), bool); tb[ty0:ty1, tx0:tx1] = True
tm = ndi.binary_dilation((lum > 100) & tb, S, iterations=3)
bgr = cv2.cvtColor(M.astype(np.uint8), cv2.COLOR_RGB2BGR)
clean = cv2.inpaint(bgr, tm.astype(np.uint8) * 255, 6, cv2.INPAINT_TELEA)
plate_rgb = cv2.cvtColor(clean, cv2.COLOR_BGR2RGB)

# [E] plate: erase the lettering too
ex0, ey0, ex1, ey1 = bbox(360, 100, 500, 195)
eb = np.zeros((H, W), bool); eb[ey0:ey1, ex0:ex1] = True
em = ndi.binary_dilation(((R > 150) & (G > 90) & (B < 140) & eb) | ((lum > 120) & eb), S, iterations=3)
clean2 = cv2.inpaint(plate_rgb[..., ::-1].copy(), em.astype(np.uint8) * 255, 6, cv2.INPAINT_TELEA)
eplate_rgb = clean2[..., ::-1]

# e-plate mask: its own zone (above the name plate)
ez = np.zeros((H, W), bool)
x0, y0, x1, y1 = bbox(268, 0, 592, 212)
ez[y0:y1, x0:x1] = True
em2 = ndi.binary_closing(nb & ez, S, iterations=2)
em2 = ndi.binary_fill_holes(em2)
em2 = ndi.binary_opening(em2, S, iterations=1)
lab, n = ndi.label(em2)
eplate_mask = lab == lab[BY + 150, BX + 430]
save(eplate_rgb, eplate_mask, bbox(268, 0, 592, 212), SCALE_PLATE, "assets/ui/eplate.png")

# name plate pieces (rows 200..458)
LY0, LY1 = 200, 458
pm = plate_mask.copy()
pm[:BY + LY0] = False                                   # drop the [E] plate that touches the top rim
save(plate_rgb, pm, bbox(14, LY0, 330, LY1), SCALE_PLATE, "assets/ui/nameplate_left.png")
save(plate_rgb, pm, bbox(330, LY0, 372, LY1), SCALE_PLATE, "assets/ui/nameplate_band.png")
save(plate_rgb, pm, bbox(540, LY0, 842, LY1), SCALE_PLATE, "assets/ui/nameplate_right.png")
save(plate_rgb, pm, bbox(388, 300, 466, 376), SCALE_PLATE, "assets/ui/nameplate_notch.png")

# ------------------------------------------------------------------ pedestal + crystal
EX, EY = 440, 420
def ebox(x0, y0, x1, y1):
    return (EX + x0, EY + y0, EX + x1, EY + y1)

ped = np.zeros((H, W), bool)
for (a, b, c, d) in [(70, 375, 312, 432), (98, 432, 284, 588), (80, 586, 306, 628), (55, 626, 328, 692)]:
    ped[EY + b:EY + d, EX + a:EX + c] = True
save(M.astype(np.uint8), ped, ebox(55, 375, 328, 692), SCALE_OBJ, "assets/ui/echo_pedestal.png", feather=0.5)

cry = np.zeros((H, W), np.uint8)
pts = np.array([[EX + 192, EY + 146], [EX + 262, EY + 224], [EX + 190, EY + 354], [EX + 122, EY + 224]], np.int32)
cv2.fillPoly(cry, [pts], 1)
save(M.astype(np.uint8), cry.astype(bool), ebox(118, 142, 266, 358), SCALE_OBJ, "assets/ui/echo_crystal.png", feather=0.5)
