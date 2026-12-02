"""Replaces the PLAYER (undead_warrior) art with assets/reference/undead_warrior_sheet_v4.png.
The PNG carries a silhouette matte in its alpha channel; that matte is used to cut each animation row into frames.
Writes assets/sprites/undead_warrior_sheet.png and patches the "undead_warrior" entry of scripts/sprite_defs.gd.
pip install pillow numpy scipy ; python3 build_player_from_sheet.py"""
import os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/undead_warrior_sheet_v4.png')
OUT = os.path.join(PROJ, 'assets/sprites/undead_warrior_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
img = np.asarray(Image.open(SRC).convert('RGBA')).astype(int)
rgb = img[..., :3]; A = img[..., 3]

# name: (x0, x1, y0, y1, frame count)
BOX = {'idle': (5,385,150,310,4), 'walk': (390,985,150,310,7), 'run': (1000,1536,150,310,6),
       'attack1': (5,775,330,555,7), 'attack2': (780,1536,330,555,6),
       'hurt': (5,400,630,775,4), 'death': (455,1536,630,775,8),
       'jump': (5,475,845,1000,5), 'dodge': (478,990,845,1000,5)}
# approximate x (sheet pixels) of the boundaries between frames where frames touch; each is snapped to the thinnest nearby column
CUTS = {'run': [1128,1208,1288,1368,1448], 'attack1': [114,215,313,408,509,612], 'attack2': [891,982,1080,1192,1380],
        'hurt': [111,200,289], 'death': [550,647,737,855,972,1133,1325], 'dodge': [572,665,790,897]}
LABEL_BANDS = [(0,90),(100,160),(335,395),(575,635),(790,850)]   # dark title plates sit in these y bands

def build_mask():
    a = A.astype(float)
    m = np.clip((a-90)*255/90, 0, 255)                           # tighten the soft matte
    hard = m > 128
    lab,n = ndi.label(hard, structure=np.ones((3,3)))
    for j,sl in enumerate(ndi.find_objects(lab),1):               # drop the label plates (short, wide, inside a label band)
        h = sl[0].stop-sl[0].start
        if h <= 66 and any(b0 <= sl[0].start <= b1 for b0,b1 in LABEL_BANDS) and (sl[1].stop-sl[1].start) > 60:
            hard[lab == j] = False; m[lab == j] = 0
    m[~hard] = np.minimum(m[~hard], 0)
    return m.astype(np.uint8), hard
M, HARD = build_mask()
L = rgb.mean(-1); S = rgb.max(-1)-rgb.min(-1)
ARC = HARD & (L > 150) & (S < 60)                                # white slash arcs (kept with the frame they belong to)

def runs_of(cp):
    runs = []; s0 = None
    for x,v in enumerate(cp):
        if v and s0 is None: s0 = x
        if not v and s0 is not None: runs.append([s0,x]); s0 = None
    if s0 is not None: runs.append([s0,len(cp)])
    return runs

def body_cuts(body, N):
    runs = runs_of(body.any(0))
    runs = [r for r in runs if r[1]-r[0] >= 8]
    while len(runs) > N:
        i = int(np.argmin([runs[q+1][0]-runs[q][1] for q in range(len(runs)-1)])); runs[i][1] = runs[i+1][1]; del runs[i+1]
    if len(runs) < N:                                            # touching frames: split the widest run at its thinnest column
        prof = body.sum(0)
        while len(runs) < N:
            q = int(np.argmax([r[1]-r[0] for r in runs])); a,b = runs[q]; w = b-a
            lo,hi = a+int(w*0.3), b-int(w*0.3); x = lo+int(np.argmin(prof[lo:hi]))
            runs[q:q+1] = [[a,x],[x,b]]
    return [runs[0][0]] + [(runs[q][1]+runs[q+1][0])//2 for q in range(N-1)] + [runs[-1][1]]

def extract():
    data = {}
    for name,(x0,x1,y0,y1,N) in BOX.items():
        sl = (slice(y0,y1), slice(x0,x1))
        m = HARD[sl].copy(); arc = ARC[sl]
        arclab,na = ndi.label(arc, structure=np.ones((3,3)))
        arcmask = np.zeros_like(m)
        for j in range(1,na+1):
            if (arclab == j).sum() > 250: arcmask |= arclab == j
        body = m & ~ndi.binary_dilation(arcmask, iterations=2)
        if name in CUTS:
            prof = body.sum(0).astype(float); cu = [int(np.where(body.any(0))[0].min())]
            for c in CUTS[name]:
                c -= x0; lo,hi = max(c-14,0), min(c+15,len(prof)); cu.append(lo+int(np.argmin(prof[lo:hi])))
            cu.append(int(np.where(body.any(0))[0].max())+1)
        else: cu = body_cuts(body, N)
        slot = np.zeros(m.shape[1], int)
        for q in range(N): slot[(0 if q == 0 else cu[q]):(m.shape[1] if q == N-1 else cu[q+1])] = q
        assign = np.where(m, slot[None,:], -1)
        alab,nn = ndi.label(ndi.binary_dilation(arcmask, iterations=2) & m, structure=np.ones((3,3)))
        for j in range(1,nn+1):                                   # a whole slash arc goes to ONE frame (the one at its centre)
            comp = alab == j; xs = np.where(comp.any(0))[0]; assign[comp] = slot[int(np.median(xs))]
        fr = []
        for q in range(N):
            fm = assign == q; core = fm & body
            yy,xx = np.where(core); bx = float(np.median(xx)); by = int(np.percentile(yy,99.5))+1
            ys2,xs2 = np.where(fm); xa,xb,ya,yb = xs2.min(), xs2.max()+1, ys2.min(), ys2.max()+1
            rgba = np.zeros((yb-ya, xb-xa, 4), np.uint8)
            rgba[...,:3] = rgb[y0:y1, x0:x1][ya:yb, xa:xb]; rgba[...,3] = np.where(fm, M[sl], 0)[ya:yb, xa:xb]
            fr.append(dict(img=Image.fromarray(rgba), ax=bx-xa, by=by-ya, feet=y0+by))
        data[name] = fr
    return data

def build():
    d = extract(); j = d['jump']
    plan = [('idle', [(f,'idle') for f in d['idle']], None, 6, True),
            ('walk', [(f,'walk') for f in d['walk']], None, 9, True),
            ('run',  [(f,'run') for f in d['run']], None, 10, True),
            ('attack', [(f,'attack1') for f in d['attack1']], 0.43, None, False),
            ('heavy',  [(f,'attack2') for f in d['attack2']], 0.73, None, False),
            ('dash',   [(f,'dodge') for f in d['dodge']], 0.26, None, False),
            ('hurt',   [(f,'hurt') for f in d['hurt']], 0.30, None, False),
            ('death',  [(f,'death') for f in d['death']], 0.857, None, False),
            # player.gd holds frame 0 = rising, 1 = apex, 2 = falling, 3 = landing
            ('jump', [(j[1],'jump'),(j[2],'jump'),(j[3],'jump'),(j[0],'jump')], None, 8, False)]
    rowfeet = {k: float(np.median([f['feet'] for f in v])) for k,v in d.items()}
    Lm=Rm=Tm=Bm=0
    for _,fr,_,_,_ in plan:
        for f,row in fr:
            dy = f['feet']-rowfeet[row]; w,h = f['img'].size
            Lm=max(Lm,f['ax']); Rm=max(Rm,w-f['ax']); Tm=max(Tm,f['by']-dy); Bm=max(Bm,h-f['by']+dy)
    pad = 3; fw = int(np.ceil(2*max(Lm,Rm)))+2*pad; fw += fw%2; gy = int(np.ceil(Tm))+pad; fh = gy+int(np.ceil(Bm))+pad
    cols = max(len(fr) for _,fr,_,_,_ in plan); rows = len(plan)
    sheet = Image.new('RGBA', (cols*fw, rows*fh), (0,0,0,0)); adefs = {}
    for r,(name,fr,dur,fps,loop) in enumerate(plan):
        for c,(f,row) in enumerate(fr):
            dy = f['feet']-rowfeet[row]
            sheet.alpha_composite(f['img'], (int(round(c*fw + fw/2 - f['ax'])), int(round(r*fh + gy - f['by'] + dy))))
        adefs[name] = {"row": r, "n": len(fr), "fps": round(len(fr)/dur,2) if dur else fps, "loop": loop}
    sheet.save(OUT)
    idle_h = float(np.median([f['img'].height for f in d['idle']]))
    scale = round(2*78.0/idle_h, 3)                               # 78 px on screen (same as before); x2 because sprite_defs.gd assumes 2x sheets
    entry = {"path": "res://assets/sprites/undead_warrior_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows,
             "cx": fw//2, "gy": gy, "scale": scale, "logical_scale": 1.25, "filter": "linear", "anims": adefs}
    line = '    "undead_warrior": ' + json.dumps(entry) + ','
    src = open(DEFS).read()
    src = re.sub(r'    "undead_warrior": \{.*\},\n', lambda _: line+'\n', src, count=1)
    open(DEFS,'w').write(src)
    print('frame', fw, fh, 'sheet', sheet.size, 'scale', scale, 'idle_h', idle_h)
    json.dump(dict(fw=fw,fh=fh,cols=cols,rows=rows,gy=gy,counts={k:len(v) for k,v in d.items()}), open('/home/claude/work/info.json','w'))
if __name__ == '__main__': build()
