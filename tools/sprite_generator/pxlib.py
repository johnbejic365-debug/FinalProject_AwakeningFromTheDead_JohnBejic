"""Small pixel-art toolkit: supersampled masks -> crisp shaded pixels -> coloured outline."""
import math
import numpy as np
from PIL import Image, ImageDraw

SS = 4
OUT = (20, 14, 30)
SH_T = (34, 26, 66)      # shadow tint (cool purple)
LI_T = (255, 236, 196)   # highlight tint (warm)


def mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def dark(c, k=0.38):
    return mix(c, SH_T, k)


def lite(c, k=0.28):
    return mix(c, LI_T, k)


def rad(a):
    return math.radians(a)


def dv(a, l):
    """Vector pointing DOWN rotated forward (+x) by a degrees."""
    return (math.sin(rad(a)) * l, math.cos(rad(a)) * l)


def uv(a, l):
    """Vector pointing UP rotated clockwise (toward +x) by a degrees."""
    return (math.sin(rad(a)) * l, -math.cos(rad(a)) * l)


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def sub(p, q):
    return (p[0] - q[0], p[1] - q[1])


def mul(p, k):
    return (p[0] * k, p[1] * k)


def rot(p, a):
    c, s = math.cos(rad(a)), math.sin(rad(a))
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def shift(M, dx, dy):
    """shift(M,dx,dy)[y,x] = M[y-dy, x-dx], zero padded."""
    H, W = M.shape
    R = np.zeros_like(M)
    ys, yd = slice(max(0, dy), min(H, H + dy)), slice(max(0, -dy), min(H, H - dy))
    xs, xd = slice(max(0, dx), min(W, W + dx)), slice(max(0, -dx), min(W, W - dx))
    R[ys, xs] = M[yd, xd]
    return R


BR = [(1, 0), (0, 1), (1, 1)]
TL = [(-1, 0), (0, -1), (-1, -1)]


def band(M, t, dirs):
    out = np.zeros_like(M)
    for k in range(1, t + 1):
        for dx, dy in dirs:
            out |= M & ~shift(M, -dx * k, -dy * k)
    return out


class Mk:
    """Mask builder (draws at SS x resolution, returns boolean mask)."""

    def __init__(self, W, H):
        self.W, self.H = W, H
        self.im = Image.new("L", (W * SS, H * SS), 0)
        self.d = ImageDraw.Draw(self.im)

    def poly(self, pts):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=255)
        return self

    def ell(self, cx, cy, rx, ry=None):
        ry = rx if ry is None else ry
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=255)
        return self

    def cap(self, p0, r0, p1, r1=None):
        r1 = r0 if r1 is None else r1
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy) or 1e-6
        nx, ny = -dy / L, dx / L
        self.poly([(p0[0] + nx * r0, p0[1] + ny * r0), (p1[0] + nx * r1, p1[1] + ny * r1),
                   (p1[0] - nx * r1, p1[1] - ny * r1), (p0[0] - nx * r0, p0[1] - ny * r0)])
        self.ell(p0[0], p0[1], r0)
        self.ell(p1[0], p1[1], r1)
        return self

    def rect(self, x0, y0, x1, y1):
        self.d.rectangle([x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1], fill=255)
        return self

    def get(self):
        a = np.asarray(self.im.resize((self.W, self.H), Image.BOX))
        return a >= 128


class Canvas:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.rgb = np.zeros((H, W, 3), np.float32)
        self.a = np.zeros((H, W), np.float32)
        self.grp = np.full((H, W), -1, np.int32)
        self._gid = {}

    def mk(self):
        return Mk(self.W, self.H)

    def gid(self, g):
        if g is None:
            g = "_anon%d" % len(self._gid)
        if g not in self._gid:
            self._gid[g] = len(self._gid)
        return self._gid[g]

    def paint(self, mask, base, shade=2, hi=1, line=True, grp=None, alpha=1.0, flat=False,
              hcol=None, scol=None, lcol=None, linek=0.55):
        M = mask
        if M is None or not M.any():
            return
        gid = self.gid(grp)
        col = np.empty((self.H, self.W, 3), np.float32)
        col[:] = base
        if not flat:
            sh = band(M, shade, BR) if shade else np.zeros_like(M)
            hl = (band(M, hi, TL) & ~sh) if hi else np.zeros_like(M)
            col[sh] = scol or dark(base, 0.36)
            col[hl] = hcol or lite(base, 0.26)
        over = None
        if line:
            inner = shift(M, 1, 0) & shift(M, -1, 0) & shift(M, 0, 1) & shift(M, 0, -1)
            edge = M & ~inner
            over = edge & (self.a > 0) & (self.grp != gid)
        self.rgb[M] = col[M]
        self.a[M] = alpha
        self.grp[M] = gid
        if over is not None and over.any():
            self.rgb[over] = lcol or mix(dark(base, linek), OUT, 0.35)

    def px(self, x, y, color, alpha=1.0):
        xi, yi = int(math.floor(x)), int(math.floor(y))
        if 0 <= xi < self.W and 0 <= yi < self.H:
            self.rgb[yi, xi] = color
            self.a[yi, xi] = alpha

    def pxs(self, pts, color, alpha=1.0):
        for x, y in pts:
            self.px(x, y, color, alpha)

    def outline(self, col=OUT, ghost=False):
        A = self.a > 0
        res_rgb = self.rgb.copy()
        res_a = self.a.copy()
        assigned = np.zeros_like(A)
        for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
            nb = shift(A, dx, dy)  # nb[y,x] = A[y-dy,x-dx]  -> neighbour at (x-dx, y-dy)
            cond = (~A) & nb & ~assigned
            if not cond.any():
                continue
            src = np.zeros_like(self.rgb)
            for c in range(3):
                src[..., c] = shift(self.rgb[..., c], dx, dy)
            sa = shift(self.a, dx, dy)
            ys, xs = np.nonzero(cond)
            for y, x in zip(ys, xs):
                res_rgb[y, x] = mix(dark(tuple(src[y, x]), 0.5), col, 0.55)
                res_a[y, x] = max(0.55, sa[y, x]) if ghost else 1.0
            assigned |= cond
        self.rgb, self.a = res_rgb, res_a

    def image(self):
        arr = np.zeros((self.H, self.W, 4), np.uint8)
        arr[..., :3] = np.clip(self.rgb, 0, 255).astype(np.uint8)
        arr[..., 3] = np.clip(self.a * 255, 0, 255).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")


def fx_layer(W, H):
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def arc_fx(img, center, r_in, r_out, a0, a1, color, alpha=0.8, steps=18):
    """Crescent slash: angles measured from up, clockwise. Thickens toward a1."""
    SSf = 4
    big = Image.new("RGBA", (img.width * SSf, img.height * SSf), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    outer, inner = [], []
    for i in range(steps + 1):
        t = i / steps
        a = a0 + (a1 - a0) * t
        thick = math.sin(math.pi * min(1, t * 0.9 + 0.1))
        ro = r_in + (r_out - r_in) * (0.35 + 0.65 * thick)
        ri = r_in
        outer.append((center[0] + math.sin(rad(a)) * ro, center[1] - math.cos(rad(a)) * ro))
        inner.append((center[0] + math.sin(rad(a)) * ri, center[1] - math.cos(rad(a)) * ri))
    pts = outer + inner[::-1]
    d.polygon([(x * SSf, y * SSf) for x, y in pts], fill=color + (int(255 * alpha),))
    small = big.resize(img.size, Image.BOX)
    arr = np.array(small)
    arr[..., 3] = np.where(arr[..., 3] > 90, np.minimum(255, arr[..., 3] * 1.1), 0)
    img.alpha_composite(Image.fromarray(arr.astype(np.uint8), "RGBA"))


def glow_fx(img, c, r, color, alpha=0.5):
    """Soft additive-looking glow composited OVER the image (does not recolour body pixels)."""
    W, H = img.size
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx + 0.5 - c[0], yy + 0.5 - c[1])
    a = np.zeros((H, W), np.float32)
    for rr, aa in [(r, 0.30), (r * 0.66, 0.5), (r * 0.36, 0.9)]:
        a = np.where(d <= rr, np.maximum(a, aa), a)
    layer = np.zeros((H, W, 4), np.uint8)
    layer[..., :3] = color
    layer[..., 3] = np.clip(a * alpha * 255, 0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(layer, "RGBA"))
