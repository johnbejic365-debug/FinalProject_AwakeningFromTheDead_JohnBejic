"""Cuts every character's animation rows out of assets/reference/character_sheet_v2.png (4x4 grid of character
cards: IDLE / WALK / RUN / ATTACK 1 / ATTACK 2 / HURT / DEATH) and rebuilds assets/sprites/*_sheet.png
plus scripts/sprite_defs.gd.   pip install pillow numpy scipy ;  python3 build_from_new_sheet.py
Native-resolution sheets go to assets/sprites/lowres_original/, 2x Scale2x versions to assets/sprites/."""
import os, json, shutil
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.ndimage import gaussian_filter1d

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/character_sheet_v2.png')
OUT = os.path.join(PROJ, 'assets/sprites'); LOW = os.path.join(OUT, 'lowres_original')
im = np.asarray(Image.open(SRC).convert('RGB')).astype(int)
NAMES = ['undead_warrior','lysa','miles','elder_marlock','nino','village_guard','skeleton','zombie','slime','ghoul',
         'bone_archer','wraith','undead_knight','necromancer','grave_king','grave_slime']
CUT = [190,187,171,176,183,180,173,174,186,179,173,173,186,181,173,175]   # x (inside card) where the frames start
LS  = [133,124,116,117,128,121,117,117,128,121,117,117,128,121,117,119]   # x where the row labels start
ENEMY_SHEETS = {'skeleton','zombie','slime','ghoul','bone_archer','wraith','undead_knight','necromancer','grave_king','grave_slime'}
ROWS = ['idle','walk','run','attack1','attack2','hurt','death']
# frames per row (idle, walk, run, attack1, attack2, hurt, death)
COUNTS = {'undead_warrior':[6,6,5,6,6,5,7],'lysa':[5,5,5,5,5,5,6],'miles':[5,5,5,5,6,5,5],'elder_marlock':[5,6,5,6,6,5,7],
 'nino':[5,5,5,6,5,5,5],'village_guard':[6,6,6,6,6,4,6],'skeleton':[5,5,5,5,6,4,6],'zombie':[5,5,5,6,6,5,6],
 'slime':[5,5,4,4,3,4,4],'ghoul':[5,6,5,6,5,4,5],'bone_archer':[6,6,6,6,5,4,5],'wraith':[5,5,5,6,5,4,5],
 'undead_knight':[6,6,5,6,6,4,6],'necromancer':[6,6,5,6,6,4,5],'grave_king':[6,6,5,6,6,4,6],'grave_slime':[5,5,6,6,5,4,4]}
# on-screen height (px, idle pose) each character should have in game = the size of the previous art
TARGET_H = {'undead_warrior':78,'skeleton':82,'zombie':80,'ghoul':72,'bone_archer':82,'wraith':80,'undead_knight':96,
 'necromancer':100,'grave_king':126,'slime':46,'grave_slime':50,'village_guard':92,'lysa':81,'nino':80,'elder_marlock':82,'miles':84}
# previous timings: [duration seconds, fps, loop] so gameplay (strike timing, cooldowns) is unchanged
OLD = json.loads('''{"undead_warrior": {"idle": [0.833, 6, true], "walk": [0.556, 9, true], "run": [0.4, 10, true], "attack": [0.43, 9.3, false], "heavy": [0.73, 5.48, false], "dash": [0.26, 15.38, false], "hurt": [0.3, 13.33, false], "death": [0.857, 7, false], "jump": [0.5, 8, false]}, "skeleton": {"idle": [1.0, 6, true], "walk": [0.727, 11, true], "attack": [0.5, 12, false], "hurt": [0.25, 8, false], "death": [0.714, 7, false]}, "zombie": {"idle": [1.2, 5, true], "walk": [1.143, 7, true], "attack": [0.667, 9, false], "hurt": [0.25, 8, false], "death": [0.833, 6, false]}, "ghoul": {"idle": [0.857, 7, true], "walk": [0.533, 15, true], "attack": [0.5, 12, false], "hurt": [0.25, 8, false], "death": [0.714, 7, false]}, "bone_archer": {"idle": [1.0, 6, true], "walk": [0.8, 10, true], "attack": [0.75, 8, false], "hurt": [0.25, 8, false], "death": [0.714, 7, false]}, "wraith": {"idle": [1.0, 6, true], "walk": [0.889, 9, true], "attack": [0.667, 9, false], "hurt": [0.25, 8, false], "death": [0.833, 6, false]}, "undead_knight": {"idle": [1.2, 5, true], "walk": [1.0, 8, true], "attack": [0.667, 9, false], "hurt": [0.25, 8, false], "death": [0.833, 6, false]}, "necromancer": {"idle": [1.0, 6, true], "walk": [1.0, 8, true], "attack": [0.75, 8, false], "hurt": [0.25, 8, false], "death": [0.833, 6, false]}, "grave_king": {"idle": [1.2, 5, true], "walk": [1.0, 8, true], "attack": [0.545, 11, false], "heavy": [0.889, 9, false], "hurt": [0.25, 8, false], "death": [1.0, 5, false]}, "slime": {"idle": [0.8, 5, true], "move": [0.667, 9, true], "attack": [0.5, 10, false], "hurt": [0.25, 8, false], "death": [0.833, 6, false]}, "village_guard": {"idle": [0.667, 6, true], "walk": [0.6, 10, true], "talk": [0.75, 8, false], "hurt": [0.25, 8, false], "death": [0.714, 7, false]}}''')
for n in ['lysa','nino','elder_marlock','miles']: OLD[n] = OLD['village_guard']
OLD['grave_slime'] = OLD['slime']

lum = im.mean(-1)
def labels(i):
    r,c = divmod(i,4); x0,y0 = c*384, r*256
    reg = (lum < 120)[y0+45:y0+256, x0+LS[i]:x0+CUT[i]-6]
    rp = reg.sum(1) > 0; cs = []; s = None
    for y,v in enumerate(rp):
        if v and s is None: s = y
        if not v and s is not None:
            if y-s >= 4: cs.append(((s+y)//2)+45)
            s = None
    return cs
def fgmask(reg):
    l = reg.mean(-1); s = reg.max(-1)-reg.min(-1)
    bg = (l > 178) & (s < 48)
    lab,_ = ndi.label(bg)
    border = set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]]))) - {0}
    return ~np.isin(lab, list(border))
def defringe(rgb, m, passes=2):
    l = rgb.mean(-1); s = rgb.max(-1)-rgb.min(-1); light = (l > 150) & (s < 70)
    for _ in range(passes):
        edge = m & ~ndi.binary_erosion(m, iterations=1, border_value=0); m = m & ~(edge & light)
    return m
def cuts_for(prof, N, a, b):
    pitch = (b-a)/N; cuts = [a]
    for k in range(1,N):
        c0 = int(a+k*pitch); lo = max(cuts[-1]+6, c0-int(pitch*0.35)); hi = min(b-6, c0+int(pitch*0.35))
        seg = prof[lo:hi+1]; cuts.append(lo+int(np.argmin(seg)) if len(seg) > 0 else c0)
    cuts.append(b); return cuts

def extract():
    data = {}
    for i,n in enumerate(NAMES):
        r,c = divmod(i,4); x0,y0 = c*384, c and r*0 or 0
        x0,y0 = c*384, r*256
        cs = labels(i); assert len(cs) == 7, (n, cs)
        bounds = [cs[0]-17] + [(cs[k]+cs[k+1])//2 for k in range(6)] + [min(cs[6]+18,255)]
        X0 = x0+CUT[i]; X1 = x0+384-8; data[n] = {}
        for k,row in enumerate(ROWS):
            ya = y0+bounds[k]+1; yb = y0+bounds[k+1]
            reg = im[ya:yb, X0:X1]; m = fgmask(reg)
            m = ndi.binary_opening(m, iterations=1) | (m & ndi.binary_dilation(ndi.binary_opening(m, iterations=1), iterations=1))
            m = defringe(reg, m)
            lab,nn = ndi.label(m, structure=np.ones((3,3))); sz = ndi.sum(m, lab, range(1,nn+1))
            for j,s in enumerate(sz,1):
                if s < 10: m[lab == j] = False
            lab,nn = ndi.label(m, structure=np.ones((3,3))); sz = ndi.sum(m, lab, range(1,nn+1))
            big = np.isin(lab, [j for j,s in enumerate(sz,1) if s >= 40])
            near = ndi.binary_dilation(big, iterations=14)
            for j,s in enumerate(sz,1):
                if s < 40 and not (near & (lab == j)).any(): m[lab == j] = False
            l = reg.mean(-1); s_ = reg.max(-1)-reg.min(-1)
            fx = (l > 120) & (s_ > 90) & (reg[...,2] > reg[...,1]+30)          # bright magic glow
            body = m & ~ndi.binary_dilation(fx, iterations=1)
            prof = gaussian_filter1d(body.sum(0).astype(float), 1.0)
            xs = np.where(body.sum(0) > 0)[0]; a,b = xs.min(), xs.max()+1
            N = COUNTS[n][k]
            if n == 'slime':
                cp = m.any(0); runs = []; s0 = None
                for x,v in enumerate(cp):
                    if v and s0 is None: s0 = x
                    if not v and s0 is not None: runs.append([s0,x]); s0 = None
                if s0 is not None: runs.append([s0,len(cp)])
                gap = 1
                while True:
                    mg = []
                    for ra,rb in runs:
                        if mg and ra-mg[-1][1] <= gap: mg[-1][1] = rb
                        else: mg.append([ra,rb])
                    if len(mg) <= N or gap > 40: break
                    gap += 1
                if len(mg) > N:                                   # still too many: join the smallest neighbours
                    while len(mg) > N:
                        i2 = int(np.argmin([mg[q+1][0]-mg[q][1] for q in range(len(mg)-1)])); mg[i2][1] = mg[i2+1][1]; del mg[i2+1]
                cu = [mg[0][0]] + [ (mg[q][1]+mg[q+1][0])//2 for q in range(len(mg)-1)] + [mg[-1][1]]
                N = len(mg)
            else:
                cu = cuts_for(prof, N, a, b)
            slotof = np.zeros(m.shape[1], int)
            for q in range(N):
                lo = 0 if q == 0 else cu[q]; hi = m.shape[1] if q == N-1 else cu[q+1]; slotof[lo:hi] = q
            centers = []
            for q in range(N):
                cols = slotof == q; yy,xx = np.where(body[:,cols])
                centers.append(float(np.median(xx))+np.where(cols)[0][0] if len(xx) else (cu[q]+cu[q+1])/2)
            lab,nn = ndi.label(ndi.binary_dilation(m, iterations=1, structure=np.ones((3,3))), structure=np.ones((3,3)))
            assign = np.full(m.shape, -1)
            for q in range(N):
                cols = slotof == q; assign[:,cols] = np.where(m[:,cols], q, -1)
            for j in range(1,nn+1):                                              # glow-only blobs belong to the frame on their left
                comp = (lab == j) & m
                if not comp.any() or (comp & body).any(): continue
                yy,xx = np.where(comp); cx = xx.mean()
                left = [q for q in range(N) if centers[q] <= cx+4]; assign[comp] = left[-1] if left else 0
            fr = []
            for q in range(N):
                fm = assign == q
                if not fm.any(): continue
                yy,xx = np.where(fm & body) if (fm & body).any() else np.where(fm)
                bx = float(np.median(xx)); by = int(yy.max())+1
                ys2,xs2 = np.where(fm); x1,x2,y1,y2 = xs2.min(), xs2.max()+1, ys2.min(), ys2.max()+1
                rgba = np.zeros((y2-y1, x2-x1, 4), np.uint8); rgba[...,:3] = reg[y1:y2, x1:x2]; rgba[...,3] = fm[y1:y2, x1:x2]*255
                fr.append(dict(img=Image.fromarray(rgba), ax=bx-x1, by=by-y1, rowy=y1+by-y1))   # rowy: feet y inside the row strip
            data[n][row] = fr
    return data

def scale2x(a):
    p = np.pad(a, ((1,1),(1,1),(0,0)), mode='edge'); P = p[1:-1,1:-1]; A = p[:-2,1:-1]; D = p[2:,1:-1]; C = p[1:-1,:-2]; B = p[1:-1,2:]
    eq = lambda x,y: (x == y).all(axis=2)
    e0 = eq(C,A) & ~eq(C,D) & ~eq(A,B); e1 = eq(A,B) & ~eq(A,C) & ~eq(B,D); e2 = eq(D,C) & ~eq(D,B) & ~eq(C,A); e3 = eq(B,D) & ~eq(B,A) & ~eq(D,C)
    h,w = a.shape[:2]; out = np.zeros((h*2, w*2, a.shape[2]), a.dtype)
    out[0::2,0::2] = np.where(e0[...,None], A, P); out[0::2,1::2] = np.where(e1[...,None], B, P)
    out[1::2,0::2] = np.where(e2[...,None], C, P); out[1::2,1::2] = np.where(e3[...,None], D, P)
    return out

def anim_plan(n, d):
    """list of (anim_name, [(frame, row)...], fps, loop) using this game's animation names"""
    F = lambda row: d[row]
    rowsof = lambda row: [(f,row) for f in F(row)]
    old = OLD[n]; plan = []
    def timed(name, frames, loop=False):
        dur = old[name][0] if name in old else 0.5
        plan.append((name, frames, round(len(frames)/dur,2), loop))
    def looped(name, frames):
        plan.append((name, frames, old[name][1] if name in old else 8, True))
    if n == 'undead_warrior':
        looped('idle', rowsof('idle')); looped('walk', rowsof('walk')); looped('run', rowsof('run'))
        timed('attack', rowsof('attack1')); timed('heavy', rowsof('attack2'))
        timed('dash', rowsof('run')[:4]); timed('hurt', rowsof('hurt')); timed('death', rowsof('death'))
        r = F('run'); h = F('hurt')
        plan.append(('jump', [(r[2],'run'),(r[1],'run'),(r[3],'run'),(r[4],'run')], 8, False))   # no jump row in the new art: borrowed from RUN
    elif n in ('village_guard','lysa','nino','elder_marlock','miles'):
        looped('idle', rowsof('idle')); looped('walk', rowsof('walk'))
        plan.append(('talk', rowsof('idle'), round(len(F('idle'))/0.75,2), False))                # new art has no talk row: idle loop
        timed('hurt', rowsof('hurt')); timed('death', rowsof('death'))
    else:
        mv = 'move' if n in ('slime','grave_slime') else 'walk'
        looped('idle', rowsof('idle')); looped(mv, rowsof('walk'))
        timed('attack', rowsof('attack1'))
        if n == 'grave_king': timed('heavy', rowsof('attack2'))
        timed('hurt', rowsof('hurt')); timed('death', rowsof('death'))
    return plan

def build():
    data = extract(); defs = {}
    os.makedirs(LOW, exist_ok=True)
    for n in NAMES:
        d = data[n]; plan = anim_plan(n, d)
        rowfeet = {row: float(np.median([f['rowy'] for f in d[row]])) for row in d}
        # anchor offsets: x = body centre, y = feet relative to the row's median feet line (keeps jumps/lunges)
        L=R=T=B=0
        for _,frames,_,_ in plan:
            for f,row in frames:
                dy = f['rowy']-rowfeet[row]; w,h = f['img'].size
                L=max(L,f['ax']); R=max(R,w-f['ax']); T=max(T,f['by']-dy); B=max(B,h-f['by']+dy)
        pad = 3; fw = int(np.ceil(2*max(L,R)))+2*pad; fw += fw%2; gy = int(np.ceil(T))+pad; fh = gy+int(np.ceil(B))+pad
        cols = max(len(fr) for _,fr,_,_ in plan); rows = len(plan)
        sheet = Image.new('RGBA', (cols*fw, rows*fh), (0,0,0,0)); adefs = {}
        for r,(name,frames,fps,loop) in enumerate(plan):
            for c,(f,row) in enumerate(frames):
                dy = f['rowy']-rowfeet[row]
                sheet.alpha_composite(f['img'], (int(round(c*fw + fw/2 - f['ax'])), int(round(r*fh + gy - f['by'] + dy))))
            adefs[name] = {"row": r, "n": len(frames), "fps": fps, "loop": loop}
        sheet.save(os.path.join(LOW, n+'_sheet.png'))
        Image.fromarray(scale2x(np.array(sheet))).save(os.path.join(OUT, n+'_sheet.png'))
        idle_h = float(np.median([f['img'].height for f in d['idle']]))
        s = round(TARGET_H[n]/idle_h, 3)
        defs[n] = {"path": f"res://assets/sprites/{n}_sheet.png", "fw": fw*2, "fh": fh*2, "cols": cols, "rows": rows,
                   "cx": fw, "gy": gy*2, "scale": s, "logical_scale": 1.7 if n in ENEMY_SHEETS else 1.25, "filter": "nearest", "anims": adefs}
        print(f"{n:15s} frame {fw}x{fh}  sheet {cols}x{rows}  scale {s}")
    # keep the sheets this build doesn't touch (items etc. aren't in SHEETS) -> write the defs file
    txt = ("extends RefCounted\n## Frame layout of every sprite sheet (generated by tools/new_sheet/build_from_new_sheet.py).\n"
           "## fw/fh = frame size (px, 2x sheets); cx/gy = pixel inside a frame that sits on the feet; anims: row, n frames, fps, loop.\n"
           "## \"scale\" = on-screen size multiplier, \"logical_scale\" = size of the old art (health-bar / muzzle offsets use it), \"filter\": \"nearest\" keeps the pixel art crisp.\n\n"
           "const UPSCALED_2X := true   # sheets are stored at 2x; frame sizes below are in these 2x pixels\n"
           "const SHEETS := {\n" + ",\n".join(f'    "{n}": {json.dumps(v)}' for n,v in defs.items()) + "\n}\n")
    open(os.path.join(PROJ, 'scripts/sprite_defs.gd'), 'w', encoding='utf-8').write(txt)
if __name__ == '__main__': build()
