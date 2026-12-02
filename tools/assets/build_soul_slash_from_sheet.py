"""Builds assets/sprites/fx_soul_slash.png (8-frame animated Soul Slash, 4 cols x 2 rows) from
assets/reference/soul_slash_sheet.png (blue energy crescent sheet, art bulges LEFT, transparent background).
Each frame keeps its original position inside its grid cell so the sweep stays aligned.
pip install pillow numpy ; python3 tools/assets/build_soul_slash_from_sheet.py"""
import os
import numpy as np
from PIL import Image

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
SRC = os.path.join(PROJ, 'assets/reference/soul_slash_sheet.png')
OUT = os.path.join(PROJ, 'assets/sprites/fx_soul_slash.png')
CW, CH, PAD = 448, 512, 32            # output cell size, left padding
COLS = [(0, 400), (400, 740), (740, 1118), (1118, 1536)]          # top row cut positions
COLS2 = [(0, 390), (390, 780), (780, 1160), (1160, 1536)]         # bottom row cut positions

src = Image.open(SRC).convert('RGBA')
out = Image.new('RGBA', (CW * 4, CH * 2), (0, 0, 0, 0))
for r, cuts in enumerate((COLS, COLS2)):
    for c, (x0, x1) in enumerate(cuts):
        crop = src.crop((x0, r * 512, x1, r * 512 + 512))
        # position inside the cell = original position relative to the nominal 384px grid + PAD
        out.paste(crop, (c * CW + PAD + (x0 - c * 384), r * CH))
out.save(OUT)
print('ok', out.size)
