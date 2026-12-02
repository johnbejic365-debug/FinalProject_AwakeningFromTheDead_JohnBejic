"""Replaces the SKELETON enemy with assets/reference/skeleton_sheet_v2.png (black background; walk 10 / attack 8 / death 8 frames).
idle = two calm walk poses, hurt = first death frames (stagger). Writes assets/sprites/skeleton_sheet.png and patches
the "skeleton" entry in scripts/sprite_defs.gd.   python3 build_skeleton_from_sheet.py"""
import os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/skeleton_sheet_v2.png')
OUT = os.path.join(PROJ, 'assets/sprites/skeleton_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
rgb = np.asarray(Image.open(SRC).convert('RGB')).astype(int)
TARGET_H = 82.0; STORED_H = 2*TARGET_H
ROWS = {'walk': (105,335,10), 'attack': (440,700,8), 'death': (790,990,8)}
PLATES = [(0,100),(350,435),(710,795)]

mx = rgb.max(-1)
dark = mx < 30
lab,_ = ndi.label(dark)
border = set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]]))) - {0}
bg = np.isin(lab, list(border))
lab2,n2 = ndi.label(dark & ~bg)
sz = ndi.sum(dark & ~bg, lab2, range(1,n2+1))
for j,s in enumerate(sz,1):                                        # black pockets between the legs / under the arm
    if s > 40: bg |= lab2 == j
FG = ~bg
FG = ndi.binary_opening(FG, structure=np.ones((2,2)))
lab,_ = ndi.label(FG, structure=np.ones((3,3)))
for j,sl in enumerate(ndi.find_objects(lab),1):                    # drop the title plates and specks
    h = sl[0].stop-sl[0].start; w = sl[1].stop-sl[1].start
    if (h <= 100 and any(a <= sl[0].start <= b for a,b in PLATES)) or (lab[sl] == j).sum() < 30: FG[lab == j] = False
# soft edge: pixels near the threshold fade out
alpha = np.where(FG, np.clip((mx-18)*255/40, 150, 255), 0).astype(np.uint8)
alpha = np.where(FG & ndi.binary_erosion(FG, iterations=1, border_value=0), 255, alpha)

def runs_of(cp, minw=3):
    runs = []; s0 = None
    for x,v in enumerate(cp):
        if v and s0 is None: s0 = x
        if not v and s0 is not None:
            if x-s0 > minw: runs.append([s0,x])
            s0 = None
    if s0 is not None: runs.append([s0,len(cp)])
    return runs

SPLIT = {'attack': [598]}                                           # frames whose slash arc touches the next frame
frames = {}
for name,(y0,y1,N) in ROWS.items():
    m = FG[y0:y1]
    runs = runs_of(m.any(0))
    for xc in SPLIT.get(name, []):
        for q,(a,b) in enumerate(runs):
            if a < xc < b: runs[q:q+1] = [[a,xc],[xc,b]]; break
    while len(runs) > N:
        i = int(np.argmin([runs[q+1][0]-runs[q][1] for q in range(len(runs)-1)])); runs[i][1] = runs[i+1][1]; del runs[i+1]
    print(name, len(runs), runs)
    assert len(runs) == N, name
    fr = []
    for xa,xb in runs:
        mm = m[:, xa:xb]; ys,xs = np.where(mm); ya,yb = ys.min(), ys.max()+1
        reg = rgb[y0:y1, xa:xb]
        body = mm & (reg[...,0] > reg[...,2] + 8)                    # bone / cloth (excludes the blue-white sword and slash arc)
        by_ = np.where(body.any(1))[0]; bx = float(np.median(np.where(body)[1])); bot = by_.max()+1
        rgba = np.zeros((yb-ya, xb-xa, 4), np.uint8)
        rgba[...,:3] = reg[ya:yb]; rgba[...,3] = np.where(mm, alpha[y0:y1, xa:xb], 0)[ya:yb]
        fr.append(dict(img=Image.fromarray(rgba), ax=bx, by=bot-ya))
    frames[name] = fr
W,A,D = frames['walk'], frames['attack'], frames['death']
idle_src_h = float(np.median([f['img'].height for f in W])); k = STORED_H/idle_src_h
def scaled(f):
    w,h = f['img'].size
    return dict(img=f['img'].resize((max(1,round(w*k)), max(1,round(h*k))), Image.LANCZOS), ax=f['ax']*k, by=f['by']*k)
plan = [('idle',  [W[0],W[4]], 6/4, 0, True),                       # fps given below
        ('walk',  W, None, 0.0, True),
        ('attack', A, None, 0.6, False),
        ('hurt',  [D[0],D[1],D[2],D[1]], None, 0.3, False),
        ('death', D, None, 0.9, False)]
fps = {'idle': 1.5, 'walk': 12}
plan = [(n,[scaled(x) for x in fr],fps.get(n), dur, loop) for n,fr,_,dur,loop in [(p[0],p[1],0,p[3],p[4]) for p in plan]]
Lm = max(x['ax'] for _,fr,_,_,_ in plan for x in fr); Rm = max(x['img'].width-x['ax'] for _,fr,_,_,_ in plan for x in fr)
Tm = max(x['by'] for _,fr,_,_,_ in plan for x in fr); Bm = max(x['img'].height-x['by'] for _,fr,_,_,_ in plan for x in fr)
pad = 3; fw = int(np.ceil(2*max(Lm,Rm)))+2*pad; fw += fw%2; gy = int(np.ceil(Tm))+pad; fh = gy+int(np.ceil(Bm))+pad
cols = max(len(fr) for _,fr,_,_,_ in plan); rows = len(plan)
sheet = Image.new('RGBA', (cols*fw, rows*fh), (0,0,0,0)); adefs = {}
for r,(name,fr,f_,dur,loop) in enumerate(plan):
    for c,x in enumerate(fr):
        sheet.alpha_composite(x['img'], (int(round(c*fw + fw/2 - x['ax'])), int(round(r*fh + gy - x['by']))))
    adefs[name] = {"row": r, "n": len(fr), "fps": f_ if f_ else round(len(fr)/dur,2), "loop": loop}
sheet.save(OUT)
entry = {"path": "res://assets/sprites/skeleton_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows, "cx": fw//2, "gy": gy,
         "scale": round(2*TARGET_H/STORED_H,3), "logical_scale": 1.7, "filter": "linear", "anims": adefs}
src = open(DEFS).read()
src = re.sub(r'    "skeleton": \{.*\},\n', lambda _: '    "skeleton": ' + json.dumps(entry) + ',\n', src, count=1)
open(DEFS,'w').write(src)
print('frame', fw, fh, 'sheet', sheet.size)
json.dump(dict(fw=fw,fh=fh,cols=cols,rows=rows), open('/home/claude/work/info_skel.json','w'))
