from extract import *

PLAYER_ROWS = {
 'idle':(400,76,656,150,5),'walk':(664,76,916,150,5),'run':(924,76,1136,150,4),
 'attack':(400,178,656,264,4),'heavy':(664,178,916,264,4),'dodge':(924,178,1136,264,4),
 'hurt':(400,292,592,366,4),'death':(598,292,962,366,6),'jump':(968,292,1136,366,3)}

def build_rgba(reg, mask, d, T=34):
    eff = effect_pixels(reg)
    eff_d = ndi.binary_dilation(eff, iterations=2) & mask
    # effect glow gets a soft alpha, body is binary
    a = mask.astype(np.float32)
    soft = np.clip((d - T*0.6)/(T*2.0), 0, 1)
    a[eff_d] = np.maximum(soft[eff_d], 0.0)
    # big glow pixels stay fully opaque if bright
    lum = 0.3*reg[...,0]+0.59*reg[...,1]+0.11*reg[...,2]
    a[eff_d & (lum>200)] = 1.0
    rgba = np.zeros(reg.shape[:2]+(4,), np.uint8)
    rgba[...,:3] = np.clip(reg,0,255).astype(np.uint8)
    rgba[...,3] = (a*255).astype(np.uint8)
    return rgba, eff & mask

def body_bbox(mask, eff):
    body = mask & ~ndi.binary_dilation(eff, iterations=1)
    body = ndi.binary_opening(body, iterations=1)
    lab,n = ndi.label(body, structure=np.ones((3,3)))
    if n==0: 
        ys,xs=np.where(mask); return xs.min(),ys.min(),xs.max()+1,ys.max()+1
    sizes = ndi.sum(body, lab, range(1,n+1))
    i = int(np.argmax(sizes))+1
    # include other sizeable pieces near the main one
    ys,xs = np.where(lab==i)
    return xs.min(),ys.min(),xs.max()+1,ys.max()+1

def get_player_frames():
    out = {}
    for k,(x0,y0,x1,y1,n) in PLAYER_ROWS.items():
        reg,mask,d,bg = seg((x0,y0,x1,y1))
        rgba, eff = build_rgba(reg, mask, d)
        comps = [c for c in components(mask, gap=3) if (c[3]-c[1])>8 and (c[2]-c[0])>8]
        assert len(comps)==n, (k, len(comps))
        fr=[]
        for (cx0,cy0,cx1,cy1,mm) in comps:
            sub = rgba[cy0:cy1, cx0:cx1].copy()
            sub[...,3] = np.where(mm[cy0:cy1, cx0:cx1], sub[...,3], 0)
            bb = body_bbox(mm[cy0:cy1, cx0:cx1], eff[cy0:cy1, cx0:cx1])
            fr.append(dict(img=Image.fromarray(sub,'RGBA'), body=bb))
        out[k]=fr
    return out

if __name__=='__main__':
    fr = get_player_frames()
    W=1500; sheet = Image.new('RGBA',(W,700),(60,64,76,255)); x=y=4; rowh=0
    for k,lst in fr.items():
        for f in lst:
            im=f['img']; 
            if x+im.width*2>W: x=4;y+=rowh+6;rowh=0
            big=im.resize((im.width*2,im.height*2),Image.NEAREST)
            sheet.alpha_composite(big,(x,y)); x+=big.width+6; rowh=max(rowh,big.height)
        x=4;y+=rowh+10;rowh=0
    sheet.convert('RGB').save('player_check.png')
