"""Procedural 16-bit style Himalayan background (Jammu & Kashmir inspired).

Everything is generated from code at 480x270 and shown at 2x nearest-neighbour,
so the scene has the chunky pixel look of a 90s arcade game.
"""
import numpy as np, cv2

IW, IH = 480, 270
_B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16.0
BAYER = np.tile(_B4, (IH // 4 + 1, IW // 4 + 1))[:IH, :IW]

def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], np.float32)

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def vnoise(h, w, cy, cx, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((int(h / cy) + 3, int(w / cx) + 3)).astype(np.float32)
    up = cv2.resize(g, (g.shape[1] * 8, g.shape[0] * 8), interpolation=cv2.INTER_CUBIC)
    up = cv2.resize(up, (int(g.shape[1] * cx), int(g.shape[0] * cy)), interpolation=cv2.INTER_CUBIC)
    return np.clip(up[:h, :w], 0, 1)

def fbm(h, w, cy, cx, seed, octs=4, gain=0.5):
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for i in range(octs):
        out += amp * vnoise(h, w, max(cy / 2**i, 1.5), max(cx / 2**i, 1.5), seed + 31 * i)
        tot += amp; amp *= gain
    return out / tot

def vnoise1(n, cell, seed):
    rng = np.random.default_rng(seed)
    g = rng.random(int(n / cell) + 3).astype(np.float32)
    x = np.linspace(0, len(g) - 3, n)
    return np.interp(x, np.arange(len(g)), g)  # linear is fine for 1-D ridges

def fbm1(n, cell, seed, octs=5, gain=0.55):
    out = np.zeros(n, np.float32); amp = 1.0; tot = 0
    for i in range(octs):
        out += amp * vnoise1(n, max(cell / 2**i, 2), seed + 17 * i); tot += amp; amp *= gain
    return out / tot

def ramp(colors, t, dither=True, steps=None):
    """Map t in [0,1] to a colour ramp with optional ordered dithering."""
    cols = np.array([hexc(c) if isinstance(c, str) else c for c in colors], np.float32)
    n = len(cols) - 1
    x = np.clip(t, 0, 1) * n
    if dither and x.shape == BAYER.shape:
        x = np.floor(x + 0.5 + (BAYER - 0.5) * 0.55)
    else:
        x = np.round(x)
    x = np.clip(x, 0, n).astype(int)
    return cols[x]

def over(dst, rgb, a):
    dst[:] = dst * (1 - a[..., None]) + rgb * a[..., None]

# ------------------------------------------------------------------ sky
def sky():
    y = np.linspace(0, 1, IH, dtype=np.float32)[:, None] * np.ones((1, IW), np.float32)
    x = np.arange(IW, dtype=np.float32)[None, :]
    t = smooth(0.0, 0.62, y)
    sun = np.exp(-(((x - 335) / 150) ** 2 + ((np.arange(IH)[:, None] - 150) / 80) ** 2))
    cols = ['#5b7ca6', '#7192b8', '#8fadc9', '#aec4d9', '#c9d8e4', '#dde6ec', '#ecece6', '#f3e9d2']
    base = ramp(cols[:6], t * 0.95 + 0.04 * sun)
    glow = ramp(['#dfe8ee', '#f2eadb', '#f7e3bd'], np.clip(sun * 1.25, 0, 1))
    m = smooth(0.25, 0.9, sun)[..., None]
    img = base * (1 - m) + glow * m
    return img.astype(np.float32)

# ------------------------------------------------------------------ mountains
def mountain(base_y, peak_h, seed, cell, rough, pal, snow_depth, facet=0.9, haze=0.0, x_off=0, ridge_pow=1.5):
    n = IW
    r = np.zeros(n, np.float32); amp = 1.0; tot = 0
    for i in range(6):
        nz = vnoise1(n + 400, cell / 2**i, seed + 13 * i)[x_off:x_off + n]
        r += amp * (1 - np.abs(2 * nz - 1)); tot += amp; amp *= rough
    r = (r / tot) ** ridge_pow
    r = (r - r.min()) / (r.max() - r.min() + 1e-6)
    h = base_y - peak_h * r
    dh = cv2.GaussianBlur(np.gradient(h).astype(np.float32).reshape(1, -1), (0, 0), 2.2).ravel()
    yy = np.arange(IH, dtype=np.float32)[:, None]
    depth = yy - h[None, :]
    inside = depth >= 0
    n1 = fbm(IH, IW, 9, 14, seed + 5, 4)
    n2 = fbm(IH, IW, 40, 4, seed + 9, 3)          # vertical couloirs
    lit = np.clip(0.5 - np.tanh(dh[None, :] * 1.1) * 0.36 * facet + (n1 - 0.5) * 0.42 + (n2 - 0.5) * 0.30, 0, 1)
    sdepth = snow_depth * (0.35 + 1.3 * fbm(IH, IW, 12, 10, seed + 21, 4)) * (0.55 + 0.9 * (r[None, :] ** 0.8))
    snow = inside & (depth < sdepth)
    rock_t = np.clip(lit * 0.85 + 0.08 * np.clip(depth / 90, 0, 1), 0, 1)
    rock = ramp(pal['rock'], rock_t)
    snw = ramp(pal['snow'], np.clip(lit * 1.05 + 0.1, 0, 1))
    rgb = np.where(snow[..., None], snw, rock)
    # darker lower foot of the range
    foot = smooth(base_y - 40, base_y + 4, yy) * np.ones((1, IW), np.float32)
    rgb = rgb * (1 - 0.18 * foot[..., None])
    if haze > 0:
        hz = hexc(pal['haze']); k = haze * smooth(base_y - peak_h, base_y, yy)[..., None]
        rgb = rgb * (1 - k) + hz * k
    a = inside.astype(np.float32)
    # dither the silhouette to 1 px (no AA) -> crisp pixel art
    return rgb.astype(np.float32), a, h

# ------------------------------------------------------------------ pines
def pine(img, cx, by, h, w, pal, rng, snow=True, trunk=True):
    n = int(np.clip(h / 8, 3, 12))
    dark, mid, light = pal['dark'], pal['mid'], pal['light']
    if trunk:
        cv2.rectangle(img, (int(cx - max(1, w // 14)), int(by - h * 0.12)), (int(cx + max(1, w // 14)), int(by)), pal['trunk'], -1)
    tier_h = h * 0.9 / n * 1.9
    for k in range(n):
        apex_y = by - h + k * (h * 0.82 / n)
        base_y = min(apex_y + tier_h, by - h * 0.06)
        half = (w / 2) * (0.22 + 0.78 * (k + 1) / n)
        jag = rng.uniform(-0.12, 0.12) * half
        tri_l = np.array([[cx, apex_y], [cx - half, base_y], [cx, base_y - tier_h * 0.12]], np.int32)
        tri_r = np.array([[cx, apex_y], [cx + half + jag, base_y], [cx, base_y - tier_h * 0.12]], np.int32)
        cv2.fillConvexPoly(img, tri_l, mid, cv2.LINE_8)
        cv2.fillConvexPoly(img, tri_r, dark, cv2.LINE_8)
        # lit edge on the left
        cv2.line(img, (int(cx), int(apex_y)), (int(cx - half), int(base_y)), light, 1, cv2.LINE_8)
        if snow:
            sn = np.array([[cx, apex_y], [cx - half * 0.62, apex_y + (base_y - apex_y) * 0.62],
                           [cx - half * 0.15, apex_y + (base_y - apex_y) * 0.42], [cx + half * 0.3, apex_y + (base_y - apex_y) * 0.55]], np.int32)
            cv2.fillConvexPoly(img, sn, pal['snow'], cv2.LINE_8)

def _pal_rgb(pal):
    return {k: tuple(int(v) for v in hexc(c)) if isinstance(c, str) else c for k, c in pal.items()}

def pine_row(base_curve, count, hmin, hmax, wmul, pal, seed, xrange=(0, IW)):
    pal = _pal_rgb(pal)
    rng = np.random.default_rng(seed)
    img = np.zeros((IH, IW, 3), np.uint8); a = np.zeros((IH, IW), np.uint8)
    xs = np.sort(rng.uniform(xrange[0] - 10, xrange[1] + 10, count))
    for x in xs:
        by = int(base_curve[int(np.clip(x, 0, IW - 1))] + rng.integers(0, 6))
        h = rng.uniform(hmin, hmax); w = h * wmul * rng.uniform(0.8, 1.15)
        pine(img, int(x), by, h, w, pal, rng)
    # alpha = any painted pixel
    painted = (img.sum(2) > 0)
    return img.astype(np.float32), painted.astype(np.float32)

# ------------------------------------------------------------------ rocks
def rock(img, cx, cy, rw, rh, rng, cols, snow=True):
    k = rng.integers(7, 10)
    ang = np.sort(rng.uniform(0, 2 * np.pi, k))
    pts = np.stack([cx + np.cos(ang) * rw * rng.uniform(0.7, 1.0, k), cy + np.sin(ang) * rh * rng.uniform(0.6, 1.0, k) * (np.sin(ang) < 0) +
                    np.sin(ang) * rh * 0.55 * (np.sin(ang) >= 0)], 1).astype(np.int32)
    cv2.fillPoly(img, [pts], cols[1], cv2.LINE_8)
    # shade side (right/bottom)
    sh = pts.copy(); sh[:, 0] = np.maximum(sh[:, 0], cx + rw * 0.15)
    cv2.fillPoly(img, [sh], cols[0], cv2.LINE_8)
    # lit facet (left/top)
    lt = pts.copy(); lt[:, 0] = np.minimum(lt[:, 0], cx - rw * 0.1); lt[:, 1] = np.minimum(lt[:, 1], cy + rh * 0.1)
    cv2.fillPoly(img, [lt], cols[2], cv2.LINE_8)
    if snow:
        top = pts[pts[:, 1] < cy - rh * 0.2]
        if len(top) >= 3:
            cap = top.copy(); cap[:, 1] += (rng.uniform(2, 5, len(cap))).astype(np.int32)
            cv2.fillPoly(img, [np.vstack([top, cap[::-1]])], cols[3], cv2.LINE_8)

def build(seed=11):
    out = {}
    rng = np.random.default_rng(seed)
    out['sky'] = sky()
    pal_far = dict(rock=['#3c4b64', '#566884', '#7a8ca8', '#a9b8cc'], snow=['#7c93b4', '#a9bdd5', '#dbe6f1', '#f7fafc'], haze='#c3d2e1')
    rgb, a, _ = mountain(150, 122, 3, 130, 0.55, pal_far, 52, facet=1.0, haze=0.40, ridge_pow=1.35)
    out['far'] = (rgb, a)
    pal_mid = dict(rock=['#1f2c2e', '#34443f', '#4f5f55', '#7b8576'], snow=['#6f87a3', '#9db2c8', '#cfdce8', '#eef4f8'], haze='#a9bac8')
    rgb, a, _ = mountain(204, 96, 8, 80, 0.6, pal_mid, 20, facet=1.2, haze=0.18, x_off=60, ridge_pow=1.15)
    out['mid'] = (rgb, a)

    yy = np.arange(IH)[:, None]
    def field(ridge, c_top, c_bot, span):
        m = yy >= ridge[None, :]
        t = np.clip((yy - ridge[None, :]) / span, 0, 1)
        return ramp([c_top, c_bot], t, dither=False), m.astype(np.float32)

    # far pine row on a hazy shelf
    pal_p1 = dict(dark='#33504f', mid='#46665f', light='#8cb0a8', snow='#dbe7ee', trunk='#2e3c36')
    ridge1 = 206 - 12 * fbm1(IW, 70, 40)
    f1, f1a = field(ridge1, '#9db6c6', '#cfdde8', 26)
    r1, r1a = pine_row(ridge1, 120, 14, 26, 0.55, pal_p1, 51)
    out['ridge1'] = (np.where(r1a[..., None] > 0, r1, f1), np.maximum(r1a, f1a))

    # valley floor + river (drawn as ground colour; river added animated later)
    ridge_v = 220 - 4 * fbm1(IW, 120, 44)
    fv, fva = field(ridge_v, '#d6e3ec', '#e9f0f5', 16)
    out['valley'] = (fv, fva)
    # river centre line (S-curve)
    rx = np.arange(IW)
    ry = 224 + 4.5 * np.sin(rx / 38.0 + 0.6) + 2.0 * np.sin(rx / 15.0)
    out['river'] = (rx, ry)

    # near pine row (dark, bigger)
    pal_p2 = dict(dark='#1b3226', mid='#2b4c37', light='#6f9a7c', snow='#eaf2f6', trunk='#241d18')
    ridge2 = 236 - 3 * fbm1(IW, 90, 45)
    r2, r2a = pine_row(ridge2, 46, 30, 56, 0.5, pal_p2, 52)
    out['ridge2'] = (r2, r2a)

    # foreground ground (snow, track, rocks, tufts)
    g = np.zeros((IH, IW, 3), np.float32); ga = np.zeros((IH, IW), np.float32)
    top = 232 - 3 * fbm1(IW, 60, 46)
    t = np.clip((yy - top[None, :]) / 36.0, 0, 1)
    gsnow = ramp(['#c3d3e0', '#dbe6ee', '#eef3f7', '#f8fafc'], t * np.ones((1, IW), np.float32))
    nsh = fbm(IH, IW, 5, 28, 61, 4)
    shade = (nsh > 0.58).astype(np.float32) * smooth(0.0, 0.4, t)
    gsnow = gsnow * (1 - 0.14 * shade[..., None]) + hexc('#9db2cb') * 0.14 * shade[..., None]
    # gravel mountain-road strip
    road_c = 249 + 3 * np.sin(rx / 52.0 + 1.3)
    road = (np.abs(yy - road_c[None, :]) < (5 + 2 * np.sin(rx / 31.0)[None, :])).astype(np.float32)
    gravel = ramp(['#6f685f', '#8d857a', '#a79e90'], np.clip(fbm(IH, IW, 3, 5, 63, 3) * 1.1, 0, 1), dither=False)
    gsnow = np.where(road[..., None] > 0, gravel, gsnow)
    m = (yy >= top[None, :]).astype(np.float32)
    g[:] = gsnow; ga[:] = m
    img8 = np.clip(g, 0, 255).astype(np.uint8).copy()
    rr = np.random.default_rng(77)
    rcols = [(58, 66, 82), (112, 120, 132), (160, 168, 178), (242, 247, 250)]
    for (cx, cy, rw, rh) in [(34, 262, 30, 20), (74, 266, 18, 12), (118, 258, 12, 8), (452, 262, 34, 22), (418, 268, 20, 12), (300, 256, 8, 5), (160, 257, 6, 4), (250, 254, 7, 4)]:
        rock(img8, cx, cy, rw, rh, rr, rcols)
    # olive / khaki grass tufts
    for _ in range(90):
        x = rr.integers(0, IW); y = rr.integers(236, 268)
        col = [(75, 83, 32), (96, 104, 48), (195, 176, 145), (120, 112, 70)][rr.integers(0, 4)]
        hh = rr.integers(2, 5)
        for k in range(rr.integers(2, 4)):
            cv2.line(img8, (x + k, y), (x + k + rr.integers(-1, 2), y - hh), col, 1)
    # snow sparkle
    for _ in range(140):
        x = rr.integers(0, IW); y = rr.integers(236, 270); img8[y, x] = (255, 255, 255)
    out['ground'] = (img8.astype(np.float32), np.maximum(ga, (img8.sum(2) > 0).astype(np.float32) * (yy >= 236)))

    # foreground pines (drawn over everything but the sprite and fx)
    fgi = np.zeros((IH, IW, 3), np.uint8)
    pal_f = _pal_rgb(dict(dark='#16291e', mid='#264532', light='#6f9a7c', snow='#f1f5f9', trunk='#2b221b'))
    rf = np.random.default_rng(91)
    pine(fgi, 20, 270, 188, 74, pal_f, rf)
    pine(fgi, 70, 272, 140, 54, pal_f, rf)
    out['fg'] = (fgi.astype(np.float32), (fgi.sum(2) > 0).astype(np.float32))
    return out
