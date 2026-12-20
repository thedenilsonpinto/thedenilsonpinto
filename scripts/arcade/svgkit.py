"""Tiny SVG toolkit for the arcade panels (standard library only).

What GitHub allows in a README image: plain SVG with <style> keyframes or SMIL. No scripts,
no external files, no web fonts. Every document built here follows those rules, carries a
<title>/<desc>, and switches animation off for visitors who prefer reduced motion.
"""
from __future__ import annotations

import base64
import io
from pathlib import Path
from xml.sax.saxutils import escape

from . import palette as P
from .pixfont import char_paths, text_path, text_width

REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.rv{opacity:1!important}}"


def n(v: float) -> str:
    """Compact number formatting."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


class Doc:
    def __init__(self, w: int, h: int, title: str, desc: str = "", crisp: bool = True):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.crisp = crisp
        self._css: list[str] = []
        self._defs: list[str] = []
        self._body: list[str] = []
        self._uid = 0

    # --- structure -------------------------------------------------------------
    def uid(self, prefix: str = "i") -> str:
        self._uid += 1
        return f"{prefix}{self._uid}"

    def css(self, *rules: str) -> "Doc":
        self._css += rules
        return self

    def keyframes(self, name: str, body: str) -> "Doc":
        self._css.append(f"@keyframes {name}{{{body}}}")
        return self

    def defs(self, *xml: str) -> "Doc":
        self._defs += xml
        return self

    def add(self, *xml: str) -> "Doc":
        self._body += xml
        return self

    # --- primitives ------------------------------------------------------------
    def rect(self, x, y, w, h, fill, extra: str = "") -> str:
        return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{fill}"{(" " + extra) if extra else ""}/>'

    def text(self, s: str, x: float, y: float, px: int = 3, fill: str = P.SNOW, shadow: str | None = None,
             anchor: str = "start", gap: int = 1, extra: str = "") -> str:
        d, _ = text_path(s, x, y, px, gap, anchor)
        out = ""
        if shadow:
            off = max(1, px // 3)
            ds, _ = text_path(s, x + off, y + off, px, gap, anchor)
            out += f'<path d="{ds}" fill="{shadow}"/>'
        return out + f'<path d="{d}" fill="{fill}"{(" " + extra) if extra else ""}/>'

    def typed(self, s: str, x: float, y: float, px: int, fill: str, delay: float, step: float = 0.05,
              shadow: str | None = None, anchor: str = "start", cls: str = "rv") -> str:
        """Per-character staggered reveal (opacity pop). Needs the 'pop' keyframes (added on demand)."""
        self.keyframes("pop", "0%{opacity:0}100%{opacity:1}")
        self.css(f".{cls}{{animation:pop .1s linear both}}")  # visible by default; only animated renderers start from 0
        out = []
        glyphs = [c for c in s if c != " "]  # char_paths skips spaces; keep indices aligned
        off = max(1, px // 3)
        for i, (d, _x) in enumerate(char_paths(s, x, y, px, 1, anchor)):
            dl = f"{delay + i * step:.2f}s"
            if shadow:
                ds, _w = text_path(glyphs[i], _x + off, y + off, px)
                out.append(f'<path class="{cls}" style="animation-delay:{dl}" d="{ds}" fill="{shadow}"/>')
            out.append(f'<path class="{cls}" style="animation-delay:{dl}" d="{d}" fill="{fill}"/>')
        return "".join(out)

    def image(self, png: bytes, x: float, y: float, w: float, h: float, extra: str = "", mime: str = "image/png") -> str:
        b64 = base64.b64encode(png).decode()
        return (f'<image x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" preserveAspectRatio="none" '
                f'{extra + " " if extra else ""}href="data:{mime};base64,{b64}"/>')

    # --- output ----------------------------------------------------------------
    def render(self) -> str:
        css = "".join(self._css) + REDUCED
        rendering = ' shape-rendering="crispEdges"' if self.crisp else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'role="img" aria-labelledby="t d"{rendering}>'
                f'<title id="t">{escape(self.title)}</title><desc id="d">{escape(self.desc)}</desc>'
                f"<style>{css}</style><defs>{''.join(self._defs)}</defs>{''.join(self._body)}</svg>")

    def save(self, path: Path | str) -> int:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = self.render().encode()
        path.write_bytes(data)
        return len(data)


# --- pixel sprites ----------------------------------------------------------------

def sprite(grid: list[str], pal: dict[str, str], px: int, x: float, y: float, extra: str = "") -> str:
    """Draw a character-grid sprite as one <path> per colour. '.' and ' ' are transparent."""
    by: dict[str, list[str]] = {}
    for r, row in enumerate(grid):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch in pal:
                e = c
                while e < len(row) and row[e] == ch:
                    e += 1
                by.setdefault(ch, []).append(f"M{c * px} {r * px}h{(e - c) * px}v{px}h-{(e - c) * px}z")
                c = e
            else:
                c += 1
    paths = "".join(f'<path d="{"".join(v)}" fill="{pal[k]}"/>' for k, v in by.items())
    return f'<g transform="translate({n(x)} {n(y)})"{(" " + extra) if extra else ""}>{paths}</g>'


def sprite_size(grid: list[str], px: int) -> tuple[int, int]:
    return max(len(r) for r in grid) * px, len(grid) * px


# --- military panel ---------------------------------------------------------------

def panel(x: float, y: float, w: float, h: float, px: int = 4, fill: str = P.PANEL, line: str = P.KHAKI,
          alpha: float = 1.0, rivets: bool = True) -> str:
    """Arcade/military panel: notched corners, double stroke, corner rivets. Returns SVG markup."""
    x, y, w, h = round(x), round(y), round(w), round(h)
    notch = px
    outer = (f"M{x + notch} {y}h{w - 2 * notch}v{notch}h{notch}v{h - 2 * notch}h-{notch}v{notch}h-{w - 2 * notch}"
             f"v-{notch}h-{notch}v-{h - 2 * notch}h{notch}z")
    inner = (f"M{x + notch + 2} {y + 2}h{w - 2 * notch - 4}v{notch}h{notch}v{h - 2 * notch - 4}h-{notch}v{notch}h-{w - 2 * notch - 4}"
             f"v-{notch}h-{notch}v-{h - 2 * notch - 4}h{notch}z")
    s = f'<path d="{outer}" fill="{fill}" fill-opacity="{n(alpha)}"/>'
    s += f'<path d="{outer}" fill="none" stroke="{line}" stroke-width="2"/>'
    s += f'<path d="{inner}" fill="none" stroke="{line}" stroke-opacity=".35" stroke-width="1"/>'
    if rivets:
        for rx, ry in ((x + 7, y + 7), (x + w - 9, y + 7), (x + 7, y + h - 9), (x + w - 9, y + h - 9)):
            s += f'<rect x="{rx}" y="{ry}" width="2" height="2" fill="{P.GOLD}"/>'
    return s


def png_bytes(img) -> bytes:
    """PIL image -> PNG bytes (optimised)."""
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


__all__ = ["Doc", "sprite", "sprite_size", "panel", "n", "text_path", "text_width", "png_bytes", "P"]
