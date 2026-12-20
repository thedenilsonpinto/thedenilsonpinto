"""Section artwork: navigation buttons, dividers, loader, experience road, education path,
certification badges, skills board and footer. All pure SVG (standard library only).

Text drawn inside these images always repeats information that also exists as native
Markdown in the README, so nothing important lives only in a picture.
"""
from __future__ import annotations

import numpy as np

from . import palette as P
from .icons import icon_markup
from .pixfont import text_width
from .svgkit import Doc, panel, sprite
from .panels import flag_css, flag_svg, mountain_strip, pixel_soldier_icon, soldier_icon_css, stars

W = 1000


def wrap(s: str, px: int, maxw: int) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        t = (cur + " " + word).strip()
        if text_width(t, px) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def pine(x: float, y: float, h: int, col: str = P.FOREST_DK, snow: bool = True) -> str:
    """Tiny vector pine (stacked triangles) standing on baseline y."""
    out = [f'<rect x="{x - 2:.0f}" y="{y - 6:.0f}" width="4" height="6" fill="{P.BROWN_DK}"/>']
    layers = max(3, h // 12)
    for i in range(layers):
        w = (h * 0.55) * (0.45 + 0.55 * i / (layers - 1))
        yy = y - 6 - (layers - i) * (h - 6) / layers
        out.append(f'<path d="M{x - w / 2:.0f} {yy + (h - 6) / layers + 3:.0f}L{x:.0f} {yy:.0f}L{x + w / 2:.0f} {yy + (h - 6) / layers + 3:.0f}z" fill="{col}"/>')
        if snow:
            out.append(f'<path d="M{x - w / 4:.0f} {yy + (h - 6) / layers * 0.6:.0f}L{x:.0f} {yy:.0f}L{x + w / 4:.0f} {yy + (h - 6) / layers * 0.6:.0f}z" fill="{P.SNOW}" opacity=".85"/>')
    return "".join(out)


# ====================================================================== navigation buttons
NAV = [  # (file key, label, icon, anchor)
    ("about", "ABOUT", "doc", "#about"),
    ("flashdrop", "FLASHDROP", "wifi", "#flashdrop"),
    ("projects", "PROJECTS", "folder", "#projects"),
    ("skills", "SKILLS", "chip", "#skills"),
    ("experience", "EXPERIENCE", "flag", "#experience"),
    ("education", "EDUCATION", "cap", "#education"),
    ("certifications", "CERTIFICATIONS", "medal", "#certifications"),
    ("github", "GITHUB", "github", "#github"),
    ("contact", "CONTACT", "mail", "#contact"),
]


def nav_button(label: str, icon: str) -> Doc:
    tw = text_width(label, 2)
    w, h = tw + 62, 36
    d = Doc(w, h, f"{label.title()} (navigation button)", f"Navigation button: {label.title()}.")
    d.add(panel(1, 1, w - 2, h - 2, px=4, fill=P.PANEL_LT, line=P.KHAKI, rivets=False))
    d.add(icon_markup(icon, 2, 12, 8))
    d.add(d.text(label, 40, 11, 2, P.SNOW))
    d.keyframes("nb", "0%,60%{opacity:1}61%,100%{opacity:0}")
    d.add(f'<rect x="40" y="27" width="{tw}" height="2" fill="{P.GOLD}" opacity=".55"/>'
          f'<rect x="{w - 14}" y="15" width="4" height="6" fill="{P.GOLD}" style="animation:nb 1.2s steps(1) infinite"/>')
    return d


# ====================================================================== divider / loader
def divider() -> Doc:
    d = Doc(W, 22, "Section divider", "Decorative pixel divider with a moving marker.")
    d.add(f'<rect x="0" y="10" width="{W}" height="2" fill="{P.KHAKI}" opacity=".35"/>')
    for x in range(40, W, 40):
        d.add(f'<rect x="{x}" y="8" width="6" height="6" fill="{P.OLIVE}"/>')
    d.keyframes("dv", "from{transform:translateX(-20px)}to{transform:translateX(1000px)}")
    d.add(f'<rect x="0" y="6" width="10" height="10" fill="{P.GOLD}" style="animation:dv 7s linear infinite"/>')
    return d


def loader(label: str = "AWAITING FIRST PULSE RUN") -> Doc:
    tw = text_width(label, 2)
    w = max(tw, 300) + 48
    d = Doc(w, 74, "Loading indicator", f"Retro loading bar: {label.title()}.")
    d.add(panel(1, 1, w - 2, 72, fill=P.PANEL))
    d.add(d.text(label, 24, 16, 2, P.GOLD))
    d.add(f'<rect x="24" y="44" width="{w - 48}" height="12" fill="none" stroke="{P.KHAKI}" stroke-width="2"/>')
    cells = (w - 56) // 14
    d.keyframes("ldc", "0%{opacity:.15}100%{opacity:1}")
    for i in range(cells):
        d.add(f'<rect x="{28 + i * 14}" y="48" width="10" height="4" fill="{P.OLIVE_LT}" style="animation:ldc 1.2s steps(1) {i * 0.08:.2f}s infinite alternate"/>')
    return d


# ====================================================================== experience road
def experience_road(items: list[dict]) -> Doc:
    H = 330
    d = Doc(W, H, "Mission experience road",
            "Mountain road timeline with three milestones, all in 2026: " + "; ".join(f"{i['org']} — {i['role']}" for i in items) + ".")
    d.add(f'<rect width="{W}" height="{H}" fill="#C9D5E0"/>')
    d.add(f'<rect y="0" width="{W}" height="120" fill="#AFC0CF"/>')
    d.add(f'<g transform="translate(0 70)">{mountain_strip(W, 150, 41, P.BLUE_LT, "#DCE5EC")}</g>')
    d.add(f'<g transform="translate(0 130)">{mountain_strip(W, 120, 17, P.BLUE_DK, P.BLUE)}</g>')
    d.add(f'<rect y="250" width="{W}" height="{H - 250}" fill="{P.BLUE_XDK}"/>')
    for i in range(34):
        d.add(pine(14 + i * 30 + (i * 7) % 11, 254 + (i % 3) * 2, 40 + (i * 13) % 26, P.FOREST_DK if i % 2 else P.FOREST))
    # road
    d.add(f'<path d="M0 282H{W}V314H0z" fill="{P.BLUE_XDK}"/><rect y="282" width="{W}" height="2" fill="{P.KHAKI}" opacity=".5"/><rect y="312" width="{W}" height="2" fill="{P.KHAKI}" opacity=".5"/>')
    d.keyframes("rd", "from{transform:translateX(0)}to{transform:translateX(-80px)}")
    dash = "".join(f'<rect x="{x}" y="297" width="40" height="3" fill="{P.GOLD}"/>' for x in range(0, W + 120, 80))
    d.add(f'<g style="animation:rd 2.4s linear infinite">{dash}</g>')
    flag_css(d)
    soldier_icon_css(d)
    d.keyframes("walk", "from{transform:translateX(-40px)}to{transform:translateX(1040px)}")
    d.add(f'<g style="animation:walk 20s linear infinite">{pixel_soldier_icon(0, 258, 3)}</g>')
    # milestones
    xs = [170, 500, 830]
    for k, (it, cx) in enumerate(zip(items, xs), 1):
        pw = 300
        px0 = cx - pw // 2
        d.add(panel(px0, 10, pw, 164, fill=P.PANEL, alpha=0.94))
        d.add(d.text(f"MILESTONE {k:02d}  ·  {it['year']}", px0 + 18, 30, 2, P.GOLD))
        y = 56
        sz = 3 if text_width(it["org"].upper(), 3) <= pw - 36 else 2
        for ln in wrap(it["org"].upper(), sz, pw - 36):
            d.add(d.text(ln, px0 + 18, y, sz, P.SNOW))
            y += 7 * sz + 6
        y += 4
        for ln in wrap(it["role"].upper(), 2, pw - 36):
            d.add(d.text(ln, px0 + 18, y, 2, P.KHAKI))
            y += 20
        extra = it.get("mode") or it.get("field", "")
        if extra:
            for ln in wrap(extra.upper(), 2, pw - 36):
                d.add(d.text(ln, px0 + 18, y, 2, P.BLUE_LT))
                y += 20
        # signpost
        d.add(f'<rect x="{cx - 2}" y="174" width="4" height="82" fill="{P.BROWN_DK}"/><path d="M{cx - 9} 174h18l-9 9z" fill="{P.GOLD}"/>')
        d.add(f'<rect x="{cx - 14}" y="252" width="28" height="6" fill="{P.BROWN_DK}"/>')
        d.add(f'<g><rect x="{cx - 12}" y="276" width="24" height="4" fill="{P.GOLD}"/></g>')
    return d


# ====================================================================== education path
def education_path(edu: list[dict]) -> Doc:
    H = 250
    d = Doc(W, H, "Education path", "Education path: Diploma in Computer Engineering 2021–2024, then B.Tech in Artificial Intelligence and Data Science 2024–2027, final year.")
    d.add(f'<rect width="{W}" height="{H}" fill="#B8C7D3"/>')
    d.add(f'<g transform="translate(0 40)">{mountain_strip(W, 130, 61, P.BLUE_LT, "#DFE7EE")}</g>')
    d.add(f'<g transform="translate(0 90)">{mountain_strip(W, 100, 23, P.BLUE_DK, P.BLUE)}</g>')
    d.add(f'<rect y="196" width="{W}" height="{H - 196}" fill="{P.FOREST_DK}"/>')
    for i in range(30):
        d.add(pine(10 + i * 34, 198 + (i % 2) * 2, 36 + (i * 11) % 20, P.FOREST))
    # path
    d.add(f'<rect x="0" y="214" width="{W}" height="10" fill="{P.BROWN_DK}"/><rect x="0" y="214" width="{W}" height="2" fill="{P.KHAKI}" opacity=".6"/>')
    d.keyframes("pa", "from{transform:translateX(0)}to{transform:translateX(-60px)}")
    d.add(f'<g style="animation:pa 2.2s linear infinite">' + "".join(f'<rect x="{x}" y="218" width="30" height="2" fill="{P.GOLD}"/>' for x in range(0, W + 120, 60)) + "</g>")
    soldier_icon_css(d)
    d.keyframes("w2", "from{transform:translateX(-30px)}to{transform:translateX(1030px)}")
    d.add(f'<g style="animation:w2 22s linear infinite">{pixel_soldier_icon(0, 182, 3)}</g>')
    # two campus gates
    spec = [
        (60, "DIPLOMA IN COMPUTER ENGINEERING", "2021 – 2024", "COMPLETED  ·  80%"),
        (530, "B.TECH ARTIFICIAL INTELLIGENCE & DATA SCIENCE", "2024 – 2027", "FINAL YEAR  ·  CSI COLLEGE OF ENGINEERING, KETTI"),
    ]
    for x0, title, years, status in spec:
        pw = 410
        d.add(panel(x0, 14, pw, 146, fill=P.PANEL, alpha=0.94))
        y = 30
        for ln in wrap(title, 2, pw - 40):
            d.add(d.text(ln, x0 + 20, y, 2, P.SNOW))
            y += 20
        d.add(d.text(years, x0 + 20, y + 6, 3, P.GOLD))
        y += 40
        for ln in wrap(status, 2, pw - 40):
            d.add(d.text(ln, x0 + 20, y, 2, P.KHAKI))
            y += 20
    d.add(d.text("▶", 484, 74, 3, P.GOLD))
    return d


# ====================================================================== certifications
def certification_badges(certs: list[dict]) -> Doc:
    n = len(certs)
    H = 250
    d = Doc(W, H, "Certification badges", "Pixel medals for the five certifications listed on the resume.")
    d.add(f'<rect width="{W}" height="{H}" fill="{P.PANEL}"/>')
    d.add(f'<g transform="translate(0 160)" opacity=".9">{mountain_strip(W, 90, 7, P.FOREST_DK, P.BLUE_XDK)}</g>')
    gap = 12
    cw = (W - 24 - gap * (n - 1)) // n
    d.keyframes("sh", "0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}")
    for i, c in enumerate(certs):
        x0 = 12 + i * (cw + gap)
        d.add(panel(x0, 12, cw, H - 24, fill=P.PANEL_LT, alpha=0.95, rivets=False))
        d.add(f'<g style="animation:sh 2.6s ease-in-out {i * 0.3:.1f}s infinite">{icon_markup("medal", 4, x0 + cw // 2 - 20, 28)}</g>')
        y = 84
        name = c["name"].upper()
        name = name.replace("INTERNSHIP IN ARTIFICIAL INTELLIGENCE & DATA SCIENCE", "INTERNSHIP IN AI & DATA SCIENCE")
        for ln in wrap(name, 2, cw - 24):
            d.add(d.text(ln, x0 + cw // 2, y, 2, P.SNOW, anchor="middle"))
            y += 20
        if c.get("issuer"):
            y += 8
            for ln in wrap(c["issuer"].upper(), 2, cw - 24):
                d.add(d.text(ln, x0 + cw // 2, y, 2, P.GOLD, anchor="middle"))
                y += 20
    return d


# ====================================================================== skills board
def skills_board(categories: list[dict], icon_map: dict[str, str]) -> Doc:
    """Decorative board: every skill from the resume as an icon tile. No levels, no percentages."""
    tile_w, tile_h, gap, per_row = 148, 100, 8, 3
    colw = per_row * tile_w + (per_row - 1) * gap
    # two balanced columns of categories (indices into ``categories``)
    left = [c for i, c in enumerate(categories) if i % 2 == 0]
    right = [c for i, c in enumerate(categories) if i % 2 == 1]
    top = 54

    def col_h(col):
        return sum(26 + ((len(c["items"]) + per_row - 1) // per_row) * (tile_h + gap) for c in col)

    H = top + max(col_h(left), col_h(right)) + 22
    d = Doc(W, H, "Engineering training base: skills", "Skill tiles taken from the resume, grouped by category. Tiles show no proficiency levels.")
    d.add(f'<rect width="{W}" height="{H}" fill="{P.PANEL}"/>')
    d.add(f'<g transform="translate(0 {H - 70})" opacity=".5">{mountain_strip(W, 70, 3, P.FOREST_DK, P.BLUE_XDK)}</g>')
    d.add(d.text("SKILLS LISTED ON THE RESUME", 20, 16, 2, P.GOLD))
    d.add(d.text("NO LEVELS · NO PERCENTAGES", W - 20, 18, 1, P.BLUE_LT, anchor="end"))
    d.add(f'<rect x="20" y="36" width="{W - 40}" height="1" fill="{P.KHAKI}" opacity=".35"/>')
    d.keyframes("tl", "0%,100%{transform:translateY(0)}50%{transform:translateY(-2px)}")
    idx = 0
    for ci, col in enumerate((left, right)):
        x_base = 20 + ci * (colw + 36)
        y = top
        for cat in col:
            d.add(d.text(cat["name"].upper(), x_base, y + 4, 2, P.KHAKI))
            y += 26
            for k, it in enumerate(cat["items"]):
                r, c = divmod(k, per_row)
                x0 = x_base + c * (tile_w + gap)
                y0 = y + r * (tile_h + gap)
                d.add(panel(x0, y0, tile_w, tile_h, px=4, fill=P.PANEL_LT, rivets=False, alpha=0.96))
                d.add(f'<g style="animation:tl 3s ease-in-out {(idx % 7) * 0.2:.1f}s infinite">{icon_markup(icon_map.get(it, "chip"), 3, x0 + tile_w // 2 - 15, y0 + 14)}</g>')
                lines = wrap(it.upper(), 2, tile_w - 16)[:2]
                ty = y0 + 56 if len(lines) == 1 else y0 + 52
                for ln in lines:
                    d.add(d.text(ln, x0 + tile_w // 2, ty, 2, P.SNOW, anchor="middle"))
                    ty += 18
                idx += 1
            y += ((len(cat["items"]) + per_row - 1) // per_row) * (tile_h + gap)
    return d


# ====================================================================== footer
def footer(tagline: str, name: str) -> Doc:
    H = 230
    d = Doc(W, H, "Footer: sunset over the Himalayas", f"{name}. {tagline} Sunset over pixel mountains with the Indian flag waving.")
    d.defs('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" stop-color="{P.BLUE_XDK}"/><stop offset=".45" stop-color="{P.BROWN_DK}"/>'
           f'<stop offset=".8" stop-color="{P.BROWN}"/><stop offset="1" stop-color="{P.GOLD}"/></linearGradient>')
    d.add(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
    d.keyframes("sunp", "0%,100%{opacity:.85}50%{opacity:1}")
    d.add(f'<circle cx="760" cy="150" r="46" fill="{P.GOLD}" style="animation:sunp 5s ease-in-out infinite"/><circle cx="760" cy="150" r="66" fill="{P.GOLD}" opacity=".18"/>')
    stars(d, 22, 80)
    d.add(f'<g transform="translate(0 100)">{mountain_strip(W, 90, 91, P.BROWN_DK, P.BLUE_DK)}</g>')
    d.add(f'<g transform="translate(0 135)">{mountain_strip(W, 80, 12, P.FOREST_DK, P.BLUE_XDK)}</g>')
    d.add(f'<rect y="200" width="{W}" height="30" fill="{P.BLACK}"/>')
    for i in range(36):
        d.add(pine(8 + i * 28 + (i * 5) % 9, 204, 34 + (i * 17) % 22, P.BLACK, snow=False))
    # flag pole
    flag_css(d)
    d.add(f'<rect x="52" y="64" width="4" height="140" fill="{P.KHAKI}"/><rect x="49" y="60" width="10" height="6" fill="{P.GOLD}"/>')
    d.add(flag_svg(56, 68, 64, 42))
    d.add(d.text(tagline, W // 2, 54, 3, P.SNOW, shadow=P.BLACK, anchor="middle"))
    d.add(d.text("GAME COMPLETE  ·  THANKS FOR VISITING", W // 2, 94, 2, P.KHAKI, anchor="middle"))
    d.add(d.text(f"THE HIMALAYAN AI FRONTIER  ·  ARCADE EDITION 2.0", W // 2, 208, 1, P.GOLD, anchor="middle"))
    soldier_icon_css(d)
    d.keyframes("fw2", "from{transform:translateX(-30px)}to{transform:translateX(1030px)}")
    d.add(f'<g style="animation:fw2 28s linear infinite">{pixel_soldier_icon(0, 174, 3)}</g>')
    d.add(f'<rect x="3" y="3" width="{W - 6}" height="{H - 6}" fill="none" stroke="{P.KHAKI}" stroke-width="2"/>')
    return d


# ====================================================================== reusable panoramas
SKILL_ICONS = {
    "Python": "terminal", "SQL": "database", "Machine Learning": "nodes", "NLP": "text", "Generative AI": "spark", "LLMs": "chat",
    "Gemini API": "spark", "NLTK": "text", "Pandas": "table", "NumPy": "matrix", "Power BI": "chart", "Streamlit": "window",
    "Git": "branch", "GitHub": "github",
}


def mountain_panorama(kind: str) -> Doc:
    """Layered vector mountain panorama (day / dusk / night) for reuse in documents and pages."""
    H = 220
    sky = {"day": (P.BLUE_LT, "#DCE5EC"), "dusk": (P.BROWN_DK, P.GOLD), "night": (P.BLACK, P.BLUE_XDK)}[kind]
    d = Doc(W, H, f"Mountain panorama ({kind})", f"Layered pixel mountains at {kind}.")
    d.defs(f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/><stop offset="1" stop-color="{sky[1]}"/></linearGradient>')
    d.add(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
    if kind == "night":
        stars(d, 40, 100, seed=8)
        d.add(f'<circle cx="800" cy="50" r="18" fill="{P.SNOW}"/><circle cx="808" cy="46" r="16" fill="{P.BLACK}" opacity=".35"/>')
    else:
        d.add(f'<circle cx="760" cy="{70 if kind == "day" else 120}" r="30" fill="{P.SNOW if kind == "day" else P.GOLD}" opacity=".9"/>')
    d.add(f'<g transform="translate(0 40)">{mountain_strip(W, 170, 71, P.BLUE if kind != "night" else P.BLUE_DK, P.SNOW if kind == "day" else P.BLUE_LT)}</g>')
    d.add(f'<g transform="translate(0 100)">{mountain_strip(W, 120, 29, P.FOREST if kind != "night" else P.FOREST_DK, P.BLUE_DK)}</g>')
    d.add(f'<rect y="190" width="{W}" height="30" fill="{P.BLACK if kind == "night" else P.FOREST_DK}"/>')
    for i in range(34):
        d.add(pine(8 + i * 30 + (i * 7) % 11, 196 + (i % 3) * 2, 36 + (i * 13) % 24, P.FOREST_DK if kind != "night" else P.BLACK, snow=kind != "night"))
    return d
