"""
Builds the loading-screen layers from the NEW painted mockup
(assets/reference/loading_screen_new_original.png, 1671x941).

  assets/backgrounds/loading_screen.png   1920x1080 painted scene. Logo + bar frame stay painted in;
                                          the red fill and the "LOADING..." text are removed (they are live in Godot)
  assets/ui/loading_bar_fill.png          blood-red fill strip -> TextureProgressBar "progress"

Run from the project root:   python3 tools/loading_screen/build_loading_assets_v2.py
Needs: numpy, scipy, opencv-python, Pillow.
"""
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi

SRC = "assets/reference/loading_screen_new_original.png"
bgr = cv2.imread(SRC)
H, W = bgr.shape[:2]
rgb = bgr[..., ::-1]

# bar interior (measured on the 1671x941 source)
IX0, IX1, IY0, IY1 = 474, 1194, 838, 872
# "LOADING..." text box
TX0, TX1, TY0, TY1 = 725, 950, 786, 826

clean = bgr.copy()

# 1) empty the bar: flat near-black like the original interior
clean[IY0:IY1, IX0:IX1] = (4, 5, 8)

# 2) remove the "LOADING..." text (bright letters only) by inpainting
box = np.zeros((H, W), bool); box[TY0:TY1, TX0:TX1] = True
lum = 0.3 * rgb[..., 0] + 0.59 * rgb[..., 1] + 0.11 * rgb[..., 2]
m = (lum > 70) & box
m = ndi.binary_dilation(m, np.ones((3, 3), bool), iterations=3)
clean = cv2.inpaint(clean, m.astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA)

# 3) scale to 1920x1080 (source is 1671x941 -> 1920 wide = 1081 tall, crop 1px)
sc = 1920 / W
out = cv2.resize(clean, (1920, int(round(H * sc))), interpolation=cv2.INTER_CUBIC)[:1080]
cv2.imwrite("assets/backgrounds/loading_screen.png", out)
print("background", out.shape, "scale", sc)

# 4) fill strip: real red pixels from the mockup, mirror-tiled to the full interior width
w, h = IX1 - IX0, IY1 - IY0
strip = rgb[IY0:IY1, IX0 + 4:842 - 4]
tile = strip
while tile.shape[1] < w:
    tile = np.concatenate([tile, tile[:, ::-1]], axis=1)
fill = np.dstack([tile[:, :w], np.full((h, w), 255, np.uint8)])
Image.fromarray(fill.astype(np.uint8), "RGBA").save("assets/ui/loading_bar_fill.png")
print("fill", fill.shape)
