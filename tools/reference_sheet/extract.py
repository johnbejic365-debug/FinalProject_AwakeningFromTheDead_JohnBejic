import numpy as np, json
from PIL import Image
from scipy import ndimage as ndi

import os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = Image.open(os.path.join(HERE,'../../assets/reference/character_sheet.png')).convert('RGB')
A = np.asarray(SRC).astype(np.float32)

def bg_color(box):
    x0,y0,x1,y1 = box
    reg = A[y0:y1, x0:x1]
    ring = np.concatenate([reg[0], reg[-1], reg[:,0], reg[:,-1]])
    return np.median(ring, axis=0)

def seg(box, T=34, min_px=30, merge=6):
    """return RGBA crop (full region) + mask for sprite(s) in box, bg removed"""
    x0,y0,x1,y1 = box
    reg = A[y0:y1, x0:x1]
    bg = bg_color(box)
    d = np.sqrt(((reg-bg)**2).sum(-1))
    m = d > T
    m = ndi.binary_opening(m, iterations=1) | (d > T*2.2)
    m = ndi.binary_closing(m, iterations=2)
    m = ndi.binary_fill_holes(m)
    lab, n = ndi.label(m, structure=np.ones((3,3)))
    sizes = ndi.sum(m, lab, range(1,n+1))
    keep = np.zeros_like(m)
    for i,s in enumerate(sizes, start=1):
        if s >= min_px: keep |= (lab==i)
    return reg, keep, d, bg

def effect_pixels(reg):
    r,g,b = reg[...,0],reg[...,1],reg[...,2]
    lum = 0.3*r+0.59*g+0.11*b
    return (lum>135)&(b>=r+8)&(b>=g-5)

def components(mask, gap=7):
    dil = ndi.binary_dilation(mask, iterations=gap)
    lab,n = ndi.label(dil, structure=np.ones((3,3)))
    out=[]
    for i in range(1,n+1):
        mm = (lab==i)&mask
        ys,xs = np.where(mm)
        if len(xs)==0: continue
        out.append((xs.min(), ys.min(), xs.max()+1, ys.max()+1, mm))
    out.sort(key=lambda c:c[0])
    return out

def to_rgba(reg, mask):
    # slightly soften: alpha from mask, edge pixels keep colour
    rgba = np.zeros(reg.shape[:2]+(4,), np.uint8)
    rgba[...,:3] = np.clip(reg,0,255).astype(np.uint8)
    rgba[...,3] = (mask*255).astype(np.uint8)
    return rgba
