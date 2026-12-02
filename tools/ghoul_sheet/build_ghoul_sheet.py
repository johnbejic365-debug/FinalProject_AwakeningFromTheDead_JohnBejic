"""Builds assets/sprites/ghoul_sheet.png from assets/reference/ghoul_sprites_source.png.
Rows: 0 idle(7)  1 walk/crawl(7)  2 attack(7)  3 hurt(7)  4 death(7). Needs pillow, numpy, scipy."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "assets", "reference", "ghoul_sprites_source.png")
OUT = os.path.join(ROOT, "assets", "sprites", "ghoul_sheet.png")
FW, FH, COLS = 340, 200, 7
CX, GY = FW // 2, FH - 34
im = Image.open(SRC).convert("RGBA"); rgba = np.array(im); alpha = rgba[..., 3] > 40
lab, n = ndi.label(ndi.binary_dilation(alpha, iterations=1)); objs = ndi.find_objects(lab)
frames_by_row = {}
bands = {"idle": (60, 215), "walk": (280, 435), "attack": (475, 650), "hurt": (655, 840), "death": (870, 1010)}
for name, (y0, y1) in bands.items():
    comps = []
    for i, s in enumerate(objs):
        if alpha[s].sum() < 5000 or s[1].start < 20 and s[1].stop < 200 and (s[0].stop - s[0].start) < 70:
            continue                                   # skip the label plates
        cy = (s[0].start + s[0].stop) / 2
        if y0 <= cy <= y1 and (s[0].stop - s[0].start) > 70 or (name == "death" and y0 <= cy <= y1 and alpha[s].sum() > 5000):
            comps.append((s[1].start, i + 1))
    comps.sort()
    row = []
    for _, l in comps:
        m = (lab == l) & (rgba[..., 3] > 0)
        ys, xs = np.where(m)
        sub = np.zeros((ys.max() - ys.min() + 1, xs.max() - xs.min() + 1, 4), np.uint8)
        mm = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        sub[mm] = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1][mm]
        row.append((Image.fromarray(sub, "RGBA"), ys.max() + 1))
    frames_by_row[name] = row
sheet = Image.new("RGBA", (FW * COLS, FH * len(bands)), (0, 0, 0, 0))
info = {}
for r, name in enumerate(bands):
    row = frames_by_row[name]; info[name] = len(row)
    base = float(np.median([b for _, b in row]))        # frames were drawn on one baseline: keep their relative height
    for c, (f, bottom) in enumerate(row):
        a = np.array(f)[..., 3] > 40
        xs = np.where(a.any(axis=0))[0]
        w = a.sum(axis=0).astype(float)
        cx_f = (w * np.arange(len(w))).sum() / w.sum()  # centre of mass
        px = int(round(CX - cx_f)); py = int(round(GY - f.height + (bottom - base)))
        if px < 0 or px + f.width > FW or py < 0 or py + f.height > FH: print("WARN", name, c, f.size, px, py)
        sheet.paste(f, (c * FW + px, r * FH + py), f)
sheet.save(OUT); print(OUT, sheet.size, info)
