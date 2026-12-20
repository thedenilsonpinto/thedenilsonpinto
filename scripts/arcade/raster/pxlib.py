"""Pixel-art primitives for the Jammu & Kashmir environments (numpy + OpenCV).

Everything is generated procedurally at a small 'art' resolution (e.g. 500x130) and shown at
2x nearest-neighbour. All noise is horizontally periodic, so any layer can scroll forever
(walking / running animations) without a seam.
"""
from __future__ import annotations

import cv2
import numpy as np

_B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16.0


def hexc(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


class PX:
    """A drawing context of art size (W, H)."""

    def __init__(self, W: int, H: int):
        self.W, self.H = W, H
        self.bayer = np.tile(_B4, (H // 4 + 1, W // 4 + 1))[:H, :W]
        self.yy = np.arange(H, dtype=np.float32)[:, None]
        self.xx = np.arange(W, dtype=np.float32)[None, :]
        self.u = H / 130.0           # design unit: scenes are authored for H = 130

    # ---------------------------------------------------------------- noise (x-periodic)
    def noise(self, cy: float, cx: float, seed: int) -> np.ndarray:
        gw = max(2, int(round(self.W / cx)))
        gh = int(self.H / cy) + 3
        g = np.random.default_rng(seed).random((gh, gw)).astype(np.float32)
        g3 = np.tile(g, (1, 3))
        up = cv2.resize(g3, (gw * 3 * 8, gh * 8), interpolation=cv2.INTER_CUBIC)
        up = cv2.resize(up, (self.W * 3, int(gh * cy)), interpolation=cv2.INTER_CUBIC)
        up = up[:, self.W:2 * self.W]
        if up.shape[0] < self.H:
            up = np.pad(up, ((0, self.H - up.shape[0]), (0, 0)), mode="edge")
        return np.clip(up[:self.H], 0, 1)

    def fbm(self, cy, cx, seed, octs=4, gain=0.5) -> np.ndarray:
        out = np.zeros((self.H, self.W), np.float32)
        amp, tot = 1.0, 0.0
        for i in range(octs):
            out += amp * self.noise(max(cy / 2 ** i, 1.5), max(cx / 2 ** i, 1.5), seed + 31 * i)
            tot += amp
            amp *= gain
        return out / tot

    def noise1(self, cell: float, seed: int) -> np.ndarray:
        m = max(2, int(round(self.W / cell)))
        g = np.random.default_rng(seed).random(m).astype(np.float32)
        x = np.arange(self.W, dtype=np.float32) * m / self.W
        i0 = np.floor(x).astype(int)
        f = x - i0
        f = f * f * (3 - 2 * f)
        return g[i0 % m] * (1 - f) + g[(i0 + 1) % m] * f

    def fbm1(self, cell, seed, octs=5, gain=0.55) -> np.ndarray:
        out = np.zeros(self.W, np.float32)
        amp, tot = 1.0, 0.0
        for i in range(octs):
            out += amp * self.noise1(max(cell / 2 ** i, 2), seed + 17 * i)
            tot += amp
            amp *= gain
        return out / tot

    # ---------------------------------------------------------------- colour
    def ramp(self, colors, t, dither=True) -> np.ndarray:
        cols = np.array([hexc(c) if isinstance(c, str) else c for c in colors], np.float32)
        n = len(cols) - 1
        x = np.clip(t, 0, 1) * n
        if dither and x.shape == self.bayer.shape:
            x = np.floor(x + 0.5 + (self.bayer - 0.5) * 0.55)
        else:
            x = np.round(x)
        return cols[np.clip(x, 0, n).astype(int)]

    def sky(self, colors, glow=None, top=0.0, bottom=0.75) -> np.ndarray:
        """Vertical gradient sky. ``glow`` = (x_frac, y_frac, radius_frac, [colors])."""
        t = smooth(top, bottom, self.yy / self.H) * np.ones((1, self.W), np.float32)
        img = self.ramp(colors, t)
        if glow:
            gx, gy, gr, gcols = glow
            d = np.sqrt(((self.xx - gx * self.W) / (gr * self.W * 1.6)) ** 2 + ((self.yy - gy * self.H) / (gr * self.H * 1.5)) ** 2)
            g = np.clip(1 - d, 0, 1) ** 1.5
            gl = self.ramp(gcols, np.clip(g * 1.3, 0, 1))
            m = smooth(0.12, 0.75, g)[..., None]
            img = img * (1 - m) + gl * m
        return img.astype(np.float32)

    # ---------------------------------------------------------------- terrain layers
    def mountain(self, base_y, peak_h, seed, cell, rough, pal, snow_depth, facet=0.9, haze=0.0, ridge_pow=1.5):
        """Ridged-noise mountain range. Returns (rgb, alpha, ridge_y)."""
        W, H = self.W, self.H
        r = np.zeros(W, np.float32)
        amp, tot = 1.0, 0.0
        for i in range(6):
            nz = self.noise1(cell / 2 ** i, seed + 13 * i)
            r += amp * (1 - np.abs(2 * nz - 1))
            tot += amp
            amp *= rough
        r = (r / tot) ** ridge_pow
        r = (r - r.min()) / (r.max() - r.min() + 1e-6)
        h = base_y - peak_h * r
        g = np.gradient(np.concatenate([h[-12:], h, h[:12]])).astype(np.float32)
        dh = cv2.GaussianBlur(g.reshape(1, -1), (0, 0), 2.2).ravel()[12:-12]
        depth = self.yy - h[None, :]
        inside = depth >= 0
        n1 = self.fbm(9 * self.u, 14 * self.u, seed + 5, 4)
        n2 = self.fbm(40 * self.u, 4 * self.u, seed + 9, 3)
        lit = np.clip(0.5 - np.tanh(dh[None, :] * 1.1) * 0.36 * facet + (n1 - 0.5) * 0.42 + (n2 - 0.5) * 0.30, 0, 1)
        sd = snow_depth * (0.35 + 1.3 * self.fbm(12 * self.u, 10 * self.u, seed + 21, 4)) * (0.55 + 0.9 * (r[None, :] ** 0.8))
        snow = inside & (depth < sd)
        rock = self.ramp(pal["rock"], np.clip(lit * 0.85 + 0.08 * np.clip(depth / (90 * self.u), 0, 1), 0, 1))
        snw = self.ramp(pal["snow"], np.clip(lit * 1.05 + 0.1, 0, 1))
        img = np.where(snow[..., None], snw, rock)
        foot = smooth(base_y - 40 * self.u, base_y + 4, self.yy) * np.ones((1, W), np.float32)
        img = img * (1 - 0.18 * foot[..., None])
        if haze > 0:
            k = haze * smooth(base_y - peak_h, base_y, self.yy)[..., None]
            img = img * (1 - k) + hexc(pal["haze"]) * k
        return img.astype(np.float32), inside.astype(np.float32), h

    def field(self, ridge, c_top, c_bot, span, dither=False):
        m = self.yy >= ridge[None, :]
        t = np.clip((self.yy - ridge[None, :]) / span, 0, 1)
        return self.ramp([c_top, c_bot] if isinstance(c_top, str) else c_top, t, dither=dither), m.astype(np.float32)


# ------------------------------------------------------------------ canvases for drawn objects
class Layer:
    """RGB uint8 canvas + painted mask, with x-wrapped drawing helpers."""

    def __init__(self, W: int, H: int):
        self.W, self.H = W, H
        self.img = np.zeros((H, W, 3), np.uint8)
        self.mask = np.zeros((H, W), np.uint8)

    def wrap(self, fn, cx, *a, **k):
        for off in (-self.W, 0, self.W):
            fn(self.img, cx + off, *a, **k)

    def finish(self):
        painted = (self.mask > 0) | (self.img.sum(2) > 0)
        return self.img.astype(np.float32), painted.astype(np.float32)


def _c(v):
    return tuple(int(x) for x in (hexc(v) if isinstance(v, str) else v))


def poly(img, pts, col):
    cv2.fillPoly(img, [np.array(pts, np.int32)], _c(col), cv2.LINE_8)


def rect(img, x0, y0, x1, y1, col):
    cv2.rectangle(img, (int(x0), int(y0)), (int(x1), int(y1)), _c(col), -1)


def line(img, p0, p1, col, w=1):
    cv2.line(img, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), _c(col), w, cv2.LINE_8)


def disc(img, cx, cy, r, col):
    cv2.circle(img, (int(cx), int(cy)), int(max(r, 1)), _c(col), -1, cv2.LINE_8)


def pine(img, cx, by, h, w, pal, rng, snow=True, trunk=True):
    """Layered conifer. ``pal`` keys: dark, mid, light, snow, trunk."""
    n = int(np.clip(h / 8, 3, 12))
    if trunk:
        cv2.rectangle(img, (int(cx - max(1, w // 14)), int(by - h * 0.12)), (int(cx + max(1, w // 14)), int(by)), _c(pal["trunk"]), -1)
    tier_h = h * 0.9 / n * 1.9
    for k in range(n):
        apex_y = by - h + k * (h * 0.82 / n)
        base_y = min(apex_y + tier_h, by - h * 0.06)
        half = (w / 2) * (0.22 + 0.78 * (k + 1) / n)
        jag = rng.uniform(-0.12, 0.12) * half
        cv2.fillConvexPoly(img, np.array([[cx, apex_y], [cx - half, base_y], [cx, base_y - tier_h * 0.12]], np.int32), _c(pal["mid"]), cv2.LINE_8)
        cv2.fillConvexPoly(img, np.array([[cx, apex_y], [cx + half + jag, base_y], [cx, base_y - tier_h * 0.12]], np.int32), _c(pal["dark"]), cv2.LINE_8)
        cv2.line(img, (int(cx), int(apex_y)), (int(cx - half), int(base_y)), _c(pal["light"]), 1, cv2.LINE_8)
        if snow:
            sn = np.array([[cx, apex_y], [cx - half * 0.62, apex_y + (base_y - apex_y) * 0.62],
                           [cx - half * 0.15, apex_y + (base_y - apex_y) * 0.42], [cx + half * 0.3, apex_y + (base_y - apex_y) * 0.55]], np.int32)
            cv2.fillConvexPoly(img, sn, _c(pal["snow"]), cv2.LINE_8)


def pine_row(px: PX, base_curve, count, hmin, hmax, wmul, pal, seed, snow=True):
    rng = np.random.default_rng(seed)
    L = Layer(px.W, px.H)
    xs = np.sort(rng.uniform(0, px.W, count))
    for x in xs:
        by = int(base_curve[int(np.clip(x, 0, px.W - 1)) % px.W] + rng.integers(0, max(2, int(6 * px.u))))
        h = rng.uniform(hmin, hmax)
        w = h * wmul * rng.uniform(0.8, 1.15)
        L.wrap(lambda img, cx, by=by, h=h, w=w: pine(img, int(cx), by, h, w, pal, rng, snow=snow), x)
    return L.finish()


def boulder(img, cx, cy, rw, rh, rng, cols, snow=True):
    k = rng.integers(7, 10)
    ang = np.sort(rng.uniform(0, 2 * np.pi, k))
    pts = np.stack([cx + np.cos(ang) * rw * rng.uniform(0.7, 1.0, k),
                    cy + np.sin(ang) * rh * rng.uniform(0.6, 1.0, k) * (np.sin(ang) < 0) + np.sin(ang) * rh * 0.55 * (np.sin(ang) >= 0)], 1).astype(np.int32)
    cv2.fillPoly(img, [pts], _c(cols[1]), cv2.LINE_8)
    sh = pts.copy()
    sh[:, 0] = np.maximum(sh[:, 0], cx + rw * 0.15)
    cv2.fillPoly(img, [sh], _c(cols[0]), cv2.LINE_8)
    lt = pts.copy()
    lt[:, 0] = np.minimum(lt[:, 0], cx - rw * 0.1)
    lt[:, 1] = np.minimum(lt[:, 1], cy + rh * 0.1)
    cv2.fillPoly(img, [lt], _c(cols[2]), cv2.LINE_8)
    if snow and len(cols) > 3:
        top = pts[pts[:, 1] < cy - rh * 0.2]
        if len(top) >= 3:
            cap = top.copy()
            cap[:, 1] += rng.uniform(2, 5, len(cap)).astype(np.int32)
            cv2.fillPoly(img, [np.vstack([top, cap[::-1]])], _c(cols[3]), cv2.LINE_8)


def chinar(img, cx, by, h, pal, rng):
    """Broad-crowned chinar (Kashmir plane tree) built from overlapping discs."""
    tw = max(2, int(h * 0.07))
    rect(img, cx - tw, by - h * 0.45, cx + tw, by, pal["trunk"])
    for _ in range(44):
        a = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0, h * 0.34)
        disc(img, cx + np.cos(a) * r * 1.1, by - h * 0.68 + np.sin(a) * r * 0.75, h * rng.uniform(0.07, 0.13), pal["mid"])
    for _ in range(14):
        a = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0, h * 0.3)
        disc(img, cx + np.cos(a) * r - h * 0.06, by - h * 0.74 + np.sin(a) * r * 0.7, h * rng.uniform(0.07, 0.12), pal["light"])
    for _ in range(10):
        a = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(h * 0.1, h * 0.36)
        disc(img, cx + np.cos(a) * r + h * 0.05, by - h * 0.6 + np.sin(a) * r * 0.6, h * rng.uniform(0.05, 0.09), pal["dark"])


def house(img, x, by, w, h, wall, roof, roof_dk, window, rng, snow=None):
    """Small pitched-roof Kashmiri-style house."""
    rect(img, x, by - h, x + w, by, wall)
    rect(img, x + w * 0.55, by - h, x + w, by, roof_dk if False else wall)
    poly(img, [(x - 2, by - h), (x + w / 2, by - h - h * 0.55), (x + w + 2, by - h)], roof)
    poly(img, [(x + w / 2, by - h - h * 0.55), (x + w + 2, by - h), (x + w / 2, by - h)], roof_dk)
    if snow:
        poly(img, [(x - 2, by - h), (x + w / 2, by - h - h * 0.55), (x + w / 2 - 2, by - h - h * 0.42), (x + 2, by - h - 1)], snow)
    ww = max(2, int(w * 0.16))
    for i in range(2):
        wx = x + w * (0.2 + 0.42 * i)
        rect(img, wx, by - h * 0.7, wx + ww, by - h * 0.7 + ww * 1.3, window)
    rect(img, x + w * 0.42, by - h * 0.42, x + w * 0.58, by, roof_dk)


def tent(img, cx, by, w, h, wall, wall_dk, door):
    poly(img, [(cx - w / 2, by), (cx, by - h), (cx + w / 2, by)], wall)
    poly(img, [(cx, by - h), (cx + w / 2, by), (cx + w * 0.12, by)], wall_dk)
    poly(img, [(cx - w * 0.1, by), (cx + w * 0.02, by - h * 0.55), (cx + w * 0.14, by)], door)
    line(img, (cx, by - h), (cx, by - h - 3), wall_dk)


def sprinkle(img, rng, n, x0, x1, y0, y1, cols, tall=(2, 5)):
    """Grass tufts / wild-flower specks."""
    for _ in range(n):
        x = rng.integers(x0, x1)
        y = rng.integers(y0, y1)
        col = cols[rng.integers(0, len(cols))]
        hh = rng.integers(tall[0], tall[1])
        for k in range(rng.integers(2, 4)):
            cv2.line(img, (x + k, y), (x + k + rng.integers(-1, 2), y - hh), _c(col), 1)


def composite(layers, W, H, base=None):
    """Alpha-composite [(rgb, alpha)] back-to-front into an (H, W, 3) float image."""
    out = np.zeros((H, W, 3), np.float32) if base is None else base.copy()
    for im, a in layers:
        out = out * (1 - a[..., None]) + im * a[..., None]
    return out


def to_u8(img):
    return np.clip(img, 0, 255).astype(np.uint8)
