from frames import *
SINGLES = {
 'lysa':(1190,62,1256,150),'miles':(1305,58,1378,150),'elder_marlock':(1428,58,1495,150),
 'nino':(1188,205,1258,302),'village_guard':(1325,200,1415,302),
 'skeleton':(1180,395,1252,468),'zombie':(1268,395,1330,468),'slime':(1355,395,1412,468),'ghoul':(1432,395,1492,468),
 'bone_archer':(1178,498,1248,574),'wraith':(1266,498,1328,574),'undead_knight':(1350,495,1425,574),'necromancer':(1445,495,1505,574),
 'grave_king':(1176,640,1352,768),
}
def get_single(name):
    reg,mask,d,bg = seg(SINGLES[name], T=30)
    rgba,eff = build_rgba(reg, mask, d, T=30)
    comps = [c for c in components(mask, gap=4) if (c[3]-c[1])>6]
    # merge every component (spear / staff / sword may be separate)
    x0=min(c[0] for c in comps);y0=min(c[1] for c in comps);x1=max(c[2] for c in comps);y1=max(c[3] for c in comps)
    full = np.zeros_like(mask)
    for c in comps: full |= c[4]
    sub = rgba[y0:y1,x0:x1].copy(); sub[...,3]=np.where(full[y0:y1,x0:x1], sub[...,3],0)
    return Image.fromarray(sub,'RGBA')
if __name__=='__main__':
    sheet=Image.new('RGBA',(1500,520),(60,64,76,255)); x=4;y=4;rh=0
    for k in SINGLES:
        im=get_single(k); print(k, im.size)
        big=im.resize((im.width*3,im.height*3),Image.NEAREST)
        if x+big.width>1500: x=4;y+=rh+6;rh=0
        sheet.alpha_composite(big,(x,y)); x+=big.width+8; rh=max(rh,big.height)
    sheet.convert('RGB').save('singles_check.png')
