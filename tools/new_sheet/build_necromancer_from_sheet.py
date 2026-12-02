"""Replaces the NECROMANCER enemy with assets/reference/necromancer_sheet_v3.png (transparent bg; idle 8 / walk 8 / attack 6 / hurt 5 / death 7).
Writes assets/sprites/necromancer_sheet.png and patches the "necromancer" entry in scripts/sprite_defs.gd.   python3 build_necromancer_from_sheet.py"""
import os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/necromancer_sheet_v3.png')
OUT = os.path.join(PROJ, 'assets/sprites/necromancer_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
TARGET_H = 100.0; STORED_H = 2*TARGET_H            # idle height on screen (px, staff flame included); sheets are stored at 2x
WALK_FRAMES = 6    # walk row frames 7-8 of the source already show the cast pose; set to 8 to use them anyway
BANDS = {'idle': (0,270,8), 'walk': (270,470,8), 'attack': (470,665,6), 'hurt': (665,850,5), 'death': (850,1100,7)}

img = np.asarray(Image.open(SRC).convert('RGBA'))
rgb = img[..., :3]; a = img[..., 3]
FG = a > 60
def is_junk(sl):                                                   # the dark brush-stroke title plates on the left
    w = sl[1].stop-sl[1].start; h = sl[0].stop-sl[0].start
    return sl[1].start <= 45 and w >= 200 and h <= 70
lab, n = ndi.label(FG, structure=np.ones((3,3)))
objs = ndi.find_objects(lab)
big = {}; junk = []
for j, sl in enumerate(objs, 1):
    if is_junk(sl): junk.append(j); continue
    if (lab[sl] == j).sum() >= 1000: big[j] = sl

def cuts_for(prof, N, a0, b0):                                      # split a merged blob at the thinnest columns
    pitch = (b0-a0)/N; cuts = [a0]
    for k in range(1, N):
        c0 = int(a0+k*pitch); lo = max(cuts[-1]+6, c0-int(pitch*0.3)); hi = min(b0-6, c0+int(pitch*0.3))
        seg = prof[lo:hi+1]; cuts.append(lo+int(np.argmin(seg)) if len(seg) else c0)
    cuts.append(b0); return cuts

core = np.zeros(lab.shape, int)                                    # frame id of each real body pixel
frame_ids = {}; nid = 1
for name, (y0, y1, N) in BANDS.items():
    ids = sorted([j for j, sl in big.items() if y0 <= (sl[0].start+sl[0].stop)/2 < y1], key=lambda j: big[j][1].start)
    parts = {j: 1 for j in ids}
    while sum(parts.values()) < N:                                 # merged blobs: give the extra frames to the widest blob per frame
        j = max(ids, key=lambda j: (big[j][1].stop-big[j][1].start)/parts[j]); parts[j] += 1
    lst = []
    for j in ids:
        m = lab == j; k = parts[j]
        if k == 1: core[m] = nid; lst.append(nid); nid += 1; continue
        xs = np.where(m.any(0))[0]; cu = cuts_for(m.sum(0).astype(float), k, xs.min(), xs.max()+1)
        if name == 'walk' and k == 2: cu = [xs.min(), 1041, xs.max()+1]      # frame 6's staff touches frame 7's cloak tail
        for q in range(k):
            sub = m.copy(); sub[:, :cu[q]] = False; sub[:, cu[q+1]:] = False
            core[sub] = nid; lst.append(nid); nid += 1
    print(name, len(lst)); assert len(lst) == N, (name, len(lst))
    frame_ids[name] = lst

keep = core > 0
dist, (iy, ix) = ndi.distance_transform_edt(~keep, return_indices=True)
owner = np.where(keep, core, core[iy, ix])
junkmask = np.isin(lab, junk)
owner = np.where(keep | ((a >= 30) & (dist < 40) & ~junkmask), owner, 0)       # specks / sparks join the nearest frame
owner[junkmask] = 0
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
        cc = c[ya:yb, xa:xb]; hh = cc.shape[0]
        l = rgb[ya:yb, xa:xb].astype(int).mean(-1); s_ = rgb[ya:yb, xa:xb].astype(int).max(-1)-rgb[ya:yb, xa:xb].astype(int).min(-1)
        glow = (l > 110) & (s_ > 90)
        low = cc & ~glow; low[:int(hh*0.55)] = False                # legs / robe hem only, so beams, staffs and reaching arms don't move the anchor
        ax = float(np.median(np.where(low)[1])) if low.any() else cc.shape[1]/2
        by = float(np.where(cc.any(1))[0].max()+1)
        fr.append(dict(img=Image.fromarray(rgba), ax=ax, by=by))
    frames[name] = fr
frames['walk'] = frames['walk'][:WALK_FRAMES]

k = STORED_H / float(np.median([f['img'].height for f in frames['idle']]))
def scaled(f):
    w, h = f['img'].size
    return dict(img=f['img'].resize((max(1, round(w*k)), max(1, round(h*k))), Image.LANCZOS), ax=f['ax']*k, by=f['by']*k)

# name, frames, fps, loop.  attack: 5 wind-up frames, the dark-magic burst leaves the hand on frame 6 -> strike = 5/6 of the animation
plan = [('idle',   frames['idle'],   6.0,  True),
        ('walk',   frames['walk'],   8.0,  True),
        ('attack', frames['attack'], 10.0, False),
        ('hurt',   frames['hurt'],   20.0, False),
        ('death',  frames['death'],  8.4,  False)]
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
# hand position in the burst frame (on-screen px from the feet) for muzzle_x / muzzle_y in enemy.gd (enemy.gd multiplies them by logical_scale/2 = 0.85)
f = plan[2][1][5]; arr = np.asarray(f['img']); al = arr[..., 3] > 100
l = arr[..., :3].astype(int).mean(-1); sat = arr[..., :3].astype(int).max(-1)-arr[..., :3].astype(int).min(-1)
dark = al & ~((l > 110) & (sat > 90)); ys_, xs_ = np.where(dark); xr = xs_.max(); ty = ys_[xs_ > xr-6].mean()
print('hand tip: x %.1f  y %.1f on-screen px from feet' % ((xr-f['ax'])/2, (f['by']-ty)/2))
entry = {"path": "res://assets/sprites/necromancer_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows, "cx": fw//2, "gy": gy,
         "scale": round(2*TARGET_H/STORED_H, 3), "logical_scale": 1.7, "filter": "linear", "anims": adefs}
src = open(DEFS).read()
src, cnt = re.subn(r'    "necromancer": \{.*\},\n', lambda _: '    "necromancer": ' + json.dumps(entry) + ',\n', src, count=1)
assert cnt == 1
open(DEFS, 'w').write(src)
print('frame', fw, fh, 'sheet', sheet.size)
