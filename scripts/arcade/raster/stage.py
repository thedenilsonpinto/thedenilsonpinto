"""Stage: composes a scrolling pixel-art environment, the photo-sprite soldier, fx and weather
into frames, and exports small looping animated WebP files.
"""
from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .fx import Art, over
from .pxlib import PX, composite, hexc, to_u8
from .soldier import Soldier

ORIG_X, ORIG_FOOT = 590.0, 1295.0       # sprite anchor (body centre, boot soles) in source pixels
SPRITE_H_PX = 1284.0                    # source sprite height

TINTS = {                               # (rgb multiplier, mix strength) per environment mood
    "gulmarg": ((1.06, 0.97, 0.90), 0.55), "pahalgam": ((0.95, 1.00, 1.04), 0.4), "sonamarg": ((1.0, 1.0, 1.0), 0.0),
    "winter_camp": ((0.80, 0.84, 0.98), 0.7), "rocky_pass": ((1.04, 1.0, 0.95), 0.3), "snow_road": ((0.96, 0.99, 1.03), 0.4),
    "pine_fog": ((0.92, 0.97, 0.97), 0.5), "dal_lake": ((0.55, 0.64, 0.90), 0.85), "kashmir_valley": ((1.12, 0.96, 0.82), 0.7),
}


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Stage:
    def __init__(self, env, soldier: Soldier, k: int = 2, sprite_h: float = 0.66, roll: int = 0, scroll: float = 0.0):
        self.env, self.sol, self.k = env, soldier, k
        self.Wa, self.Ha = env.W, env.H
        self.W, self.H = env.W * k, env.H * k
        self.s = sprite_h * self.H / SPRITE_H_PX          # source px -> final px
        self.roll, self.scroll = roll, scroll
        self.ground = env.ground_y * k
        self.mid = None                                     # optional [(rgb, a)] inserted after the sky (clouds)
        self.fog = None                                     # optional art-res (rgb, a) drawn over the ground, behind the foreground
        self.vignette = self._vignette()

    def _vignette(self):
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        d = np.sqrt(((xx - self.W / 2) / (self.W * 0.75)) ** 2 + ((yy - self.H / 2) / (self.H * 0.85)) ** 2)
        return (1 - 0.22 * np.clip(d - 0.55, 0, 1) ** 1.2)[..., None]

    # ---------------------------------------------------------------- background
    def _shifted(self, l, t):
        sh = int(round(l.speed * self.scroll * t * self.Wa)) + (0 if l.front else self.roll)
        if sh == 0:
            return l.rgb, l.a
        return np.roll(l.rgb, -sh, axis=1), np.roll(l.a, -sh, axis=1)

    def back(self, t) -> np.ndarray:
        parts = []
        for i, l in enumerate(self.env.back()):
            parts.append(self._shifted(l, t))
            if i == 0 and self.mid:
                parts += self.mid(t)
        if self.fog:
            parts += self.fog(t)
        img = composite(parts, self.Wa, self.Ha)
        return cv2.resize(img, None, fx=self.k, fy=self.k, interpolation=cv2.INTER_NEAREST)

    def front(self, t):
        parts = [self._shifted(l, t) for l in self.env.front_layers()]
        if not parts:
            return None
        rgb = np.zeros((self.Ha, self.Wa, 3), np.float32)
        a = np.zeros((self.Ha, self.Wa), np.float32)
        for r_, a_ in parts:
            rgb = rgb * (1 - a_[..., None]) + r_ * a_[..., None]
            a = np.maximum(a, a_)
        return (cv2.resize(rgb, None, fx=self.k, fy=self.k, interpolation=cv2.INTER_NEAREST),
                cv2.resize(a, None, fx=self.k, fy=self.k, interpolation=cv2.INTER_NEAREST))

    # ---------------------------------------------------------------- sprite
    def sprite(self, **pose):
        return self.sol.to_rgba(self.sol.pose(**pose), self.s)

    def place(self, f, x, rgba, dy=0.0, shadow=True, air=0.0, tint=None, flip=False, opacity=1.0):
        """Composite the sprite so its boots stand at (x, ground + dy). ``air`` = height above ground (shadow)."""
        s = self.s
        if flip:
            rgba = rgba[:, ::-1]
        h, w = rgba.shape[:2]
        ox = int(round(x - (ORIG_X * s if not flip else (self.sol.W - ORIG_X) * s)))
        oy = int(round(self.ground + dy - ORIG_FOOT * s))
        if shadow:
            sh = np.zeros(f.shape[:2], np.float32)
            cv2.ellipse(sh, (int(x), int(self.ground + 1)), (int(self.H * 0.115 * (1 - 0.4 * min(air / (self.H * 0.3), 1))), max(2, int(self.H * 0.018))),
                        0, 0, 360, 1.0, -1, cv2.LINE_AA)
            sh = cv2.GaussianBlur(sh, (0, 0), 1.2) * 0.38 * (1 - 0.6 * min(air / (self.H * 0.3), 1))
            f *= (1 - sh[..., None])
        # crop the sprite to its bbox for speed
        x0, y0, x1, y1 = Soldier.crop_bbox(rgba, 3)
        sp = rgba[y0:y1, x0:x1].astype(np.float32)
        y1, x1 = y0 + sp.shape[0], x0 + sp.shape[1]
        rgb, a = sp[..., :3], sp[..., 3] / 255.0
        if tint is None:
            tint = TINTS.get(self.env.key, ((1, 1, 1), 0.0))
        mult, strength = tint
        rgb = rgb * (1 - strength) + rgb * np.array(mult, np.float32) * strength
        dx0, dy0 = ox + x0, oy + y0
        X0, Y0 = max(dx0, 0), max(dy0, 0)
        X1, Y1 = min(dx0 + (x1 - x0), self.W), min(dy0 + (y1 - y0), self.H)
        if X1 <= X0 or Y1 <= Y0:
            return
        sl_rgb = rgb[Y0 - dy0:Y1 - dy0, X0 - dx0:X1 - dx0]
        sl_a = a[Y0 - dy0:Y1 - dy0, X0 - dx0:X1 - dx0]
        region = f[Y0:Y1, X0:X1]
        # 1px dark outline (arcade readability)
        ol = cv2.dilate((sl_a > 0.15).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32) * opacity
        region[:] = region * (1 - ol[..., None] * 0.85) + np.array([16, 21, 16], np.float32) * ol[..., None] * 0.85
        region[:] = region * (1 - (sl_a * opacity)[..., None]) + sl_rgb * (sl_a * opacity)[..., None]

    def muzzle_xy(self, x, G, M0=(831.0, 657.0), dy=0.0):
        p = G @ np.array([M0[0], M0[1], 1.0])
        return x + (p[0] - ORIG_X) * self.s, self.ground + dy + (p[1] - ORIG_FOOT) * self.s

    # ---------------------------------------------------------------- finishing
    def finish(self, f, grade=None):
        f = f * self.vignette
        if grade:
            f = f * np.array(grade, np.float32)
        return np.clip(f, 0, 255).astype(np.uint8)


def over_art(f, art: Art, k: int = 2, opacity: float = 1.0):
    rgb, a = art.upscale(k)
    over(f, rgb, a, opacity)


def fade_edges(f, i, n, edge=4):
    """Dip to black at the loop seam for animations that are not seamless by construction."""
    d = min(i, n - 1 - i)
    if d < edge:
        f *= (0.25 + 0.75 * d / edge)
    return f


# ===================================================================== export
def export_webp(frames, path: Path, fps: int, quality: int = 70, method: int = 6):
    path.parent.mkdir(parents=True, exist_ok=True)
    ims = [Image.fromarray(f) for f in frames]
    ims[0].save(path, format="WEBP", save_all=True, append_images=ims[1:], duration=int(round(1000 / fps)), loop=0,
                quality=quality, method=method, lossless=False, minimize_size=True)
    return path.stat().st_size


def export_png(frame, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(frame).save(path, optimize=True)
    return path.stat().st_size
