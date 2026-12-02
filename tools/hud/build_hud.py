"""Builds the gothic HUD art in assets/ui/ from the HUD mockup image.
Usage: python3 build_hud.py path/to/hud_mockup.png   (needs Pillow)
The mockup text/icons are erased so Godot can draw live values on top."""
import sys, os
from PIL import Image, ImageDraw
import numpy as np
from scipy import ndimage
src = sys.argv[1]
out = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'ui')
im = Image.open(src).convert('RGB')
S = 0.84   # asset scale (2x of the 0.42 on-screen scale used by main.gd)

def keyed(box, name):
    c = im.crop(box).convert('RGBA'); px = c.load()
    for y in range(c.height):
        for x in range(c.width):
            r, g, b, _ = px[x, y]
            a = max(0, min(255, int((max(r, g, b) - 22) * 255 / 60)))
            px[x, y] = (r, g, b, a)
    c = c.resize((max(1, int(c.width * S)), max(1, int(c.height * S))), Image.LANCZOS)
    c.save(os.path.join(out, name))

keyed((395, 100, 455, 172), 'hud_icon_xp.png')
keyed((712, 100, 785, 172), 'hud_icon_coin.png')
keyed((1000, 95, 1066, 172), 'hud_icon_potion.png')
keyed((1328, 95, 1395, 172), 'hud_icon_soul.png')

# red HP fill (kept separately so the game can scale it by health)
FX0, FX1, FY0, FY1 = 196, 840, 234, 288
im.crop((FX0, FY0, FX1, FY1)).resize((int((FX1-FX0)*S), int((FY1-FY0)*S)), Image.LANCZOS).save(os.path.join(out, 'hud_hp_fill.png'))

d = ImageDraw.Draw(im)
INT = (0, 0, 11)
for x0, x1 in [(195, 322), (392, 652), (712, 942), (1003, 1262), (1326, 1562)]:
    d.rectangle((x0, 100, x1, 172), fill=INT)          # top bar interiors
d.rectangle((FX0, FY0, FX1, FY1), fill=(0, 0, 8))      # empty HP trough
d.rectangle((945, 238, 1175, 284), fill=(0, 0, 9))     # HP text

def cutout(c, thresh=48, force=()):
    """Make the night-sky background around the frame transparent (flood from the edges).
    The frame is dilated first so tiny gaps in the border cannot let the flood into the panel."""
    rgb = np.array(c.convert('RGB')).astype(int)
    frame = rgb.max(axis=2) >= thresh
    sealed = ndimage.binary_dilation(frame, iterations=3)
    lab, n = ndimage.label(~sealed)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(edge))
    bg = ndimage.binary_erosion(bg, iterations=2) | (bg & ~ndimage.binary_dilation(frame, iterations=1))
    solid = ~bg
    for x0, y0, x1, y1 in force:      # panels that are open on one side: keep solid
        solid[y0:y1, x0:x1] = True
    # drop stray specks (tree branches etc.) that are not part of the big frame pieces
    lab2, n2 = ndimage.label(solid, structure=np.ones((3, 3)))
    sizes = ndimage.sum(solid, lab2, range(1, n2 + 1))
    keep = [i + 1 for i, sz in enumerate(sizes) if sz > 1500]
    solid = np.isin(lab2, keep)
    alpha = (solid * 255).astype(np.uint8)
    from PIL import ImageFilter
    alpha = np.array(Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(0.7)))
    return Image.fromarray(np.dstack([rgb.astype(np.uint8), alpha]), 'RGBA')

def save(box, name, force=()):
    c = cutout(im.crop(box), force=force)
    c = c.resize((int(c.width*S), int(c.height*S)), Image.LANCZOS)
    c.save(os.path.join(out, name)); print(name, c.size)
save((20, 40, 1650, 215), 'hud_top.png')
save((30, 195, 1250, 355), 'hud_hp.png', force=[(895-30, 236-195, 1205-30, 287-195)])
