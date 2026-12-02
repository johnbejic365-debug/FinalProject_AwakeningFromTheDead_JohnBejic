"""Slices the 16-frame crow flying image (4x4 grid, reading order = flap cycle) into assets/sprites/crow_sheet.png
(16 cols x 1 row, 400x360 cells). Frames are aligned on the crow's eye so the head doesn't jitter while the wings flap.
The faint haze around the birds is wiped so the background is fully transparent.
usage: python3 tools/crows/make_crow_sheet.py tools/crows/crow_source.png"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

src = Image.open(sys.argv[1]).convert("RGBA")
a = np.array(src)
H, W = a.shape[:2]
mask = a[:, :, 3] > 60
big = ndimage.binary_dilation(mask, iterations=3)
lab, n = ndimage.label(big)
sizes = ndimage.sum(big, lab, range(1, n + 1))
boxes = []
for i, sl in enumerate(ndimage.find_objects(lab)):
    if sizes[i] > 8000:                       # the 16 birds (specks are smaller)
        ys, xs = sl
        boxes.append((ys.start, ys.stop, xs.start, xs.stop, i + 1))
assert len(boxes) == 16, len(boxes)
# reading order: 4 rows, then left -> right inside each row
boxes.sort(key=lambda b: (round((b[0] + b[1]) / 2 / (H / 4)), b[2]))
rows = [sorted(boxes[r * 4:(r + 1) * 4], key=lambda b: b[2]) for r in range(4)]
boxes = [b for r in rows for b in r]

CW, CH = 400, 360
EYE = (300, 190)                             # where the eye lands in every cell
sheet = Image.new("RGBA", (CW * 16, CH), (0, 0, 0, 0))
for k, (y0, y1, x0, x1, lid) in enumerate(boxes):
    keep = (lab == lid) & ndimage.binary_dilation(mask, iterations=2)
    frame = a.copy()
    frame[~keep] = (0, 0, 0, 0)
    crop = frame[y0:y1, x0:x1]
    # eye = the small bright pixel near the top-right of the head
    lum = crop[:, :, :3].astype(int).sum(2)
    eyes = (lum > 330) & (crop[:, :, 3] > 200)
    ys_, xs_ = np.nonzero(eyes)
    if len(xs_):
        # the eye is in the right half; take the right-most bright cluster
        sel = xs_ > crop.shape[1] * 0.55
        if sel.any():
            ys_, xs_ = ys_[sel], xs_[sel]
        ey, ex = ys_.mean(), xs_.mean()
    else:
        ey, ex = crop.shape[0] * 0.4, crop.shape[1] * 0.8
    ox, oy = int(round(EYE[0] - ex)), int(round(EYE[1] - ey))
    img = Image.fromarray(crop)
    assert 0 <= ox and ox + img.width <= CW and 0 <= oy and oy + img.height <= CH, (k, ox, oy, img.size)
    cell = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    cell.alpha_composite(img, (ox, oy))
    sheet.alpha_composite(cell, (k * CW, 0))
sheet.save("assets/sprites/crow_sheet.png")
print("saved", sheet.size)
