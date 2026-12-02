"""Builds assets/ui/inventory_frame.png (1000x700) by re-slicing the dialogue frame so it can be taller.
Straight rail/bar sections are stretched; skull corners, cross and gem stay 1:1."""
from PIL import Image
S = Image.open("assets/ui/dialogue_frame.png").convert("RGBA")
W, H = 1000, 700
cols = [(0, 130), (130, 335), (335, 590), (590, 800), (800, 926)]   # source x bands
rows = [(0, 175), (175, 225), (225, 309)]                           # source y bands
out_cols = [130, 242, 255, 243, 130]                                # target widths (sum 1000)
out_rows = [175, H - 175 - 84, 84]                                  # target heights
out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
y = 0
for ri, (y0, y1) in enumerate(rows):
    x = 0
    for ci, (x0, x1) in enumerate(cols):
        piece = S.crop((x0, y0, x1, y1)).resize((out_cols[ci], out_rows[ri]), Image.NEAREST)
        out.alpha_composite(piece, (x, y))
        x += out_cols[ci]
    y += out_rows[ri]
out.save("assets/ui/inventory_frame.png")
print(out.size)
