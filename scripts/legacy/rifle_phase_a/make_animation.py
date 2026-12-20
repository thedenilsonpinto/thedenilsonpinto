"""Render the 8 s Himalayan arcade firing loop (160 frames @ 20 fps, 960x540)."""
import sys, os, math, argparse
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import bg as BG
from sprite_rig import Rig, WS

W, H = 960, 540
FPS, N = 20, 160
DUR = N / FPS
SF = 0.32                     # final sprite scale
SX, SY = 358, 68              # sprite crop top-left in frame
CROP_X0, CROP_X1 = 192, 628   # ws crop columns (orig x 300..981)
BORE0 = 47.5                  # barrel direction at rest (deg below horizontal)
M0 = (831.0, 657.0)           # muzzle exit (orig coords, rest pose)
E0 = (650.0, 430.0)           # ejection port (orig coords)
PHI_AIM = 20.0
SHOTS = [40, 42, 44, 46, 48, 50, 62, 64, 66, 68, 70, 72, 84, 86, 88, 90, 92, 94, 96, 98, 100]
T_RAISE = (1.2, 1.85)
T_LOWER = (5.45, 6.25)

def sstep(a, b, t):
    x = np.clip((t - a) / (b - a), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)

def to_final(p):
    return (SX + SF * p[0] - 96.0, SY + SF * p[1])

# ------------------------------------------------------------------ pose timeline
def pose_at(t):
    raise_k = sstep(*T_RAISE, t) - sstep(*T_LOWER, t)
    antic = math.exp(-((t - 1.02) / 0.09) ** 2)          # tiny wind-up before the raise
    settle = math.exp(-((t - 6.35) / 0.12) ** 2)          # tiny settle after lowering
    breathe = math.sin(2 * math.pi * t / 2.0 + 0.4)
    sway = math.sin(2 * math.pi * t / 4.0)
    rec = sum(11.0 * math.exp(-(t - s / FPS) / 0.06) for s in SHOTS if s / FPS <= t + 1e-9)
    rec = min(rec, 17.0); rk = rec / 11.0
    idle_amp = 1.0 - 0.7 * raise_k
    phi = PHI_AIM * raise_k + 0.5 * math.sin(2 * math.pi * t / 2.0 + 1.0) * idle_amp - 1.6 * antic + 0.8 * settle
    return dict(phi=phi,
                recoil=rec * raise_k,
                kick=min(1.7 * rk, 3.2) * raise_k,
                lean=0.35 * sway - 1.6 * raise_k + 0.65 * min(rk, 1.6) + 0.8 * antic,
                body_dx=-2.4 * min(rk, 1.6) * raise_k + 1.2 * antic,
                body_dy=3.4 * breathe * (1 - 0.5 * raise_k) + 5.0 * antic - 2.0 * settle,
                head_tilt=-6.0 * raise_k + 0.4 * sway + 0.8 * min(rk, 1.6) * raise_k,
                head_dy=-1.6 * math.sin(2 * math.pi * t / 2.0 - 0.3) - 2.0 * min(rk, 1.5) * raise_k,
                gun_off=(6.0 * raise_k, 30.0 * raise_k),
                raise_k=raise_k)

# ------------------------------------------------------------------ helpers
def bayer_full():
    b = np.tile(BG._B4, (H // 4 + 1, W // 4 + 1))[:H, :W]; return b
BAY = bayer_full()

def alpha_quant(a, levels=4):
    q = np.floor(a * levels + BAY[:a.shape[0], :a.shape[1]] * 0.999) / levels
    return np.clip(q, 0, 1)

class Layers:
    def __init__(self):
        out = BG.build()
        self.o = out
        self.sky = out['sky']
        rng = np.random.default_rng(5)
        S = {'c1': 28, 'c2': 52, 'fa': 70, 'fb': 100, 'fc': 120, 'fd': 150}
        self.S = S
        def cloud_tex(cy, cx, seed, thr0, thr1, y0, y1, S_, yscale=1.0):
            w = BG.IW + 2 * S_
            d = BG.fbm(BG.IH, w, cy, cx, seed, 5, 0.55)
            yy = np.arange(BG.IH, dtype=np.float32)[:, None]
            env = BG.smooth(y0, y0 + (y1 - y0) * 0.3, yy) * (1 - BG.smooth(y0 + (y1 - y0) * 0.55, y1, yy))
            return d, env
        self.c1 = cloud_tex(10, 46, 101, .5, .66, 4, 80, S['c1'])
        self.c2 = cloud_tex(9, 60, 102, .5, .68, 96, 168, S['c2'])
        def fog_tex(cy, cx, seed, S_):
            w = BG.IW + 2 * S_
            return BG.fbm(BG.IH, w, cy, cx, seed, 4, 0.55)
        self.fa = fog_tex(22, 90, 111, S['fa'])
        self.fb = fog_tex(14, 70, 112, S['fb'])
        self.fc = fog_tex(10, 60, 113, S['fc'])
        self.fd = fog_tex(9, 50, 114, S['fd'])

    @staticmethod
    def drift(tex, S_, u):
        o2 = int(round(S_ * u)); o1 = o2 + S_
        a = tex[:, o1:o1 + BG.IW]; b = tex[:, o2:o2 + BG.IW]
        return (1 - u) * a + u * b

    def cloud(self, tex_env, S_, u, thr0, thr1, strength):
        d_t, env = tex_env
        d = self.drift(d_t, S_, u)
        a = BG.smooth(thr0, thr1, d) * env * strength
        d_dn = np.roll(d, 3, axis=0)
        shade = np.clip(0.55 + (d - d_dn) * 7.0, 0, 1)
        rgb = BG.ramp(['#aabcd2', '#cddae7', '#eef2f4', '#fbf6ea'], shade, dither=False)
        aq = np.floor(a * 4 + BG.BAYER * 0.999) / 4
        return rgb, np.clip(aq, 0, 1)

    def fog(self, tex, S_, u, y0, y1, amax, thr=(0.38, 0.72), color='#e4ecf2', tilt=0.0):
        d = self.drift(tex, S_, u)
        yy = np.arange(BG.IH, dtype=np.float32)[:, None]
        env = BG.smooth(y0, y0 + (y1 - y0) * 0.5, yy) * (1 - BG.smooth(y0 + (y1 - y0) * 0.6, y1, yy))
        a = BG.smooth(thr[0], thr[1], d) * env * amax
        aq = np.floor(a * 5 + BG.BAYER * 0.999) / 5
        return np.ones((BG.IH, BG.IW, 3), np.float32) * BG.hexc(color), np.clip(aq, 0, 1)

    def background(self, u, t):
        o = self.o
        can = self.sky.copy()
        rgb, a = self.cloud(self.c1, self.S['c1'], u, .5, .66, 0.85); BG.over(can, rgb, a)
        rgb, a = o['far']; BG.over(can, rgb, a)
        rgb, a = self.cloud(self.c2, self.S['c2'], u, .52, .7, 0.75); BG.over(can, rgb, a)
        rgb, a = o['mid']; BG.over(can, rgb, a)
        rgb, a = self.fog(self.fa, self.S['fa'], u, 150, 214, 0.62); BG.over(can, rgb, a)
        rgb, a = o['ridge1']; BG.over(can, rgb, a)
        rgb, a = o['valley']; BG.over(can, rgb, a)
        self.river(can, t)
        rgb, a = self.fog(self.fb, self.S['fb'], u, 196, 236, 0.55); BG.over(can, rgb, a)
        rgb, a = o['ridge2']; BG.over(can, rgb, a)
        rgb, a = self.fog(self.fc, self.S['fc'], u, 218, 246, 0.42); BG.over(can, rgb, a)
        rgb, a = o['ground']; BG.over(can, rgb, a)
        rgb, a = o['fg']; BG.over(can, rgb, a)
        return can

    def river(self, can, t):
        rx, ry = self.o['river']
        img = can.astype(np.float32)
        for x in range(60, 400):
            y = int(ry[x]); wv = 3 + (x % 7 == 0)
            img[y - 1:y + wv, x] = BG.hexc('#7f9bb5')
            img[y - 1, x] = BG.hexc('#b7cbdc')
        # animated glints: integer cycles per loop => seamless
        rng = np.random.default_rng(3)
        for i in range(26):
            x = int(rng.integers(64, 396)); ph = rng.random(); cyc = int(rng.integers(1, 4))
            v = 0.5 + 0.5 * math.sin(2 * math.pi * (cyc * t / DUR + ph))
            if v > 0.82:
                y = int(ry[x]) + 1; img[y, x:x + 3] = (255, 255, 255)
        can[:] = img

# ------------------------------------------------------------------ effects
def glow_disc(shape, c, r, color, k):
    h, w = shape; x0, x1 = int(max(c[0] - r, 0)), int(min(c[0] + r, w)); y0, y1 = int(max(c[1] - r, 0)), int(min(c[1] + r, h))
    if x1 <= x0 or y1 <= y0: return None
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt((xx - c[0]) ** 2 + (yy - c[1]) ** 2) / r
    f = np.clip(1 - d, 0, 1) ** 2.2 * k
    return (y0, y1, x0, x1, f[..., None] * np.array(color, np.float32))

def draw_flash(add, solid, p, ang, size, rng, stage):
    """Orange arcade muzzle flash: additive glow + hard-edged star."""
    g = glow_disc(add.shape[:2], p, 120 * size, (255, 140, 40), 0.55 if stage == 0 else 0.28)
    if g: y0, y1, x0, x1, v = g; add[y0:y1, x0:x1] += v
    if stage > 0: return
    def star(scale, jit):
        pts = []
        for k in range(16):
            a = ang + k * math.pi / 8
            if k == 0: r = 70
            elif k in (1, 15): r = 22
            elif k in (2, 14): r = 34 + rng.uniform(-4, 6)
            elif k == 8: r = 16
            elif k % 2 == 0: r = 30 + rng.uniform(-6, 8)
            else: r = 15 + rng.uniform(-2, 3)
            r *= scale * size * (1 + jit * rng.uniform(-1, 1))
            pts.append((p[0] + math.cos(a) * r, p[1] + math.sin(a) * r))
        return np.array(pts, np.float32)
    # draw on the 2x pixel grid for a chunky look: snap points to even px
    def snap(P): return (np.round(P / 2) * 2).astype(np.int32)
    j = 0.12
    cv2.fillPoly(solid, [snap(star(1.0, j))], (255, 153, 51), cv2.LINE_8)       # saffron outer
    cv2.fillPoly(solid, [snap(star(0.66, j))], (255, 205, 80), cv2.LINE_8)       # yellow
    cv2.fillPoly(solid, [snap(star(0.34, 0.05))], (255, 247, 225), cv2.LINE_8)   # white-hot core

def draw_tracer(add, p0, ang, dist, length, v_alpha=1.0):
    d = np.array([math.cos(ang), math.sin(ang)], np.float32)
    seg = 14.0
    n = int(length / seg) + 1
    for i in range(n):
        s1 = dist - i * seg; s0 = s1 - seg
        if s1 <= 0: break
        s0 = max(s0, 0.0)
        a = (1 - i / n) ** 1.6 * v_alpha
        pa = p0 + d * s0; pb = p0 + d * s1
        if (pb[0] < -20 and pa[0] < -20) or (pa[0] > W + 20 and pb[0] > W + 20): continue
        for width, col, k in ((15, (255, 110, 25), 0.16), (9, (255, 150, 45), 0.30), (5, (255, 195, 80), 0.55), (3, (255, 248, 225), 0.98)):
            layer = np.zeros(add.shape, np.uint8)
            cv2.line(layer, (int(pa[0]), int(pa[1])), (int(pb[0]), int(pb[1])), col, width, cv2.LINE_AA)
            add += layer.astype(np.float32) * (a * k)

class Particle:
    __slots__ = ('p', 'v', 'r0', 'gr', 'life', 't0', 'a0', 'kind', 'ang', 'w', 'traj', 'landed')
    def __init__(self, **k):
        for a, b in k.items(): setattr(self, a, b)

def build_fx():
    rng = np.random.default_rng(2026)
    casings, smoke = [], []
    for s in SHOTS:
        t0 = s / FPS
        casings.append(Particle(t0=t0, v=(rng.uniform(110, 220), rng.uniform(-250, -150)), ang=rng.uniform(0, 6.28), w=rng.uniform(-24, 24),
                                gr=rng.uniform(484, 494), p=None, kind='casing', life=0, r0=0, a0=1))
        for i in range(2):
            smoke.append(Particle(t0=t0, kind='muzzle', v=(rng.uniform(18, 70), rng.uniform(-38, -10)), r0=rng.uniform(5, 8), gr=rng.uniform(12, 22),
                                  life=rng.uniform(1.0, 1.5), a0=rng.uniform(0.8, 1.0), p=None, ang=0, w=0))
        smoke.append(Particle(t0=t0, kind='port', v=(rng.uniform(10, 30), rng.uniform(-60, -35)), r0=rng.uniform(3, 5), gr=rng.uniform(8, 14),
                              life=rng.uniform(0.9, 1.2), a0=0.65, p=None, ang=0, w=0))
    # lingering wisps after each burst
    for s0, s1 in ((50, 60), (72, 82), (100, 112)):
        for f in range(s0, s1, 2):
            smoke.append(Particle(t0=f / FPS, kind='muzzle', v=(rng.uniform(8, 26), rng.uniform(-34, -16)), r0=rng.uniform(4, 6), gr=rng.uniform(8, 14),
                                  life=rng.uniform(1.2, 1.6), a0=0.55, p=None, ang=0, w=0))
    return casings, smoke


# ------------------------------------------------------------------ renderer
class Renderer:
    def __init__(self, mirror_head=True):
        self.rig = Rig(mirror_head=mirror_head)
        self.L = Layers()
        self.casing_p, self.smoke_p = build_fx()
        rng = np.random.default_rng(8)
        self.rng_flash = {s: np.random.default_rng(1000 + s) for s in SHOTS}
        # snow flakes
        def flakes(n, size, k, amp, alpha, seed):
            r = np.random.default_rng(seed)
            return dict(x0=r.uniform(0, W, n), y0=r.uniform(0, H, n), ph=r.uniform(0, 1, n), m=r.integers(1, 3, n), amp=r.uniform(amp * .5, amp, n),
                        size=size, k=k, alpha=alpha)
        self.snow_far = flakes(150, 2, 1, 10, 0.55, 1)
        self.snow_mid = flakes(80, 2, 2, 16, 0.85, 2)
        self.snow_near = flakes(30, 4, 3, 24, 0.95, 3)
        self._prep_fx_positions()
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
        self.vign = (1 - 0.20 * np.clip(r2 - 0.25, 0, 1.5))[..., None]
        # ground shadow
        sh = np.zeros((H, W), np.float32)
        cv2.ellipse(sh, (446, 484), (100, 12), 0, 0, 360, 1.0, -1)
        self.shadow = cv2.GaussianBlur(sh, (0, 0), 5) * 0.42

    # -- geometry
    def map_point(self, p, pose, on_gun=True):
        r = self.rig
        G = r.gun_matrix(pose['phi'], pose['recoil'], pose['kick'], pose['gun_off']) if on_gun else np.eye(3)
        U = r._tr(pose['body_dx'], pose['body_dy']) @ r._rot(pose['lean'], *__import__('sprite_rig').HIP)
        q = U @ G @ np.array([p[0], p[1], 1.0])
        return np.array(to_final(q[:2]), np.float32)

    def bore_angle(self, pose):
        return math.radians(BORE0 - pose['phi'] - pose['kick'] - pose['lean'])

    def _prep_fx_positions(self):
        for c in self.casing_p:
            pose = pose_at(c.t0); p = self.map_point(E0, pose)
            traj = []; x, y = p; vx, vy = c.v; t = 0.0; dt = 1 / 200.0; landed = None; g = 1500.0; ang = c.ang
            while t < 2.6:
                traj.append((x, y, ang, landed is not None))
                vy += g * dt; x += vx * dt; y += vy * dt; ang += c.w * dt; t += dt
                if y >= c.gr and vy > 0:
                    y = c.gr; vy = -vy * 0.36; vx *= 0.55; c.w *= 0.5
                    if abs(vy) < 90 and landed is None: landed = t; vy = 0; vx = 0; c.w = 0
            c.traj = np.array(traj, np.float32); c.landed = landed if landed else 1.0
        for sp in self.smoke_p:
            pose = pose_at(sp.t0)
            sp.p = self.map_point(M0 if sp.kind == 'muzzle' else E0, pose)
            if sp.kind == 'muzzle':
                ang = self.bore_angle(pose); d = np.array([math.cos(ang), math.sin(ang)], np.float32)
                sp.p = sp.p + d * 6
        self.muzzle_cache = {}
        for s in SHOTS:
            pose = pose_at(s / FPS); self.muzzle_cache[s] = (self.map_point(M0, pose), self.bore_angle(pose))

    # -- snow
    @staticmethod
    def draw_snow(img, S, t):
        ph = S['ph']; x = (S['x0'] + S['amp'] * np.sin(2 * np.pi * (S['m'] * t / DUR + ph))) % W
        y = (S['y0'] + S['k'] * H * t / DUR) % H
        s = S['size']
        for xi, yi in zip(x, y):
            xi = int(xi) // 2 * 2; yi = int(yi) // 2 * 2
            img[yi:yi + s, xi:xi + s] = img[yi:yi + s, xi:xi + s] * (1 - S['alpha']) + np.array([244, 248, 252], np.float32) * S['alpha']

    # -- sprite
    def sprite_rgba(self, pose):
        o = self.rig.render(phi=pose['phi'], recoil=pose['recoil'], kick=pose['kick'], lean=pose['lean'], body_dx=pose['body_dx'],
                            body_dy=pose['body_dy'], head_tilt=pose['head_tilt'], head_dy=pose['head_dy'], gun_off=pose['gun_off'])
        crop = o[0:840, CROP_X0:CROP_X1]
        sm = cv2.resize(crop, (218, 420), interpolation=cv2.INTER_AREA)
        a = sm[..., 3]; rgb = sm[..., :3] / np.maximum(a[..., None], 1e-4)
        blur = cv2.GaussianBlur(rgb, (0, 0), 1.0); rgb = np.clip(rgb + 0.45 * (rgb - blur), 0, 255)
        rgb = rgb * np.array([0.97, 1.0, 1.045], np.float32)             # cold ambient light
        a_r = np.roll(a, -3, axis=1); rim = cv2.GaussianBlur(np.clip(a * (1 - a_r), 0, 1), (0, 0), 1.1)
        rgb = np.clip(rgb + rim[..., None] * np.array([255, 205, 140], np.float32) * 0.55, 0, 255)   # back-light from the low sun
        return rgb, a

    def paste_sprite(self, frame, rgb, a):
        m = (a > 0.35).astype(np.uint8)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        ring = cv2.dilate(m, k).astype(np.float32); ring = cv2.GaussianBlur(ring, (0, 0), 0.6)
        oa = np.maximum(a, ring * 0.95)
        orgb = np.where((a[..., None] > 0.5), rgb, np.array([16, 21, 16], np.float32))
        y0, x0 = SY, SX; h, w = a.shape
        roi = frame[y0:y0 + h, x0:x0 + w]
        roi[:] = roi * (1 - oa[..., None]) + orgb * oa[..., None]

    def render_frame(self, k):
        t = k / FPS; u = k / N
        pose = pose_at(t)
        bgi = self.L.background(u, t)
        frame = cv2.resize(bgi, (W, H), interpolation=cv2.INTER_NEAREST)
        frame = frame * (1 - self.shadow[..., None]) + np.array([20, 32, 52], np.float32) * self.shadow[..., None]
        self.draw_snow(frame, self.snow_far, t)
        rgb, a = self.sprite_rgba(pose)
        self.paste_sprite(frame, rgb, a)
        # foreground low fog (very light so feet stay readable)
        fr, fa = self.L.fog(self.L.fd, self.L.S['fd'], u, 244, 268, 0.20)
        fa = cv2.resize(fa, (W, H), interpolation=cv2.INTER_NEAREST); frame = frame * (1 - fa[..., None]) + np.array([232, 240, 246], np.float32) * fa[..., None]
        self.draw_snow(frame, self.snow_mid, t)
        # ---- effects
        add = np.zeros((H, W, 3), np.float32); solid = np.zeros((H, W, 3), np.uint8)
        for s in SHOTS:
            t0 = s / FPS
            if t < t0: continue
            p0, ang = self.muzzle_cache[s]
            tau = t - t0 + 0.025
            dist = 3800.0 * tau
            if dist < 1700:
                draw_tracer(add, p0 + np.array([math.cos(ang), math.sin(ang)], np.float32) * 10, ang, dist, 300.0)
        for s in SHOTS:
            if k == s or k == s + 1:
                p = self.map_point(M0, pose); ang = self.bore_angle(pose)
                p = p + np.array([math.cos(ang), math.sin(ang)], np.float32) * 6
                draw_flash(add, solid, p, ang, 1.0 if k == s else 0.6, self.rng_flash[s], 0 if k == s else 1)
                g = glow_disc((H, W), p, 300, (255, 150, 60), 0.10 if k == s else 0.04)
                if g: y0, y1, x0, x1, v = g; add[y0:y1, x0:x1] += v
        # smoke (soft, quantised for a pixel look)
        sa = np.zeros((H, W), np.float32)
        for sp in self.smoke_p:
            tau = t - sp.t0
            if tau < 0 or tau > sp.life: continue
            r = sp.r0 + sp.gr * tau
            pos = sp.p + np.array(sp.v, np.float32) * tau + np.array([6.0, -10.0], np.float32) * tau * tau
            al = sp.a0 * (1 - tau / sp.life) ** 1.3 * float(np.clip(0.35 + tau / 0.05, 0, 1))
            cv2.circle(sa, (int(pos[0]), int(pos[1])), int(r), al, -1, cv2.LINE_AA)
        if sa.max() > 0:
            sa = cv2.GaussianBlur(sa, (0, 0), 2.6)
            sq = alpha_quant(np.clip(sa * 1.7, 0, 0.9), 5)
            lo = np.roll(np.roll(sq, 3, 0), 3, 1)                      # lower-right rim = shadow side
            up = np.roll(np.roll(sq, -3, 0), -3, 1)                    # upper-left rim = lit side
            shadow = np.clip(sq - up, 0, 1); light = np.clip(sq - lo, 0, 1)
            col = np.array([150, 164, 186], np.float32)
            frame = frame * (1 - sq[..., None] * 0.82) + col * (sq[..., None] * 0.82)
            frame = frame * (1 - shadow[..., None] * 0.55) + np.array([92, 106, 130], np.float32) * (shadow[..., None] * 0.55)
            frame = frame * (1 - light[..., None] * 0.7) + np.array([236, 240, 246], np.float32) * (light[..., None] * 0.7)
        # casings
        for c in self.casing_p:
            tau = t - c.t0
            if tau < 0: continue
            idx = int(tau * 200)
            if idx >= len(c.traj): continue
            x, y, ang, landed = c.traj[idx]
            if tau - c.landed > 0.9 and c.landed < 5: alpha = max(0.0, 1 - (tau - c.landed - 0.9) / 0.5)
            else: alpha = 1.0
            if alpha <= 0: continue
            rect = ((float(x), float(y)), (12, 5), math.degrees(float(ang)))
            box = cv2.boxPoints(rect).astype(np.int32)
            layer = frame.copy()
            cv2.fillConvexPoly(layer, box, (214, 168, 78), cv2.LINE_AA)
            hl = cv2.boxPoints(((float(x), float(y) - 1), (9, 1.8), math.degrees(float(ang)))).astype(np.int32)
            cv2.fillConvexPoly(layer, hl, (255, 226, 140), cv2.LINE_AA)
            frame = frame * (1 - alpha) + layer * alpha if alpha < 1 else layer
        frame = np.clip(frame + add, 0, 255)
        frame = np.where(solid.sum(2, keepdims=True) > 0, solid.astype(np.float32), frame)
        self.draw_snow(frame, self.snow_near, t)
        frame = frame * self.vign
        return np.clip(frame, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='work/frames_main')
    ap.add_argument('--frames', default='all')
    ap.add_argument('--variant', default='mirrored', choices=['mirrored', 'original'])
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    R = Renderer(mirror_head=(a.variant == 'mirrored'))
    ks = range(N) if a.frames == 'all' else [int(x) for x in a.frames.split(',')]
    for k in ks:
        cv2.imwrite(f'{a.out}/f{k:03d}.png', cv2.cvtColor(R.render_frame(k), cv2.COLOR_RGB2BGR))
    print('done', len(list(ks)))
