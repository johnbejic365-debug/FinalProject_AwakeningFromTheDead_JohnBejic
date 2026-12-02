"""
Builds assets/ui/inventory_frame.png from the painted inventory mockup
(assets/reference/inventory_mockup_original.png, 1637x961).

The ornate panel is cut out of the screenshot (the HUD / graveyard behind it is removed) and ALL TEXT is
erased from it. The sword slot, icons, divider lines and the red CLOSE button plate stay painted in;
every word is a real Label in scripts/main.gd so it can be edited in Godot.

Run from the project root:   python3 tools/hud/make_inventory_frame_v2.py
Needs: numpy, scipy, opencv-python, Pillow.
"""
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi

SRC = "assets/reference/inventory_mockup_original.png"
M = np.array(Image.open(SRC).convert("RGB")).astype(int)
H, W, _ = M.shape
R, G, B = M[..., 0], M[..., 1], M[..., 2]
lum = 0.3 * R + 0.59 * G + 0.11 * B
S = np.ones((3, 3), bool)
OX, OY = 300, 180          # origin used for the zone boxes below


def box(x0, y0, x1, y1, ox=OX, oy=OY):
    b = np.zeros((H, W), bool)
    b[oy + y0:oy + y1, ox + x0:ox + x1] = True
    return b


# ---------- 1) cut the panel out of the background ----------
nb = ((R >= 0.85 * B) & (lum > 12)) | (lum > 90) | ((R > 40) & (R > 1.3 * B)) | (lum < 10)
body = box(75, 85, 962, 640)
orn = (box(380, 0, 660, 100) | box(10, 60, 205, 420) | box(838, 60, 1030, 420)
       | box(30, 560, 205, 690) | box(838, 560, 1010, 690) | box(465, 600, 585, 700))
m = body | (nb & orn)
# strip leftover blue graveyard / grass bits that hang around the corner ornaments
gem = box(15, 245, 55, 292) | box(965, 245, 1010, 292)
bgish = ((B > 1.5 * R + 15) & (lum < 85) & ~body & ~gem) | ((G > R) & (G > 0.9 * B) & (lum > 20) & ~body)
m &= ~bgish
m = ndi.binary_closing(m, S, iterations=2)
m = ndi.binary_fill_holes(m)
m = ndi.binary_opening(m, S, iterations=1)
lab, n = ndi.label(m)
m = lab == lab[OY + 300, OX + 500]

# ---------- 2) erase every piece of text ----------
red_txt = (R > 110) & (G < 70) & (R > 2.2 * B)
silver = (lum > 105)
text_boxes = [
    (box(248, 100, 772, 136), silver),                 # title on the banner plate
    (box(380, 196, 672, 242), red_txt | silver),       # "Rusted Sword"
    (box(380, 281, 855, 314), silver),                 # description
    (box(443, 333, 775, 365), silver),                 # health potions line
    (box(443, 373, 775, 405), silver),                 # coins line
    (box(443, 436, 925, 508), silver),                 # soul skills (2 lines)
    (box(436, 554, 586, 596), silver),                 # CLOSE [I]
]
tm = np.zeros((H, W), bool)
for b, c in text_boxes:
    tm |= b & c
tm = ndi.binary_dilation(tm, S, iterations=3)
bgr = cv2.cvtColor(M.astype(np.uint8), cv2.COLOR_RGB2BGR)
clean = cv2.inpaint(bgr, tm.astype(np.uint8) * 255, 6, cv2.INPAINT_TELEA)
clean = cv2.cvtColor(clean, cv2.COLOR_BGR2RGB).astype(np.float32)
rng = np.random.default_rng(3)
clean = np.where(tm[..., None], np.clip(clean + rng.normal(0, 1.6, (H, W, 1)), 0, 255), clean)

# ---------- 3) save ----------
a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.7)
rgba = np.dstack([clean.astype(np.uint8), (a * 255).astype(np.uint8)])
ys, xs = np.where(m)
x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
out = Image.fromarray(rgba[y0:y1, x0:x1], "RGBA")
out.save("assets/ui/inventory_frame.png")
print("inventory_frame.png", out.size, "crop origin", (x0, y0))
