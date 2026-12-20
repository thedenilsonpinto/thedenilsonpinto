"""Original pixel-art project illustrations and the FlashDrop communication centre (pure SVG).

The FlashDrop animation is a *concept* animation: packets travelling between device icons are
decorative and say nothing about real transfer speed. The image states this on its face.
"""
from __future__ import annotations

import numpy as np

from . import palette as P
from .icons import icon_markup
from .panels import mountain_strip, stars
from .pixfont import text_width
from .sections import wrap
from .svgkit import Doc, panel, n

CW, CH = 480, 220     # project card illustration size

STATUS_STYLE = {
    "PLANNED": (P.BLUE_DK, P.SNOW),
    "IN PROGRESS": (P.GOLD, P.BLACK),
    "COMPLETED": (P.OLIVE_LT, P.SNOW),
}


def _scene(d: Doc, tone: str, label: str, seed: int) -> None:
    d.add(f'<rect width="{d.w}" height="{d.h}" fill="{P.PANEL}"/>')
    d.add(f'<rect width="{d.w}" height="{d.h}" fill="{tone}" opacity=".14"/>')
    d.add(f'<g transform="translate(0 {d.h - 70})" opacity=".8">{mountain_strip(d.w, 70, seed, P.FOREST_DK, P.BLUE_XDK)}</g>')
    d.add(d.text(label, 14, 12, 1, P.GOLD))
    d.add(f'<rect x="3" y="3" width="{d.w - 6}" height="{d.h - 6}" fill="none" stroke="{P.KHAKI}" stroke-width="2"/>')


def _doc_sheet(x, y, w, h, lines: int, accent: str = P.GOLD) -> str:
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{P.SNOW}"/><rect x="{x}" y="{y}" width="{w}" height="6" fill="{P.KHAKI}"/>'
    for i in range(lines):
        ww = w - 20 - (i * 13 % 30)
        s += f'<rect x="{x + 10}" y="{y + 18 + i * 13}" width="{ww}" height="4" fill="{P.BLUE_LT if i % 3 else accent}"/>'
    return s


def resume_analyzer() -> Doc:
    d = Doc(CW, CH, "Illustration: Smart AI Resume Analyzer Pro", "Pixel art: a resume sheet is scanned by a magnifier while check marks appear and a report sheet is produced.")
    _scene(d, P.OLIVE, "MISSION 01", 4)
    d.add(_doc_sheet(60, 36, 130, 150, 9))
    d.keyframes("mg", "0%,100%{transform:translate(0,0)}50%{transform:translate(0,92px)}")
    d.add(f'<g style="animation:mg 4s ease-in-out infinite"><circle cx="170" cy="62" r="17" fill="none" stroke="{P.GOLD}" stroke-width="5"/>'
          f'<circle cx="170" cy="62" r="13" fill="{P.GOLD}" opacity=".18"/><path d="M182 74l16 16" stroke="{P.GOLD}" stroke-width="6"/></g>')
    d.keyframes("tk", "0%,20%{opacity:0}30%,100%{opacity:1}")
    for i in range(3):
        d.add(f'<path d="M228 {70 + i * 30}l8 8 16-18" fill="none" stroke="{P.OLIVE_LT}" stroke-width="5" style="animation:tk 4s steps(1) {i * 0.8:.1f}s infinite"/>')
        d.add(f'<rect x="262" y="{66 + i * 30}" width="{70 + i * 16}" height="8" fill="{P.BLUE_LT}" opacity=".7"/>')
    d.keyframes("bar", "0%{width:0}80%,100%{width:100px}")
    d.add(f'<rect x="228" y="168" width="100" height="10" fill="none" stroke="{P.KHAKI}" stroke-width="2"/>'
          f'<rect x="228" y="168" width="100" height="10" fill="{P.GOLD}" style="animation:bar 4s steps(10) infinite"/>')
    d.add(d.text("SCAN", 228, 150, 2, P.KHAKI))
    d.add(_doc_sheet(366, 52, 84, 112, 6, P.OLIVE_LT))
    d.add(d.text("PDF", 392, 172, 2, P.GOLD))
    return d


def cyber_detective() -> Doc:
    d = Doc(CW, CH, "Illustration: AI Cyber Detective", "Pixel art: a suspicious message bubble with a warning sign is swept by a radar, next to a shield.")
    _scene(d, P.BLUE, "MISSION 02", 9)
    d.add(f'<rect x="40" y="40" width="190" height="90" fill="{P.SNOW}"/><path d="M60 130l-10 24 34-24z" fill="{P.SNOW}"/>')
    for i, w in enumerate((140, 110, 150)):
        d.add(f'<rect x="56" y="{56 + i * 22}" width="{w}" height="8" fill="{P.BLUE_LT}"/>')
    d.keyframes("wn", "0%,49%{opacity:1}50%,100%{opacity:.25}")
    d.add(f'<g style="animation:wn 1s steps(1) infinite"><path d="M200 24l26 44h-52z" fill="{P.GOLD}"/><rect x="198" y="38" width="4" height="16" fill="{P.BLACK}"/><rect x="198" y="58" width="4" height="4" fill="{P.BLACK}"/></g>')
    # radar
    d.add(f'<circle cx="340" cy="112" r="64" fill="{P.BLACK}" opacity=".6"/>')
    for r in (22, 44, 64):
        d.add(f'<circle cx="340" cy="112" r="{r}" fill="none" stroke="{P.OLIVE_LT}" stroke-width="2" opacity=".8"/>')
    d.keyframes("sw", "from{transform:rotate(0)}to{transform:rotate(360deg)}")
    d.add(f'<g style="animation:sw 3.2s linear infinite;transform-origin:340px 112px"><path d="M340 112L340 48A64 64 0 0 1 385 67z" fill="{P.OLIVE_LT}" opacity=".55"/><rect x="339" y="48" width="2" height="64" fill="{P.SNOW}"/></g>')
    d.add(f'<rect x="318" y="86" width="6" height="6" fill="{P.GOLD}"/><rect x="362" y="120" width="6" height="6" fill="{P.GOLD}"/>')
    d.add(icon_markup("shield", 4, 412, 40))
    for i, t in enumerate(("PHISHING", "OTP THEFT", "FAKE JOB")):
        d.add(f'<rect x="{40 + i * 96}" y="164" width="88" height="20" fill="{P.PANEL_LT}" stroke="{P.KHAKI}" stroke-width="1"/>')
        d.add(d.text(t, 84 + i * 96, 170, 1, P.SNOW, anchor="middle"))
    return d


def interview_guide() -> Doc:
    d = Doc(CW, CH, "Illustration: AI Smart Interview Guide", "Pixel art: a microphone with a moving sound wave, a question bubble and a report sheet.")
    _scene(d, P.GOLD, "MISSION 03", 14)
    d.add(icon_markup("mic", 8, 60, 44))
    d.keyframes("wv", "0%,100%{transform:scaleY(.25)}50%{transform:scaleY(1)}")
    for i in range(9):
        h = 30 + (i * 17) % 50
        d.add(f'<rect x="{168 + i * 14}" y="{108 - h // 2}" width="8" height="{h}" fill="{P.GOLD}" style="animation:wv {0.9 + (i % 4) * 0.2:.1f}s ease-in-out {i * 0.1:.1f}s infinite;transform-box:fill-box;transform-origin:50% 50%"/>')
    d.add(f'<rect x="168" y="30" width="150" height="40" fill="{P.SNOW}"/><path d="M180 70l-6 16 20-16z" fill="{P.SNOW}"/>')
    d.add(d.text("Q?", 186, 40, 3, P.BLACK))
    d.add(_doc_sheet(352, 38, 96, 128, 7, P.GOLD))
    d.add(d.text("REPORT", 400, 172, 1, P.KHAKI, anchor="middle"))
    return d


def ai_vision() -> Doc:
    d = Doc(CW, CH, "Illustration: AI Vision Pro", "Pixel art: a mountain photo in a frame is scanned by a line and framed by a detection box, with three label placeholders.")
    _scene(d, P.FOREST, "MISSION 04", 22)
    d.add(f'<rect x="44" y="34" width="230" height="150" fill="{P.BLUE_XDK}"/>')
    d.add(f'<svg x="44" y="74" width="230" height="110" viewBox="0 0 230 110" overflow="hidden">{mountain_strip(230, 110, 5, P.BLUE, P.BLUE_LT)}</svg>')
    d.add(f'<circle cx="228" cy="62" r="12" fill="{P.GOLD}"/>')
    d.add(f'<rect x="44" y="34" width="230" height="150" fill="none" stroke="{P.KHAKI}" stroke-width="3"/>')
    d.keyframes("sc", "0%,100%{transform:translateY(0)}50%{transform:translateY(146px)}")
    d.add(f'<rect x="46" y="34" width="226" height="3" fill="{P.OLIVE_LT}" style="animation:sc 3.4s linear infinite"/>')
    for (x, y, dx, dy) in ((84, 90, 1, 1), (224, 90, -1, 1), (84, 150, 1, -1), (224, 150, -1, -1)):
        d.add(f'<path d="M{x} {y + dy * 16}V{y}H{x + dx * 16}" fill="none" stroke="{P.GOLD}" stroke-width="3"/>')
    d.add(d.text("TOP-3", 312, 40, 2, P.GOLD))
    for i in range(3):
        d.add(f'<rect x="312" y="{70 + i * 34}" width="140" height="18" fill="{P.PANEL_LT}" stroke="{P.KHAKI}" stroke-width="1"/>')
        d.add(f'<rect x="318" y="{76 + i * 34}" width="{70 - i * 10}" height="6" fill="{P.OLIVE_LT}"/>')
    return d


def chatbot() -> Doc:
    d = Doc(CW, CH, "Illustration: CodeOrbit Rule-Based Chatbot", "Pixel art: a conversation with two chat bubbles and an animated typing indicator.")
    _scene(d, P.BROWN, "MISSION 05", 31)
    d.add(f'<rect x="56" y="38" width="190" height="42" fill="{P.SNOW}"/><path d="M70 80l-8 14 24-14z" fill="{P.SNOW}"/>')
    d.add(f'<rect x="72" y="52" width="150" height="6" fill="{P.BLUE_LT}"/><rect x="72" y="64" width="90" height="6" fill="{P.BLUE_LT}"/>')
    d.add(f'<rect x="230" y="102" width="190" height="42" fill="{P.GOLD}"/><path d="M400 144l8 14-24-14z" fill="{P.GOLD}"/>')
    d.add(f'<rect x="246" y="116" width="150" height="6" fill="{P.BLACK}" opacity=".6"/><rect x="246" y="128" width="110" height="6" fill="{P.BLACK}" opacity=".6"/>')
    d.keyframes("dt", "0%,100%{opacity:.2}50%{opacity:1}")
    d.add(f'<rect x="56" y="156" width="74" height="26" fill="{P.PANEL_LT}" stroke="{P.KHAKI}" stroke-width="1"/>')
    for i in range(3):
        d.add(f'<rect x="{70 + i * 18}" y="166" width="8" height="8" fill="{P.SNOW}" style="animation:dt 1.2s steps(1) {i * 0.3:.1f}s infinite"/>')
    d.add(icon_markup("chat", 5, 386, 42))
    return d


def technova() -> Doc:
    d = Doc(CW, CH, "Illustration: TechNova 2K26 website", "Pixel art: a browser window showing an event website layout with a banner, cards and pennant flags.")
    _scene(d, P.BLUE, "MISSION 06", 40)
    d.add(f'<rect x="64" y="26" width="352" height="156" fill="{P.SNOW}"/><rect x="64" y="26" width="352" height="16" fill="{P.KHAKI}"/>')
    for i in range(3):
        d.add(f'<rect x="{72 + i * 12}" y="31" width="6" height="6" fill="{P.BROWN_DK}"/>')
    d.add(f'<rect x="76" y="52" width="328" height="44" fill="{P.BLUE_XDK}"/>')
    d.add(d.text("TECHNOVA 2K26", 240, 66, 2, P.GOLD, anchor="middle"))
    for i in range(3):
        d.add(f'<rect x="{76 + i * 112}" y="106" width="104" height="60" fill="{P.BLUE_LT}"/><rect x="{84 + i * 112}" y="116" width="60" height="6" fill="{P.SNOW}"/><rect x="{84 + i * 112}" y="128" width="84" height="4" fill="{P.SNOW}" opacity=".7"/>')
    d.keyframes("pn", "0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}")
    for i, x in enumerate(range(76, 404, 32)):
        c = (P.GOLD, P.OLIVE_LT, P.KHAKI)[i % 3]
        d.add(f'<path d="M{x} 96h24l-12 14z" fill="{c}" style="animation:pn 2s ease-in-out {i * 0.1:.1f}s infinite;transform-origin:{x + 12}px 96px"/>')
    return d


# ====================================================================== FlashDrop
def _phone(x, y, w=54, h=96, accent=P.GOLD) -> str:
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{P.BLACK}" stroke="{P.KHAKI}" stroke-width="3"/>'
            f'<rect x="{x + 7}" y="{y + 12}" width="{w - 14}" height="{h - 26}" fill="{P.BLUE_XDK}"/>'
            f'<rect x="{x + 12}" y="{y + 18}" width="{w - 24}" height="6" fill="{accent}"/>'
            f'<rect x="{x + 12}" y="{y + 30}" width="{w - 24}" height="4" fill="{P.BLUE_LT}"/>'
            f'<rect x="{x + 12}" y="{y + 40}" width="{w - 34}" height="4" fill="{P.BLUE_LT}"/>'
            f'<rect x="{x + w // 2 - 6}" y="{y + 5}" width="12" height="3" fill="{P.KHAKI}"/>')


def _laptop(x, y, w=150, h=92, accent=P.GOLD) -> str:
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{P.BLACK}" stroke="{P.KHAKI}" stroke-width="3"/>'
            f'<rect x="{x + 8}" y="{y + 8}" width="{w - 16}" height="{h - 16}" fill="{P.BLUE_XDK}"/>'
            f'<rect x="{x + 16}" y="{y + 16}" width="{w // 2 - 20}" height="6" fill="{accent}"/>'
            f'<rect x="{x + 16}" y="{y + 28}" width="{w - 48}" height="4" fill="{P.BLUE_LT}"/>'
            f'<rect x="{x + 16}" y="{y + 38}" width="{w - 70}" height="4" fill="{P.BLUE_LT}"/>'
            f'<path d="M{x - 14} {y + h + 3}h{w + 28}v8h-{w + 28}z" fill="{P.KHAKI}"/><rect x="{x + w // 2 - 14}" y="{y + h + 3}" width="28" height="3" fill="{P.BROWN_DK}"/>')


def _qr(x, y, cell=7, seed=7, n_=11) -> str:
    r = np.random.default_rng(seed)
    g = r.random((n_, n_)) > 0.5
    for (ox, oy) in ((0, 0), (n_ - 3, 0), (0, n_ - 3)):
        g[oy:oy + 3, ox:ox + 3] = True
        g[oy + 1, ox + 1] = False
    out = f'<rect x="{x - 6}" y="{y - 6}" width="{n_ * cell + 12}" height="{n_ * cell + 12}" fill="{P.SNOW}"/>'
    for j in range(n_):
        for i in range(n_):
            if g[j, i]:
                out += f'<rect x="{x + i * cell}" y="{y + j * cell}" width="{cell}" height="{cell}" fill="{P.BLACK}"/>'
    return out


def flashdrop_centre() -> Doc:
    W, H = 1000, 440
    d = Doc(W, H, "FlashDrop communication centre (concept animation)",
            "Concept animation of the FlashDrop idea: Android, iOS, Windows and macOS devices exchange file icons through a central hub and a cloud node, "
            "with a QR pairing illustration. Illustrative only, not a measured transfer.")
    d.add(f'<rect width="{W}" height="{H}" fill="{P.PANEL}"/>')
    d.keyframes("gr", "0%,100%{opacity:.07}50%{opacity:.16}")
    d.add(f'<g style="animation:gr 5s ease-in-out infinite">' + "".join(f'<rect x="{x}" y="0" width="1" height="{H}" fill="{P.KHAKI}"/>' for x in range(0, W, 40))
          + "".join(f'<rect x="0" y="{y}" width="{W}" height="1" fill="{P.KHAKI}"/>' for y in range(0, H, 40)) + "</g>")
    stars(d, 18, 60, seed=5)
    d.add(f'<g transform="translate(0 {H - 90})" opacity=".85">{mountain_strip(W, 90, 52, P.FOREST_DK, P.BLUE_XDK)}</g>')
    d.add(d.text("FLASHDROP COMMUNICATION CENTRE", 24, 18, 2, P.GOLD))
    d.add(d.text("CONCEPT ANIMATION · NOT A MEASURED TRANSFER", W - 24, 20, 1, P.BLUE_LT, anchor="end"))
    hub = (500, 250)
    # devices (name, x, y, kind, label position)
    dev = [("ANDROID", 90, 50, "phone"), ("WINDOWS", 70, 186, "laptop"), ("IOS", 856, 50, "phone"), ("MACOS", 780, 186, "laptop")]
    centre = {}
    for name, x, y, kind in dev:
        if kind == "phone":
            d.add(_phone(x, y, accent=P.GOLD if name == "ANDROID" else P.KHAKI))
            centre[name] = (x + 27, y + 48)
            d.add(d.text(name, x + 27, y + 108, 2, P.SNOW, anchor="middle"))
        else:
            d.add(_laptop(x, y, accent=P.GOLD if name == "WINDOWS" else P.KHAKI))
            centre[name] = (x + 75, y + 46)
            d.add(d.text(name, x + 75, y + 110, 2, P.SNOW, anchor="middle"))
    # cloud node
    cl = (500, 80)
    d.add(icon_markup("cloud", 8, cl[0] - 40, 42))
    d.add(d.text("FLASHCLOUD", cl[0], 128, 2, P.SNOW, anchor="middle"))
    # hub
    d.add(f'<rect x="{hub[0] - 40}" y="{hub[1] - 28}" width="80" height="56" fill="{P.BLACK}" stroke="{P.GOLD}" stroke-width="3"/>')
    d.add(icon_markup("wifi", 4, hub[0] - 20, hub[1] - 20))
    d.add(d.text("FLASHHUB", hub[0], hub[1] + 40, 2, P.GOLD, anchor="middle"))
    # wireless arcs
    d.keyframes("ar", "0%{opacity:0}30%{opacity:.9}100%{opacity:0}")
    for k, r in enumerate((54, 74, 94)):
        d.add(f'<path d="M{hub[0] - r} {hub[1] - 6}A{r} {r} 0 0 1 {hub[0] + r} {hub[1] - 6}" fill="none" stroke="{P.GOLD}" stroke-width="3" stroke-dasharray="6 6" style="animation:ar 2.4s linear {k * 0.4:.1f}s infinite"/>')
    # links + packets
    links = [("ANDROID", hub, 0.0), (hub, "IOS", 1.2), ("WINDOWS", hub, 2.4), (hub, "MACOS", 3.6), (hub, cl, 0.6), (cl, hub, 3.0)]
    for i, (a, b, delay) in enumerate(links):
        pa = centre[a] if isinstance(a, str) else a
        pb = centre[b] if isinstance(b, str) else b
        d.add(f'<path d="M{pa[0]} {pa[1]}L{pb[0]} {pb[1]}" stroke="{P.KHAKI}" stroke-width="2" stroke-dasharray="4 8" opacity=".5"/>')
        d.keyframes(f"pk{i}", f"0%{{transform:translate({pa[0] - 8}px,{pa[1] - 8}px);opacity:0}}10%{{opacity:1}}90%{{opacity:1}}"
                              f"100%{{transform:translate({pb[0] - 8}px,{pb[1] - 8}px);opacity:0}}")
        d.add(f'<g style="animation:pk{i} 4.8s linear {delay}s infinite"><rect width="16" height="16" fill="{P.GOLD}"/><rect x="3" y="3" width="10" height="3" fill="{P.BLACK}"/><rect x="3" y="8" width="7" height="3" fill="{P.BLACK}"/></g>')
    # QR pairing
    qx, qy = 36, 350
    d.add(panel(18, 334, 232, 92, fill=P.PANEL_LT, alpha=0.95, rivets=False))
    d.add(_qr(qx + 8, qy, 6, 9, 11))
    d.keyframes("qs", "0%,100%{transform:translateY(0)}50%{transform:translateY(64px)}")
    d.add(f'<rect x="{qx + 2}" y="{qy}" width="76" height="3" fill="{P.OLIVE_LT}" style="animation:qs 2.4s linear infinite"/>')
    d.add(d.text("QR PAIRING", 148, 352, 2, P.GOLD))
    d.add(d.text("ILLUSTRATIVE", 148, 376, 1, P.BLUE_LT))
    d.add(d.text("NOT A REAL CODE", 148, 390, 1, P.BLUE_LT))
    # status
    d.add(panel(W - 250, 334, 232, 92, fill=P.PANEL_LT, alpha=0.95, rivets=False))
    d.add(d.text("STATUS", W - 232, 348, 2, P.GOLD))
    d.add(d.text("IN DEVELOPMENT", W - 232, 372, 2, P.SNOW))
    d.add(d.text("FINAL-YEAR PROJECT", W - 232, 396, 1, P.KHAKI))
    d.add(f'<rect x="3" y="3" width="{W - 6}" height="{H - 6}" fill="none" stroke="{P.KHAKI}" stroke-width="2"/>')
    return d


def flashdrop_modules(modules: list[dict], status: dict[str, str]) -> Doc:
    """Module status board. ``status`` maps module name -> PLANNED | IN PROGRESS | COMPLETED."""
    icons = {"FlashHub": "chip", "FlashSend": "up", "FlashReceive": "down", "FlashGroup": "nodes", "FlashCloud": "cloud", "FlashAI": "spark"}
    cols, tw, th, gap = 3, 316, 130, 10
    rows = (len(modules) + cols - 1) // cols
    H = 40 + rows * (th + gap) + 8
    W = cols * tw + (cols - 1) * gap + 20
    d = Doc(W, H, "FlashDrop module status board",
            "Status board for the six FlashDrop modules: " + ", ".join(f"{m['name']} {status.get(m['name'], 'PLANNED').lower()}" for m in modules) + ".")
    d.add(f'<rect width="{W}" height="{H}" fill="{P.PANEL}"/>')
    d.add(d.text("MODULE STATUS BOARD", 14, 12, 2, P.GOLD))
    d.add(d.text("FROM THE PROJECT CONFIG · DEFAULT: PLANNED", W - 14, 16, 1, P.BLUE_LT, anchor="end"))
    d.keyframes("pl", "0%,100%{opacity:1}50%{opacity:.55}")
    for i, m in enumerate(modules):
        r, c = divmod(i, cols)
        x0, y0 = 10 + c * (tw + gap), 40 + r * (th + gap)
        st = status.get(m["name"], "PLANNED")
        bg, fg = STATUS_STYLE[st]
        d.add(panel(x0, y0, tw, th, fill=P.PANEL_LT, alpha=0.95, rivets=False))
        d.add(icon_markup(icons.get(m["name"], "chip"), 4, x0 + 16, y0 + 16))
        d.add(d.text(m["name"].upper(), x0 + 70, y0 + 18, 3, P.SNOW))
        for k, ln in enumerate(wrap(m["desc"].upper(), 1, tw - 90)[:2]):
            d.add(d.text(ln, x0 + 70, y0 + 48 + k * 14, 1, P.KHAKI))
        pw = text_width(st, 2) + 20
        anim = ' style="animation:pl 1.6s ease-in-out infinite"' if st == "IN PROGRESS" else ""
        d.add(f'<g{anim}><rect x="{x0 + 16}" y="{y0 + th - 38}" width="{pw}" height="24" fill="{bg}"/>' + d.text(st, x0 + 26, y0 + th - 32, 2, fg) + "</g>")
    return d


PROJECT_ART = {
    "resume-analyzer": resume_analyzer,
    "cyber-detective": cyber_detective,
    "interview-guide": interview_guide,
    "ai-vision": ai_vision,
    "chatbot": chatbot,
    "technova": technova,
}


def flashdrop_card() -> Doc:
    """Compact FlashDrop card art for the project grid (mirrors the full centre in miniature)."""
    d = Doc(CW, CH, "Illustration: FlashDrop", "Pixel art: a phone and a laptop exchange a file through a wireless link.")
    _scene(d, P.GOLD, "FEATURED", 55)
    d.add(_phone(60, 50, 50, 90))
    d.add(_laptop(300, 54, 130, 80))
    d.keyframes("fl", "0%{transform:translateX(0);opacity:0}15%{opacity:1}85%{opacity:1}100%{transform:translateX(166px);opacity:0}")
    d.add(f'<g style="animation:fl 2.6s linear infinite"><rect x="124" y="84" width="16" height="16" fill="{P.GOLD}"/><rect x="127" y="88" width="10" height="3" fill="{P.BLACK}"/></g>')
    d.add(f'<path d="M122 108H300" stroke="{P.KHAKI}" stroke-width="2" stroke-dasharray="4 8" opacity=".6"/>')
    d.add(icon_markup("wifi", 4, 202, 40))
    d.add(d.text("CONCEPT ART", 240, 190, 1, P.BLUE_LT, anchor="middle"))
    return d
