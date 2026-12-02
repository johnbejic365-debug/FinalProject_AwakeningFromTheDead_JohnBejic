"""Replaces the PLAYER (undead_warrior) art with the red-caped dark knight sheet assets/reference/red_knight_sheet.png.
Writes assets/sprites/undead_warrior_sheet.png, patches the "undead_warrior" entry of scripts/sprite_defs.gd,
then run tools/scene/build_character_scenes.py (and tools/new_sheet/patch_loading_hero.py) to refresh the .tscn files.
pip install pillow numpy scipy ; python3 tools/new_sheet/build_player_red_knight.py"""
import os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/red_knight_sheet.png')
OUT = os.path.join(PROJ, 'assets/sprites/undead_warrior_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
img = np.asarray(Image.open(SRC).convert('RGBA')).astype(int)
rgb = img[..., :3]; A = img[..., 3]

# name: (y0, y1, x0, x1, N frames, approx cut x positions between frames (sheet px); each snaps to the thinnest nearby column)
ROWS = {
 'idle':   (70, 230,   190,  830, 8, [282,356,429,507,584,662,740]),
 'walk':   (70, 230,   830, 1520, 8, [922,1006,1090,1174,1258,1342,1426]),
 'run':    (255, 430,   10,  830, 8, [135,237,332,429,527,623,720]),
 'jump':   (255, 430,  840, 1520, 6, [945,1055,1170,1288,1400]),
 'attack': (463, 620,   10,  840, 6, [133,264,398,540,690]),
 'skill':  (440, 620,  840, 1520, 4, [1000,1214,1360]),
 'hurt':   (650, 810,   10,  360, 3, [128,235]),
 'death':  (650, 810,  365,  930, 4, [475,585,745]),
 'turn':   (650, 810,  985, 1520, 5, [1100,1220,1318,1420]),
}

# 1) drop caption plates / divider lines (wide and short components) and tiny specks
hard = A > 128
lab, n = ndi.label(ndi.binary_dilation(hard, iterations=2), structure=np.ones((3, 3)))
junk = np.zeros_like(hard)
for j, sl in enumerate(ndi.find_objects(lab), 1):
    h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
    comp = (lab == j)
    if (h <= 30 and w >= 50) or (hard & comp).sum() < 25:
        junk |= ndi.binary_dilation(comp, iterations=2)
alpha = np.where(A >= 40, A, 0); alpha[junk] = 0
alpha[430:462, 900:1160] = 0                       # leftover letter fragment of the SKILL caption
M = alpha > 0
ARMOR = M & (rgb[..., 0] <= rgb[..., 2] + 12)      # navy armour pixels: used to find the feet / body centre of every frame

def snap(prof, c, win=14):
    lo, hi = max(c - win, 0), min(c + win + 1, len(prof))
    return lo + int(np.argmin(prof[lo:hi]))

def extract():
    data = {}
    for name, (y0, y1, x0, x1, N, cuts) in ROWS.items():
        band = M[y0:y1, x0:x1]; prof = band.sum(0).astype(float)
        cu = [0] + [snap(prof, c - x0) for c in cuts] + [x1 - x0]
        fr = []
        for q in range(N):
            sl = np.zeros_like(band); sl[:, cu[q]:cu[q+1]] = band[:, cu[q]:cu[q+1]]
            ys, xs = np.where(sl); ya, yb, xa, xb = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            arm = ARMOR[y0:y1, x0:x1] & sl; ay, ax = np.where(arm)
            bx = float(np.median(ax)) if len(ax) else (xa + xb) / 2
            by = int(np.percentile(ay, 99.5)) + 1 if len(ay) else yb
            rgba = np.zeros((yb - ya, xb - xa, 4), np.uint8)
            rgba[..., :3] = rgb[y0:y1, x0:x1][ya:yb, xa:xb]
            rgba[..., 3] = np.where(sl, alpha[y0:y1, x0:x1], 0)[ya:yb, xa:xb]
            fr.append(dict(img=Image.fromarray(rgba), ax=bx - xa, by=by - ya))
        data[name] = fr
    return data

def build():
    d = extract(); j = d['jump']
    # (anim, frames, total duration or None, fps, loop)
    plan = [('idle',  d['idle'], None, 6, True),
            ('walk',  d['walk'], None, 10, True),
            ('run',   d['run'], None, 12, True),
            ('attack', d['attack'], 0.43, None, False),
            ('heavy',  d['skill'], 0.73, None, False),                       # SKILL / SPECIAL row = heavy attack (RMB)
            ('dash',   [d['run'][i] for i in (1, 3, 5, 7)], 0.26, None, False),  # no dedicated dash row: run strides, fast
            ('hurt',   d['hurt'], 0.30, None, False),
            ('death',  d['death'], 0.857, None, False),
            # player.gd holds frame 0 = rising, 1 = apex, 2 = falling, 3 = landing
            ('jump',   [j[2], j[3], j[4], j[5]], None, 8, False)]
    Lm = Rm = Tm = Bm = 0
    for _, fr, _, _, _ in plan:
        for f in fr:
            w, h = f['img'].size
            Lm = max(Lm, f['ax']); Rm = max(Rm, w - f['ax']); Tm = max(Tm, f['by']); Bm = max(Bm, h - f['by'])
    pad = 3; fw = int(np.ceil(2 * max(Lm, Rm))) + 2 * pad; fw += fw % 2
    gy = int(np.ceil(Tm)) + pad; fh = gy + int(np.ceil(Bm)) + pad
    cols = max(len(fr) for _, fr, _, _, _ in plan); rows = len(plan)
    sheet = Image.new('RGBA', (cols * fw, rows * fh), (0, 0, 0, 0)); adefs = {}
    for r, (name, fr, dur, fps, loop) in enumerate(plan):
        for c, f in enumerate(fr):
            sheet.alpha_composite(f['img'], (int(round(c * fw + fw / 2 - f['ax'])), int(round(r * fh + gy - f['by']))))
        adefs[name] = {"row": r, "n": len(fr), "fps": round(len(fr) / dur, 2) if dur else fps, "loop": loop}
    sheet.save(OUT)
    idle_h = float(np.median([f['img'].height for f in d['idle']]))
    scale = round(2 * 78.0 / idle_h, 3)       # 78 px tall on screen like the previous player; x2 because sprite_defs.gd assumes 2x sheets
    entry = {"path": "res://assets/sprites/undead_warrior_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows,
             "cx": fw // 2, "gy": gy, "scale": scale, "logical_scale": 1.25, "filter": "linear", "anims": adefs}
    line = '    "undead_warrior": ' + json.dumps(entry) + ','
    src = open(DEFS).read()
    src = re.sub(r'    "undead_warrior": \{.*\},\n', lambda _: line + '\n', src, count=1)
    open(DEFS, 'w').write(src)
    print('frame', fw, fh, 'sheet', sheet.size, 'scale', scale, 'idle_h', idle_h)
if __name__ == '__main__': build()
