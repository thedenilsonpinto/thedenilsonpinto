"""Nine original Jammu & Kashmir pixel-art environments.

Each environment is composed differently (its own landmarks, terrain and light), so none is a
recoloured copy of another:

  gulmarg        sunrise ski bowl: gondola pylons, timber hut, pink-lit peaks, snow slope
  pahalgam       river valley: wooden bridge, forested banks, meadow, overcast sky
  sonamarg       alpine meadow: glacier peak, zig-zag mountain road, wildflowers, stream
  winter_camp    dusk expedition camp: tents, lit command tent, campfire, flagpole
  rocky_pass     clear-sky rocky pass: cliffs, scree, boulders, training obstacle course
  snow_road      snowfall on a mountain road: pine avenue, roadside poles, snow banks
  pine_fog       fog-bound pine forest: sun shafts, log cabin, layered mist
  dal_lake       night on Dal Lake: houseboats, shikara, chinar tree, reflections, stars
  kashmir_valley sunset valley: terraced fields, chinar trees, village, flagpole

Every layer is horizontally periodic, so it can scroll without a seam.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .pxlib import (PX, Layer, boulder, chinar, composite, disc, hexc, house, line, pine, pine_row, poly,
                    rect, sprinkle, tent, to_u8)


@dataclass
class Lyr:
    name: str
    rgb: np.ndarray         # (H, W, 3) float32
    a: np.ndarray           # (H, W) float32
    speed: float = 0.0      # scroll distance per loop, in widths (0, 0.5, 1)
    front: bool = False     # drawn in front of the soldier


@dataclass
class Env:
    key: str
    W: int
    H: int
    ground_y: int
    layers: list[Lyr]
    weather: list[str]
    time: str
    title: str
    extras: dict = field(default_factory=dict)

    def flat(self, front: bool = True) -> np.ndarray:
        parts = [(l.rgb, l.a) for l in self.layers if front or not l.front]
        return to_u8(composite(parts, self.W, self.H))

    def back(self) -> list[Lyr]:
        return [l for l in self.layers if not l.front]

    def front_layers(self) -> list[Lyr]:
        return [l for l in self.layers if l.front]


def _opaque(rgb):
    return rgb, np.ones(rgb.shape[:2], np.float32)


def _ground(px: PX, top, c_top, c_bot, span, seed, snow=False, shade=None):
    """Foreground strip from ``top`` (per-column y) to the bottom."""
    t = np.clip((px.yy - top[None, :]) / span, 0, 1) * np.ones((1, px.W), np.float32)
    img = px.ramp(c_top if isinstance(c_top, list) else [c_top, c_bot], t, dither=True)
    if shade is not None:
        nsh = px.fbm(5 * px.u, 28 * px.u, seed, 4)
        s = (nsh > 0.58).astype(np.float32) * (0.2 + 0.8 * np.clip(t, 0, 1))
        img = img * (1 - 0.15 * s[..., None]) + hexc(shade) * 0.15 * s[..., None]
    return img.astype(np.float32), (px.yy >= top[None, :]).astype(np.float32)


def _scrollable(W: int, H: int, scroll: bool):
    """For scrolling envs the mid layer is built at half width and tiled twice (period W/2)."""
    return (PX(W // 2, H), 2) if scroll else (PX(W, H), 1)


def _tile(a: np.ndarray, k: int) -> np.ndarray:
    if k <= 1:
        return a
    return np.tile(a, (1, k, 1)) if a.ndim == 3 else np.tile(a, (1, k))


def _flag(img, x, y, w, h):
    """Static tricolour (saffron / white / green) with a tiny chakra dot."""
    t = max(1, h // 3)
    rect(img, x, y, x + w, y + t, "#FF9933")
    rect(img, x, y + t, x + w, y + 2 * t, "#FFFFFF")
    rect(img, x, y + 2 * t, x + w, y + 3 * t, "#138808")
    cv2_disc = disc
    cv2_disc(img, x + w / 2, y + 1.5 * t, max(1, t / 2.2), "#000080")


# ===================================================================== 1 · GULMARG (sunrise)
def gulmarg(W=500, H=130, seed=3, scroll=False) -> Env:
    px = PX(W, H); u = px.u
    sky = px.sky(["#3a5379", "#566f9b", "#8791ae", "#c39d9d", "#e6b78f", "#f4d29d"],
                 glow=(0.70, 0.64, 0.34, ["#e6b78f", "#f4cf8f", "#fbe7b8"]), bottom=0.80)
    far, fa, _ = px.mountain(0.62 * H, 0.54 * H, seed, 120, .55,
                             dict(rock=["#45506c", "#6b7795", "#9ba5be", "#cdb8b4"], snow=["#8d98b8", "#c9c0d0", "#efd6cc", "#fff4e4"], haze="#dcbca9"),
                             44 * u, facet=1.0, haze=.30, ridge_pow=1.35)
    mid, ma, _ = px.mountain(0.74 * H, 0.34 * H, seed + 8, 80, .6,
                             dict(rock=["#1f2d2c", "#34453f", "#51625a", "#7f8a7e"], snow=["#7c8fa8", "#b0bdcf", "#dfe5ec", "#f6f2ea"], haze="#c9b3a8"),
                             18 * u, facet=1.2, haze=.20, ridge_pow=1.15)
    ridge = 0.80 * H - 8 * u * px.fbm1(70, seed + 40)
    fl, fla = px.field(ridge, "#aab9c9", "#dbe2ea", 22 * u)
    pr, pra = pine_row(px, ridge, 90, 12 * u, 24 * u, 0.55, dict(dark="#33504f", mid="#46665f", light="#9cb7ae", snow="#e3e6ea", trunk="#2e3c36"), seed + 51)
    forest = (np.where(pra[..., None] > 0, pr, fl), np.maximum(pra, fla))
    # gondola line: two lattice pylons, sagging cable, one cabin
    gl = Layer(W, H)
    gx = [int(0.20 * W), int(0.60 * W)]
    top = int(0.40 * H)
    for x in gx:
        base = int(0.86 * H)
        poly(gl.img, [(x - 5 * u, base), (x - 1, top), (x + 1, top), (x + 5 * u, base)], "#2c3436")
        for k in range(1, 7):
            yy_ = top + k * (base - top) / 7
            hw = 1 + 4 * u * k / 7
            line(gl.img, (x - hw, yy_), (x + hw, yy_ - 2), "#4a5658")
        rect(gl.img, x - 6, top - 2, x + 6, top, "#2c3436")
    xs = np.arange(gx[0], gx[1] + 1)
    sag = (np.sin((xs - gx[0]) / (gx[1] - gx[0]) * np.pi)) * 6 * u
    for x_, s_ in zip(xs, sag):
        gl.img[int(top - 1 + s_), x_] = (28, 34, 36)
    cx = int(gx[0] + 0.42 * (gx[1] - gx[0]))
    cy = int(top - 1 + np.sin(0.42 * np.pi) * 6 * u)
    line(gl.img, (cx, cy), (cx, cy + 4 * u), "#2c3436")
    rect(gl.img, cx - 5 * u, cy + 4 * u, cx + 5 * u, cy + 4 * u + 6 * u, "#b5a46c")
    rect(gl.img, cx - 4 * u, cy + 5 * u, cx + 4 * u, cy + 7.5 * u, "#8fb4c9")
    gondola = gl.finish()
    # snow bowl + timber hut + ski tracks
    gt = 0.845 * H - 5 * u * px.fbm1(90, seed + 61)
    gimg, ga = _ground(px, gt, ["#c4d0dd", "#dbe4ec", "#eef2f6", "#fafbfc"], None, 34 * u, seed + 62, shade="#9aaec8")
    gimg = to_u8(gimg).copy()
    rng = np.random.default_rng(seed + 63)
    for k in range(2):
        for x in range(0, W):
            y = int(0.93 * H + 3 * np.sin(x / 38 + k * 1.7) + k * 4 * u)
            if 0 <= y < H:
                gimg[y, x] = (152, 170, 196)
    hut = Layer(W, H)
    hx, hb = int(0.80 * W), int(0.88 * H)
    rect(hut.img, hx, hb - 14 * u, hx + 26 * u, hb, "#6c4f35")
    for k in range(1, 5):
        line(hut.img, (hx, hb - 14 * u + k * 3 * u), (hx + 26 * u, hb - 14 * u + k * 3 * u), "#4d3724")
    poly(hut.img, [(hx - 3 * u, hb - 14 * u), (hx + 13 * u, hb - 24 * u), (hx + 29 * u, hb - 14 * u)], "#5b4a3a")
    poly(hut.img, [(hx - 3 * u, hb - 14 * u), (hx + 13 * u, hb - 24 * u), (hx + 12 * u, hb - 21 * u), (hx - 1 * u, hb - 14 * u)], "#f2f5f8")
    rect(hut.img, hx + 4 * u, hb - 10 * u, hx + 9 * u, hb - 5 * u, "#f4cf8f")
    rect(hut.img, hx + 15 * u, hb - 9 * u, hx + 21 * u, hb, "#3a2c20")
    # foreground pines (front, drawn over the soldier)
    fg = Layer(W, H)
    pal_f = dict(dark="#16291e", mid="#264532", light="#6f9a7c", snow="#f1f5f9", trunk="#2b221b")
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 4, 1.02 * H, 0.40 * H, pal_f, rng), 0.03 * W)
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 4, 0.76 * H, 0.30 * H, pal_f, rng), 0.09 * W)
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 4, 0.60 * H, 0.24 * H, pal_f, rng), 0.96 * W)
    layers = [Lyr("sky", *_opaque(sky)), Lyr("far", far, fa), Lyr("mid", mid, ma), Lyr("forest", *forest),
              Lyr("gondola", *gondola), Lyr("ground", gimg.astype(np.float32), ga), Lyr("hut", *hut.finish()),
              Lyr("fg", *fg.finish(), front=True)]
    return Env("gulmarg", W, H, int(0.88 * H), layers, ["snow", "sunrise", "wind", "clear"], "sunrise", "GULMARG")


# ===================================================================== 2 · PAHALGAM (river valley)
def pahalgam(W=500, H=130, seed=5, scroll=False) -> Env:
    px = PX(W, H); u = px.u
    pm, k = _scrollable(W, H, scroll)
    sky = px.sky(["#6b87a8", "#86a0bb", "#a5b9cb", "#c4d1dc", "#dbe3e8"], glow=(0.5, 0.6, 0.5, ["#dbe3e8", "#eef1f1"]), bottom=0.7)
    far, fa, _ = px.mountain(0.60 * H, 0.44 * H, seed, 110, .55,
                             dict(rock=["#4a5d74", "#66798f", "#8da0b4", "#b4c3d1"], snow=["#9fb0c4", "#c4d1de", "#e4ecf3", "#f8fafc"], haze="#c5d2de"),
                             26 * u, haze=.42, ridge_pow=1.3)
    # forested slopes on both banks: dense dark pine rows on a mountain body
    body, ba, ridge_m = pm.mountain(0.78 * H, 0.38 * H, seed + 2, 90, .6,
                                    dict(rock=["#1c3025", "#2a4535", "#3f5e49", "#5f7b62"], snow=["#7c8fa0", "#a8b6c4", "#d3dde5", "#eef3f6"], haze="#9fb3b4"),
                                    6 * u, facet=1.1, haze=.22, ridge_pow=1.2)
    pr, pra = pine_row(pm, ridge_m + 2 * u, 70, 12 * u, 26 * u, 0.5, dict(dark="#16281e", mid="#24412f", light="#5d8a6b", snow="#cfd8d6", trunk="#241d18"), seed + 7, snow=False)
    mid_rgb = np.where(pra[..., None] > 0, pr, body)
    mid_a = np.maximum(pra, ba)
    mid_rgb, mid_a = _tile(mid_rgb, k), _tile(mid_a, k)
    # valley meadow
    top = 0.80 * H + 0 * px.xx.ravel()
    mead = px.ramp(["#6f8e4e", "#5d7c42", "#4b6a37"], np.clip((px.yy - 0.80 * H) / (0.10 * H), 0, 1) * np.ones((1, W), np.float32))
    mead_a = (px.yy >= 0.80 * H).astype(np.float32) * np.ones((1, W), np.float32)
    # river (lighter band, S-curve) with banks and a wooden bridge
    rx = np.arange(W)
    ry = 0.835 * H + 2.5 * u * np.sin(rx / (W / 11.0)) + 1.2 * u * np.sin(rx / (W / 29.0))
    rw = 4.5 * u + 1.5 * u * np.sin(rx / (W / 7.0))
    d = np.abs(px.yy - ry[None, :])
    water = d < rw[None, :]
    wcol = px.ramp(["#5c7f98", "#7fa1b6", "#a7c3d1", "#d3e3ea"], np.clip(0.35 + 0.4 * px.fbm(3 * u, 20 * u, seed + 9, 3), 0, 1), dither=False)
    bank = (d < rw[None, :] + 1.5) & ~water
    river = np.where(water[..., None], wcol, np.where(bank[..., None], hexc("#c9c0a8"), mead))
    river_a = np.maximum(mead_a, 0)
    br = Layer(W, H)
    bx0, bx1 = int(0.28 * W), int(0.44 * W)
    by = int(ry[(bx0 + bx1) // 2] - rw[(bx0 + bx1) // 2] - 1)
    rect(br.img, bx0, by - 2, bx1, by + 1, "#7a5a3a")
    for x in range(bx0, bx1, 4):
        line(br.img, (x, by - 2), (x, by + 1), "#4d3724")
    for x in range(bx0 + 2, bx1, 14):
        rect(br.img, x, by - 9 * u, x + 1.5, by - 2, "#5e4630")
    line(br.img, (bx0, by - 9 * u), (bx1, by - 9 * u), "#5e4630")
    line(br.img, (bx0, by - 5 * u), (bx1, by - 5 * u), "#5e4630")
    rect(br.img, bx0 - 2, by - 2, bx0 + 2, by + 9 * u, "#4d3724")
    rect(br.img, bx1 - 2, by - 2, bx1 + 2, by + 9 * u, "#4d3724")
    # near bank: foreground grass + stones
    gt = 0.90 * H - 2 * u * px.fbm1(70, seed + 11)
    g, ga = _ground(px, gt, ["#62803f", "#527035", "#425e2f", "#38512a"], None, 22 * u, seed + 12)
    g8 = to_u8(g).copy()
    rng = np.random.default_rng(seed + 13)
    sprinkle(g8, rng, 150, 0, W, int(0.91 * H), H - 1, [(94, 120, 60), (140, 156, 78), (196, 176, 145), (232, 232, 220)], tall=(2, 5))
    for cx, cy, rw_, rh_ in [(0.06, 0.97, 16, 9), (0.18, 0.99, 10, 6), (0.52, 0.96, 12, 7), (0.74, 0.98, 14, 8), (0.9, 0.97, 9, 6)]:
        for off in (-W, 0, W):
            boulder(g8, int(cx * W) + off, int(cy * H), rw_ * u, rh_ * u, rng, [(70, 78, 84), (122, 130, 134), (168, 174, 176)], snow=False)
    fg = Layer(W, H)
    pal_f = dict(dark="#14261c", mid="#223f2d", light="#5d8a6b", snow="#cfd8d6", trunk="#241d18")
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 4, 0.92 * H, 0.34 * H, pal_f, rng, snow=False), 0.015 * W)
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 4, 0.70 * H, 0.27 * H, pal_f, rng, snow=False), 0.975 * W)
    layers = [Lyr("sky", *_opaque(sky)), Lyr("far", far, fa), Lyr("mid", mid_rgb, mid_a, speed=0.5 if scroll else 0),
              Lyr("river", river, river_a, speed=1.0 if scroll else 0), Lyr("bridge", *br.finish()),
              Lyr("ground", g8.astype(np.float32), ga, speed=1.0 if scroll else 0), Lyr("fg", *fg.finish(), front=True)]
    return Env("pahalgam", W, H, int(0.93 * H), layers, ["rain", "cloudy", "river"], "day", "PAHALGAM",
               extras=dict(river_y=ry.tolist(), river_w=rw.tolist()))


# ===================================================================== 3 · SONAMARG (alpine meadow)
def sonamarg(W=500, H=130, seed=9, scroll=False) -> Env:
    px = PX(W, H); u = px.u
    pm, k = _scrollable(W, H, scroll)
    sky = px.sky(["#4f7fb0", "#6c98c3", "#8db3d3", "#b3cfe2", "#d5e5ef"], bottom=0.72)
    far, fa, _ = px.mountain(0.58 * H, 0.52 * H, seed, 130, .5,
                             dict(rock=["#3d5470", "#57708f", "#86a0bd", "#b6cadc"], snow=["#9fc0d8", "#c7e0ee", "#eaf5fa", "#ffffff"], haze="#c8dbe8"),
                             60 * u, facet=1.1, haze=.30, ridge_pow=1.4)
    # near mountain with a zig-zag road
    body, ba, ridge_m = pm.mountain(0.82 * H, 0.52 * H, seed + 3, 110, .55,
                                    dict(rock=["#4a4a38", "#6b6a4c", "#8f8a62", "#b5a77c"], snow=["#9fb0c0", "#c8d4de", "#e8eef3", "#fbfcfd"], haze="#b8c4cc"),
                                    14 * u, facet=1.1, haze=.12, ridge_pow=1.25)
    rb = Layer(pm.W, H)
    peak = int(np.argmin(ridge_m))
    pts = []
    y_top = int(ridge_m[peak]) + 10 * u
    for i in range(6):
        y = y_top + i * (0.79 * H - y_top) / 6
        xx = peak + (-1) ** i * (5 + i * 5) * u
        pts.append((xx, y))
    for a_, b_ in zip(pts[:-1], pts[1:]):
        line(rb.img, a_, b_, "#d7c9a2", 1)
        line(rb.img, (a_[0], a_[1] + 1), (b_[0], b_[1] + 1), "#8a7b5a", 1)
    rr, ra = rb.finish()
    ra = ra * (ba > 0)                                   # keep the road inside the mountain silhouette
    mid_rgb = np.where(ra[..., None] > 0, rr, body)
    mid_rgb, mid_a = _tile(mid_rgb, k), _tile(np.maximum(ba, ra), k)
    # meadow: yellow-green with wildflowers, shallow stream
    mt = 0.80 * H - 3 * u * px.fbm1(80, seed + 20)
    m, ma = _ground(px, mt, ["#8da34f", "#7a9244", "#657f39", "#52692f"], None, 26 * u, seed + 21)
    m8 = to_u8(m).copy()
    rng = np.random.default_rng(seed + 22)
    for _ in range(420):
        x, y = rng.integers(0, W), rng.integers(int(0.82 * H), H - 1)
        col = [(245, 223, 120), (255, 255, 255), (213, 160, 70), (240, 200, 90)][rng.integers(0, 4)]
        m8[y, x] = col
    sprinkle(m8, rng, 160, 0, W, int(0.83 * H), H - 1, [(85, 110, 52), (130, 150, 70), (160, 150, 90)], tall=(2, 5))
    sx = np.arange(W)
    sy = 0.865 * H + 2 * u * np.sin(sx / (W / 9.0)) + u * np.sin(sx / (W / 23.0))
    sw = 2.6 * u + 0.8 * u * np.sin(sx / (W / 6.0))
    wat = np.abs(px.yy - sy[None, :]) < sw[None, :]
    for ch in range(3):
        m8[..., ch] = np.where(wat, [92, 140, 170][ch], m8[..., ch])
    # cairn + timber-and-stone herder hut
    props = Layer(W, H)
    hx, hb = int(0.70 * W), int(0.86 * H)
    rect(props.img, hx, hb - 11 * u, hx + 22 * u, hb, "#7c7a74")
    for yy_ in range(int(hb - 11 * u), int(hb), 3):
        line(props.img, (hx, yy_), (hx + 22 * u, yy_), "#5b5a55")
    poly(props.img, [(hx - 2 * u, hb - 11 * u), (hx + 11 * u, hb - 20 * u), (hx + 24 * u, hb - 11 * u)], "#6b4f35")
    rect(props.img, hx + 8 * u, hb - 7 * u, hx + 14 * u, hb, "#3a2c20")
    for i, (dx, w_) in enumerate([(0, 8), (1, 6), (2, 4), (2.5, 2.5)]):
        rect(props.img, int(0.34 * W) - w_ * u / 2 + dx, hb - (i + 1) * 3 * u, int(0.34 * W) + w_ * u / 2 + dx, hb - i * 3 * u, ["#8a8a86", "#767672", "#9a9a94", "#6a6a66"][i])
    fg = Layer(W, H)
    pal_f = dict(dark="#16291e", mid="#264532", light="#6f9a7c", snow="#e8f0f4", trunk="#2b221b")
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 4, 0.80 * H, 0.30 * H, pal_f, rng, snow=False), 0.99 * W)
    layers = [Lyr("sky", *_opaque(sky)), Lyr("far", far, fa), Lyr("mid", mid_rgb, mid_a, speed=0.5 if scroll else 0),
              Lyr("ground", m8.astype(np.float32), ma, speed=1.0 if scroll else 0), Lyr("props", *props.finish(), speed=1.0 if scroll else 0),
              Lyr("fg", *fg.finish(), front=True)]
    return Env("sonamarg", W, H, int(0.93 * H), layers, ["cloudy", "wind", "clear"], "day", "SONAMARG")


# ===================================================================== 4 · WINTER CAMP (dusk)
def winter_camp(W=500, H=130, seed=14, scroll=False) -> Env:
    px = PX(W, H); u = px.u
    sky = px.sky(["#1b2a45", "#2c4166", "#4c5f82", "#8a7f86", "#d39a6b", "#f0b970"], glow=(0.20, 0.76, 0.40, ["#d39a6b", "#f0b970", "#fad99a"]), bottom=0.84)
    far, fa, _ = px.mountain(0.66 * H, 0.46 * H, seed, 110, .55,
                             dict(rock=["#202a40", "#34415e", "#55648a", "#8d8aa0"], snow=["#4d5b80", "#7d86a4", "#b79d9a", "#e6bf9a"], haze="#8a7c86"),
                             34 * u, haze=.30, ridge_pow=1.35)
    mid, ma, _ = px.mountain(0.76 * H, 0.26 * H, seed + 5, 70, .6,
                             dict(rock=["#101a1c", "#1b2b2a", "#2a3d38", "#445650"], snow=["#4a5878", "#6d789a", "#9aa3be", "#c5c3cf"], haze="#4a5470"),
                             8 * u, haze=.25, ridge_pow=1.15)
    ridge = 0.80 * H - 6 * u * px.fbm1(60, seed + 7)
    pr, pra = pine_row(px, ridge, 110, 12 * u, 24 * u, 0.55, dict(dark="#0f1d19", mid="#17302a", light="#35564c", snow="#9aa3b6", trunk="#1c1612"), seed + 9)
    fl, fla = px.field(ridge, "#3a4660", "#566178", 20 * u)
    forest = (np.where(pra[..., None] > 0, pr, fl), np.maximum(pra, fla))
    gt = 0.84 * H - 3 * u * px.fbm1(80, seed + 11)
    g, ga = _ground(px, gt, ["#59647f", "#7b86a0", "#a1a9bd", "#c8cdd9"], None, 30 * u, seed + 12, shade="#2c3650")
    g8 = to_u8(g).copy()
    camp = Layer(W, H)
    gb = int(0.90 * H)
    olive, olive_dk, door = "#4b5320", "#283618", "#161a12"
    for cx, w_, h_ in [(0.52, 40, 28), (0.64, 30, 22), (0.88, 34, 24), (0.30, 26, 19)]:
        tent(camp.img, int(cx * W), gb - (2 if cx < 0.4 else 0), w_ * u, h_ * u, olive, olive_dk, door)
    # command tent window glow + snow cap
    rect(camp.img, 0.52 * W - 3 * u, gb - 12 * u, 0.52 * W + 3 * u, gb - 7 * u, "#f4cf8f")
    for cx, h_ in [(0.52, 28), (0.64, 22), (0.88, 24)]:
        poly(camp.img, [(cx * W - 3 * u, gb - h_ * u + 4 * u), (cx * W, gb - h_ * u), (cx * W + 3 * u, gb - h_ * u + 4 * u)], "#e9edf3")
    # flagpole
    fx = int(0.755 * W)
    rect(camp.img, fx, gb - 46 * u, fx + 1.5, gb, "#c3b091")
    _flag(camp.img, fx + 2, gb - 46 * u, 15 * u, 9 * u)
    # crates and sandbag wall
    for i in range(5):
        for j in range(2 if i < 4 else 1):
            rect(camp.img, 0.40 * W + i * 7 * u, gb - 4 * u * (j + 1), 0.40 * W + i * 7 * u + 6.5 * u, gb - 4 * u * j - 0.5, ["#8b7355", "#6e5a42"][(i + j) % 2])
    # campfire pit (flame drawn later as animated overlay; embers here)
    fire_x = int(0.42 * W) if False else int(0.18 * W)
    rect(camp.img, fire_x - 5 * u, gb - 2 * u, fire_x + 5 * u, gb, "#2a211a")
    poly(camp.img, [(fire_x - 3 * u, gb - 2 * u), (fire_x, gb - 9 * u), (fire_x + 3 * u, gb - 2 * u)], "#e8a33d")
    poly(camp.img, [(fire_x - 1.5 * u, gb - 2 * u), (fire_x, gb - 6 * u), (fire_x + 1.5 * u, gb - 2 * u)], "#fad99a")
    rng = np.random.default_rng(seed + 20)
    fg = Layer(W, H)
    pal_f = dict(dark="#0c1814", mid="#14281f", light="#2d4a3e", snow="#aab3c4", trunk="#1c1612")
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 4, 0.98 * H, 0.38 * H, pal_f, rng), 0.025 * W)
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 4, 0.70 * H, 0.28 * H, pal_f, rng), 0.975 * W)
    layers = [Lyr("sky", *_opaque(sky)), Lyr("far", far, fa), Lyr("mid", mid, ma), Lyr("forest", *forest),
              Lyr("ground", g8.astype(np.float32), ga), Lyr("camp", *camp.finish()), Lyr("fg", *fg.finish(), front=True)]
    return Env("winter_camp", W, H, int(0.92 * H), layers, ["snow", "dusk", "fire"], "dusk", "WINTER EXPEDITION CAMP",
               extras=dict(fire=(fire_x, gb - 6 * u)))


# ===================================================================== 5 · ROCKY PASS (training ground)
def rocky_pass(W=500, H=130, seed=21, scroll=False) -> Env:
    px = PX(W, H); u = px.u
    sky = px.sky(["#5d86b6", "#7ba0c8", "#a1bfd9", "#c8dbe8", "#e4eef3"], bottom=0.74)
    far, fa, _ = px.mountain(0.62 * H, 0.52 * H, seed, 100, .62,
                             dict(rock=["#4a4a50", "#6f6d6b", "#9a9186", "#c4b9a6"], snow=["#9aa4b2", "#c4ccd6", "#e7ecf1", "#fafbfc"], haze="#c3c8cd"),
                             14 * u, facet=1.3, haze=.30, ridge_pow=1.2)
    mid, ma, ridge_m = px.mountain(0.80 * H, 0.46 * H, seed + 4, 60, .66,
                                   dict(rock=["#2e2b28", "#4d463d", "#7a6b57", "#a8957a"], snow=["#8d98a8", "#b9c2cd", "#dfe5ea", "#f5f7f9"], haze="#a9a39a"),
                                   5 * u, facet=1.5, haze=.12, ridge_pow=1.05)
    # scree fans below the cliff
    sc = Layer(W, H)
    rng = np.random.default_rng(seed + 6)
    for _ in range(26):
        cx = rng.integers(0, W)
        for off in (-W, 0, W):
            wid = rng.integers(14, 34) * u
            poly(sc.img, [(cx + off - wid, 0.84 * H), (cx + off, 0.66 * H + rng.integers(0, 12) * u), (cx + off + wid, 0.84 * H)], ["#8a7b66", "#7a6c59", "#9b8b72"][rng.integers(0, 3)])
    scree = sc.finish()
    gt = 0.86 * H - 2 * u * px.fbm1(80, seed + 8)
    g, ga = _ground(px, gt, ["#a8997f", "#97876e", "#85765f", "#6f624e"], None, 20 * u, seed + 9, shade="#4a3f30")
    g8 = to_u8(g).copy()
    # gravel specks
    for _ in range(700):
        x, y = rng.integers(0, W), rng.integers(int(0.87 * H), H - 1)
        g8[y, x] = [(120, 108, 88), (200, 188, 164), (90, 80, 64)][rng.integers(0, 3)]
    # training obstacle course: wall, hurdle bars, tyre row, rope frame
    oc = Layer(W, H)
    gb = int(0.91 * H)
    wx = int(0.18 * W)
    rect(oc.img, wx, gb - 20 * u, wx + 12 * u, gb, "#8b7355")
    for k in range(1, 5):
        line(oc.img, (wx, gb - 20 * u + k * 4 * u), (wx + 12 * u, gb - 20 * u + k * 4 * u), "#5e4e38")
    rect(oc.img, wx - 1, gb - 22 * u, wx + 13 * u, gb - 20 * u, "#c3b091")
    for i in range(3):
        hx = int(0.38 * W + i * 15 * u)
        rect(oc.img, hx, gb - 9 * u, hx + 1.5, gb, "#c3b091")
        rect(oc.img, hx + 9 * u, gb - 9 * u, hx + 9 * u + 1.5, gb, "#c3b091")
        rect(oc.img, hx, gb - 9 * u, hx + 9 * u, gb - 8 * u, "#4b5320")
    for i in range(5):
        tx = int(0.58 * W + i * 7 * u)
        disc(oc.img, tx, gb - 3 * u, 3 * u, "#1b1f1b")
        disc(oc.img, tx, gb - 3 * u, 1.3 * u, "#4a4f48")
    rx = int(0.82 * W)
    for dx in (0, 22 * u):
        rect(oc.img, rx + dx, gb - 26 * u, rx + dx + 2, gb, "#8b7355")
    rect(oc.img, rx, gb - 26 * u, rx + 22 * u + 2, gb - 24 * u, "#8b7355")
    for k in range(4):
        line(oc.img, (rx + 2, gb - 24 * u + k * 5 * u), (rx + 22 * u, gb - 24 * u + k * 5 * u), "#c3b091")
    for k in range(5):
        line(oc.img, (rx + 2 + k * 4.5 * u, gb - 24 * u), (rx + 2 + k * 4.5 * u, gb - 4 * u), "#c3b091")
    # boulders (front) + dry shrubs
    fg = Layer(W, H)
    for cx, cy, rw_, rh_ in [(0.04, 1.00, 30, 17), (0.97, 0.99, 24, 14), (0.50, 1.02, 16, 8)]:
        fg.wrap(lambda im, x, cy=cy, rw_=rw_, rh_=rh_: boulder(im, int(x), int(cy * H), rw_ * u, rh_ * u, rng, [(48, 44, 40), (112, 102, 90), (170, 158, 140)], snow=False), cx * W)
    layers = [Lyr("sky", *_opaque(sky)), Lyr("far", far, fa), Lyr("mid", mid, ma), Lyr("scree", *scree),
              Lyr("ground", g8.astype(np.float32), ga), Lyr("course", *oc.finish()), Lyr("fg", *fg.finish(), front=True)]
    return Env("rocky_pass", W, H, int(0.93 * H), layers, ["clear", "wind"], "day", "ROCKY MOUNTAIN PASS")


# ===================================================================== 6 · SNOW ROAD
def snow_road(W=500, H=130, seed=31, scroll=False) -> Env:
    px = PX(W, H); u = px.u
    pm, k = _scrollable(W, H, scroll)
    sky = px.sky(["#7d8ea3", "#95a4b5", "#afbac7", "#c9d1da", "#dde3e9"], bottom=0.7)
    far, fa, _ = px.mountain(0.62 * H, 0.40 * H, seed, 100, .55,
                             dict(rock=["#5c6a7d", "#7c8a9b", "#a2adba", "#c9d2db"], snow=["#aab6c4", "#cdd6df", "#e9eef3", "#f8fafc"], haze="#cdd5dd"),
                             30 * u, haze=.55, ridge_pow=1.25)
    ridge = 0.78 * H - 5 * u * pm.fbm1(60, seed + 3)
    prA, paA = pine_row(pm, ridge, 60, 16 * u, 30 * u, 0.55, dict(dark="#2c4a45", mid="#40645c", light="#8fb0a8", snow="#e6ebef", trunk="#2e3c36"), seed + 5)
    flA, faA = pm.field(ridge, "#b9c6d2", "#dde4eb", 22 * u)
    mid_rgb = _tile(np.where(paA[..., None] > 0, prA, flA), k)
    mid_a = _tile(np.maximum(paA, faA), k)
    # snow bank / verge, then the road itself (dark asphalt, cleared lane)
    vt = 0.80 * H
    verge = px.ramp(["#d9e1e9", "#eef2f6", "#f8fafc"], np.clip((px.yy - vt) / (0.06 * H), 0, 1) * np.ones((1, W), np.float32))
    road_top, road_bot = 0.865 * H, 0.97 * H
    inroad = (px.yy >= road_top) & (px.yy <= road_bot)
    asph = px.ramp(["#4a4f55", "#3d4247", "#33383d"], np.clip((px.yy - road_top) / (road_bot - road_top), 0, 1) * np.ones((1, W), np.float32), dither=False)
    img = np.where(inroad[..., None], asph, verge)
    img = np.where((px.yy > road_bot)[..., None], hexc("#f2f6f9"), img)
    # dashed centre line + snow-edge irregularity
    cl = int(0.915 * H)
    for x in range(0, W, int(10 * u)):
        img[cl:cl + max(1, int(u)), x:x + int(5 * u)] = hexc("#d9d2a6")
    rng = np.random.default_rng(seed + 7)
    for _ in range(260):
        x = rng.integers(0, W)
        y = int(road_top) + rng.integers(-1, 3)
        img[y, x] = hexc("#f4f7fa")
    ga = (px.yy >= vt).astype(np.float32) * np.ones((1, W), np.float32)
    # roadside poles (black / yellow) and guard posts, a milestone
    pl = Layer(W, H)
    for i in range(8):
        x = int((i + 0.5) * W / 8)
        rect(pl.img, x, road_top - 13 * u, x + 1.5 * u, road_top, "#1b1f1b")
        for j in range(3):
            rect(pl.img, x, road_top - 13 * u + j * 4.4 * u + 0.5, x + 1.5 * u, road_top - 13 * u + j * 4.4 * u + 2.2 * u, "#e3c34a")
    ms = int(0.47 * W)
    rect(pl.img, ms, road_top - 9 * u, ms + 8 * u, road_top, "#e9edf0")
    rect(pl.img, ms, road_top - 9 * u, ms + 8 * u, road_top - 7 * u, "#b5a46c")
    rect(pl.img, ms + 1.5 * u, road_top - 5.5 * u, ms + 6.5 * u, road_top - 4 * u, "#64748b")
    fg = Layer(W, H)
    pal_f = dict(dark="#243d39", mid="#365a52", light="#86a8a0", snow="#f0f4f7", trunk="#2b221b")
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 6, 0.96 * H, 0.36 * H, pal_f, rng), 0.02 * W)
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 6, 0.62 * H, 0.24 * H, pal_f, rng), 0.985 * W)
    layers = [Lyr("sky", *_opaque(sky)), Lyr("far", far, fa), Lyr("mid", mid_rgb, mid_a, speed=0.5 if scroll else 0),
              Lyr("road", img.astype(np.float32), ga, speed=1.0 if scroll else 0), Lyr("poles", *pl.finish(), speed=1.0 if scroll else 0),
              Lyr("fg", *fg.finish(), front=True)]
    return Env("snow_road", W, H, int(0.945 * H), layers, ["snow", "cloudy"], "day", "SNOW-COVERED MOUNTAIN ROAD",
               extras=dict(road_top=road_top, milestone_x=ms))


# ===================================================================== 7 · PINE FOREST (fog)
def pine_fog(W=500, H=130, seed=41, scroll=False) -> Env:
    px = PX(W, H); u = px.u
    sky = px.sky(["#6e8286", "#8a9c9c", "#a8b6b0", "#c8d0c3", "#e3e4d0"], glow=(0.35, 0.35, 0.45, ["#c8d0c3", "#e8e6cf", "#f4efd0"]), bottom=0.8)
    rng = np.random.default_rng(seed)
    layers = [Lyr("sky", *_opaque(sky))]
    specs = [(0.66, 10, 20, 0.5, dict(dark="#6a8280", mid="#7d9593", light="#a6bbb6", snow="#d9dfdc", trunk="#5e6e69"), 140, "#a9bab4", "#c3cfc7"),
             (0.74, 16, 32, 0.5, dict(dark="#3f5d58", mid="#53746d", light="#86a79f", snow="#cdd6d3", trunk="#34423d"), 100, "#7f9a93", "#a1b6ae"),
             (0.83, 26, 50, 0.5, dict(dark="#1f3a33", mid="#2e5047", light="#5f8478", snow="#c4cfcb", trunk="#2a2f2a"), 60, "#587268", "#7d968c")]
    for i, (base, hmin, hmax, wm, pal, cnt, c0, c1) in enumerate(specs):
        ridge = base * H - 4 * u * px.fbm1(60, seed + i * 7)
        pr, pa = pine_row(px, ridge, cnt, hmin * u, hmax * u, wm, pal, seed + 20 + i, snow=False)
        fl, fa = px.field(ridge, c0, c1, 24 * u)
        layers.append(Lyr(f"forest{i}", np.where(pa[..., None] > 0, pr, fl), np.maximum(pa, fa)))
    gt = 0.88 * H - 2 * u * px.fbm1(70, seed + 31)
    g, ga = _ground(px, gt, ["#3d4a35", "#323e2b", "#2a3524", "#222c1d"], None, 18 * u, seed + 32)
    g8 = to_u8(g).copy()
    # needle-litter specks + ferns
    for _ in range(500):
        x, y = rng.integers(0, W), rng.integers(int(0.9 * H), H - 1)
        g8[y, x] = [(94, 74, 48), (60, 72, 46), (120, 104, 70)][rng.integers(0, 3)]
    sprinkle(g8, rng, 120, 0, W, int(0.9 * H), H - 1, [(70, 98, 56), (96, 120, 70)], tall=(3, 6))
    layers.append(Lyr("ground", g8.astype(np.float32), ga))
    # log cabin (the 'library')
    cb = Layer(W, H)
    cx0, cb_y = int(0.70 * W), int(0.92 * H)
    cw, ch = 44 * u, 22 * u
    rect(cb.img, cx0, cb_y - ch, cx0 + cw, cb_y, "#6a4a30")
    for k in range(int(ch / (3 * u))):
        yy_ = cb_y - ch + k * 3 * u
        line(cb.img, (cx0, yy_), (cx0 + cw, yy_), "#4a3320")
        disc(cb.img, cx0, yy_ + 1.5 * u, 1.6 * u, "#7a573a")
        disc(cb.img, cx0 + cw, yy_ + 1.5 * u, 1.6 * u, "#7a573a")
    poly(cb.img, [(cx0 - 4 * u, cb_y - ch), (cx0 + cw / 2, cb_y - ch - 16 * u), (cx0 + cw + 4 * u, cb_y - ch)], "#4a3a2c")
    poly(cb.img, [(cx0 - 4 * u, cb_y - ch), (cx0 + cw / 2, cb_y - ch - 16 * u), (cx0 + cw / 2 - 2, cb_y - ch - 13 * u), (cx0 - 2 * u, cb_y - ch)], "#dfe6e6")
    for wx in (cx0 + 6 * u, cx0 + cw - 14 * u):
        rect(cb.img, wx, cb_y - 16 * u, wx + 8 * u, cb_y - 8 * u, "#f0cf8a")
        line(cb.img, (wx + 4 * u, cb_y - 16 * u), (wx + 4 * u, cb_y - 8 * u), "#4a3320")
    rect(cb.img, cx0 + cw / 2 - 4 * u, cb_y - 12 * u, cx0 + cw / 2 + 4 * u, cb_y, "#2c2018")
    rect(cb.img, cx0 + cw - 8 * u, cb_y - ch - 12 * u, cx0 + cw - 3 * u, cb_y - ch - 4 * u, "#5a5a56")
    layers.append(Lyr("cabin", *cb.finish()))
    fg = Layer(W, H)
    pal_f = dict(dark="#12241f", mid="#1d3a31", light="#436a5e", snow="#c4cfcb", trunk="#241d18")
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 6, 1.05 * H, 0.38 * H, pal_f, rng, snow=False), 0.03 * W)
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 6, 0.82 * H, 0.32 * H, pal_f, rng, snow=False), 0.10 * W)
    fg.wrap(lambda im, cx: pine(im, int(cx), H + 6, 0.70 * H, 0.28 * H, pal_f, rng, snow=False), 0.97 * W)
    layers.append(Lyr("fg", *fg.finish(), front=True))
    return Env("pine_fog", W, H, int(0.945 * H), layers, ["fog", "sunbeams"], "morning", "HIMALAYAN PINE FOREST",
               extras=dict(cabin=(cx0, cb_y, cw, ch)))


# ===================================================================== 8 · DAL LAKE (night)
def dal_lake(W=500, H=130, seed=51, scroll=False) -> Env:
    px = PX(W, H); u = px.u
    sky = px.sky(["#0b1426", "#13213b", "#1c3050", "#2b4468", "#44587a"], bottom=0.52)
    rng = np.random.default_rng(seed)
    st = np.zeros((H, W, 3), np.float32)
    sa = np.zeros((H, W), np.float32)
    for _ in range(170):
        x, y = rng.integers(0, W), rng.integers(0, int(0.42 * H))
        st[y, x] = hexc(["#f1f5f9", "#c3b091", "#94a3b8"][rng.integers(0, 3)])
        sa[y, x] = 1.0
    moon = Layer(W, H)
    mx, my = int(0.74 * W), int(0.20 * H)
    disc(moon.img, mx, my, 9 * u, "#e8e6d4")
    disc(moon.img, mx + 3 * u, my - 2 * u, 8 * u, "#13213b") if False else None
    disc(moon.img, mx - 2 * u, my + 1 * u, 1.6 * u, "#cfcdb8")
    disc(moon.img, mx + 3 * u, my - 3 * u, 1.1 * u, "#cfcdb8")
    far, fa, _ = px.mountain(0.50 * H, 0.38 * H, seed, 110, .55,
                             dict(rock=["#0f1a2d", "#182740", "#243656", "#34486b"], snow=["#2e4066", "#46608a", "#6f87ad", "#a9bad3"], haze="#2e4062"),
                             24 * u, haze=.35, ridge_pow=1.3)
    mid, ma, ridge_m = px.mountain(0.58 * H, 0.18 * H, seed + 3, 70, .6,
                                   dict(rock=["#0a1220", "#101c30", "#182843", "#22375a"], snow=["#1e2e4c", "#2e4468", "#46608a", "#6c84aa"], haze="#1c2c48"),
                                   4 * u, haze=.2, ridge_pow=1.1)
    # far shore: lights of lakeside houses
    shore = Layer(W, H)
    sy0 = int(0.60 * H)
    rect(shore.img, 0, sy0, W, sy0 + 2 * u, "#0a111d")
    for x in range(0, W, int(6 * u)):
        if rng.random() < 0.55:
            h_ = rng.integers(3, 7) * u
            rect(shore.img, x, sy0 - h_, x + 4 * u, sy0, "#0c1523")
            if rng.random() < 0.6:
                rect(shore.img, x + 1.2 * u, sy0 - h_ + 1.5 * u, x + 2.6 * u, sy0 - h_ + 2.8 * u, "#f0cf8a")
    # lake: darker gradient + horizontal ripple dashes + mirrored reflections
    lake_top = int(0.60 * H)
    water = px.ramp(["#16253f", "#101c30", "#0b1424"], np.clip((px.yy - lake_top) / (0.35 * H), 0, 1) * np.ones((1, W), np.float32), dither=False)
    wa = (px.yy >= lake_top).astype(np.float32) * np.ones((1, W), np.float32)
    # boats & houseboats
    hb = Layer(W, H)
    wl = int(0.74 * H)
    for hx, hw, hh in [(0.08, 54, 15), (0.34, 46, 13)]:
        x0 = int(hx * W)
        rect(hb.img, x0, wl - hh * u, x0 + hw * u, wl, "#3a2a1e")
        poly(hb.img, [(x0 - 2 * u, wl - hh * u), (x0 + 4 * u, wl - hh * u - 6 * u), (x0 + hw * u - 4 * u, wl - hh * u - 6 * u), (x0 + hw * u + 2 * u, wl - hh * u)], "#1c1c1a")
        for wx in range(int(x0 + 4 * u), int(x0 + hw * u - 6 * u), int(9 * u)):
            rect(hb.img, wx, wl - hh * u + 3 * u, wx + 5 * u, wl - hh * u + 8 * u, "#f0cf8a")
        rect(hb.img, x0 - 3 * u, wl, x0 + hw * u + 3 * u, wl + 2 * u, "#16110d")
    sx0 = int(0.58 * W)
    poly(hb.img, [(sx0, wl), (sx0 + 12 * u, wl + 3 * u), (sx0 + 40 * u, wl + 3 * u), (sx0 + 52 * u, wl - 2 * u), (sx0 + 40 * u, wl + 0.5 * u), (sx0 + 12 * u, wl + 0.5 * u)], "#2c2018")
    rect(hb.img, sx0 + 14 * u, wl - 7 * u, sx0 + 34 * u, wl + 0.5 * u, "#8b7355")
    poly(hb.img, [(sx0 + 13 * u, wl - 7 * u), (sx0 + 24 * u, wl - 11 * u), (sx0 + 35 * u, wl - 7 * u)], "#4b5320")
    rect(hb.img, sx0 + 50 * u, wl - 8 * u, sx0 + 50 * u + 1.5, wl - 1 * u, "#c3b091")
    disc(hb.img, sx0 + 50.5 * u, wl - 9 * u, 2 * u, "#f0cf8a")
    hbr, hba = hb.finish()
    # reflections of mountains/shore/boats mirrored into the lake
    scene = composite([(sky, np.ones((H, W), np.float32)), (far, fa), (mid, ma), shore.finish(), hb.finish()], W, H)
    refl = np.zeros_like(scene)
    for y in range(lake_top, H):
        src = int(lake_top - 1 - (y - lake_top) * 0.9)
        if src >= 0:
            wob = int(round(1.5 * np.sin(y * 1.3)))
            refl[y] = np.roll(scene[src], wob, axis=0)
    lake = water * 0.78 + refl * 0.22
    rip = (px.fbm(1.5, 22 * u, seed + 9, 3) > 0.64) & (px.yy > lake_top + 3)
    lake = np.where(rip[..., None], np.clip(lake + 26, 0, 255), lake)
    # jetty (wooden ghat) in the foreground where the soldier stands
    jt = Layer(W, H)
    jy = int(0.915 * H)
    rect(jt.img, 0, jy, W, H, "#4d3a28")
    for x in range(0, W, int(12 * u)):
        line(jt.img, (x, jy), (x, H), "#2c2018")
    rect(jt.img, 0, jy, W, jy + 2, "#8b7355")
    for x in range(int(4 * u), W, int(46 * u)):
        rect(jt.img, x, jy - 7 * u, x + 3 * u, jy, "#3a2a1e")
        disc(jt.img, x + 1.5 * u, jy - 8 * u, 2.3 * u, "#f0cf8a")
    # chinar tree silhouette (front)
    fg = Layer(W, H)
    chinar(fg.img, int(0.03 * W), int(H + 6), 0.92 * H, dict(trunk="#0b0f0c", mid="#10170f", light="#1a2316", dark="#070a06"), rng)
    # lotus pads
    lp = Layer(W, H)
    for _ in range(14):
        x, y = rng.integers(0, W), rng.integers(int(0.8 * H), int(0.9 * H))
        if rng.random() < 0.7:
            lp.img[y, x:x + 4] = (60, 100, 70)
    layers = [Lyr("sky", *_opaque(sky)), Lyr("stars", st, sa), Lyr("moon", *moon.finish()), Lyr("far", far, fa), Lyr("mid", mid, ma),
              Lyr("shore", *shore.finish()), Lyr("lake", lake.astype(np.float32), wa), Lyr("boats", hbr, hba), Lyr("pads", *lp.finish()),
              Lyr("ground", *jt.finish()), Lyr("fg", *fg.finish(), front=True)]
    return Env("dal_lake", W, H, int(0.915 * H), layers, ["night", "stars", "ripples"], "night", "DAL LAKE",
               extras=dict(lake_top=lake_top))


# ===================================================================== 9 · KASHMIR VALLEY (sunset)
def kashmir_valley(W=500, H=130, seed=61, scroll=False) -> Env:
    px = PX(W, H); u = px.u
    sky = px.sky(["#27406a", "#4a5f86", "#8a7f92", "#d09a86", "#f0b072", "#fad28a"], glow=(0.45, 0.70, 0.42, ["#e9a06c", "#f6c07c", "#fce6a8"]), bottom=0.80)
    far, fa, _ = px.mountain(0.56 * H, 0.50 * H, seed, 120, .55,
                             dict(rock=["#3a4668", "#5a6288", "#8f86a0", "#c79a96"], snow=["#9d8fa4", "#d0a8a0", "#f4c49a", "#ffe6b8"], haze="#d9a58c"),
                             46 * u, haze=.28, ridge_pow=1.35)
    hills, ha, ridge_h = px.mountain(0.74 * H, 0.18 * H, seed + 3, 90, .55,
                                     dict(rock=["#2a3a30", "#3d5340", "#5a7348", "#86925a"], snow=["#8a8aa0", "#b8a6a6", "#e1c3a6", "#f4dcb4"], haze="#c8987f"),
                                     0, haze=.22, ridge_pow=1.0)
    # terraced fields: stepped horizontal bands of green and gold
    tf = Layer(W, H)
    band_cols = ["#5d7a3a", "#7b8f3f", "#a39a46", "#6b8a3c", "#8d9a45", "#c0a54a"]
    rng = np.random.default_rng(seed + 5)
    top = 0.76 * H
    for i in range(6):
        y0 = top + i * 4.4 * u
        step = 0
        pts = [(0, H), (0, y0)]
        for x in range(0, W + 1, int(10 * u)):
            step = (step + rng.uniform(-1.2, 1.2) * u) * 0.6
            pts.append((x, y0 + step))
        pts += [(W, H)]
        poly(tf.img, pts, band_cols[i % len(band_cols)])
        line(tf.img, (0, y0), (W, y0), "#3b4f2b")
    fields = tf.finish()
    # village: houses with pitched roofs + chinar trees in autumn red
    vl = Layer(W, H)
    vb = int(0.84 * H)
    for hx, w_, h_ in [(0.12, 22, 13), (0.22, 18, 11), (0.47, 24, 14), (0.57, 18, 11), (0.69, 22, 13)]:
        for off in (-W, 0, W):
            house(vl.img, int(hx * W) + off, vb, w_ * u, h_ * u, "#cbb994", "#7a4a34", "#573425", "#f0cf8a", rng)
    for cx, hh in [(0.05, 54), (0.30, 46), (0.40, 38), (0.64, 50), (0.80, 44), (0.92, 36)]:
        for off in (-W, 0, W):
            chinar(vl.img, int(cx * W) + off, vb + 2, hh * u, dict(trunk="#3a2a1e", mid="#b4532a", light="#e08a3c", dark="#7c2f1d"), rng)
    village = vl.finish()
    gt = 0.90 * H - 2 * u * px.fbm1(70, seed + 9)
    g, ga = _ground(px, gt, ["#6b8a3c", "#587535", "#456030", "#374c27"], None, 20 * u, seed + 10)
    g8 = to_u8(g).copy()
    # footpath + flowers
    for x in range(W):
        y = int(0.965 * H + 2 * np.sin(x / 40))
        g8[y:y + int(3 * u), x] = (173, 150, 110)
    sprinkle(g8, rng, 160, 0, W, int(0.91 * H), H - 1, [(112, 140, 62), (190, 170, 80), (230, 200, 100), (240, 240, 230)], tall=(2, 5))
    # flagpole (the animated flag is added as an overlay in the SVG/frames)
    fl = Layer(W, H)
    fx = int(0.82 * W)
    rect(fl.img, fx, int(0.30 * H), fx + 2, int(0.92 * H), "#c3b091")
    disc(fl.img, fx + 1, int(0.30 * H), 2.2, "#b5a46c")
    fg = Layer(W, H)
    fg.wrap(lambda im, cx: chinar(im, int(cx), H + 8, 0.95 * H, dict(trunk="#1b130e", mid="#8d3f22", light="#c9762f", dark="#4f1f14"), rng), 0.97 * W)
    layers = [Lyr("sky", *_opaque(sky)), Lyr("far", far, fa), Lyr("hills", hills, ha), Lyr("fields", *fields), Lyr("village", *village),
              Lyr("ground", g8.astype(np.float32), ga), Lyr("flagpole", *fl.finish()), Lyr("fg", *fg.finish(), front=True)]
    return Env("kashmir_valley", W, H, int(0.93 * H), layers, ["sunset", "clouds", "wind"], "sunset", "KASHMIR VALLEY",
               extras=dict(flag=(fx + 2, int(0.30 * H) + 2)))


ENVS = {f.__name__: f for f in (gulmarg, pahalgam, sonamarg, winter_camp, rocky_pass, snow_road, pine_fog, dal_lake, kashmir_valley)}
