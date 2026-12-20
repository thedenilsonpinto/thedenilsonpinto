"""Frame-level pixel effects for the animation library (numpy + OpenCV).

Two drawing surfaces are used:
  * ``Art``  - an art-resolution RGBA canvas (chunky pixels, upscaled 2x nearest-neighbour):
               explosions, smoke, drones, terminal UI, confetti, flags, text.
  * float images at final resolution: weather (snow, rain, fog, clouds), glow.

All periodic effects use integer cycle counts per loop, so every animation loops seamlessly.
"""
from __future__ import annotations

import cv2
import numpy as np

from ..pixfont import CH, CW, glyph
from .pxlib import PX, hexc


# ===================================================================== art-res canvas
class Art:
    def __init__(self, W: int, H: int):
        self.W, self.H = W, H
        self.rgb = np.zeros((H, W, 3), np.uint8)
        self.a = np.zeros((H, W), np.uint8)

    @staticmethod
    def _c(c):
        return tuple(int(v) for v in (hexc(c) if isinstance(c, str) else c))

    def rect(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        cv2.rectangle(self.rgb, (x0, y0), (x1 - 1, y1 - 1), self._c(c), -1)
        cv2.rectangle(self.a, (x0, y0), (x1 - 1, y1 - 1), 255, -1)

    def disc(self, cx, cy, r, c):
        cv2.circle(self.rgb, (int(round(cx)), int(round(cy))), int(max(r, 0)), self._c(c), -1, cv2.LINE_8)
        cv2.circle(self.a, (int(round(cx)), int(round(cy))), int(max(r, 0)), 255, -1, cv2.LINE_8)

    def line(self, p0, p1, c, w=1):
        p0 = (int(round(p0[0])), int(round(p0[1])))
        p1 = (int(round(p1[0])), int(round(p1[1])))
        cv2.line(self.rgb, p0, p1, self._c(c), w, cv2.LINE_8)
        cv2.line(self.a, p0, p1, 255, w, cv2.LINE_8)

    def poly(self, pts, c):
        p = np.array([[int(round(x)), int(round(y))] for x, y in pts], np.int32)
        cv2.fillPoly(self.rgb, [p], self._c(c), cv2.LINE_8)
        cv2.fillPoly(self.a, [p], 255, cv2.LINE_8)

    def px(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.W and 0 <= y < self.H:
            self.rgb[y, x] = self._c(c)
            self.a[y, x] = 255

    def text(self, s, x, y, c="#F1F5F9", scale=1, shadow=None):
        """Pixel text at art resolution (5x7 font, ``scale`` art pixels per font pixel)."""
        cx = int(x)
        for ch in s:
            g = glyph(ch)
            for r, row in enumerate(g):
                for k in range(CW):
                    if row[k] == "#":
                        if shadow:
                            self.rect(cx + k * scale + 1, y + r * scale + 1, cx + (k + 1) * scale + 1, y + (r + 1) * scale + 1, shadow)
            for r, row in enumerate(g):
                for k in range(CW):
                    if row[k] == "#":
                        self.rect(cx + k * scale, y + r * scale, cx + (k + 1) * scale, y + (r + 1) * scale, c)
            cx += (CW + 1) * scale
        return cx

    def sprite(self, grid, pal, x, y, flip=False):
        for r, row in enumerate(grid):
            row = row[::-1] if flip else row
            for c, ch in enumerate(row):
                if ch in pal:
                    self.px(x + c, y + r, pal[ch])

    def upscale(self, k: int = 2):
        rgb = cv2.resize(self.rgb, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)
        a = cv2.resize(self.a, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)
        return rgb.astype(np.float32), (a.astype(np.float32) / 255.0)


def text_width_art(s: str, scale: int = 1) -> int:
    return (len(s) * (CW + 1) - 1) * scale


def over(dst: np.ndarray, rgb: np.ndarray, a: np.ndarray, opacity: float = 1.0) -> None:
    a = (a * opacity)[..., None]
    dst[:] = dst * (1 - a) + rgb * a


def add_glow(dst: np.ndarray, cx, cy, r, color, strength=0.6):
    """Soft additive glow (warm light) at final resolution."""
    H, W = dst.shape[:2]
    x0, x1 = int(max(cx - r, 0)), int(min(cx + r, W))
    y0, y1 = int(max(cy - r, 0)), int(min(cy + r, H))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    g = np.clip(1 - d, 0, 1) ** 2 * strength
    dst[y0:y1, x0:x1] += g[..., None] * hexc(color)[None, None, :] * 0.5
    np.clip(dst, 0, 255, out=dst)


# ===================================================================== weather
class Snow:
    def __init__(self, W, H, n=110, seed=1, sizes=(1, 2), speeds=(1, 2, 3), sway=6.0, color="#F1F5F9"):
        r = np.random.default_rng(seed)
        self.W, self.H = W, H
        self.x0 = r.uniform(0, W, n)
        self.y0 = r.uniform(0, H, n)
        self.v = r.choice(speeds, n)
        self.s = r.choice(sizes, n)
        self.m = r.choice([1, 2], n)
        self.ph = r.uniform(0, 2 * np.pi, n)
        self.sway = sway
        self.color = hexc(color)
        self.drift = r.uniform(0.0, 0.5, n)

    def draw(self, f, t, opacity=0.95):
        y = (self.y0 + self.v * self.H * t) % self.H
        x = (self.x0 + self.sway * np.sin(2 * np.pi * self.m * t + self.ph) + self.drift * y) % self.W
        for xi, yi, si in zip(x.astype(int), y.astype(int), self.s):
            f[yi:yi + si, xi:xi + si] = f[yi:yi + si, xi:xi + si] * (1 - opacity) + self.color * opacity


class Rain:
    def __init__(self, W, H, n=120, seed=2, color="#C8D6E2"):
        r = np.random.default_rng(seed)
        self.W, self.H = W, H
        self.x0 = r.uniform(0, W, n)
        self.y0 = r.uniform(0, H, n)
        self.v = r.choice([5, 6, 7], n)
        self.l = r.integers(5, 10, n)
        self.color = hexc(color)

    def draw(self, f, t, opacity=0.55):
        y = (self.y0 + self.v * self.H * t) % self.H
        x = (self.x0 - 0.18 * y) % self.W
        for xi, yi, li in zip(x, y, self.l):
            for k in range(int(li)):
                px_, py_ = int(xi - 0.18 * k) % self.W, int(yi + k)
                if 0 <= py_ < self.H:
                    f[py_, px_] = f[py_, px_] * (1 - opacity) + self.color * opacity


class Wind:
    """Thin horizontal wind streaks sliding right; one full width per loop (integer cycle)."""

    def __init__(self, W, H, n=14, seed=3, y_range=(0.15, 0.8), color="#F1F5F9"):
        r = np.random.default_rng(seed)
        self.W, self.H = W, H
        self.x0 = r.uniform(0, W, n)
        self.y = r.uniform(y_range[0] * H, y_range[1] * H, n).astype(int)
        self.l = r.integers(14, 40, n)
        self.v = r.choice([1, 2], n)
        self.color = hexc(color)

    def draw(self, f, t, opacity=0.35):
        x = (self.x0 + self.v * self.W * t) % self.W
        for xi, yi, li in zip(x.astype(int), self.y, self.l):
            a, b = xi, min(xi + li, self.W)
            f[yi, a:b] = f[yi, a:b] * (1 - opacity) + self.color * opacity
            if xi + li > self.W:
                f[yi, 0:xi + li - self.W] = f[yi, 0:xi + li - self.W] * (1 - opacity) + self.color * opacity


class Drift:
    """Soft noise layer (clouds / fog) that slides ``shift`` px per loop using a cross-fade
    so the loop closes exactly. ``alpha`` is a periodic (H, W) float map in [0, 1]."""

    def __init__(self, alpha: np.ndarray, color_lo, color_hi, shift: int, opacity=1.0, lit=None):
        self.n = alpha.astype(np.float32)
        self.lo, self.hi = hexc(color_lo), hexc(color_hi)
        self.shift, self.opacity = int(shift), opacity
        self.lit = lit

    def at(self, t):
        s = self.shift
        a1 = np.roll(self.n, -(int(s * t) + s), axis=1)
        a0 = np.roll(self.n, -int(s * t), axis=1)
        return (1 - t) * a1 + t * a0

    def draw(self, f, t, opacity=None):
        a = self.at(t)
        h = a.shape[0]
        shade = np.clip(np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None] * 0.6 + a * 0.5, 0, 1)
        col = self.lo[None, None, :] * (1 - shade[..., None]) + self.hi[None, None, :] * shade[..., None]
        over(f[:a.shape[0]], col, a, self.opacity if opacity is None else opacity)


def cloud_alpha(px: PX, seed: int, coverage=0.52, band=(0.0, 0.45), soft=0.07):
    """Periodic puffy-cloud alpha map (art res)."""
    n = px.fbm(14 * px.u, 46 * px.u, seed, 4, 0.55)
    n2 = px.fbm(5 * px.u, 18 * px.u, seed + 7, 3)
    v = n * 0.75 + n2 * 0.25
    yy = px.yy / px.H
    env = np.clip((yy - band[0]) / 0.08, 0, 1) * np.clip((band[1] - yy) / 0.12, 0, 1)
    a = np.clip((v * env - (1 - coverage) * 0.62) / soft, 0, 1)
    return (np.floor(a * 3 + 0.5) / 3).astype(np.float32)          # 4 tones = pixel-art shading


def fog_alpha(px: PX, seed: int, y0=0.55, y1=1.0, density=0.5):
    n = px.fbm(10 * px.u, 70 * px.u, seed, 3)
    yy = px.yy / px.H
    env = np.clip((yy - y0) / 0.15, 0, 1) * np.clip((y1 - yy) / 0.2 + 0.4, 0, 1)
    a = np.clip((n * 1.25 - 0.28) * env * density * 1.6, 0, 1)
    return (np.floor(a * 4 + 0.5) / 4).astype(np.float32)


# ===================================================================== combat-free arcade effects (art res)
def explosion(art: Art, cx, cy, p: float, scale=1.0):
    """Retro explosion sprite. p in [0, 1]: fireball grows, fades to smoke."""
    if p < 0 or p > 1:
        return
    rng = np.random.default_rng(11)
    R = 15 * scale
    grow = np.sin(min(p / 0.45, 1) * np.pi / 2)
    r = R * (0.25 + 0.75 * grow)
    fade = np.clip((p - 0.35) / 0.65, 0, 1)
    if p < 0.7:
        # fireball: layered jagged discs
        for k, c in enumerate(["#5E4E38", "#B5622A", "#E8A33D", "#F6D27A", "#FFF6D6"]):
            rr = r * (1.0 - 0.18 * k) * (1.0 - 0.4 * fade)
            pts = []
            for i in range(14):
                a = i / 14 * 2 * np.pi
                j = 1 + 0.22 * np.sin(a * 3 + k) + rng.uniform(-0.08, 0.08)
                pts.append((cx + np.cos(a) * rr * j, cy - 2 * scale + np.sin(a) * rr * j * 0.85))
            if rr > 1:
                art.poly(pts, c)
    # debris sparks
    for i in range(10):
        a = i / 10 * 2 * np.pi + 0.3
        d = R * 1.5 * grow * (0.8 + 0.4 * ((i * 37) % 10) / 10)
        x, y = cx + np.cos(a) * d, cy - 3 * scale + np.sin(a) * d * 0.7 + 14 * (p ** 2)
        if p < 0.8:
            art.rect(x, y, x + 2, y + 2, "#F6D27A" if i % 2 else "#E8A33D")
    # smoke plume: three-tone puffs rising
    if p > 0.25:
        q = (p - 0.25) / 0.75
        for i, (dx, c) in enumerate([(-6, "#8A8F94"), (0, "#A6ABAE"), (6, "#7B8084"), (-2, "#C5C9CB")]):
            rr = (5 + 5 * q + i) * scale * (1.0 - 0.25 * q)
            art.disc(cx + dx * scale * (0.5 + q), cy - 4 * scale - q * 20 * scale - i * 3, rr, c)
    # ground dust ring
    if 0.1 < p < 0.85:
        w = int(30 * scale * min((p - 0.1) / 0.5, 1))
        art.rect(cx - w, cy + 5 * scale, cx + w, cy + 7 * scale, "#C3B091")


def muzzle_flash(art: Art, x, y, ang, size=1.0):
    pts = []
    for i in range(12):
        a = ang + (i - 6) * 0.09
        r = (11 if i % 2 == 0 else 5) * size
        pts.append((x + np.cos(a) * r, y + np.sin(a) * r * 0.6))
    art.poly([(x, y)] + pts, "#FF9933")
    art.poly([(x, y)] + [(x + (px_ - x) * 0.6, y + (py_ - y) * 0.6) for px_, py_ in pts], "#F6D27A")
    art.disc(x, y, 2 * size, "#FFFFFF")


def pixel_burst(art: Art, cx, cy, p: float, seed=0, color="#E8A33D"):
    """Non-graphic 'defeated' effect: a ring of square shards that scatter and fade."""
    r = np.random.default_rng(seed)
    for i in range(16):
        a = i / 16 * 2 * np.pi + r.uniform(-.2, .2)
        d = 4 + 20 * p * r.uniform(.6, 1.2)
        s = 3 if p < .5 else 2
        if p < 0.9:
            art.rect(cx + np.cos(a) * d, cy + np.sin(a) * d * 0.8 + 8 * p * p, cx + np.cos(a) * d + s, cy + np.sin(a) * d * 0.8 + 8 * p * p + s,
                     color if i % 3 else "#F1F5F9")


def confetti(art: Art, t: float, n=46, seed=5, colors=("#B5A46C", "#F1F5F9", "#C3B091", "#FF9933", "#138808")):
    r = np.random.default_rng(seed)
    for i in range(n):
        x0, y0 = r.uniform(0, art.W), r.uniform(0, art.H)
        v = r.choice([1, 2])
        x = (x0 + 5 * np.sin(2 * np.pi * (t + i / n))) % art.W
        y = (y0 + v * art.H * t) % art.H
        art.rect(x, y, x + 2, y + 2, colors[i % len(colors)])


def flag(art: Art, x, y, w, h, t: float, pole=True):
    """Waving tricolour (saffron / white / green, navy chakra) drawn as vertical slices."""
    band = h / 3
    for i in range(int(w)):
        off = 1.6 * np.sin(2 * np.pi * (t * 2 - i / (w * 0.9))) * (i / w)
        for k, c in enumerate(["#FF9933", "#FFFFFF", "#138808"]):
            art.rect(x + i, y + k * band + off, x + i + 1, y + (k + 1) * band + off, c)
    cxm = x + w / 2
    cym = y + 1.5 * band + 1.6 * np.sin(2 * np.pi * (t * 2 - 0.5)) * 0.5
    art.disc(cxm, cym, max(1.0, band / 2.3), "#000080")
    if pole:
        art.rect(x - 2, y - 2, x, y + h + 40, "#C3B091")
        art.disc(x - 1, y - 3, 2, "#B5A46C")


def smoke_puff(art: Art, x, y, p: float, size=1.0):
    if not 0 <= p <= 1:
        return
    r = (3 + 6 * p) * size
    c = ["#C5C9CB", "#A6ABAE", "#8A8F94"][min(2, int(p * 3))]
    art.disc(x + 4 * p, y - 12 * p * size, r, c)


# ===================================================================== drone silhouettes (fictional NPCs)
DRONE = ["..........K..........",
         "..........K..........",
         ".....KKKKKKKKKKK.....",
         "...KKKKKKKKKKKKKKK...",
         "..KKKKKKKaaKKKKKKKK..",
         ".KKKKKKKaAAaKKKKKKKK.",
         ".KKKKKKKaAAaKKKKKKKK.",
         "..KKKKKKKaaKKKKKKKK..",
         "...KKKKKKKKKKKKKKK...",
         ".....KKKKKKKKKKK.....",
         "..K..K.......K..K....",
         ".KK..K.......K..KK..."]


def drone(art: Art, x, y, bob=0.0, dim=1.0):
    pal = {"K": (24, 28, 24), "a": (181, 164, 108), "A": (240, 207, 138)}
    art.sprite(DRONE, pal, int(x), int(y + bob))
    art.rect(x + 2, y + bob + 12, x + 8, y + bob + 13, (20, 24, 20))


def terminal(art: Art, x, y, w=62, h=42, lines=None, t=0.0, title="AI-TERMINAL"):
    """Retro command-terminal monitor with scrolling content."""
    art.rect(x - 3, y - 3, x + w + 3, y + h + 3, "#2B3646")
    art.rect(x - 2, y - 2, x + w + 2, y + h + 2, "#101510")
    art.rect(x, y, x + w, y + h, "#0E1A12")
    art.rect(x, y, x + w, y + 7, "#283618")
    art.text(title, x + 3, y + 1, "#C3B091", 1)
    for i, ln in enumerate(lines or []):
        art.text(ln[0], x + 3, y + 10 + i * 8, ln[1], 1)
    art.rect(x + w / 2 - 4, y + h + 3, x + w / 2 + 4, y + h + 8, "#2B3646")
    art.rect(x + w / 2 - 12, y + h + 8, x + w / 2 + 12, y + h + 10, "#475569")


def bar_chart(art: Art, x, y, w, h, t, n=7, seed=3, color="#B5A46C"):
    r = np.random.default_rng(seed)
    base = r.uniform(0.25, 1.0, n)
    for i in range(n):
        v = np.clip(base[i] * (0.65 + 0.35 * np.sin(2 * np.pi * t + i)), 0.1, 1)
        bw = w / n
        art.rect(x + i * bw + 1, y + h * (1 - v), x + (i + 1) * bw - 1, y + h, color)
