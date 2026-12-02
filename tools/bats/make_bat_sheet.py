"""Slices the 8-frame bat image (flying cycle) into assets/sprites/bat_sheet.png (8 cols x 1 row, 272x304 cells).
Frames are aligned on the bat's red eyes so the body doesn't jitter while the wings flap.
usage: python3 tools/bats/make_bat_sheet.py <source_bat_image.png>"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

src = Image.open(sys.argv[1]).convert("RGBA")
a = np.array(src)
mask = a[:, :, 3] > 100
lab, n = ndimage.label(ndimage.binary_dilation(mask, iterations=6))
boxes = []
for i, sl in enumerate(ndimage.find_objects(lab)):
    ys, xs = sl
    if (lab[sl] == i + 1).sum() > 5000:
        boxes.append((xs.start, xs.stop, ys.start, ys.stop, i + 1))
boxes.sort()                      # left -> right = flap order
assert len(boxes) == 8, len(boxes)

CW, CH = 272, 304
EYE = (200, 200)                  # where the eyes land inside every cell
sheet = Image.new("RGBA", (CW * 8, CH), (0, 0, 0, 0))
for k, (x0, x1, y0, y1, lid) in enumerate(boxes):
    keep = ndimage.binary_dilation(lab == lid, iterations=1) & (ndimage.binary_dilation(mask, iterations=2))
    frame = a.copy()
    frame[~keep] = (0, 0, 0, 0)    # wipe the near-invisible white haze around the bat
    crop = frame[y0:y1, x0:x1]
    # eye centre = bright red pixels
    r, g, b = crop[:, :, 0].astype(int), crop[:, :, 1].astype(int), crop[:, :, 2].astype(int)
    eyes = (r > 190) & (g < 90) & (b < 90) & (crop[:, :, 3] > 200)
    ey, ex = ndimage.center_of_mass(eyes) if eyes.any() else ((y1 - y0) / 2, (x1 - x0) / 2)
    ox, oy = int(round(EYE[0] - ex)), int(round(EYE[1] - ey))
    cell = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    img = Image.fromarray(crop)
    assert 0 <= ox and ox + img.width <= CW and 0 <= oy and oy + img.height <= CH, (k, ox, oy, img.size)
    cell.alpha_composite(img, (ox, oy))
    sheet.alpha_composite(cell, (k * CW, 0))
sheet.save("assets/sprites/bat_sheet.png")
print("saved", sheet.size)
