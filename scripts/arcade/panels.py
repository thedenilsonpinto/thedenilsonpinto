"""Animated SVG panels: hero, level banners, transitions, weather overlays.

Banners embed a pixel-art environment (PNG, base64) and the posed soldier sprite, then add
animation in SVG itself (CSS keyframes, no scripts): drifting clouds, snowfall, rain, fog,
twinkling stars, fire flicker, a waving flag, sprite breathing and a typed title reveal.
"""
from __future__ import annotations

import io
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

from . import palette as P
from .pixfont import text_width
from .raster.envs import ENVS
from .raster.fx import cloud_alpha, fog_alpha
from .raster.pxlib import PX, hexc
from .raster.soldier import Soldier
from .raster.stage import TINTS
from .raster.animations import soldier, SRC  # noqa: F401  (shared soldier instance)
from .svgkit import Doc, panel, sprite

BW, BH = 1000, 260          # level banner size
HH = 440                    # hero height
KEY_ART_W = 500


# ====================================================================== raster helpers
def png(img: Image.Image, colors: int | None = None) -> bytes:
    if colors:
        img = img.quantize(colors=colors, method=Image.Quantize.FASTOCTREE if img.mode == "RGBA" else Image.Quantize.MEDIANCUT,
                           dither=Image.Dither.NONE)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


@lru_cache(maxsize=None)
def env_png(key: str, h_art: int, colors: int = 80) -> bytes:
    env = ENVS[key](KEY_ART_W, h_art)
    flat = env.flat(front=True)
    big = cv2.resize(flat, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    return png(Image.fromarray(big), colors)


@lru_cache(maxsize=None)
def env_meta(key: str, h_art: int):
    return ENVS[key](KEY_ART_W, h_art)


POSES = {
    "idle": dict(scarf=18),
    "aim": dict(phi=20.0, gun_off=(6.0, 30.0)),
    "march": dict(legs_l=(0, 100, 0.95), legs_r=(0, 0, 1.0), lean=1.0, body_dy=-6, scarf=22),
    "run": dict(legs_l=(15, 120, 0.93), legs_r=(-15, 0, 1.0), lean=8, body_dy=-10, scarf=30, gun_off=(0, 10)),
    "present": dict(phi=100.0, gun_off=(-260.0, 200.0), rskin_alpha=1.0, head_tilt=-3, scarf=20),
    "victory": dict(phi=95.0, gun_off=(-250.0, 190.0), rskin_alpha=1.0, body_dy=-8, scarf=26),
    "crouch": dict(squash=0.80, lean=9, gun_off=(0, 30), head_dy=8),
}


@lru_cache(maxsize=None)
def sprite_rgba(pose: str, height: int, env_key: str | None = None, outline: bool = True) -> np.ndarray:
    """Posed soldier as straight-alpha RGBA, ``height`` px tall (boots to hair), tinted for the environment."""
    sol = soldier()
    s = height / 1284.0
    rgba = sol.to_rgba(sol.pose(**POSES[pose]), s).astype(np.float32)
    x0, y0, x1, y1 = Soldier.crop_bbox(rgba.astype(np.uint8), 3)
    rgba = rgba[y0:y1, x0:x1]
    if env_key:
        mult, k = TINTS.get(env_key, ((1, 1, 1), 0.0))
        rgba[..., :3] = rgba[..., :3] * (1 - k) + rgba[..., :3] * np.array(mult, np.float32) * k
    a = rgba[..., 3] / 255.0
    if outline:
        ol = cv2.dilate((a > 0.15).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
        out = np.zeros_like(rgba)
        out[..., :3] = np.array([16, 21, 16], np.float32)
        out[..., 3] = ol * 255 * 0.9
        # sprite over outline
        a3 = a[..., None]
        rgb = out[..., :3] * (1 - a3) + rgba[..., :3] * a3
        al = np.maximum(out[..., 3], rgba[..., 3])
        rgba = np.dstack([rgb, al])
    return np.clip(rgba, 0, 255).astype(np.uint8)


@lru_cache(maxsize=None)
def sprite_png(pose: str, height: int, env_key: str | None = None) -> tuple[bytes, int, int]:
    arr = sprite_rgba(pose, height, env_key)
    h, w = arr.shape[:2]
    return png(Image.fromarray(arr), 128), w, h


@lru_cache(maxsize=None)
def cloud_png(key: str, h_art: int, seed: int, lo: str, hi: str, coverage=0.5, band=(0.0, 0.45)) -> bytes:
    px = PX(KEY_ART_W, h_art)
    a = cloud_alpha(px, seed, coverage, band)
    lo_c, hi_c = hexc(lo), hexc(hi)
    sh = np.clip(a * 1.2, 0, 1)[..., None]
    rgb = lo_c * (1 - sh) + hi_c * sh
    rgba = np.dstack([rgb, a * 235]).astype(np.uint8)
    rgba = cv2.resize(rgba, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    return png(Image.fromarray(rgba), 8)


@lru_cache(maxsize=None)
def fog_png(h_art: int, seed: int, color: str, y0=0.5) -> bytes:
    px = PX(KEY_ART_W, h_art)
    a = fog_alpha(px, seed, y0=y0, density=0.7)
    rgba = np.dstack([np.ones((h_art, KEY_ART_W, 3), np.float32) * hexc(color), a * 215]).astype(np.uint8)
    rgba = cv2.resize(rgba, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    return png(Image.fromarray(rgba), 8)


# ====================================================================== weather (SVG)
def add_drift(d: Doc, data: bytes, h: int, name: str, secs: int, opacity: float = 1.0, y: int = 0, dir: int = -1) -> None:
    """A periodic RGBA layer (period = 1000) drifting sideways; seamless because it is drawn twice."""
    iid = d.uid("dl")
    d.keyframes(f"dr{name}", "from{transform:translateX(0)}to{transform:translateX(%dpx)}" % (dir * 1000))
    d.css(f".dr{name}{{animation:dr{name} {secs}s linear infinite}}")
    img = d.image(data, 0, y, 1000, h, extra=f'id="{iid}"')
    d.defs(img)
    d.add(f'<g opacity="{opacity}"><g class="dr{name}"><use href="#{iid}" x="0"/><use href="#{iid}" x="1000"/></g></g>')


def snow_layers(d: Doc, H: int, w: int = BW, density: int = 1, speed: float = 1.0, seed: int = 4) -> None:
    """Two parallax snowfall layers from tiled patterns (seamless: translate by exactly one tile)."""
    r = np.random.default_rng(seed)
    for li, (tw, th, n, size, secs, op) in enumerate([(70, 220, 10 * density, 2, 11 / speed, 0.95), (50, 160, 8 * density, 3, 7 / speed, 0.9)]):
        flakes = "".join(f'<rect x="{int(r.uniform(0, tw))}" y="{int(r.uniform(0, th))}" width="{size}" height="{size}" fill="{P.SNOW}"/>' for _ in range(n))
        pid = d.uid("sn")
        d.defs(f'<pattern id="{pid}" width="{tw}" height="{th}" patternUnits="userSpaceOnUse">{flakes}</pattern>')
        d.keyframes(f"sn{li}", "from{transform:translate(0,0)}to{transform:translate(%dpx,%dpx)}" % (-tw, th))
        d.css(f".sn{li}{{animation:sn{li} {secs:.1f}s linear infinite}}")
        d.add(f'<g opacity="{op}"><rect class="sn{li}" x="{tw}" y="{-th}" width="{w + tw}" height="{H + th}" fill="url(#{pid})"/></g>')


def rain_layers(d: Doc, H: int, w: int = BW, seed: int = 9) -> None:
    r = np.random.default_rng(seed)
    tw, th = 80, 120
    drops = "".join(f'<path d="M{int(r.uniform(0, tw))} {int(r.uniform(0, th))}l-4 12" stroke="#C8D6E2" stroke-width="1.5"/>' for _ in range(12))
    pid = d.uid("rn")
    d.defs(f'<pattern id="{pid}" width="{tw}" height="{th}" patternUnits="userSpaceOnUse">{drops}</pattern>')
    d.keyframes("rn", "from{transform:translate(0,0)}to{transform:translate(%dpx,%dpx)}" % (-tw, th))
    d.css(".rn{animation:rn .8s linear infinite}")
    d.add(f'<g opacity=".5"><rect class="rn" x="{tw}" y="{-th}" width="{w + tw}" height="{H + th}" fill="url(#{pid})"/></g>')


def stars(d: Doc, n: int, ymax: int, seed: int = 2) -> None:
    r = np.random.default_rng(seed)
    d.keyframes("tw", "0%,100%{opacity:.15}50%{opacity:1}")
    for i in range(n):
        d.add(f'<rect x="{int(r.uniform(4, BW - 4))}" y="{int(r.uniform(4, ymax))}" width="2" height="2" fill="{P.SNOW}" '
              f'style="animation:tw {r.uniform(1.6, 4):.1f}s ease-in-out {r.uniform(0, 3):.1f}s infinite"/>')


def flag_svg(x: int, y: int, w: int = 60, h: int = 40, slices: int = 15) -> str:
    """Waving tricolour: vertical slices that bob in sequence (CSS), navy chakra."""
    sw = w / slices
    t = h / 3
    out = []
    for i in range(slices):
        out.append(f'<g class="fw" style="animation-delay:-{i * 0.09:.2f}s">'
                   f'<rect x="{x + i * sw:.1f}" y="{y}" width="{sw + .6:.1f}" height="{t:.1f}" fill="{P.SAFFRON}"/>'
                   f'<rect x="{x + i * sw:.1f}" y="{y + t:.1f}" width="{sw + .6:.1f}" height="{t:.1f}" fill="#FFFFFF"/>'
                   f'<rect x="{x + i * sw:.1f}" y="{y + 2 * t:.1f}" width="{sw + .6:.1f}" height="{t:.1f}" fill="{P.FLAG_GREEN}"/></g>')
    cx, cy = x + w / 2, y + h / 2
    chakra = f'<circle cx="{cx}" cy="{cy}" r="{t * 0.36:.1f}" fill="none" stroke="{P.FLAG_BLUE}" stroke-width="1.6"/><circle cx="{cx}" cy="{cy}" r="1.3" fill="{P.FLAG_BLUE}"/>'
    return "".join(out) + f'<g class="fw" style="animation-delay:-{slices * 0.045:.2f}s">{chakra}</g>'


def flag_css(d: Doc) -> None:
    d.keyframes("fw", "0%,100%{transform:translateY(-1.6px)}50%{transform:translateY(1.6px)}")
    d.css(".fw{animation:fw 1.3s ease-in-out infinite}")


# ====================================================================== common furniture
def level_pips(cur: int, total: int, x: int, y: int) -> str:
    out = []
    for i in range(1, total + 1):
        col = P.GOLD if i == cur else (P.OLIVE if i < cur else P.BLUE_XDK)
        out.append(f'<rect x="{x + (i - 1) * 14}" y="{y}" width="10" height="10" fill="{col}"/>')
        if i == cur:
            out.append(f'<rect x="{x + (i - 1) * 14 - 2}" y="{y - 2}" width="14" height="14" fill="none" stroke="{P.SNOW}" stroke-width="1"/>')
    return "".join(out)


def frame(w: int, h: int, d: Doc) -> str:
    """Thin khaki pixel frame with corner notches drawn over the artwork."""
    c = P.KHAKI
    return (f'<path d="M0 0h{w}v{h}h-{w}z M3 3v{h - 6}h{w - 6}v-{h - 6}z" fill="{P.BLACK}" fill-rule="evenodd"/>'
            f'<rect x="3" y="3" width="{w - 6}" height="{h - 6}" fill="none" stroke="{c}" stroke-width="2"/>'
            f'<rect x="8" y="8" width="{w - 16}" height="{h - 16}" fill="none" stroke="{c}" stroke-opacity=".28" stroke-width="1"/>'
            + "".join(f'<rect x="{x}" y="{y}" width="4" height="4" fill="{P.GOLD}"/>' for x, y in ((6, 6), (w - 10, 6), (6, h - 10), (w - 10, h - 10))))


def sprite_el(d: Doc, pose: str, env_key: str, height: int, cx: float, foot_y: float, bob: bool = True, flip: bool = False) -> str:
    data, w, h = sprite_png(pose, height, env_key)
    x = cx - w * 0.46
    y = foot_y - h + 2
    d.keyframes("brth", "from{transform:scaleY(1)}to{transform:scaleY(1.014)}")
    d.css(".brth{animation:brth 3.2s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:50% 100%}")
    shadow = f'<ellipse cx="{cx:.0f}" cy="{foot_y:.0f}" rx="{height * 0.17:.0f}" ry="{max(3, height * 0.025):.0f}" fill="{P.BLACK}" opacity=".35"/>'
    return shadow + d.image(data, x, y, w, h, extra=('class="brth"' if bob else ""))


from .pixsoldier import pixel_soldier_icon, soldier_icon_css  # noqa: E402,F401  (stdlib-only module, shared with the stats panels)


def mountain_strip(w: int, h: int, seed: int, col_a: str, col_b: str) -> str:
    r = np.random.default_rng(seed)
    pts = [(0, h)]
    x = 0
    while x < w + 30:
        pts.append((x, h - r.uniform(0.25, 0.9) * h))
        x += r.uniform(18, 46)
    pts.append((w, h))
    pa = "M" + "L".join(f"{int(a)} {int(b)}" for a, b in pts) + "z"
    pts2 = [(0, h)]
    x = 8
    while x < w + 30:
        pts2.append((x, h - r.uniform(0.15, 0.55) * h))
        x += r.uniform(14, 32)
    pts2.append((w, h))
    pb = "M" + "L".join(f"{int(a)} {int(b)}" for a, b in pts2) + "z"
    return f'<path d="{pa}" fill="{col_b}"/><path d="{pb}" fill="{col_a}"/>'


# ====================================================================== level banner
LEVELS = {
    2: dict(title="KNOW YOUR ENGINEER", sub="ABOUT ME  ·  FROM MY RESUME", env="pahalgam", pose="idle", wx=0.80, weather="rain", clouds=("#A9B8C6", "#EEF2F4", 8)),
    3: dict(title="OPERATION FLASHDROP", sub="FEATURED FINAL-YEAR PROJECT", env="sonamarg", pose="run", wx=0.80, weather="clouds", clouds=("#B7C9D8", "#FFFFFF", 12)),
    4: dict(title="TECHNOLOGY COMMAND CENTRE", sub="PROJECT PORTFOLIO  ·  MISSION SELECT", env="winter_camp", pose="idle", wx=0.80, weather="snow+fire", clouds=None),
    5: dict(title="ENGINEERING TRAINING BASE", sub="TECHNICAL SKILLS  ·  FROM MY RESUME", env="rocky_pass", pose="march", wx=0.80, weather="wind", clouds=("#C4D6E6", "#FFFFFF", 20)),
    6: dict(title="MISSION EXPERIENCE", sub="INTERNSHIP TIMELINE  ·  2026", env="snow_road", pose="march", wx=0.80, weather="snow", clouds=None),
    7: dict(title="KNOWLEDGE AND DISCIPLINE", sub="EDUCATION  ·  CERTIFICATIONS", env="pine_fog", pose="present", wx=0.80, weather="fog", clouds=None),
    8: dict(title="DIGITAL OPERATIONS CENTRE", sub="LIVE GITHUB STATISTICS", env="dal_lake", pose="idle", wx=0.80, weather="stars", clouds=None),
    9: dict(title="THE FINAL FRONTIER", sub="CONTACT  ·  SUNSET OVER THE VALLEY", env="kashmir_valley", pose="victory", wx=0.80, weather="flag", clouds=("#C98E80", "#FFD9A0", 61)),
}


def level_banner(n: int) -> Doc:
    spec = LEVELS[n]
    d = Doc(BW, BH, f"Level {n:02d} — {spec['title'].title()}", f"Classic arcade level banner: {spec['sub'].title()}. Pixel-art {spec['env'].replace('_', ' ')} environment with the soldier character.")
    env = spec["env"]
    d.add(d.image(env_png(env, 130), 0, 0, BW, BH))
    if spec["clouds"]:
        lo, hi, seed = spec["clouds"]
        add_drift(d, cloud_png(env, 130, seed, lo, hi), BH, "c", 150, 0.95)
    w = spec["weather"]
    if "snow" in w:
        snow_layers(d, BH, density=1)
    if w == "rain":
        rain_layers(d, BH)
    if w == "wind":
        d.keyframes("wd", "from{transform:translateX(-300px)}to{transform:translateX(1100px)}")
        for i, (y, ln, s, o) in enumerate([(70, 70, 5, .35), (110, 110, 7, .3), (150, 60, 6, .3), (188, 90, 8, .25)]):
            d.add(f'<rect y="{y}" x="0" width="{ln}" height="2" fill="{P.SNOW}" opacity="{o}" style="animation:wd {s}s linear {i * -1.3}s infinite"/>')
    if w == "fog":
        add_drift(d, fog_png(130, 31, "#D7DDD0"), BH, "f", 80, 0.8)
        d.keyframes("bm", "0%,100%{opacity:.05}50%{opacity:.20}")
        for i, x0 in enumerate((560, 640, 720)):
            d.add(f'<path d="M{x0} 0h40l-120 {BH}h-60z" fill="#F6E7B0" style="animation:bm {5 + i}s ease-in-out {i}s infinite"/>')
    if w == "stars":
        stars(d, 30, 90)
    if w == "snow+fire":
        d.keyframes("fl", "0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.35)}")
        e = env_meta(env, 130)
        fx_, fy_ = e.extras["fire"]
        d.add(f'<ellipse cx="{fx_ * 2}" cy="{fy_ * 2 + 8}" rx="40" ry="26" fill="{P.EMBER}" opacity=".14"/>'
              f'<g style="animation:fl .45s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%"><path d="M{fx_ * 2 - 6} {fy_ * 2 + 10}L{fx_ * 2} {fy_ * 2 - 10}L{fx_ * 2 + 6} {fy_ * 2 + 10}z" fill="{P.EMBER}"/>'
              f'<path d="M{fx_ * 2 - 3} {fy_ * 2 + 10}L{fx_ * 2} {fy_ * 2 - 2}L{fx_ * 2 + 3} {fy_ * 2 + 10}z" fill="#FAD99A"/></g>')
    if w == "flag":
        flag_css(d)
        fx_, fy_ = env_meta(env, 130).extras["flag"]
        d.add(flag_svg(fx_ * 2 + 2, fy_ * 2, 52, 34))
    if w == "snow" or w == "snow+fire":
        pass
    # character
    e = env_meta(env, 130)
    foot = e.ground_y * 2 + 4
    d.add(sprite_el(d, spec["pose"], env, 188, BW * spec["wx"], foot))
    if w in ("clouds", "wind"):
        pass
    # title panel
    title, sub = spec["title"], spec["sub"]
    px = 5 if text_width(title, 5) <= 560 else 4
    pw = max(text_width(title, px), text_width(sub, 2)) + 64
    d.add(panel(22, 30, pw, 124, fill=P.PANEL, alpha=0.82))
    d.add(d.text(f"LEVEL {n:02d}", 44, 46, 3, P.GOLD))
    d.add(d.text(f"/ 09", 44 + text_width(f"LEVEL {n:02d}", 3) + 12, 52, 2, P.BLUE_LT))
    d.add(d.typed(title, 44, 78, px, P.SNOW, 0.1, 0.045, shadow=P.OLIVE))
    d.add(d.text(sub, 44, 78 + 7 * px + 12, 2, P.KHAKI))
    d.add(level_pips(n, 9, 44, 78 + 7 * px + 36))
    d.add(frame(BW, BH, d))
    return d


# ====================================================================== hero
def hero(profile: dict) -> Doc:
    H_ART = 220
    d = Doc(BW, HH, f"{profile['name']} — {profile['title']}",
            f"Level 01, The Himalayan Frontier. {profile['name']}, {profile['title_line']}. {profile['tagline']} {profile['status']}. {profile['featured']}. "
            "Animated classic-arcade scene: the soldier character stands in the Gulmarg mountains at sunrise while clouds drift and snow falls.")
    env = "gulmarg"
    e = env_meta(env, H_ART)
    d.add(d.image(env_png(env, H_ART, 96), 0, 0, BW, HH))
    add_drift(d, cloud_png(env, H_ART, 5, "#E7B6A0", "#FFF1DE", 0.5, (0.0, 0.40)), HH, "c", 150, 0.95)
    d.keyframes("sun", "0%,100%{opacity:.10}50%{opacity:.26}")
    d.add(f'<ellipse cx="700" cy="268" rx="280" ry="120" fill="#F6C07C" style="animation:sun 6s ease-in-out infinite"/>')
    snow_layers(d, HH, density=1)
    d.keyframes("wd", "from{transform:translateX(-300px)}to{transform:translateX(1100px)}")
    for i, (y, ln, s, o) in enumerate([(110, 90, 6, .3), (170, 140, 8, .25), (240, 80, 7, .3), (300, 120, 9, .22)]):
        d.add(f'<rect y="{y}" x="0" width="{ln}" height="2" fill="{P.SNOW}" opacity="{o}" style="animation:wd {s}s linear {i * -1.7}s infinite"/>')
    foot = e.ground_y * 2 + 6
    d.add(sprite_el(d, "idle", env, 330, 770, foot))
    # title block
    d.add(panel(22, 30, 640, 318, fill=P.PANEL, alpha=0.90))
    d.add(d.text("LEVEL 01  ·  THE HIMALAYAN FRONTIER", 44, 52, 2, P.GOLD))
    d.add(d.typed(profile["name"], 44, 86, 6, P.SNOW, 0.15, 0.06, shadow=P.OLIVE))
    d.add(d.typed(profile["title"].upper(), 44, 140, 5, P.KHAKI, 1.4, 0.05, shadow=P.BLACK))
    d.add(d.typed("MACHINE LEARNING · LLM ENGINEER · GENERATIVE AI", 44, 186, 2, P.SNOW, 2.1, 0.03))
    d.add(d.typed(profile["tagline"], 44, 214, 2, P.GOLD, 2.9, 0.03))
    d.add(f'<rect x="44" y="242" width="590" height="1" fill="{P.KHAKI}" opacity=".4"/>')
    d.add(d.typed("B.TECH AI & DATA SCIENCE · FINAL YEAR 2027", 44, 252, 2, P.KHAKI, 3.8, 0.02))
    d.add(d.typed("FEATURED: FLASHDROP · FINAL-YEAR PROJECT", 44, 272, 2, P.KHAKI, 4.5, 0.02))
    d.keyframes("blink", "0%,60%{opacity:1}61%,100%{opacity:0}")
    d.add(f'<g style="animation:blink 1.1s steps(1) infinite">' + d.text("▶ PRESS START  ·  SCROLL DOWN", 44, 322, 2, P.GOLD) + "</g>")
    d.add(frame(BW, HH, d))
    return d


# ====================================================================== transitions
def transition(n_from: int, n_to: int, label: str) -> Doc:
    """A short 1000x70 'loading next level' strip: parallax mountains, marching icon, loader bar."""
    d = Doc(BW, 70, f"Transition to level {n_to:02d}", f"Arcade loading strip: level {n_from:02d} cleared, loading level {n_to:02d} — {label.title()}.")
    d.add(f'<rect width="{BW}" height="70" fill="{P.PANEL}"/>')
    d.add(f'<g transform="translate(0 20)">{mountain_strip(BW, 50, n_to * 7, P.FOREST_DK, P.BLUE_XDK)}</g>')
    d.keyframes("ml", "from{transform:translateX(0)}to{transform:translateX(-1000px)}")
    soldier_icon_css(d)
    d.keyframes("march", "from{transform:translateX(-30px)}to{transform:translateX(130px)}")
    d.add(f'<g style="animation:march 6s linear infinite">{pixel_soldier_icon(40, 22, 2)}</g>')
    d.add(d.text(f"LEVEL {n_from:02d} CLEARED", 260, 14, 2, P.KHAKI))
    d.add(d.text(f"LOADING LEVEL {n_to:02d}  ·  {label}", 260, 38, 2, P.SNOW))
    d.keyframes("ld", "from{width:0}to{width:300px}")
    d.add(f'<rect x="260" y="56" width="300" height="6" fill="{P.BLUE_XDK}"/>'
          f'<rect x="260" y="56" width="300" height="6" fill="{P.GOLD}" style="animation:ld 3s steps(15) infinite"/>')
    d.add(f'<rect x="0" y="0" width="{BW}" height="2" fill="{P.KHAKI}" opacity=".5"/><rect x="0" y="68" width="{BW}" height="2" fill="{P.KHAKI}" opacity=".5"/>')
    return d
