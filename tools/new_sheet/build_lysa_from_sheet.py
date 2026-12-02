"""Replaces LYSA (NPC) with assets/reference/lysa_sheet_v2.png (silhouette matte in the PNG's alpha channel).
Writes assets/sprites/lysa_sheet.png and patches the "lysa" entry in scripts/sprite_defs.gd.
Animations: idle, walk, talk (book-reading frames of ATTACK 2), hurt, death.   python3 build_lysa_from_sheet.py"""
import os, re, json, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/lysa_sheet_v2.png')
OUT = os.path.join(PROJ, 'assets/sprites/lysa_sheet.png')
DEFS = os.path.join(PROJ, 'scripts/sprite_defs.gd')
img = np.asarray(Image.open(SRC).convert('RGBA')).astype(int)
rgb = img[..., :3]; A = img[..., 3]
BOX = {'idle': (15,350,185,335,4), 'walk': (405,985,185,335,7), 'book': (805,1112,400,550,3),
       'hurt': (15,385,630,765,4), 'death': (440,1090,630,765,6)}
CUTS = {}
LABEL_BANDS = [(0,110),(120,190),(345,410),(565,625),(780,845)]

M = np.clip((A-90)*255/90, 0, 255); HARD = M > 128
lab,_ = ndi.label(HARD, structure=np.ones((3,3)))
for j,sl in enumerate(ndi.find_objects(lab),1):
    h = sl[0].stop-sl[0].start; w = sl[1].stop-sl[1].start
    if h <= 70 and w > 60 and any(b0 <= sl[0].start <= b1 for b0,b1 in LABEL_BANDS): HARD[lab == j] = False
# thin ground lines drawn under every row
thin = HARD & ~ndi.binary_opening(HARD, structure=np.ones((6,1)))
for y in np.where(thin.sum(1) > 150)[0]: HARD[y] &= ~thin[y]
HARD = ndi.binary_opening(HARD, structure=np.ones((2,2))) | (HARD & ndi.binary_dilation(ndi.binary_opening(HARD, structure=np.ones((2,2))), iterations=2))
M = np.where(HARD, M, 0).astype(np.uint8)

def runs_of(cp):
    runs = []; s0 = None
    for x,v in enumerate(cp):
        if v and s0 is None: s0 = x
        if not v and s0 is not None: runs.append([s0,x]); s0 = None
    if s0 is not None: runs.append([s0,len(cp)])
    return runs
def body_cuts(body, N):
    runs = [r for r in runs_of(body.any(0)) if r[1]-r[0] >= 12]
    while len(runs) > N:
        i = int(np.argmin([runs[q+1][0]-runs[q][1] for q in range(len(runs)-1)])); runs[i][1] = runs[i+1][1]; del runs[i+1]
    if len(runs) < N: print('WARNING fewer runs than frames', len(runs), N)
    return [runs[0][0]] + [(runs[q][1]+runs[q+1][0])//2 for q in range(len(runs)-1)] + [runs[-1][1]]

def extract():
    data = {}
    for name,(x0,x1,y0,y1,N) in BOX.items():
        sl = (slice(y0,y1), slice(x0,x1)); m = HARD[sl]
        L = rgb[sl].mean(-1); S = rgb[sl].max(-1)-rgb[sl].min(-1)
        body = m & (L < 150) | (m & (S < 90))                         # robe/hair; excludes bright magic glow
        body = ndi.binary_opening(m & ~(((rgb[sl][...,2] > 150) & (rgb[sl][...,0] > 120))), iterations=1) & m
        cu = body_cuts(body, N); print(name, [c+x0 for c in cu])
        slot = np.zeros(m.shape[1], int)
        for q in range(N): slot[(0 if q == 0 else cu[q]):(m.shape[1] if q == N-1 else cu[q+1])] = q
        # frames are cut at x0..x1 of the glow too: glow-only columns take the slot they sit in
        fr = []
        for q in range(N):
            fm = m & (slot[None,:] == q); core = fm & body
            yy,xx = np.where(core if core.any() else fm); bx = float(np.median(xx)); by = int(np.percentile(yy,99.5))+1
            ys2,xs2 = np.where(fm); xa,xb,ya,yb = xs2.min(), xs2.max()+1, ys2.min(), ys2.max()+1
            rgba = np.zeros((yb-ya, xb-xa, 4), np.uint8)
            rgba[...,:3] = rgb[sl][ya:yb, xa:xb]; rgba[...,3] = np.where(fm, M[sl], 0)[ya:yb, xa:xb]
            fr.append(dict(img=Image.fromarray(rgba), ax=bx-xa, by=by-ya, feet=y0+by))
        data[name] = fr
    return data

def build():
    d = extract(); b = d['book']
    plan = [('idle', [(f,'idle') for f in d['idle']], None, 6, True),
            ('walk', [(f,'walk') for f in d['walk']], None, 10, True),
            ('talk', [(b[0],'book'),(b[1],'book'),(b[2],'book'),(b[1],'book')], 0.75, None, False),
            ('hurt', [(f,'hurt') for f in d['hurt']], 0.25, None, False),
            ('death', [(f,'death') for f in d['death']], 0.714, None, False)]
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
    scale = round(2*81.0/idle_h, 3)                               # 81 px on screen, same as the old Lysa
    entry = {"path": "res://assets/sprites/lysa_sheet.png", "fw": fw, "fh": fh, "cols": cols, "rows": rows,
             "cx": fw//2, "gy": gy, "scale": scale, "logical_scale": 1.25, "filter": "linear", "anims": adefs}
    src = open(DEFS).read()
    src = re.sub(r'    "lysa": \{.*\},\n', lambda _: '    "lysa": ' + json.dumps(entry) + ',\n', src, count=1)
    open(DEFS,'w').write(src)
    print('frame', fw, fh, 'scale', scale, 'idle_h', idle_h)
    json.dump(dict(fw=fw,fh=fh,cols=cols,rows=rows), open('/home/claude/work/info_lysa.json','w'))
if __name__ == '__main__': build()
