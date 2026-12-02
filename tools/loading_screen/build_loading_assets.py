"""
Splits the painted loading-screen mockup (assets/reference/loading_screen_original.png)
into separate, editable layers used by scenes/loading_screen.tscn:

  assets/backgrounds/loading_screen.png   1920x1080 painted scene with logo / bar / text removed
  assets/ui/loading_logo.png              logo, transparent background
  assets/ui/loading_bar_frame.png         ornate bar frame (transparent inside)  -> TextureProgressBar "over"
  assets/ui/loading_bar_back.png          dark bar interior                       -> TextureProgressBar "under"
  assets/ui/loading_bar_fill.png          blood-red fill                          -> TextureProgressBar "progress"
  assets/ui/loading_divider.png           cross + flourish line under the tip text

Run from the project root:   python3 tools/loading_screen/build_loading_assets.py
Needs: numpy, scipy, opencv-python, Pillow.
"""
import numpy as np, cv2
from scipy import ndimage as ndi
from PIL import Image

SRC = "assets/reference/loading_screen_original.png"
OUT_W, OUT_H = 1920, 1080
CROP_TOP = 20                      # rows removed from the top after scaling to 1920 wide (rest removed at the bottom)

bgr = cv2.imread(SRC)
rgb = bgr[..., ::-1].astype(int)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
lum = 0.3 * r + 0.59 * g + 0.11 * b
H, W = lum.shape
S = np.ones((3, 3), bool)


def region_mask(x0, y0, x1, y1, lum_thr=40, red=True, close=2, keep_min=150, grow=0):
    """Mask of the bright / red artwork pixels inside a box (holes filled)."""
    box = np.zeros((H, W), bool)
    box[y0:y1, x0:x1] = True
    m = lum > lum_thr
    if red:
        m |= (r > 80) & (g < 60) & (r > 2.0 * b) & (r > 3 * g)
    m &= box
    m = ndi.binary_closing(m, S, iterations=close)
    if grow:
        m = ndi.binary_dilation(m, S, iterations=grow)
    lab, n = ndi.label(m)
    if n:
        sizes = ndi.sum(m, lab, range(1, n + 1))
        keep = np.zeros_like(m)
        for i, s in enumerate(sizes):
            if s >= keep_min:
                keep |= lab == i + 1
        m = keep
    return ndi.binary_fill_holes(m)


# ---------- masks ----------
logo = region_mask(125, 30, 675, 360, lum_thr=85, grow=5, keep_min=3000)
text = region_mask(1195, 730, 1365, 766, lum_thr=60, grow=0)
bar = region_mask(1040, 758, 1512, 826, lum_thr=30, close=3, grow=0, keep_min=2000)
tag = region_mask(1115, 820, 1440, 852, lum_thr=60, grow=0)
div = region_mask(1140, 850, 1425, 912, lum_thr=25, red=True, close=1, keep_min=20)

ui_all = text | bar | tag | div
inpaint_mask = ndi.binary_dilation(logo | ui_all, S, iterations=5)

# ---------- clean background ----------
clean = cv2.inpaint(bgr, inpaint_mask.astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA)
# second pass: red specks the first pass dragged in from the logo's red flourishes
cr, cg, cb = clean[..., 2].astype(int), clean[..., 1].astype(int), clean[..., 0].astype(int)
speck = (cr > 18) & (cr > 1.5 * cg) & (cr > 1.25 * cb)
zone = np.zeros((H, W), bool)
zone[40:352, 300:640] = True   # (left tree branches are outside this zone)
speck = ndi.binary_dilation(speck & zone & ndi.binary_dilation(inpaint_mask, S, iterations=12), S, iterations=5)
clean = cv2.inpaint(clean, speck.astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA)
# the inpainted area is smooth: add a little matching grain so it does not look flat
rng = np.random.default_rng(7)
noise = rng.normal(0, 2.2, clean.shape[:2])[..., None]
clean = np.where(inpaint_mask[..., None], np.clip(clean + noise, 0, 255), clean).astype(np.uint8)

scale = OUT_W / W
tmp = cv2.resize(clean, (OUT_W, int(round(H * scale))), interpolation=cv2.INTER_CUBIC)
tmp = tmp[CROP_TOP:CROP_TOP + OUT_H]
cv2.imwrite("assets/backgrounds/loading_screen.png", tmp)
print("background", tmp.shape, "scale", scale)


def cut(mask_, box, feather=1.2, erode=0):
    x0, y0, x1, y1 = box
    m = mask_.copy()
    if erode:
        m = ndi.binary_erosion(m, S, iterations=erode)
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather)
    rgba = np.dstack([bgr[..., ::-1], (np.clip(a, 0, 1) * 255).astype(np.uint8)])
    return Image.fromarray(rgba[y0:y1, x0:x1].astype(np.uint8), "RGBA")


# ---------- logo ----------
ys, xs = np.where(logo)
lb = (xs.min() - 2, ys.min() - 2, xs.max() + 3, ys.max() + 3)
cut(logo, lb, erode=2).save("assets/ui/loading_logo.png")
print("logo box", lb)

# ---------- progress bar ----------
FX0, FY0, FX1, FY1 = 1046, 763, 1506, 821          # frame crop box (460 x 58)
IX0, IY0, IX1, IY1 = 1084, 777, 1468, 805          # interior of the bar (384 x 28), absolute px
frame = cut(bar, (FX0, FY0, FX1, FY1), feather=0.8)
fa = np.array(frame)
ix0, iy0, ix1, iy1 = IX0 - FX0, IY0 - FY0, IX1 - FX0, IY1 - FY0
fa[iy0:iy1, ix0:ix1, 3] = 0                          # cut the interior out of the frame
Image.fromarray(fa, "RGBA").save("assets/ui/loading_bar_frame.png")

back = np.zeros((FY1 - FY0, FX1 - FX0, 4), np.uint8)
back[iy0:iy1, ix0:ix1] = (4, 5, 10, 255)
Image.fromarray(back, "RGBA").save("assets/ui/loading_bar_back.png")

# fill: take the real red strip (x 1084..1366), then mirror-tile it to the full interior width
rs = rgb[IY0:IY1, 1084:1367].astype(np.uint8)
redness = ((rgb[IY0:IY1, 1084:1367, 0] > 100) & (rgb[IY0:IY1, 1084:1367, 1] < 110)).astype(np.float32)
alpha = np.ones(rs.shape[:2], np.float32)
alpha[:, :14] = np.clip(redness[:, :14] * 1.0, 0, 1)     # keep the rounded left cap of the original
strip = np.dstack([rs, (alpha * 255).astype(np.uint8)])
tile = np.concatenate([strip, strip[:, ::-1].copy()], axis=1)
tile[:, strip.shape[1]:, 3] = 255
width = IX1 - IX0
while tile.shape[1] < width:
    tile = np.concatenate([tile, tile[:, ::-1].copy()], axis=1)
Image.fromarray(tile[:, :width].astype(np.uint8), "RGBA").save("assets/ui/loading_bar_fill.png")
print("bar frame", frame.size, "interior offset", (ix0, iy0), "interior size", (ix1 - ix0, iy1 - iy0))

# ---------- divider ----------
dys, dxs = np.where(div)
db = (dxs.min() - 2, dys.min() - 2, dxs.max() + 3, dys.max() + 3)
# faint flourish lines are not caught by the threshold mask: build alpha from brightness instead
x0, y0, x1, y1 = 1145, 855, 1415, 910
sub = rgb[y0:y1, x0:x1]
sl = lum[y0:y1, x0:x1]
a = np.clip((np.maximum(sl, sub[..., 0] * 0.6) - 30) / 35.0, 0, 1)
# drop leftover fog haze: keep only blobs that are big enough or thin horizontal lines
lab_, n_ = ndi.label(a > 0.05, structure=np.ones((3, 3)))
for i_ in range(1, n_ + 1):
    comp = lab_ == i_
    yy, xx = np.where(comp)
    if comp.sum() < 12 or (xx.max() - xx.min() < 6 and yy.max() - yy.min() < 6 and comp.sum() < 30):
        a[comp] = 0
dv = np.dstack([sub.astype(np.uint8), (a * 255).astype(np.uint8)])
Image.fromarray(dv, "RGBA").save("assets/ui/loading_divider.png")
print("divider", dv.shape)
