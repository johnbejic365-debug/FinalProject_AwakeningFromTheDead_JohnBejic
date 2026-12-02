import json, math, re, shutil, os
from frames import *
from singles import get_single, SINGLES

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'))
OUT  = PROJ + '/assets/sprites'
old = json.loads(open(PROJ+'/scripts/sprite_defs.gd').read().split(':=',1)[1])
defs = {}

def even(v): v=int(math.ceil(v)); return v+(v%2)

# ---------------------------------------------------------------- PLAYER
def body_centroid_x(img_rgba, body):
    a = np.asarray(img_rgba)[...,3]>0
    x0,y0,x1,y1 = body
    ys,xs = np.where(a[y0:y1, x0:x1]); return xs.mean()+x0

def build_player():
    fr = get_player_frames()
    # anchor each frame: (feet_x, bottom) in own image coords
    info = {}
    for k,lst in fr.items():
        bots = [f['body'][3] for f in lst]
        base = float(np.median(bots))
        info[k]=[]
        for f in lst:
            fx = body_centroid_x(f['img'], f['body'])
            by = f['body'][3] if k=='jump' else base
            info[k].append((fx, by))
    # frame extents relative to anchor
    L=R=T=B=0
    for k,lst in fr.items():
        for f,(fx,by) in zip(lst,info[k]):
            im=f['img']; L=max(L,fx); R=max(R,im.width-fx); T=max(T,by); B=max(B,im.height-by)
    fw = even(2*max(L,R)+6); fh = even(T+max(B,4)+8); gy = fh-int(max(B,4))-4
    print('player frame', fw, fh, 'gy', gy)
    order = [('idle',fr['idle'],'idle',6,True),('walk',fr['walk'],'walk',9,True),('run',fr['run'],'run',10,True),
             ('attack',fr['attack'],'attack',4/0.43,False),('heavy',fr['heavy'],'heavy',4/0.73,False),
             ('dash',fr['dodge'],'dodge',4/0.26,False),('hurt',fr['hurt'],'hurt',4/0.30,False),
             ('death',fr['death'],'death',7,False)]
    jump = [fr['jump'][0],fr['jump'][1],fr['jump'][2],fr['dodge'][2]]
    jinfo= info['jump'][:3]+[info['dodge'][2]]
    cols = 6; rows = len(order)+1
    sheet = Image.new('RGBA',(cols*fw, rows*fh),(0,0,0,0))
    adefs = {}
    def put(f, fxby, col, row):
        fx,by = fxby
        sheet.alpha_composite(f['img'], (int(round(col*fw + fw/2 - fx)), int(round(row*fh + gy - by))))
    for r,(name,lst,src,fps,loop) in enumerate(order):
        infl = info[src]
        for c,f in enumerate(lst): put(f, infl[c], c, r)
        adefs[name] = {"row":r,"n":len(lst),"fps":round(fps,2),"loop":loop}
    r = len(order)
    for c,(f,i2) in enumerate(zip(jump,jinfo)): put(f,i2,c,r)
    adefs['jump'] = {"row":r,"n":4,"fps":8,"loop":False}
    sheet.save(OUT+'/undead_warrior_sheet.png')
    defs['undead_warrior'] = {"path":"res://assets/sprites/undead_warrior_sheet.png","fw":fw,"fh":fh,"cols":cols,"rows":rows,"cx":fw//2,"gy":gy,"anims":adefs}
    return fw,fh

# ---------------------------------------------------------------- SINGLE-POSE CHARACTERS
def feet_x(sp):
    a = np.asarray(sp)[...,3]>0
    h = a.shape[0]; rows = a[int(h*0.86):]
    ys,xs = np.where(rows)
    if len(xs)==0: ys,xs=np.where(a)
    return float(xs.mean())

class Rig:
    def __init__(self, sp, fw, fh, gy):
        self.sp, self.fw, self.fh, self.gy = sp, fw, fh, gy
        self.fx = feet_x(sp)
    def render(self, sx=1, sy=1, dx=0, dy=0, rot=0, flash=0, alpha=1.0, pivot_dx=0, flatten=1.0, shift_after=0):
        sp = self.sp
        w,h = sp.size
        nw,nh = max(1,round(w*sx)), max(1,round(h*sy))
        s = sp.resize((nw,nh), Image.NEAREST) if (nw,nh)!=(w,h) else sp
        fxs = self.fx*nw/w
        cv = Image.new('RGBA',(self.fw,self.fh),(0,0,0,0))
        px = int(round(self.fw/2 - fxs + dx)); py = int(round(self.gy - nh + dy))
        cv.alpha_composite(s,(px,py))
        if rot:
            cv = cv.rotate(rot, resample=Image.NEAREST, center=(self.fw/2+dx+pivot_dx, self.gy+dy))
        if shift_after:
            cv = cv.transform(cv.size, Image.AFFINE, (1,0,-shift_after,0,1,0), resample=Image.NEAREST)
        if flatten!=1.0:
            bb = cv.getbbox()
            if bb:
                crop = cv.crop(bb); nh2=max(1,round(crop.height*flatten))
                crop = crop.resize((crop.width,nh2),Image.NEAREST)
                cv = Image.new('RGBA',cv.size,(0,0,0,0)); cv.alpha_composite(crop,(bb[0], bb[3]-nh2))
        a = np.asarray(cv).astype(np.float32)
        if flash:
            a[...,:3] = a[...,:3]*(1-flash) + 255*flash*(a[...,3:4]>0)
        a[...,3] *= alpha
        return Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA')

def pw(keys, t):
    for (t0,v0),(t1,v1) in zip(keys, keys[1:]):
        if t<=t1: 
            u = 0 if t1==t0 else (t-t0)/(t1-t0); return v0+(v1-v0)*u
    return keys[-1][1]

def make_anim(rig, kind, name, n, flavor, h, w):
    fr=[]
    for i in range(n):
        t = i/(n-1) if n>1 else 0
        if flavor=='slime':
            if name=='idle':
                sy=[1,.93,.87,.93][i%4]; sx=[1,1.04,1.08,1.04][i%4]; fr.append(rig.render(sx=sx,sy=sy))
            elif name=='move':
                dy=[0,-5,-10,-5,0,0][i]; sy=[.85,1.05,1.1,1.0,.82,.9][i]; sx=[1.1,.96,.94,1.0,1.14,1.06][i]; fr.append(rig.render(sx=sx,sy=sy,dy=dy))
            elif name=='attack':
                sy=[.85,.78,.95,.9,1.0][i]; sx=[1.08,1.14,1.2,1.12,1.0][i]; dx=[0,-3,10,8,0][i]; fr.append(rig.render(sx=sx,sy=sy,dx=dx))
            elif name=='hurt':
                fr.append(rig.render(sx=[1.2,1.1][i],sy=[.72,.85][i],flash=[.4,0][i],dx=[-3,-1][i]))
            else:
                fr.append(rig.render(sx=[1.05,1.2,1.35,1.5,1.6][i],sy=[.9,.7,.5,.3,.16][i],alpha=[1,1,.95,.9,.85][i]))
            continue
        ghost = flavor=='ghost'
        if name=='idle':
            if ghost: fr.append(rig.render(dy=-6-round(3*math.sin(2*math.pi*i/n)), sy=1+.01*math.sin(2*math.pi*i/n)))
            else: fr.append(rig.render(sy=[1,1.018,1.035,1.018][i%4]))
        elif name in ('walk','move'):
            if ghost: fr.append(rig.render(dy=-6-round(4*math.sin(2*math.pi*i/n)), rot=-4+3*math.sin(2*math.pi*i/n), dx=2))
            else:
                dy=[0,-2,-1,0,-2,-1][i%6] if n==6 else -round(2*abs(math.sin(math.pi*i/(n/2))))
                fr.append(rig.render(dy=dy, rot=2.6*math.sin(2*math.pi*i/n), sy=1+0.012*math.sin(2*math.pi*i/n)))
        elif name=='talk':
            fr.append(rig.render(sy=1+.025*math.sin(math.pi*t*2), rot=-1.5*math.sin(math.pi*t*2), dy=-round(1.2*abs(math.sin(math.pi*t*2)))))
        elif name in ('attack','heavy'):
            frac = 0.55 if name=='heavy' else STRIKE.get(kind,.42)
            pk = min(int(frac*n)/(n-1), .9)          # frame that is on screen when the game applies the hit
            k = 1.4 if name=='heavy' else 1.0
            a_ = 0.6 if flavor=='ranged' else 1.0
            lo, hi = max(pk-.22,.04), min(pk+.2,.96)
            keys_r=[(0,0),(lo,12*k*a_),(pk,-22*k*a_),(hi,-8*k*a_),(1,0)]
            keys_x=[(0,0),(lo,-8*k*a_),(pk,18*k*a_),(hi,12*k*a_),(1,0)]
            keys_y=[(0,0),(lo,-4*k),(pk,0),(1,0)]
            if ghost: keys_r=[(a,b*.5) for a,b in keys_r]
            rr=pw(keys_r,t); dd=pw(keys_x,t); yy=pw(keys_y,t)+(-6 if ghost else 0)
            sy_ = 1.05 if (flavor=='ranged' and t<pk) else (0.96 if abs(t-pk)<.12 else 1.0)
            frame = Image.new('RGBA',(rig.fw,rig.fh),(0,0,0,0))
            if abs(t-pk)<=.21 and t>=pk-0.01:                      # speed afterimage right after the strike
                frame.alpha_composite(rig.render(rot=rr*.5, dx=dd-16, dy=yy, alpha=.35))
            frame.alpha_composite(rig.render(rot=rr, dx=dd, dy=yy, sy=sy_))
            fxk = FX.get(kind)
            if fxk is not None and pk-0.01 <= t <= min(pk+.34,1):
                img_,sc = fxk; sc = sc*(1.25 if name=='heavy' else 1.0)
                e = img_.resize((max(1,round(img_.width*sc)),max(1,round(img_.height*sc))), Image.LANCZOS)
                late = (t-pk) > .12
                ea = np.asarray(e).copy().astype(np.float32); ea[...,3]*=(.55 if late else 1.0); e=Image.fromarray(ea.astype(np.uint8),'RGBA')
                ex = int(rig.fw/2 + w*0.22 + dd + (8 if late else 0)); ey = int(rig.gy - h*0.55 - e.height/2)
                frame.alpha_composite(e,(ex,ey))
            fr.append(frame)
        elif name=='hurt':
            fr.append(rig.render(rot=[14,6][i%2], dx=[-5,-3][i%2], flash=[.4,0][i%2], dy=(-6 if ghost else 0)))
        elif name=='death':
            if ghost:
                fr.append(rig.render(dy=-6+round(t*8), sy=1-.55*t, sx=1+.25*t, alpha=1-.85*t**1.2, flash=.25*t)); continue
            e = t**1.25
            im = rig.render(rot=90*e, pivot_dx=-w*0.25*e, shift_after=0, dx=0, flatten=1-.28*e if e>.6 else 1.0,
                            alpha=1.0).transform((rig.fw,rig.fh), Image.AFFINE,(1,0,-(h*0.5*e),0,1,0),resample=Image.NEAREST)
            arr = np.asarray(im).copy(); arr[rig.gy+2:,:,3] = 0   # nothing below the ground line
            fr.append(Image.fromarray(arr,'RGBA'))
        else:
            fr.append(rig.render())
    return fr

def build_singles():
    FLAV = {'slime':'slime','wraith':'ghost','bone_archer':'ranged','necromancer':'ranged'}
    load_fx()
    for name in SINGLES:
        if name in PROCEDURAL:      # enemies are now drawn+animated by tools/sprite_generator
            defs[name] = old[name]; continue
        sp = get_single(name); w,h = sp.size
        if name in NPC_SCALE:
            sc = NPC_SCALE[name]; sp = sp.resize((round(w*sc),round(h*sc)), Image.LANCZOS)
            arr = np.asarray(sp).copy(); arr[...,3] = np.where(arr[...,3]>127,255,0); sp = Image.fromarray(arr,'RGBA'); w,h = sp.size
        if name=='grave_king':   # boss is bigger than the rest of the cast; trim to a sane in-game size
            sp = sp.resize((round(w*0.8),round(h*0.8)), Image.NEAREST); w,h = sp.size
        fw = even(max(w+(96 if name in ATTACKERS else 44), h+18)); fh = even(h+30); gy = fh-10
        o = old[name]; cols=o['cols']; rows=o['rows']
        sheet = Image.new('RGBA',(cols*o['fw'] if False else cols*fw, rows*fh),(0,0,0,0))
        rig = Rig(sp,fw,fh,gy)
        flav = FLAV.get(name,'normal')
        for an,a in o['anims'].items():
            frs = make_anim(rig,name,an,a['n'],flav,h,w)
            for c,im in enumerate(frs): sheet.alpha_composite(im,(c*fw, a['row']*fh))
        sheet.save(f'{OUT}/{name}_sheet.png')
        defs[name] = {"path":o['path'],"fw":fw,"fh":fh,"cols":cols,"rows":rows,"cx":fw//2,"gy":gy,"anims":o['anims']}
        print(name,(w,h),'frame',fw,fh)
        SIZES[name]=(w,h)
SIZES={}
PROCEDURAL = {'skeleton','zombie','ghoul','bone_archer','wraith','undead_knight','necromancer','grave_king','slime'}
STRIKE = {'skeleton':.38,'zombie':.4,'ghoul':.4,'bone_archer':.5,'wraith':.5,'undead_knight':.45,'necromancer':.42,'grave_king':.42}
ATTACKERS = set(STRIKE)|{'slime'}
NPC_SCALE = {'lysa':.82,'miles':.82,'elder_marlock':.82,'nino':.72,'village_guard':.82}   # so NPCs stand as tall as the player
FX = {}
def load_fx():
    pf = get_player_frames()['heavy'][2]['img']
    a = np.asarray(pf).copy()
    m = effect_pixels(a[...,:3].astype(np.float32)) & (a[...,3]>0)
    m = ndi.binary_dilation(m, iterations=1) & (a[...,3]>0)
    a[...,3] = np.where(m, a[...,3], 0)
    im = Image.fromarray(a,'RGBA'); im = im.crop(im.getbbox())
    FX['skeleton']=(im,.5); FX['undead_knight']=(im,.62); FX['grave_king']=(im,.95); FX['ghoul']=(im,.38)


if __name__=='__main__':
    build_player()
    build_singles()
    order = ['undead_warrior','skeleton','zombie','ghoul','bone_archer','wraith','undead_knight','necromancer','grave_king','slime','village_guard','lysa','nino','elder_marlock','miles']
    txt = "extends RefCounted\n## Frame layout of every sprite sheet (generated by tools/reference_sheet/build_sheets.py).\n## fw/fh = frame size (px); cx/gy = pixel inside a frame that sits on the feet; anims: row, n frames, fps, loop.\n\nconst SHEETS := {\n"
    parts = ['    "%s": %s' % (k, json.dumps(defs[k])) for k in order]
    txt += ",\n".join(parts) + "\n}\n"
    open(PROJ+'/scripts/sprite_defs.gd','w').write(txt)
    pass
