"""Builds assets/sprites/zombie_sheet.png from the supplied sprite sheet (assets/reference/zombie_sprites_source.png).
Layout (rows): 0 idle(6)  1 walk(7)  2 attack(6)  3 hurt(4)  4 death(7)  5 rise(8).  Every frame is FW x FH, feet on the
bottom line (GY) and the body centred on column CX. Run:  python3 build_zombie_sheet.py   (needs pillow, numpy, scipy)."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "assets", "reference", "zombie_sprites_source.png")
OUT = os.path.join(ROOT, "assets", "sprites", "zombie_sheet.png")
FW, FH = 340, 270
CX, GY = FW // 2, FH - 8
COLS = 8

im = Image.open(SRC).convert("RGBA")
rgba = np.array(im)
alpha = rgba[..., 3] > 40
lab, n = ndi.label(ndi.binary_dilation(alpha, iterations=1))
objs = ndi.find_objects(lab)

def comp_at(x, y):
    """label of the component whose bounding box starts nearest to (x, y)"""
    best, bd = None, 1e9
    for i, s in enumerate(objs):
        if alpha[s].sum() < 1500:
            continue
        d = abs(s[1].start - x) + abs(s[0].start - y)
        if d < bd:
            best, bd = i + 1, d
    return best

def frame_from_mask(mask):
    ys, xs = np.where(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    sub = mask[y0:y1, x0:x1]
    out[sub] = rgba[y0:y1, x0:x1][sub]
    return Image.fromarray(out, "RGBA")

def mask_of(lbl):
    return (lab == lbl) & (rgba[..., 3] > 0)

# ---- component start positions (x, y) of the frames in the source picture ----
rows = {
    "idle":   [(37, 371), (156, 370), (271, 363), (389, 369), (508, 367), (633, 367)],
    "walk":   [(767, 372), (868, 372), (1007, 370), (1077, 372), (1185, 368), (1301, 367), (1399, 372)],
    "attack": [(17, 632), (159, 629), (310, 623), (455, 623), (573, 619), (756, 645)],
    "hurt":   [(984, 636), (1111, 639), (1240, 640), (1361, 655)],
    "death":  [(15, 848), (155, 882), (317, 909), (473, 922), (681, 931), (878, 958), (1097, 965)],
}
frames = {k: [frame_from_mask(mask_of(comp_at(x, y))) for (x, y) in v] for k, v in rows.items()}

# ---- rise from grave: frames 1-5 share one dirt-covered component -> split at the emptiest column near each cut ----
big = mask_of(comp_at(8, 87))
big[:60] = False
col = big.sum(axis=0)
cuts = []
for nominal in (195, 390, 582, 777):
    w = range(nominal - 22, nominal + 22)
    cuts.append(min(w, key=lambda x: (col[x], abs(x - nominal))))
edges = [0] + cuts + [big.shape[1]]
rise = []
for a, b in zip(edges[:-1], edges[1:]):
    m = np.zeros_like(big); m[:, a:b] = big[:, a:b]
    rise.append(frame_from_mask(m))
for (x, y) in [(961, 66), (1166, 41), (1349, 12)]:
    rise.append(frame_from_mask(mask_of(comp_at(x, y))))
# the rise row was drawn bigger than the other rows: scale it so the standing zombie matches the idle height
idle_h = np.mean([f.height for f in frames["idle"]])
k = idle_h / rise[-1].height
rise = [f.resize((max(1, round(f.width * k)), max(1, round(f.height * k))), Image.LANCZOS) for f in rise]
frames["rise"] = rise

order = ["idle", "walk", "attack", "hurt", "death", "rise"]
sheet = Image.new("RGBA", (FW * COLS, FH * len(order)), (0, 0, 0, 0))
info = {}
for r, name in enumerate(order):
    info[name] = len(frames[name])
    for c, f in enumerate(frames[name]):
        a = np.array(f)[..., 3] > 40
        h = a.shape[0]
        low = a[int(h * 0.7):]
        xs = np.where(low.any(axis=0))[0]
        cx_f = (xs.min() + xs.max()) / 2.0 if len(xs) else f.width / 2.0     # centre of the feet / ground contact
        if name == "death" and c >= 3:
            cx_f = f.width / 2.0
        px = int(round(CX - cx_f)); py = GY - f.height
        if px < 0 or px + f.width > FW or py < 0:
            print("WARNING frame too big", name, c, f.size, px, py)
        sheet.alpha_composite(f, (max(px, 0), max(py, 0)), None) if False else sheet.paste(f, (c * FW + px, r * FH + py), f)
sheet.save(OUT)
print("saved", OUT, sheet.size, info)
