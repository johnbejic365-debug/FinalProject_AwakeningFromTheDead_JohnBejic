"""Replaces the SLIME enemy with assets/reference/slime_sheet_v3.png (transparent bg; idle 8 / walk 8 / attack 9 / hurt 8 / death 9).
Writes assets/sprites/slime_sheet.png and patches the "slime" entry in scripts/sprite_defs.gd.   python3 build_slime_from_sheet.py"""
import os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/slime_sheet_v3.png')
OUT = os.path.join(PROJ, 'assets/sprites/slime_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
TARGET_H = 52.0; STORED_H = 2*TARGET_H            # idle height on screen (px); sheets are stored at 2x
# attack frames used (0-based). Source frame 7 (index 6) is the red orb flying away from the slime; the game's Slime is a melee
# enemy, so the animation stops once the orb is fully out in front (index 5) and goes on with the recoil frames 8-9.
ATTACK_USE = [0, 1, 2, 3, 4, 5, 7, 8]
BANDS = {'idle': (0,230,8), 'walk': (230,440,8), 'attack': (440,670,9), 'hurt': (670,845,8), 'death': (845,1100,9)}

img = np.asarray(Image.open(SRC).convert('RGBA'))
rgb = img[..., :3]; a = img[..., 3]
FG = a > 60
def is_junk(sl):                                                   # the dark brush-stroke title plates on the left
    return sl[1].start <= 15 and (sl[1].stop-sl[1].start) >= 180 and (sl[0].stop-sl[0].start) <= 60
lab, n = ndi.label(FG, structure=np.ones((3,3)))
objs = ndi.find_objects(lab)
big = {}; junk = []; size = {}
for j, sl in enumerate(objs, 1):
    if is_junk(sl): junk.append(j); continue
    sz = (lab[sl] == j).sum()
    if sz >= 1000: big[j] = sl; size[j] = sz

core = np.zeros(lab.shape, int); frame_ids = {}; nid = 1
for name, (y0, y1, N) in BANDS.items():
    ids = sorted([j for j, sl in big.items() if y0 <= (sl[0].start+sl[0].stop)/2 < y1 and size[j] >= (4000 if name == 'attack' else 1000)], key=lambda j: big[j][1].start)   # attack: the loose orb of frame 7 is not a frame
    print(name, len(ids)); assert len(ids) == N, (name, len(ids))
    frame_ids[name] = []
    for j in ids: core[lab == j] = nid; frame_ids[name].append(nid); nid += 1

keep = core > 0
dist, (iy, ix) = ndi.distance_transform_edt(~keep, return_indices=True)
owner = np.where(keep, core, core[iy, ix])
junkmask = np.isin(lab, junk)
owner = np.where(keep | ((a >= 30) & (dist < 45) & ~junkmask), owner, 0)      # drips, orb pieces and sparks join the nearest frame
owner[junkmask] = 0
for j_ in junk:                                                    # white title letters / ragged plate edges are never part of a frame
    sl0 = objs[j_-1]; ys = slice(max(0, sl0[0].start-4), sl0[0].stop+4); xs = slice(max(0, sl0[1].start-4), sl0[1].stop+4)
    owner[ys, xs][~keep[ys, xs]] = 0
sl_, ns_ = ndi.label((owner > 0) & ~keep, structure=np.ones((3,3)))
for j_, sz_ in enumerate(ndi.sum(np.ones(sl_.shape), sl_, range(1, ns_+1)), 1):
    if sz_ < 6: owner[sl_ == j_] = 0

frames = {}
for name, ids in frame_ids.items():
    fr = []
    for fid in ids:
        m = owner == fid; c = core == fid
        soft = ndi.binary_dilation(m, iterations=2) & (a >= 8) & ((owner == fid) | (owner == 0))
        ys, xs = np.where(soft); ya, yb, xa, xb = ys.min(), ys.max()+1, xs.min(), xs.max()+1
        rgba = np.zeros((yb-ya, xb-xa, 4), np.uint8)
        rgba[..., :3] = rgb[ya:yb, xa:xb]; rgba[..., 3] = np.where(soft[ya:yb, xa:xb], a[ya:yb, xa:xb], 0)
        cc = c[ya:yb, xa:xb]; px = rgb[ya:yb, xa:xb].astype(int)
        # anchor x = the glowing red eye (the lowest big red blob; the spat orb is higher up), so the body doesn't shift between frames
        red = cc & (px[..., 0] > 180) & (px[..., 1] < 100) & (px[..., 2] < 100)
        rl, rn = ndi.label(red, structure=np.ones((3,3))); ax = None; best = -1
        for q in range(1, rn+1):
            yy, xx = np.where(rl == q)
            if len(yy) >= 150 and yy.mean() > best: best = yy.mean(); ax = float(xx.mean())
        if ax is None:
            low = cc.copy(); low[:int(cc.shape[0]*0.5)] = False
            ax = float(np.median(np.where(low)[1])) if low.any() else cc.shape[1]/2
        by = float(np.where(cc.any(1))[0].max()+1)
        fr.append(dict(img=Image.fromarray(rgba), ax=ax, by=by))
    frames[name] = fr
frames['attack'] = [frames['attack'][i] for i in ATTACK_USE]

k = STORED_H / float(np.median([f['img'].height for f in frames['idle']]))
def scaled(f):
    w, h = f['img'].size
    return dict(img=f['img'].resize((max(1, round(w*k)), max(1, round(h*k))), Image.LANCZOS), ax=f['ax']*k, by=f['by']*k)

# name, frames, fps, loop.  attack: the orb is fully out at frame 5 of 8 -> enemy.gd strike for the Slime = 4.5/8 = 0.56
plan = [('idle',   frames['idle'],   8.0,  True),
        ('move',   frames['walk'],   10.0, True),
        ('attack', frames['attack'], 14.0, False),
        ('hurt',   frames['hurt'],   30.0, False),
        ('death',  frames['death'],  10.8, False)]
plan = [(n_, [scaled(x) for x in fr], f, lp) for n_, fr, f, lp in plan]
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
entry = {"path": "res://assets/sprites/slime_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows, "cx": fw//2, "gy": gy,
         "scale": round(2*TARGET_H/STORED_H, 3), "logical_scale": 1.7, "filter": "linear", "anims": adefs}
src = open(DEFS).read()
src, cnt = re.subn(r'    "slime": \{.*\},\n', lambda _: '    "slime": ' + json.dumps(entry) + ',\n', src, count=1)
assert cnt == 1
open(DEFS, 'w').write(src)
print('frame', fw, fh, 'sheet', sheet.size)
