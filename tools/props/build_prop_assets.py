"""Renders the animated flame sprite sheets and the soft glow picture used by scenes/props/*.tscn.
The flame pixel pattern, colours, glow and sparks are the ones that used to be drawn in code by scripts/main.gd
(_draw_pixel_flame).  Run from the project root:  python3 tools/props/build_prop_assets.py
After this the pictures are normal PNGs: open them in Aseprite / Krita / GIMP, keep the grid, save.
  assets/sprites/flame_blue_sheet.png    8 frames of 48x64  (memory fragment flame)      anchor = bottom centre (24,62)
  assets/sprites/flame_violet_sheet.png  8 frames of 64x96  (Grave Echo / shrine flame)  anchor = bottom centre (32,92)
  assets/sprites/echo_glow.png           96x96 soft violet halo behind the floating crystal"""
import math, os
from PIL import Image, ImageDraw
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
os.chdir(ROOT)
FRAMES = [
 ["...o.....","...o.....","..oo.....","..omo....","..omo....",".ommmo...",".ommmo...","ommlmmo..","ommlmmo..","omllllmo.","omllwlmo.","omllwlmo.","omllwwlmo","ommlwwlmo",".ommllmo.","..ooooo.."],
 [".........",".........","...o.....","..oo.....","..omo....","..omo....",".ommmo...",".ommmo...","ommlmmo..","omllllmo.","omllwlmo.","omllwlmo.","omllwwlmo","ommlwwlmo",".ommllmo.","..ooooo.."],
 [".....o...","....oo...","....omo..","....omo..","...ommo..","...ommmo.","..ommmmo.",".ommlmmo.",".ommlmmo.","omllllmo.","omllwlmo.","omllwlmo.","omllwwlmo","ommlwwlmo",".ommllmo.","..ooooo.."],
 [".........",".........","....o....","....oo...","....omo..","...ommo..","...ommo..","..ommmo..",".ommlmmo.",".omllllmo","omllwlmo.","omllwlmo.","omllwwlmo","ommlwwlmo",".ommllmo.","..ooooo.."]]
def c(r, g, b, a=1.0): return (round(r*255), round(g*255), round(b*255), round(a*255))
BLUE = dict(o=c(.09,.27,.78), m=c(.2,.55,1.0), l=c(.5,.85,1.0), w=c(.95,1.0,1.0))
VIOLET = dict(o=c(.30,.09,.62), m=c(.58,.28,.98), l=c(.84,.64,1.0), w=c(1.0,.93,1.0))
N = 8   # frames in the sheet (the flame pattern repeats twice, the glow pulse and the sparks make one slow loop)

def over(img, box, rgba):
    """alpha-composite a flat rectangle onto img (like draw_rect with an alpha colour)"""
    x, y, w, h = [int(round(v)) for v in box]
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rectangle([x, y, x + w - 1, y + h - 1], fill=rgba)
    img.alpha_composite(layer)

def sheet(colors, px, fw, fh, base, glow, spark, name):
    out = Image.new('RGBA', (fw * N, fh), (0, 0, 0, 0))
    for i in range(N):
        im = Image.new('RGBA', (fw, fh), (0, 0, 0, 0))
        cx, by = base
        t = i / N                                   # 0..1 over the loop
        pulse = 0.5 + 0.5 * math.sin(t * math.tau)
        r = 16.0 + 2.0 * pulse
        gy = -r
        while gy <= r:                              # dithered glow
            gx = -r
            while gx <= r:
                cell = int((gx + gy) / px)
                if cell % 2 == 0 and math.hypot(gx, gy) < r:
                    over(im, (cx + gx, by - 16.0 + gy, px, px), glow)
                gx += px
            gy += px
        over(im, (cx - 14, by - 2, 28, 2), c(.2, .6, 1.0, .16))     # glow on the ground
        over(im, (cx - 8, by - 4, 16, 2), c(.3, .7, 1.0, .14))
        rows = FRAMES[i % 4]
        ox, oy = cx - 4.0 * px, by - len(rows) * px
        for ry, line in enumerate(rows):
            for cxi, ch in enumerate(line):
                if ch != '.': over(im, (ox + cxi * px, oy + ry * px, px, px), colors[ch])
        for k in range(3):                          # rising pixel sparks
            ph = (t + k * 0.33) % 1.0
            sx = math.floor((cx + math.sin(t * math.tau + k * 2.1) * 10.0) / px) * px
            sy = math.floor((oy - 4.0 - ph * 26.0) / px) * px
            over(im, (sx, sy, px, px), (spark[0], spark[1], spark[2], round((1.0 - ph) * 255)))
        out.alpha_composite(im, (i * fw, 0))
    out.save(f'assets/sprites/{name}.png'); print('wrote', name, out.size)

sheet(BLUE, 2, 48, 64, (24, 62), c(.2,.55,1.0,.13), c(.65,.92,1.0), 'flame_blue_sheet')
sheet(VIOLET, 3, 64, 96, (32, 92), c(.6,.3,1.0,.13), c(.85,.7,1.0), 'flame_violet_sheet')

# soft halo behind the floating crystal: two flat discs, like the two draw_circle() calls it replaces
g = Image.new('RGBA', (96, 96), (0, 0, 0, 0))
for rad, col in ((42, c(.55,.3,1.0,.07)), (28, c(.6,.35,1.0,.12))):
    layer = Image.new('RGBA', g.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse([48 - rad, 48 - rad, 48 + rad - 1, 48 + rad - 1], fill=col)
    g.alpha_composite(layer)
g.save('assets/sprites/echo_glow.png'); print('wrote echo_glow', g.size)
