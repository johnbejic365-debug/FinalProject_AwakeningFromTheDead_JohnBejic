"""Replaces MILES THE GREAT (NPC) with assets/reference/miles_sheet_v2.png (3 rows x 6 gesture poses, silhouette matte in the alpha channel).
Writes assets/sprites/miles_sheet.png and patches the "miles" entry in scripts/sprite_defs.gd.
Animations: idle (calm poses, slow sway), talk (gesturing loop), walk (= idle, NPCs never walk).   python3 build_miles_from_sheet.py"""
import os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/miles_sheet_v2.png')
OUT = os.path.join(PROJ, 'assets/sprites/miles_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
img = np.asarray(Image.open(SRC).convert('RGBA')).astype(int)
rgb = img[..., :3]; A = img[..., 3]
M = np.clip((A-90)*255/90, 0, 255).astype(np.uint8); HARD = M > 128
ROWS = [(60,360), (400,700), (725,1010)]
TARGET_H = 84.0          # on-screen height in px (same as the old Miles)
STORED_H = 168           # idle height stored in the sheet (2 x TARGET_H, the game's sheets are "2x")

def runs_of(cp, minw=8):
    runs = []; s0 = None
    for x,v in enumerate(cp):
        if v and s0 is None: s0 = x
        if not v and s0 is not None:
            if x-s0 > minw: runs.append((s0,x))
            s0 = None
    if s0 is not None: runs.append((s0,len(cp)))
    return runs

frames = []     # frames[row][col] = dict(img, ax, by)
k = None
for (y0,y1) in ROWS:
    runs = runs_of(HARD[y0:y1].any(0)); assert len(runs) == 6, (y0, runs)
    row = []
    for (xa,xb) in runs:
        m = HARD[y0:y1, xa:xb]; ys,xs = np.where(m); ya,yb = ys.min(), ys.max()+1
        low = m[max(yb-60,0):yb]; lx = np.where(low.any(0))[0]
        rgba = np.zeros((yb-ya, xb-xa, 4), np.uint8)
        rgba[...,:3] = rgb[y0:y1, xa:xb][ya:yb]; rgba[...,3] = np.where(m, M[y0:y1, xa:xb], 0)[ya:yb]
        row.append(dict(img=Image.fromarray(rgba), ax=float(np.median(np.where(m[max(yb-60,0):yb])[1])), by=yb-ya))
    frames.append(row)
F = lambda r,c: frames[r-1][c-1]
idle_src_h = float(np.median([F(1,1)['img'].height, F(3,1)['img'].height]))
f = STORED_H/idle_src_h

def scaled(fr):
    w,h = fr['img'].size; nw,nh = max(1,round(w*f)), max(1,round(h*f))
    return dict(img=fr['img'].resize((nw,nh), Image.LANCZOS), ax=fr['ax']*f, by=fr['by']*f)

plan = [('idle',  [F(1,1),F(3,1)], 1.4, True),
        ('talk',  [F(1,2),F(1,3),F(1,4),F(1,5),F(2,3),F(2,4),F(2,5),F(3,5),F(3,6)], 5.5, True),
        ('walk',  [F(1,1),F(3,1)], 1.4, True)]
plan = [(n,[scaled(x) for x in fr],fps,lp) for n,fr,fps,lp in plan]
Lm = max(x['ax'] for _,fr,_,_ in plan for x in fr); Rm = max(x['img'].width-x['ax'] for _,fr,_,_ in plan for x in fr)
Tm = max(x['by'] for _,fr,_,_ in plan for x in fr)
pad = 3; fw = int(np.ceil(2*max(Lm,Rm)))+2*pad; fw += fw%2; gy = int(np.ceil(Tm))+pad; fh = gy+2*pad
cols = max(len(fr) for _,fr,_,_ in plan); rows = len(plan)
sheet = Image.new('RGBA', (cols*fw, rows*fh), (0,0,0,0)); adefs = {}
for r,(name,fr,fps,loop) in enumerate(plan):
    for c,x in enumerate(fr):
        sheet.alpha_composite(x['img'], (int(round(c*fw + fw/2 - x['ax'])), int(round(r*fh + gy - x['by']))))
    adefs[name] = {"row": r, "n": len(fr), "fps": fps, "loop": loop}
sheet.save(OUT)
entry = {"path": "res://assets/sprites/miles_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows, "cx": fw//2, "gy": gy,
         "scale": round(2*TARGET_H/STORED_H,3), "logical_scale": 1.25, "filter": "linear", "anims": adefs}
src = open(DEFS).read()
src = re.sub(r'    "miles": \{.*\},\n', lambda _: '    "miles": ' + json.dumps(entry) + ',\n', src, count=1)
open(DEFS,'w').write(src)
print('frame', fw, fh, 'sheet', sheet.size)
json.dump(dict(fw=fw,fh=fh,cols=cols,rows=rows), open('/home/claude/work/info_miles.json','w'))
