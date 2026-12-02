"""Replaces the UNDEAD KNIGHT sprites with assets/reference/undead_knight_sheet_v4.png (the black knight with the red cape / red shield).
Source layout: transparent bg, one row per animation (idle / walk / attack / hurt / death / power). The first (left) image of every row is a small
reference portrait under a title plate - it is NOT an animation frame and is skipped. The POWER row (aura + purple beam) is not used by the game.
Frames used: idle 9 / walk 9 / attack 9 / hurt 8 / death 8.
Writes assets/sprites/undead_knight_sheet.png, patches the "undead_knight" entry in scripts/sprite_defs.gd and rewrites
scenes/characters/undead_knight.tscn (editable SpriteFrames).   python3 build_undead_knight_v4.py"""
import os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/undead_knight_sheet_v4.png')
OUT = os.path.join(PROJ, 'assets/sprites/undead_knight_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
TSCN = os.path.join(PROJ, 'scenes/characters/undead_knight.tscn')
TARGET_H = 110.0; STORED_H = 2*TARGET_H            # idle height on screen (px, horns included) - he is the Cursed Castle BOSS, a bit smaller than the Grave King (122)
FIXED_PARTS = {'attack': [1, 1, 2, 1, 3, 1]}               # attack blobs: f2, f3, (f4+f5 touch), f6 (+first arc), (f7+f8+f9 overlap), f10
LEFT_COL_X = 160                                    # everything that ends left of this x is the title-plate / reference-portrait column
BANDS = {'idle': (0,195,9), 'walk': (195,360,9), 'attack': (360,520,9), 'hurt': (520,690,8), 'death': (690,830,8)}

img = np.asarray(Image.open(SRC).convert('RGBA'))
rgb = img[..., :3]; a = img[..., 3]
FG = a > 60
lab, n = ndi.label(FG, structure=np.ones((3,3)))
objs = ndi.find_objects(lab)
big = {}; junk = []
for j, sl in enumerate(objs, 1):
    if sl[1].stop <= LEFT_COL_X: junk.append(j); continue          # plates + reference portraits
    if (lab[sl] == j).sum() >= 1000 and sl[0].start < 830: big[j] = sl       # (the POWER row starts at y=830 and is ignored)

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
    if name in FIXED_PARTS:                                        # frames per blob (left to right), where the widest-blob guess would be fooled by slash arcs
        assert len(FIXED_PARTS[name]) == len(ids), (name, len(ids))
        parts = dict(zip(ids, FIXED_PARTS[name]))
    while sum(parts.values()) < N:                                 # merged blobs: give the extra frames to the widest blob per frame
        j = max(ids, key=lambda j: (big[j][1].stop-big[j][1].start)/parts[j]); parts[j] += 1
    lst = []
    for j in ids:
        m = lab == j; k = parts[j]
        if k == 1: core[m] = nid; lst.append(nid); nid += 1; continue
        xs = np.where(m.any(0))[0]; cu = cuts_for(m.sum(0).astype(float), k, xs.min(), xs.max()+1)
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
for j_ in junk:                                                    # ragged plate edges / title letters: never part of a frame
    sl0 = objs[j_-1]; ys_ = slice(max(0, sl0[0].start-4), sl0[0].stop+4); xs_ = slice(max(0, sl0[1].start-4), sl0[1].stop+4)
    owner[ys_, xs_][~keep[ys_, xs_]] = 0
owner[830:] = 0                                                    # POWER row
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
        low = cc & ~glow; low[:int(hh*0.55)] = False                # legs / hem only, so the sword and slash arcs don't move the anchor
        ax = float(np.median(np.where(low)[1])) if low.any() else cc.shape[1]/2
        by = float(np.where(cc.any(1))[0].max()+1)
        fr.append(dict(img=Image.fromarray(rgba), ax=ax, by=by))
    frames[name] = fr

k = STORED_H / float(np.median([f['img'].height for f in frames['idle']]))
def scaled(f):
    w, h = f['img'].size
    return dict(img=f['img'].resize((max(1, round(w*k)), max(1, round(h*k))), Image.LANCZOS), ax=f['ax']*k, by=f['by']*k)

# name, frames, fps, loop.  attack: the big slash arc comes down around frame 6 -> enemy.gd strike for the Undead Knight = 5.5/9 = 0.61
plan = [('idle',   frames['idle'],   8.0,  True),
        ('walk',   frames['walk'],   10.0, True),
        ('attack', frames['attack'], 12.0, False),
        ('hurt',   frames['hurt'],   26.0, False),
        ('death',  frames['death'],  9.6,  False)]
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
# the boss' HEAVY swing (enemy.gd picks "heavy" 40% of the time for bosses) = the same slash row, played slower, with the game's wind-up tint
adefs["heavy"] = {"row": adefs["attack"]["row"], "n": adefs["attack"]["n"], "fps": 9.0, "loop": False}
sheet.save(OUT)
entry = {"path": "res://assets/sprites/undead_knight_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows, "cx": fw//2, "gy": gy,
         "scale": round(2*TARGET_H/STORED_H, 3), "logical_scale": 1.7, "filter": "linear", "anims": adefs}
src = open(DEFS).read()
src, cnt = re.subn(r'    "undead_knight": \{.*\},\n', lambda _: '    "undead_knight": ' + json.dumps(entry) + ',\n', src, count=1)
assert cnt == 1
open(DEFS, 'w').write(src)

# editable SpriteFrames scene (overrides row / frame count / fps / loop of sprite_defs.gd when present - keep it in sync)
sub = []; ids = {}
for name, d in adefs.items():
    if name == 'heavy': continue
    for c in range(d["n"]):
        ids[(name, c)] = len(sub)+1
        sub.append('[sub_resource type="AtlasTexture" id="AtlasTexture_%d"]\natlas = ExtResource("1")\nregion = Rect2(%d, %d, %d, %d)\n' % (len(sub)+1, c*fw, d["row"]*fh, fw, fh))
anims = []
for name, d in adefs.items():
    src_name = 'attack' if name == 'heavy' else name
    frs = ',\n'.join('{\n"duration": 1.0,\n"texture": SubResource("AtlasTexture_%d")\n}' % ids[(src_name, c)] for c in range(d["n"]))
    anims.append('{\n"frames": [%s],\n"loop": %s,\n"name": &"%s",\n"speed": %s\n}' % (frs, 'true' if d["loop"] else 'false', name, ('%g' % d["fps"])))
tscn = ('[gd_scene load_steps=%d format=3]\n\n[ext_resource type="Texture2D" path="res://assets/sprites/undead_knight_sheet.png" id="1"]\n\n' % (len(sub)+2)
        + '\n'.join(sub) + '\n[sub_resource type="SpriteFrames" id="SpriteFrames_1"]\nanimations = [' + ', '.join(anims) + ']\n\n'
        '[node name="undead_knight" type="Node2D"]\n\n[node name="Animated" type="AnimatedSprite2D" parent="."]\nscale = Vector2(0.5, 0.5)\ntexture_filter = 2\n'
        'sprite_frames = SubResource("SpriteFrames_1")\nanimation = &"idle"\nautoplay = "idle"\noffset = Vector2(0, %d)\n' % (fh//2 - gy))
open(TSCN, 'w').write(tscn)
print('frame', fw, fh, 'sheet', sheet.size)
