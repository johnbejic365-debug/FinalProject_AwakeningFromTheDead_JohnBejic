"""Replaces the GRAVE KING boss with assets/reference/grave_king_sheet_v3.png (transparent bg; idle 8 / walk 7 / attack 1 (8, the last is a loose beam) /
attack 2 (6) / hurt 5 / death 8).  Writes assets/sprites/grave_king_sheet.png and patches the "grave_king" entry in scripts/sprite_defs.gd.
python3 build_grave_king_from_sheet.py"""
import os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/grave_king_sheet_v3.png')
OUT = os.path.join(PROJ, 'assets/sprites/grave_king_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
TARGET_H = 120.0; STORED_H = 2*TARGET_H            # idle height on screen (px, staff flame included); sheets are stored at 2x
ATTACK_USE = 7                                      # attack 1: the 8th source frame is only a beam flying away without the king, so it is dropped
BANDS = {'idle': (0,225,8), 'walk': (225,410,7), 'attack': (410,580,8), 'heavy': (580,765,6), 'hurt': (765,900,5), 'death': (900,1100,8)}

img = np.asarray(Image.open(SRC).convert('RGBA'))
rgb = img[..., :3]; a = img[..., 3]
FG = a > 60
def is_junk(sl):                                                   # the dark brush-stroke title plates on the left
    return sl[1].start <= 15 and (sl[1].stop-sl[1].start) >= 160 and (sl[0].stop-sl[0].start) <= 60
lab, n = ndi.label(FG, structure=np.ones((3,3)))
# the ATTACK 2 plate touches the feet of the first ATTACK 1 frame: cut it off (it hangs below y=578)
j36 = lab[595, 100]; assert j36 > 0
cut = (lab == j36); cut[:578] = False; cut[:, :140] = (lab == j36)[:, :140];   # whole plate left of the king's feet, plus everything hanging below y=578
navy = (lab == j36) & (rgb[..., 0] < 30) & (rgb[..., 1] < 38) & (rgb[..., 2] < 62); navy[:572] = False; navy[:, 196:] = False   # plate sliver under the first frame's feet
a = np.where(cut | ndi.binary_dilation(navy, iterations=1) & (lab == j36), 0, a); FG = a > 60
lab, n = ndi.label(FG, structure=np.ones((3,3)))
objs = ndi.find_objects(lab)
big = {}; junk = []; size = {}
for j, sl in enumerate(objs, 1):
    if is_junk(sl): junk.append(j); continue
    sz = (lab[sl] == j).sum()
    if sz >= 3000: big[j] = sl; size[j] = sz                      # smaller blobs are skulls / sparks that belong to a neighbouring frame

core = np.zeros(lab.shape, int); frame_ids = {}; nid = 1
for name, (y0, y1, N) in BANDS.items():
    ids = sorted([j for j, sl in big.items() if y0 <= (sl[0].start+sl[0].stop)/2 < y1], key=lambda j: big[j][1].start)
    print(name, len(ids)); assert len(ids) == N, (name, len(ids))
    frame_ids[name] = []
    for j in ids: core[lab == j] = nid; frame_ids[name].append(nid); nid += 1

keep = core > 0
dist, (iy, ix) = ndi.distance_transform_edt(~keep, return_indices=True)
owner = np.where(keep, core, core[iy, ix])
junkmask = np.isin(lab, junk)
owner = np.where(keep | ((a >= 30) & (dist < 60) & ~junkmask), owner, 0)      # skulls, flames and sparks join the nearest frame
owner[junkmask] = 0
rects = [objs[j_-1] for j_ in junk]
for sl0 in rects:                                                  # white title letters / ragged plate edges are never part of a frame
    ys = slice(max(0, sl0[0].start-4), sl0[0].stop+4); xs = slice(max(0, sl0[1].start-4), sl0[1].stop+4)
    owner[ys, xs][~keep[ys, xs]] = 0
owner[572:622, :195][~keep[572:622, :195]] = 0                     # the ATTACK 2 plate's letters
sl_, ns_ = ndi.label((owner > 0) & ~keep, structure=np.ones((3,3)))
for j_, sz_ in enumerate(ndi.sum(np.ones(sl_.shape), sl_, range(1, ns_+1)), 1):
    if sz_ < 6: owner[sl_ == j_] = 0

frames = {}
for name, ids in frame_ids.items():
    fr = []
    for fid in ids:
        m = owner == fid; c = core == fid
        soft = ndi.binary_dilation(m, iterations=2) & (a >= 8) & ((owner == fid) | (owner == 0))
        soft[int(np.where(c.any(1))[0].max())+7:] = False             # nothing hangs below the feet (stray sparks of a neighbouring frame)
        ys, xs = np.where(soft); ya, yb, xa, xb = ys.min(), ys.max()+1, xs.min(), xs.max()+1
        rgba = np.zeros((yb-ya, xb-xa, 4), np.uint8)
        rgba[..., :3] = rgb[ya:yb, xa:xb]; rgba[..., 3] = np.where(soft[ya:yb, xa:xb], a[ya:yb, xa:xb], 0)
        cc = c[ya:yb, xa:xb]; hh = cc.shape[0]; px = rgb[ya:yb, xa:xb].astype(int)
        glow = (px.mean(-1) > 110) & ((px.max(-1)-px.min(-1)) > 90) & (px[..., 2] > px[..., 1]+30)   # bright purple magic
        low = cc & ~glow; low[:int(hh*0.55)] = False                # robe hem / feet only, so beams, flames and the staff don't move the anchor
        ax = float(np.median(np.where(low)[1])) if low.any() else cc.shape[1]/2
        by = float(np.where(cc.any(1))[0].max()+1)
        fr.append(dict(img=Image.fromarray(rgba), ax=ax, by=by, fix=(name == 'attack' and fid == ids[0])))
    frames[name] = fr
frames['attack'] = frames['attack'][:ATTACK_USE]

k = STORED_H / float(np.median([f['img'].height for f in frames['idle']]))
def scaled(f):
    w, h = f['img'].size
    im2 = f['img'].resize((max(1, round(w*k)), max(1, round(h*k))), Image.LANCZOS); ax2 = f['ax']*k; by2 = f['by']*k
    if f.get('fix'):                                    # last bits of the ATTACK 2 title plate under the first ATTACK 1 frame's left foot
        arr = np.array(im2); arr[int(by2)-9:, :max(0, int(ax2)-30), 3] = 0; im2 = Image.fromarray(arr)
    return dict(img=im2, ax=ax2, by=by2)

# name, frames, fps, loop.  attack: the purple blast comes out at frame 5 of 7 -> enemy.gd strike for the Grave King = 4/7 = 0.57
# heavy (the skull ring) always strikes at 0.55 of its length in enemy.gd = frame 4 of 6, where the skulls appear.
plan = [('idle',   frames['idle'],   6.5,  True),
        ('walk',   frames['walk'],   9.0,  True),
        ('attack', frames['attack'], 12.8, False),
        ('heavy',  frames['heavy'],  7.0,  False),
        ('hurt',   frames['hurt'],   20.0, False),
        ('death',  frames['death'],  8.0,  False)]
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
entry = {"path": "res://assets/sprites/grave_king_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows, "cx": fw//2, "gy": gy,
         "scale": round(2*TARGET_H/STORED_H, 3), "logical_scale": 1.7, "filter": "linear", "anims": adefs}
src = open(DEFS).read()
src, cnt = re.subn(r'    "grave_king": \{.*\},\n', lambda _: '    "grave_king": ' + json.dumps(entry) + ',\n', src, count=1)
assert cnt == 1
open(DEFS, 'w').write(src)
print('frame', fw, fh, 'sheet', sheet.size)
