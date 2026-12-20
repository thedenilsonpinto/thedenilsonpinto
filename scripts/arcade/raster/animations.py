"""The classic-arcade character animation library.

Every animation is a small looping animated WebP (a static PNG poster is written next to it).
The soldier is the uploaded character image, posed by puppet-style transforms of its layers
(see soldier.py). No new poses were generated; the leg march, lean, lift, squash, rifle raise
and scarf sway are all transforms of the original pixels. Combat is stylised, fictional and
non-graphic: grenades land in empty ground, 'hostile' targets are faceless glitch-drones that
dissolve into pixel shards. Nothing here is combat instruction.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .envs import ENVS
from .fx import (Art, Drift, Rain, Snow, Wind, add_glow, bar_chart, cloud_alpha, confetti, drone, explosion, flag, fog_alpha,
                 muzzle_flash, over, pixel_burst, smoke_puff, terminal, text_width_art)
from .pxlib import PX, hexc
from .soldier import Soldier
from .stage import Stage, fade_edges, over_art, smoothstep

WA, HA = 320, 104                       # art size -> 640 x 208 frames
REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "assets" / "characters" / "soldier-source.png"
_SOL: Soldier | None = None


def soldier() -> Soldier:
    global _SOL
    if _SOL is None:
        _SOL = Soldier(str(SRC))
    return _SOL


def sm(a, b, x):
    return float(smoothstep(a, b, x))


# --------------------------------------------------------------------- helpers
def make_stage(env_key, roll=0, scroll=0.0, sprite_h=0.68, **kw):
    env = ENVS[env_key](WA, HA, scroll=scroll > 0, **kw)
    return Stage(env, soldier(), roll=roll, scroll=scroll, sprite_h=sprite_h)


def clouds(stage, seed, coverage, lo, hi, shift, band=(0.0, 0.5), opacity=0.95):
    px = PX(stage.Wa, stage.Ha)
    A = cloud_alpha(px, seed, coverage, band)
    d = Drift(A, lo, hi, shift, opacity)
    lo_c, hi_c = hexc(lo), hexc(hi)

    def mid(t):
        a = d.at(t)
        shade = np.clip(a * 1.2, 0, 1)[..., None]
        return [(lo_c * (1 - shade) + hi_c * shade, a * opacity)]
    stage.mid = mid


def fog(stage, seed, color, shift, y0=0.55, density=0.55):
    px = PX(stage.Wa, stage.Ha)
    d = Drift(fog_alpha(px, seed, y0=y0, density=density), color, color, shift, 1.0)
    col = hexc(color)

    def mid(t):
        a = d.at(t)
        return [(np.ones((stage.Ha, stage.Wa, 3), np.float32) * col, a * 0.85)]
    stage.fog = mid


def march(t, steps, lift=90.0, rot=0.0, sy=1.0):
    """Alternating leg lift (puppet march). Returns (legs_l, legs_r, bob)."""
    s = np.sin(2 * np.pi * steps * t)
    l, r = max(0.0, s), max(0.0, -s)
    return (rot * l, lift * l, 1 - (1 - sy) * l), (rot * r, lift * r, 1 - (1 - sy) * r), abs(s)


def stride(t, steps, lift, rot, sy=0.93):
    """Running stride: opposite legs swing fore/aft and lift."""
    s = np.sin(2 * np.pi * steps * t)
    c = np.cos(2 * np.pi * steps * t)
    l = (rot * s, lift * max(0.0, c), 1 - (1 - sy) * max(0.0, c))
    r = (-rot * s, lift * max(0.0, -c), 1 - (1 - sy) * max(0.0, -c))
    return l, r, abs(c)


def gun_pose(k):
    """Raise-the-rifle blend (k 0..1) matching the original firing animation."""
    return dict(phi=20.0 * k, gun_off=(6.0 * k, 30.0 * k))


class Anim:
    def __init__(self, key, title, env, n, fps, note, build, poster=None, quality=70):
        self.key, self.title, self.env, self.n, self.fps, self.note, self.build = key, title, env, n, fps, note, build
        self.poster, self.quality = poster, quality


def run(anim: Anim, progress=None):
    """Render all frames of ``anim``. Returns list of uint8 (H, W, 3)."""
    frame_fn = anim.build()
    frames = []
    for i in range(anim.n):
        frames.append(frame_fn(i / anim.n, i))
    return frames


def _dust(art: Art, x, y, p, color="#C3B091", size=1.0):
    if 0 <= p <= 1:
        for j in range(3):
            art.disc(x - 6 * p * (j + 1) * size, y - 3 * p - j, (1.5 + 2.5 * p) * size, color)


# =============================================================================== 01 IDLE
def b_idle():
    st = make_stage("gulmarg", roll=0, sprite_h=0.72)
    clouds(st, 5, 0.50, "#E7B6A0", "#FFF1DE", 70, band=(0.0, 0.42))
    snow, wind = Snow(st.W, st.H, 36, 1, speeds=(1,), sway=4), Wind(st.W, st.H, 10, 4, (0.2, 0.7))
    X = st.W * 0.60

    def frame(t, i):
        f = st.back(t)
        g = 0.5 + 0.5 * np.sin(2 * np.pi * t)
        add_glow(f, st.W * 0.70, st.H * 0.62, st.H * 0.9, "#f6c07c", 0.10 + 0.05 * g)
        ph = 2 * np.pi * t
        sp = st.sprite(body_dy=11 * np.sin(ph), lean=0.8 * np.sin(ph), head_dy=5 * np.sin(ph - 0.6), head_tilt=1.2 * np.sin(ph + 0.4),
                       scarf=24, scarf_phase=ph * 2)
        st.place(f, X, sp)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        wind.draw(f, t, 0.30)
        snow.draw(f, t)
        return st.finish(f)
    return frame


# =============================================================================== 02 WALK
def b_walk():
    st = make_stage("pahalgam", scroll=1.0, sprite_h=0.70)
    clouds(st, 8, 0.45, "#A9B8C6", "#EEF2F4", 40, band=(0.0, 0.40), opacity=0.9)
    X = st.W * 0.42

    def frame(t, i):
        f = st.back(t)
        ll, lr, bob = march(t, 8, lift=95)
        sp = st.sprite(legs_l=ll, legs_r=lr, body_dy=-12 * bob, lean=1.5, scarf=26, scarf_phase=2 * np.pi * t * 4,
                       gun_off=(0, 6 * np.sin(2 * np.pi * 8 * t)))
        st.place(f, X, sp)
        art = Art(st.Wa, st.Ha)
        for k in range(8):                                    # dust puffs at each footfall
            for half in (0.0, 0.5):
                p = ((t * 8 - k - half + 8) % 8) / 0.8
                _dust(art, X / 2 - 4 + (6 if half else -2), st.ground / 2 - 1, p, "#B8AE92")
        over_art(f, art)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        return st.finish(f)
    return frame


# =============================================================================== 03 RUN
def b_run():
    st = make_stage("sonamarg", roll=40, scroll=2.0, sprite_h=0.70)
    clouds(st, 12, 0.5, "#B7C9D8", "#FFFFFF", 60, band=(0.0, 0.42))
    wind = Wind(st.W, st.H, 22, 9, (0.3, 0.9))
    trail = []
    X = st.W * 0.44

    def frame(t, i):
        f = st.back(t)
        ll, lr, bob = stride(t, 8, 120, 15)
        sp = st.sprite(legs_l=ll, legs_r=lr, body_dy=-18 * bob, lean=8, scarf=34, scarf_phase=2 * np.pi * t * 6, gun_off=(0, 10), phi=-2)
        st.place(f, X, sp)
        # motion trails: three ghost copies drifting back, fading
        for g, (dx, op) in enumerate([(-14, 0.18), (-28, 0.10)]):
            gs = st.sprite(legs_l=ll, legs_r=lr, body_dy=-18 * bob, lean=8)
            tmp = f.copy()
            st.place(tmp, X + dx, gs, shadow=False, opacity=1.0)
            f[:] = f * (1 - op) + tmp * op
        art = Art(st.Wa, st.Ha)
        for k in range(8):
            p = ((t * 8 - k + 8) % 8) / 0.9
            _dust(art, X / 2 - 3, st.ground / 2 - 1, p, "#D5CBA6", 1.2)
        over_art(f, art)
        wind.draw(f, t, 0.45)
        return st.finish(f)
    return frame


# =============================================================================== 05 GRENADE
def b_grenade():
    st = make_stage("rocky_pass", roll=60, sprite_h=0.70)
    clouds(st, 20, 0.28, "#C4D6E6", "#FFFFFF", 50, band=(0.0, 0.35), opacity=0.85)
    wind = Wind(st.W, st.H, 10, 6, (0.2, 0.6))
    X = st.W * 0.28
    tgt = (st.Wa * 0.78, st.ground / 2)

    def frame(t, i):
        f = st.back(t)
        wu = sm(0.18, 0.34, t) * (1 - sm(0.34, 0.40, t))        # wind-up (lean back)
        th = sm(0.34, 0.44, t) * (1 - sm(0.50, 0.70, t))        # follow-through (lean forward)
        lean = -9 * wu + 11 * th
        sp = st.sprite(lean=lean, body_dx=-12 * wu + 14 * th, head_tilt=-3 * wu + 3 * th, gun_off=(0, 30 * (wu + th)), body_dy=5 * np.sin(2 * np.pi * t))
        st.place(f, X, sp)
        art = Art(st.Wa, st.Ha)
        # grenade: parabolic arc, spinning pixel
        if 0.38 <= t < 0.62:
            u = (t - 0.38) / 0.24
            sx, sy = X / 2 + 14, st.ground / 2 - 50
            x = sx + (tgt[0] - sx) * u
            y = sy + (tgt[1] - sy) * u - 34 * np.sin(np.pi * u)
            c = ["#4B5320", "#6B7430"][int(u * 12) % 2]
            art.rect(x - 2, y - 2, x + 2, y + 2, c)
            art.px(x, y - 3, "#C3B091")
        # empty-area explosion + smoke
        ex = (t - 0.62) / 0.30
        if 0 <= ex <= 1:
            explosion(art, tgt[0], tgt[1], ex, 1.0)
        art.text("TRAINING RANGE", 5, 4, "#C3B091", 1, shadow="#101510")
        over_art(f, art)
        if 0.62 <= t < 0.66:
            f[:] = f * 0.9 + 255 * 0.1                         # one soft flash frame at most, not a strobe
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        wind.draw(f, t, 0.3)
        return fade_edges(st.finish(f).astype(np.float32), i, 60, 3).astype(np.uint8)
    return frame


# =============================================================================== 06 JUMP
def b_jump():
    st = make_stage("snow_road", roll=0, scroll=1.0, sprite_h=0.70)
    snow = Snow(st.W, st.H, 90, 3, speeds=(1, 2), sway=5)
    X = st.W * 0.40
    xs_art = X / 2

    def frame(t, i):
        f = st.back(t)
        # jump window
        u = np.clip((t - 0.44) / 0.24, 0, 1) if 0.44 <= t <= 0.68 else -1
        air = 0.0
        ll, lr, bob = stride(t, 8, 110, 12)
        kw = {}
        squash = 1.0
        if u >= 0:
            air = 52 * np.sin(np.pi * u)
            tuck = np.sin(np.pi * u)
            ll, lr = (-6 * tuck, 170 * tuck, 1 - 0.14 * tuck), (10 * tuck, 210 * tuck, 1 - 0.18 * tuck)
            kw = dict(lean=-3 + 6 * u)
            bob = 0
        elif 0.68 < t < 0.76:
            squash = 1 - 0.07 * np.sin(np.pi * (t - 0.68) / 0.08)
        sp = st.sprite(legs_l=ll, legs_r=lr, body_dy=(-16 * bob if u < 0 else 0), lean=kw.get("lean", 6), squash=squash, scarf=30, scarf_phase=2 * np.pi * t * 5, gun_off=(0, 8))
        st.place(f, X, sp, dy=-air, air=air)
        art = Art(st.Wa, st.Ha)
        # obstacle: sandbag-and-timber barrier scrolling with the road
        ox = (st.Wa * 0.95 - st.Wa * t) % st.Wa
        gy = st.env.ground_y
        for dx in (-st.Wa, 0, st.Wa):
            bx = ox + dx
            art.rect(bx - 9, gy - 13, bx + 9, gy - 8, "#8B7355")
            art.rect(bx - 9, gy - 8, bx + 9, gy - 3, "#6E5A42")
            art.rect(bx - 10, gy - 13, bx - 8, gy, "#C3B091")
            art.rect(bx + 8, gy - 13, bx + 10, gy, "#C3B091")
            for k in range(4):
                art.rect(bx - 9 + k * 5, gy - 3, bx - 5 + k * 5, gy, ["#4B5320", "#6B7430"][k % 2])
        # landing dust
        _dust(art, xs_art - 2, st.ground / 2 - 1, (t - 0.68) / 0.12, "#F1F5F9", 1.3)
        _dust(art, xs_art - 2, st.ground / 2 - 1, ((t * 8) % 1) / 0.9 if u < 0 else 2, "#F1F5F9", 1.0)
        over_art(f, art)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        snow.draw(f, t)
        return st.finish(f)
    return frame


# =============================================================================== 07 CROUCH
def b_crouch():
    st = make_stage("winter_camp", roll=30, sprite_h=0.70)
    snow = Snow(st.W, st.H, 70, 4, speeds=(1, 2), sway=5)
    X = st.W * 0.30
    fx_, fy_ = st.env.extras["fire"]

    def frame(t, i):
        f = st.back(t)
        down = sm(0.22, 0.40, t) * (1 - sm(0.72, 0.88, t))
        ph = 2 * np.pi * t
        sp = st.sprite(squash=1 - 0.20 * down, lean=9 * down + 0.5 * np.sin(ph), head_dy=8 * down, head_tilt=-6 * down * np.sin(ph * 2) + 1.2 * np.sin(ph),
                       gun_off=(0, 30 * down), body_dy=7 * np.sin(ph) * (1 - down), scarf=18, scarf_phase=ph * 2)
        st.place(f, X, sp)
        art = Art(st.Wa, st.Ha)
        gy = st.env.ground_y
        # sandbag wall in front of the soldier (cover)
        for row in range(2):
            for k in range(11):
                bx = st.Wa * 0.17 + k * 8 + (4 if row else 0)
                art.rect(bx, gy - 8 - row * 5 + 2, bx + 8, gy - 3 - row * 5 + 2, ["#8B7355", "#9C8B6B", "#7A6446"][(k + row) % 3])
                art.rect(bx, gy - 8 - row * 5 + 2, bx + 8, gy - 7 - row * 5 + 2, "#C3B091")
        cover = art
        # campfire flicker
        fl = 3 + 2 * np.sin(2 * np.pi * 4 * t) + np.sin(2 * np.pi * 7 * t + 1)
        over_art(f, cover)
        add_glow(f, fx_ * 2, fy_ * 2, st.H * (0.35 + 0.03 * fl), "#e8a33d", 0.30 + 0.05 * fl)
        art2 = Art(st.Wa, st.Ha)
        art2.poly([(fx_ - 3, fy_ + 4), (fx_, fy_ - fl), (fx_ + 3, fy_ + 4)], "#E8A33D")
        art2.poly([(fx_ - 1.5, fy_ + 4), (fx_, fy_ - fl * 0.5), (fx_ + 1.5, fy_ + 4)], "#FAD99A")
        over_art(f, art2)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        snow.draw(f, t)
        return st.finish(f)
    return frame


# =============================================================================== 08 MISSION CHALLENGE
def b_mission():
    st = make_stage("pine_fog", roll=90, sprite_h=0.70)
    fog(st, 31, "#D7DDD0", 50, y0=0.5, density=0.5)
    X = st.W * 0.26
    drones = [(0.62, 0.30, 0.46), (0.74, 0.42, 0.54), (0.86, 0.26, 0.62)]      # (x, y, time defeated)

    def frame(t, i):
        f = st.back(t)
        k = sm(0.18, 0.30, t) * (1 - sm(0.66, 0.78, t))
        ph = 2 * np.pi * t
        fire = [(0.36, 0.40), (0.44, 0.48), (0.52, 0.56)]            # bursts that match each drone
        in_burst = any(a <= t < b for a, b in fire) and k > 0.9
        kick = 3.0 if in_burst and (int(t * 60) % 2) else 0.0
        G = st.sol.gun_matrix(20.0 * k, 12.0 if in_burst else 0.0, kick, (6.0 * k, 30.0 * k))
        sp = st.sprite(phi=20.0 * k, gun_off=(6.0 * k, 30.0 * k), recoil=(12.0 if in_burst and (int(t * 60) % 2) else 0.0), kick=kick,
                       body_dy=6 * np.sin(ph) * (1 - k))
        st.place(f, X, sp)
        art = Art(st.Wa, st.Ha)
        for di, (dx, dy, td) in enumerate(drones):
            enter = sm(0.05 + 0.04 * di, 0.22 + 0.04 * di, t)
            x = st.Wa * (1.15 - (1.15 - dx) * enter)
            bob = 2.2 * np.sin(ph * 2 + di)
            if t < td:
                drone(art, x - 10, st.Ha * dy + bob)
            elif t < td + 0.07:
                pixel_burst(art, x, st.Ha * dy + 6 + bob, (t - td) / 0.07, di)
        # tracers (short, stylised, aimed at empty drones' positions)
        mx, my = st.muzzle_xy(X, G)
        for a, b in fire:
            if a <= t < b and (int(t * 60) % 2 == 0):
                di = fire.index((a, b))
                tx, ty = st.Wa * drones[di][0], st.Ha * drones[di][1] + 6
                u = ((t - a) / (b - a)) * 4 % 1
                x0, y0 = mx / 2 + (tx - mx / 2) * max(u - 0.2, 0), my / 2 + (ty - my / 2) * max(u - 0.2, 0)
                x1, y1 = mx / 2 + (tx - mx / 2) * u, my / 2 + (ty - my / 2) * u
                art.line((x0, y0), (x1, y1), "#F6D27A", 1)
                muzzle_flash(art, mx / 2 + 2, my / 2, -0.15, 0.7)
        if 0.76 <= t < 0.98:
            u = (t - 0.76) / 0.22
            msg = "MISSION COMPLETE"
            w = text_width_art(msg, 2)
            if (int(t * 24) % 6) < 5 or u < 0.2:
                art.rect(st.Wa / 2 - w / 2 - 6, 30, st.Wa / 2 + w / 2 + 6, 56, "#101510")
                art.rect(st.Wa / 2 - w / 2 - 6, 30, st.Wa / 2 + w / 2 + 6, 31, "#B5A46C")
                art.rect(st.Wa / 2 - w / 2 - 6, 55, st.Wa / 2 + w / 2 + 6, 56, "#B5A46C")
                art.text(msg, st.Wa / 2 - w / 2, 37, "#F1F5F9", 2, shadow="#4B5320")
        over_art(f, art)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        return fade_edges(st.finish(f).astype(np.float32), i, 60, 3).astype(np.uint8)
    return frame


# =============================================================================== 09 TECHNOLOGY
def b_tech():
    st = make_stage("dal_lake", roll=0, sprite_h=0.70)
    X0, X1 = st.W * 0.10, st.W * 0.40
    TX = st.Wa * 0.57
    star_rng = np.random.default_rng(3)
    stars = star_rng.uniform(0, 1, (30, 3))
    projects = ["FLASHDROP", "RESUME ANALYZER", "CYBER DETECTIVE", "INTERVIEW GUIDE"]

    def frame(t, i):
        f = st.back(t)
        # twinkle
        for sx, sy, sp_ in stars:
            if (np.sin(2 * np.pi * (t * 2 + sp_)) > 0.2):
                f[int(sy * st.H * 0.4):int(sy * st.H * 0.4) + 2, int(sx * st.W):int(sx * st.W) + 2] = 255
        walk = sm(0.04, 0.30, t)
        X = X0 + (X1 - X0) * walk
        moving = 0.04 < t < 0.30
        ll, lr, bob = march(t, 6, 95) if moving else ((0, 0, 1), (0, 0, 1), 0)
        ph = 2 * np.pi * t
        sp = st.sprite(legs_l=ll, legs_r=lr, body_dy=-10 * bob + (0 if moving else 7 * np.sin(ph * 2)), lean=1 + (3 if not moving else 0) * sm(0.3, 0.4, t),
                       head_tilt=-4 * sm(0.3, 0.4, t), scarf=18, scarf_phase=ph * 3)
        st.place(f, X, sp)
        art = Art(st.Wa, st.Ha)
        lines = []
        ty = st.Ha * 0.34
        if t < 0.34:
            lines = [("> AWAITING INPUT", "#9CAA55")]
        elif t < 0.50:
            n_ = int((t - 0.34) / 0.16 * 5) + 1
            lines = [(s_, "#C3B091") for s_ in ["> BOOT AI-CORE", "> LOAD DATASETS", "> INIT MODELS", "> LINK GITHUB", "> READY"][:n_]]
        elif t < 0.66:
            lines = [("> PROCESSING DATA", "#F1F5F9")]
        else:
            n_ = min(4, int((t - 0.66) / 0.26 * 4) + 1)
            lines = [(">" + p, "#B5A46C") for p in projects[:n_]]
        lines = [(s_[:16], c) for s_, c in lines]
        terminal(art, TX, ty, 104, 46, lines, t)
        if 0.50 <= t < 0.66:
            bar_chart(art, TX + 4, ty + 22, 96, 16, t * 3, 10)
            prog = (t - 0.5) / 0.16
            art.rect(TX + 4, ty + 40, TX + 4 + 96 * prog, ty + 42, "#B5A46C")
        if (int(t * 30) % 2) == 0 and t > 0.34:
            art.rect(TX + 5, ty + 36, TX + 8, ty + 38, "#F1F5F9")
        over_art(f, art)
        add_glow(f, (TX + 52) * 2, (ty + 22) * 2, st.H * 0.5, "#8fb4c9", 0.16)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        return fade_edges(st.finish(f).astype(np.float32), i, 80, 3).astype(np.uint8)
    return frame


# =============================================================================== 10 SALUTE
def b_salute():
    st = make_stage("gulmarg", roll=210, sprite_h=0.70)
    clouds(st, 44, 0.45, "#E7B6A0", "#FFF1DE", 60, band=(0.0, 0.40))
    X = st.W * 0.40
    snow = Snow(st.W, st.H, 30, 6, speeds=(1,), sway=4)

    def frame(t, i):
        f = st.back(t)
        a = sm(0.12, 0.30, t) * (1 - sm(0.76, 0.92, t))
        ph = 2 * np.pi * t
        sp = st.sprite(phi=100 * a, gun_off=(-260 * a, 200 * a), rskin_alpha=1.0, head_tilt=-3 * a, head_dy=-4 * a,
                       body_dy=7 * np.sin(ph) * (1 - a), scarf=22, scarf_phase=ph * 2)
        st.place(f, X, sp)
        art = Art(st.Wa, st.Ha)
        fx_ = st.Wa * 0.68
        flag(art, fx_, 14, 38, 24, t)
        art.rect(fx_ - 2, 14, fx_, st.env.ground_y, "#C3B091")
        over_art(f, art)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        snow.draw(f, t, 0.9)
        return st.finish(f)
    return frame


# =============================================================================== 11 MISSION COMPLETE
def b_complete():
    st = make_stage("sonamarg", roll=150, sprite_h=0.70)
    clouds(st, 51, 0.40, "#B7C9D8", "#FFFFFF", 60, band=(0.0, 0.40))
    X = st.W * 0.80

    def frame(t, i):
        f = st.back(t)
        a = sm(0.10, 0.28, t) * (1 - sm(0.80, 0.94, t))
        ph = 2 * np.pi * t
        sp = st.sprite(phi=95 * a, gun_off=(-250 * a, 190 * a), rskin_alpha=1.0, body_dy=9 * np.sin(ph) * (1 - 0.5 * a) - 12 * a * abs(np.sin(ph * 2)),
                       head_tilt=2 * np.sin(ph), scarf=26, scarf_phase=ph * 2)
        st.place(f, X, sp)
        art = Art(st.Wa, st.Ha)
        msg = "MISSION COMPLETE"
        w = text_width_art(msg, 2)
        cx = 14
        show = int(np.clip((t - 0.12) / 0.20 * len(msg), 0, len(msg))) if t < 0.85 else int(len(msg) * (1 - (t - 0.85) / 0.12))
        shown = msg[:max(show, 0)]
        for ci, ch in enumerate(shown):
            art.text(ch, cx + ci * 12, 22 + int(1.5 * np.sin(2 * np.pi * (t * 2 - ci / 16))), "#F1F5F9", 2, shadow="#4B5320")
        if show > 0:
            art.rect(cx - 2, 18, cx + w + 2, 19, "#B5A46C")
            art.rect(cx - 2, 40, cx + w + 2, 41, "#B5A46C")
        confetti(art, t, 38, 5)
        over_art(f, art)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        return st.finish(f)
    return frame


# =============================================================================== 12 FINAL SUNSET
def b_sunset():
    st = make_stage("kashmir_valley", roll=0, sprite_h=0.70)
    clouds(st, 61, 0.55, "#C98E80", "#FFD9A0", 90, band=(0.02, 0.50), opacity=0.9)
    X = st.W * 0.32
    wind = Wind(st.W, st.H, 8, 12, (0.3, 0.7), color="#FFE6B8")

    def frame(t, i):
        f = st.back(t)
        g = 0.5 + 0.5 * np.sin(2 * np.pi * t)
        add_glow(f, st.W * 0.45, st.H * 0.66, st.H * 1.1, "#f6c07c", 0.16 + 0.05 * g)
        ph = 2 * np.pi * t
        sp = st.sprite(body_dy=10 * np.sin(ph), lean=0.6 * np.sin(ph), head_tilt=-2 + 1.0 * np.sin(ph + 0.5), head_dy=4 * np.sin(ph - 0.6),
                       scarf=28, scarf_phase=ph * 2)
        st.place(f, X, sp)
        art = Art(st.Wa, st.Ha)
        fxp = st.env.extras["flag"]
        flag(art, fxp[0], fxp[1], 30, 19, t, pole=False)
        for b in range(3):                                      # distant birds, one loop across the sky
            bx = (st.Wa * (b * 0.33) + st.Wa * t) % st.Wa
            by = 16 + b * 7 + 2 * np.sin(2 * np.pi * (t * 3 + b))
            wing = 1 if int(t * 24 + b) % 2 else 0
            art.px(bx, by, "#2B3646")
            art.px(bx - 1, by - wing, "#2B3646")
            art.px(bx + 1, by - wing, "#2B3646")
        over_art(f, art)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        wind.draw(f, t, 0.3)
        return st.finish(f)
    return frame


# =============================================================================== 13 NIGHT WATCH (extra)
def b_watch():
    st = make_stage("dal_lake", roll=170, sprite_h=0.70)
    X = st.W * 0.62
    rng = np.random.default_rng(8)
    stars = rng.uniform(0, 1, (40, 3))

    def frame(t, i):
        f = st.back(t)
        for sx, sy, sp_ in stars:
            if np.sin(2 * np.pi * (t * 3 + sp_)) > 0.35:
                f[int(sy * st.H * 0.4):int(sy * st.H * 0.4) + 2, int(sx * st.W):int(sx * st.W) + 2] = 255
        ph = 2 * np.pi * t
        sp = st.sprite(body_dy=9 * np.sin(ph), head_tilt=-6 * np.sin(ph) , head_dy=3 * np.sin(ph - .6), scarf=16, scarf_phase=ph * 2)
        st.place(f, X, sp)
        fr = st.front(t)
        if fr:
            over(f, fr[0], fr[1])
        return st.finish(f)
    return frame


LIBRARY = [
    Anim("01-idle", "Idle", "gulmarg", 60, 15, "Breathing, scarf sway, wind streaks, drifting dawn clouds (Gulmarg)", b_idle, poster=0.2),
    Anim("02-walking", "Walking", "pahalgam", 60, 10, "March-step cycle over scrolling Pahalgam river valley, dust puffs", b_walk, poster=0.3),
    Anim("03-running", "Running", "sonamarg", 60, 15, "Forward-lean stride, ghost motion trails, wind (Sonamarg meadow)", b_run, poster=0.3),
    Anim("05-grenade", "Grenade action", "rocky_pass", 60, 12, "Stylised toss into an empty training area; retro explosion sprite, smoke and dust", b_grenade, poster=0.74),
    Anim("06-jumping", "Jumping", "snow_road", 60, 15, "Leaps a roadside barrier on a snowy mountain road, landing dust", b_jump, poster=0.56),
    Anim("07-crouching", "Crouching", "winter_camp", 60, 15, "Crouches behind sandbag cover at a winter expedition camp, then stands", b_crouch, poster=0.52),
    Anim("08-mission-challenge", "Mission challenge", "pine_fog", 60, 10, "Fictional faceless glitch-drones dissolve into pixel shards; MISSION COMPLETE", b_mission, poster=0.42),
    Anim("09-technology", "Technology interaction", "dal_lake", 80, 10, "Walks up to a Dal Lake terminal: boot, AI data processing, project reveal", b_tech, poster=0.82),
    Anim("10-salute", "Salute (present arms)", "gulmarg", 60, 12, "Rifle salute beside the waving national flag, Himalayan dawn", b_salute, poster=0.52),
    Anim("11-mission-complete", "Mission complete", "sonamarg", 60, 12, "Victory pose, MISSION COMPLETE lettering, subtle confetti", b_complete, poster=0.5),
    Anim("12-final-sunset", "Final sunset", "kashmir_valley", 60, 10, "Overlooking the valley at sunset: moving clouds, flag, birds", b_sunset, poster=0.3),
    Anim("13-night-watch", "Night watch (extra)", "dal_lake", 60, 10, "Night on Dal Lake: twinkling stars, breathing idle", b_watch, poster=0.2),
]
