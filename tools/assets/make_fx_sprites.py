"""Draws the arrow, the three magic orbs and the Soul Slash wave to PNG files (assets/sprites/), so they can be edited / replaced
like any other sprite. Run from the project root:  python3 tools/assets/make_fx_sprites.py"""
from PIL import Image, ImageDraw
SS = 8   # supersample

def canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))

def fin(im, w, h, path):
    im.resize((w, h), Image.LANCZOS).save(path)

def col(c, a=1.0): return (int(c[0]*255), int(c[1]*255), int(c[2]*255), int(a*255))

def layer_ellipse(base, cx, cy, r, c):
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([(cx-r)*SS, (cy-r)*SS, (cx+r)*SS, (cy+r)*SS], fill=c)
    return Image.alpha_composite(base, lay)

# ---- arrow (art 2x of the in-game size; sprite is shown at scale 0.5). logical box 48x12, origin = centre ----
W, H = 96, 24
im = canvas(W, H); d = ImageDraw.Draw(im)
def P(x, y): return ((x + 24) * 2 * SS, (y + 6) * 2 * SS)   # logical coords (origin at arrow nock-ish) -> hi-res px
def line(p, q, c, w): d.line([P(*p), P(*q)], fill=c, width=int(w * 2 * SS))
line((-16, 0), (6, 0), col((0.78, 0.7, 0.55)), 2)
d.polygon([P(6, -3), P(13, 0), P(6, 3)], fill=col((0.75, 0.78, 0.85)))
line((-16, 0), (-20, -3), col((0.8, 0.3, 0.3)), 2)
line((-16, 0), (-20, 3), col((0.8, 0.3, 0.3)), 2)
fin(im, W, H, "assets/sprites/projectile_arrow.png")

# ---- orbs: 80x80 (2x of a 40x40 logical box) ----
for name, c in (("green", (0.5, 1.0, 0.65)), ("blue", (0.5, 0.85, 1.0)), ("purple", (0.82, 0.38, 1.0))):
    S = 80
    im = canvas(S, S); k = S / 2
    im = layer_ellipse(im, k, k, 17*2, col(c, 0.18))
    im = layer_ellipse(im, k, k, 10*2, col(c, 0.4))
    im = layer_ellipse(im, k, k, 6*2, col(c, 1.0))
    im = layer_ellipse(im, k-2, k-2, 2.5*2, (255, 255, 255, 242))
    fin(im, S, S, f"assets/sprites/projectile_orb_{name}.png")

# NOTE: fx_soul_slash.png is now an 8-frame sheet built by tools/assets/build_soul_slash_from_sheet.py - this old arc is disabled.
# ---- soul slash: unit arc of radius 128 facing right; sprite origin = arc centre (see fx_slash.gd) ----
import math
R = 128; ang = 0.9
w, h = 150, 220
im = canvas(w, h); d = ImageDraw.Draw(im)
oy = h / 2
pts = [((math.cos(a) * R + 4) * SS, (oy + math.sin(a) * R) * SS) for a in [(-ang + 2*ang*i/40) for i in range(41)]]
d.line(pts, fill=col((0.55, 0.85, 1.0)), width=int(7 * SS), joint="curve")
d.line(pts, fill=(255, 255, 255, 255), width=int(3 * SS), joint="curve")
# fin(im, w, h, "assets/sprites/fx_soul_slash.png")   # disabled, see note above
print("ok")
