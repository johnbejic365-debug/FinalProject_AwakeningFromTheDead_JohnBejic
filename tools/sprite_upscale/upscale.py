"""Doubles the resolution of every character sheet (Scale2x/EPX pixel-art scaler) so characters stay crisp
instead of being stretched by non-integer scales in Godot.
Run once on the low-res sheets:  python3 upscale.py     (needs pillow numpy)
Originals are kept in assets/sprites/lowres_original/.  sprite_defs.gd frame sizes are doubled to match."""
import os, re, shutil
import numpy as np
from PIL import Image
root = os.path.join(os.path.dirname(__file__), '..', '..')
defs_path = os.path.join(root, 'scripts', 'sprite_defs.gd')
backup = os.path.join(root, 'assets', 'sprites', 'lowres_original')
defs = open(defs_path, encoding='utf-8').read()

def scale2x(a):
    h, w = a.shape[:2]
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode='edge')
    P = p[1:-1, 1:-1]; A = p[:-2, 1:-1]; D = p[2:, 1:-1]; C = p[1:-1, :-2]; B = p[1:-1, 2:]
    eq = lambda x, y: (x == y).all(axis=2)
    e0 = eq(C, A) & ~eq(C, D) & ~eq(A, B)
    e1 = eq(A, B) & ~eq(A, C) & ~eq(B, D)
    e2 = eq(D, C) & ~eq(D, B) & ~eq(C, A)
    e3 = eq(B, D) & ~eq(B, A) & ~eq(D, C)
    out = np.zeros((h * 2, w * 2, a.shape[2]), a.dtype)
    out[0::2, 0::2] = np.where(e0[..., None], A, P)
    out[0::2, 1::2] = np.where(e1[..., None], B, P)
    out[1::2, 0::2] = np.where(e2[..., None], C, P)
    out[1::2, 1::2] = np.where(e3[..., None], D, P)
    return out

for rel in sorted(set(re.findall(r'res://(assets/sprites/[a-z_]+_sheet\.png)', defs))):
    f = os.path.join(root, rel); b = os.path.join(backup, os.path.basename(rel))
    if not os.path.exists(b): shutil.copy(f, b)
    src = np.array(Image.open(b).convert('RGBA'))
    Image.fromarray(scale2x(src)).save(f)
    print(rel, src.shape[1], 'x', src.shape[0], '->', src.shape[1] * 2, 'x', src.shape[0] * 2)

if 'UPSCALED_2X' not in defs:
    defs = re.sub(r'"(fw|fh|cx|gy)": (\d+)', lambda m: '"%s": %d' % (m.group(1), int(m.group(2)) * 2), defs)
    defs = defs.replace('const SHEETS', 'const UPSCALED_2X := true   # sheets are stored at 2x; frame sizes below are in these 2x pixels\nconst SHEETS', 1)
    open(defs_path, 'w', encoding='utf-8').write(defs)
