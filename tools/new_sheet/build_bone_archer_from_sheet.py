"""Replaces the BONE ARCHER enemy with assets/reference/bone_archer_sheet_v3.png (transparent bg; idle 8 / walk 10 / attack 9 / hurt 7 / death 8).
Writes assets/sprites/bone_archer_sheet.png and patches the "bone_archer" entry in scripts/sprite_defs.gd.   python3 build_bone_archer_from_sheet.py"""
import os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/bone_archer_sheet_v3.png')
OUT = os.path.join(PROJ, 'assets/sprites/bone_archer_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
TARGET_H = 80.0; STORED_H = 2*TARGET_H            # idle height on screen (px); sheets are stored at 2x
BANDS = {'idle': (0,225,8), 'walk': (225,440,10), 'attack': (440,665,9), 'hurt': (665,840,7), 'death': (840,1100,8)}

img = np.asarray(Image.open(SRC).convert('RGBA'))
rgb = img[..., :3]; a = img[..., 3]
FG = a > 60
lab, n = ndi.label(FG, structure=np.ones((3,3)))
objs = ndi.find_objects(lab)
big = {}
for j, sl in enumerate(objs, 1):
    size = (lab[sl] == j).sum()
    h = sl[0].stop-sl[0].start; w = sl[1].stop-sl[1].start
    if sl[1].start <= 25 and w >= 120 and h <= 60: continue      # the IDLE / WALK / ... title plates
    if h <= 20 and w >= 70: continue                              # the loose arrow in the ATTACK row (the engine spawns its own projectile)
    if size >= 1500: big[j] = sl
# attach blood specks / stray pieces to the nearest real frame
keep = np.isin(lab, list(big))
dist, (iy, ix) = ndi.distance_transform_edt(~keep, return_indices=True)
owner = np.where(keep, lab, lab[iy, ix])
junk = [j for j, sl in enumerate(objs, 1) if (sl[1].start <= 25 and sl[1].stop-sl[1].start >= 120 and sl[0].stop-sl[0].start <= 60) or (sl[0].stop-sl[0].start <= 20 and sl[1].stop-sl[1].start >= 70)]
small = FG & ~keep & (dist < 40) & ~np.isin(lab, junk)
owner = np.where(keep | small, owner, 0)

frames = {}
for name, (y0, y1, N) in BANDS.items():
    ids = [j for j, sl in big.items() if y0 <= (sl[0].start+sl[0].stop)/2 < y1]
    ids.sort(key=lambda j: (big[j][1].start+big[j][1].stop)/2)
    print(name, len(ids)); assert len(ids) == N, (name, len(ids))
    fr = []
    for j in ids:
        m = owner == j
        ys, xs = np.where(m); ya, yb, xa, xb = ys.min(), ys.max()+1, xs.min(), xs.max()+1
        soft = ndi.binary_dilation(m, iterations=2) & (a >= 30) & ((owner == j) | (owner == 0))   # keep the anti-aliased rim
        ys2, xs2 = np.where(soft); ya, yb, xa, xb = min(ya, ys2.min()), max(yb, ys2.max()+1), min(xa, xs2.min()), max(xb, xs2.max()+1)
        rgba = np.zeros((yb-ya, xb-xa, 4), np.uint8)
        rgba[..., :3] = rgb[ya:yb, xa:xb]; rgba[..., 3] = np.where(soft[ya:yb, xa:xb], a[ya:yb, xa:xb], 0)
        mm = m[ya:yb, xa:xb]; hh = mm.shape[0]
        low = mm.copy(); low[:int(hh*0.5)] = False                    # legs / body only, so a reaching arm doesn't shift the anchor
        ax = float(np.median(np.where(low)[1])) if low.any() else mm.shape[1]/2
        by = float(np.where(mm.any(1))[0].max()+1)
        fr.append(dict(img=Image.fromarray(rgba), ax=ax, by=by))
    frames[name] = fr

k = STORED_H / float(np.median([f['img'].height for f in frames['idle']]))
def scaled(f):
    w, h = f['img'].size
    return dict(img=f['img'].resize((max(1, round(w*k)), max(1, round(h*k))), Image.LANCZOS), ax=f['ax']*k, by=f['by']*k)

# name, frames, fps, loop   (attack: 5 draw/aim frames + 4 recovery frames; the arrow is released after frame 5, so enemy.gd 'strike' for the Bone Archer = 5.2/9)
plan = [('idle',   frames['idle'],   7.0,  True),
        ('walk',   frames['walk'],   10.0, True),
        ('attack', frames['attack'], 9.5,  False),
        ('hurt',   frames['hurt'],   26.0, False),
        ('death',  frames['death'],  9.6,  False)]
plan = [(n, [scaled(x) for x in fr], f, lp) for n, fr, f, lp in plan]
Lm = max(x['ax'] for _, fr, _, _ in plan for x in fr); Rm = max(x['img'].width-x['ax'] for _, fr, _, _ in plan for x in fr)
Tm = max(x['by'] for _, fr, _, _ in plan for x in fr); Bm = max(x['img'].height-x['by'] for _, fr, _, _ in plan for x in fr)
pad = 3; fw = int(np.ceil(2*max(Lm, Rm)))+2*pad; fw += fw % 2; gy = int(np.ceil(Tm))+pad; fh = gy+int(np.ceil(Bm))+pad
cols = max(len(fr) for _, fr, _, _ in plan); rows = len(plan)
sheet = Image.new('RGBA', (cols*fw, rows*fh), (0, 0, 0, 0)); adefs = {}
for r, (name, fr, fps, loop) in enumerate(plan):
    for c, x in enumerate(fr):
        sheet.alpha_composite(x['img'], (int(round(c*fw + fw/2 - x['ax'])), int(round(r*fh + gy - x['by']))))
    adefs[name] = {"row": r, "n": len(fr), "fps": fps, "loop": loop}
sheet.save(OUT)
# where the arrow tip is in the full-draw frame (on-screen px from the feet), for muzzle_x / muzzle_y in enemy.gd
f = plan[2][1][2]; al = np.asarray(f['img'])[..., 3] > 100
ys_, xs_ = np.where(al); ty = ys_[xs_ > xs_.max()-6].mean()
print('arrow tip: x %.1f  y %.1f on-screen px from feet' % ((xs_.max()-f['ax'])/2, (f['by']-ty)/2))
entry = {"path": "res://assets/sprites/bone_archer_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows, "cx": fw//2, "gy": gy,
         "scale": round(2*TARGET_H/STORED_H, 3), "logical_scale": 1.7, "filter": "linear", "anims": adefs}
src = open(DEFS).read()
src, cnt = re.subn(r'    "bone_archer": \{.*\},\n', lambda _: '    "bone_archer": ' + json.dumps(entry) + ',\n', src, count=1)
assert cnt == 1
open(DEFS, 'w').write(src)
print('frame', fw, fh, 'sheet', sheet.size)
