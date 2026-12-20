"""Original 10x10 pixel pictograms (no third-party logos) and small icon SVGs.

Every pictogram is drawn from primitives in code, so it is original artwork. The same grids
feed the navigation buttons, the contact icons and the skill tiles.
"""
from __future__ import annotations

from . import palette as P
from .svgkit import Doc, sprite

N = 10
PAL = {"S": P.KHAKI, "G": P.GOLD, "W": P.SNOW, "B": P.BLUE_LT, "O": P.OLIVE_LT, "K": P.BLACK, "F": P.FOREST_LT, "R": P.BROWN}


class Grid:
    def __init__(self, n: int = N):
        self.n = n
        self.c = [["."] * n for _ in range(n)]

    def set(self, x: int, y: int, ch: str) -> "Grid":
        if 0 <= x < self.n and 0 <= y < self.n:
            self.c[y][x] = ch
        return self

    def rect(self, x0, y0, x1, y1, ch, fill=False) -> "Grid":
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if fill or x in (x0, x1) or y in (y0, y1):
                    self.set(x, y, ch)
        return self

    def line(self, x0, y0, x1, y1, ch) -> "Grid":
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.set(x0, y0, ch)
            if (x0, y0) == (x1, y1):
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy
        return self

    def disc(self, cx, cy, r, ch, fill=True) -> "Grid":
        for y in range(self.n):
            for x in range(self.n):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if (d <= r * r) and (fill or d >= (r - 1) ** 2):
                    self.set(x, y, ch)
        return self

    def rows(self) -> list[str]:
        return ["".join(r) for r in self.c]


def _terminal():
    g = Grid().rect(0, 1, 9, 8, "S").line(0, 3, 9, 3, "S")
    g.set(2, 5, "G").set(3, 6, "G").set(2, 7, "G").line(5, 7, 7, 7, "G")
    return g


def _nodes():
    g = Grid()
    L, M, R_ = [(1, 2), (1, 7)], [(4, 0), (4, 4), (4, 8)], [(8, 3), (8, 6)]
    for a in L:
        for b in M:
            g.line(a[0], a[1], b[0] + 1, b[1], "S")
    for a in M:
        for b in R_:
            g.line(a[0] + 1, a[1], b[0], b[1], "S")
    for x, y in L + M + R_:
        g.rect(x - (1 if x > 0 else 0), y, x, y + 1, "G", fill=True)
    return g


def _chat():
    g = Grid().rect(0, 1, 9, 6, "S").set(2, 7, "S").set(3, 8, "S").set(1, 7, "S")
    g.set(2, 4, "G").set(4, 4, "G").set(6, 4, "G")
    return g


def _spark():
    g = Grid()
    g.line(4, 0, 4, 9, "G").line(0, 4, 9, 4, "G")
    g.line(2, 2, 6, 6, "S").line(6, 2, 2, 6, "S")
    g.rect(3, 3, 5, 5, "W", fill=True)
    g.set(8, 8, "S").set(1, 8, "S").set(8, 1, "S")
    return g


def _table():
    g = Grid().rect(0, 1, 9, 8, "S")
    g.rect(1, 2, 8, 3, "G", fill=True).line(0, 5, 9, 5, "S").line(3, 1, 3, 8, "S").line(6, 1, 6, 8, "S")
    return g


def _chart():
    g = Grid().line(0, 0, 0, 9, "S").line(0, 9, 9, 9, "S")
    g.rect(2, 6, 3, 8, "G", fill=True).rect(5, 3, 6, 8, "G", fill=True).rect(8, 1, 9, 8, "S", fill=True)
    return g


def _text():
    g = Grid().line(0, 1, 9, 1, "S").line(0, 3, 6, 3, "S").line(0, 5, 8, 5, "S").line(0, 7, 4, 7, "S")
    g.line(1, 3, 4, 3, "G").line(5, 5, 7, 5, "G")
    g.set(8, 8, "W").set(9, 8, "W")
    return g


def _branch():
    g = Grid().line(2, 1, 2, 8, "S").line(2, 5, 7, 3, "S")
    for x, y in ((2, 1), (2, 8), (7, 3)):
        g.rect(x - 1, y - 1, x + 1, y + 1, "G", fill=True)
    return g


def _cloud():
    g = Grid().disc(2.5, 6, 2, "S").disc(5, 4, 3, "S").disc(7.5, 6, 2, "S").rect(2, 5, 7, 8, "S", fill=True)
    g.rect(2, 7, 7, 7, "W")
    return g


def _window():
    g = Grid().rect(0, 1, 9, 8, "S").line(0, 3, 9, 3, "S")
    g.set(1, 2, "G").set(2, 2, "G").rect(2, 5, 7, 6, "G", fill=True)
    return g


def _database():
    g = Grid().rect(2, 0, 7, 1, "G", fill=True).rect(1, 2, 8, 8, "S").line(2, 4, 7, 4, "G").line(2, 6, 7, 6, "G")
    g.rect(2, 9, 7, 9, "S")
    return g


def _matrix():
    g = Grid().line(1, 0, 0, 0, "S").line(0, 0, 0, 9, "S").line(0, 9, 1, 9, "S").line(8, 0, 9, 0, "S").line(9, 0, 9, 9, "S").line(8, 9, 9, 9, "S")
    for x in (2, 4, 6):
        for y in (2, 4, 6):
            g.set(x, y, "G" if x == y else "S")
    return g


def _mic():
    g = Grid().rect(3, 0, 6, 5, "S", fill=True).rect(4, 1, 5, 4, "G", fill=True)
    g.line(1, 3, 1, 5, "S").line(8, 3, 8, 5, "S").line(1, 6, 8, 6, "S").line(4, 7, 5, 7, "S").line(4, 8, 5, 8, "S").line(2, 9, 7, 9, "S")
    return g


def _shield():
    g = Grid().rect(1, 0, 8, 5, "S").line(1, 5, 4, 9, "S").line(8, 5, 5, 9, "S")
    g.line(4, 2, 4, 6, "G").line(5, 2, 5, 6, "G").line(3, 3, 6, 3, "G")
    return g


def _doc():
    g = Grid().rect(1, 0, 8, 9, "S").line(3, 2, 6, 2, "G").line(3, 4, 6, 4, "S").line(3, 6, 6, 6, "S").set(3, 8, "G").set(4, 8, "G")
    return g


def _eye():
    g = Grid().line(0, 4, 3, 1, "S").line(3, 1, 6, 1, "S").line(6, 1, 9, 4, "S").line(0, 4, 3, 7, "S").line(3, 7, 6, 7, "S").line(6, 7, 9, 4, "S")
    g.rect(4, 3, 5, 5, "G", fill=True)
    return g


def _globe():
    g = Grid().disc(4.5, 4.5, 4.5, "S", fill=False).line(0, 4, 9, 4, "S").line(4, 0, 4, 9, "S")
    g.set(2, 2, "G").set(6, 6, "G")
    return g


def _play():
    g = Grid().rect(0, 1, 9, 8, "S")
    g.line(3, 3, 3, 6, "G").line(4, 3, 4, 6, "G").line(5, 4, 5, 5, "G").set(6, 4, "G")
    return g


def _code():
    g = Grid().line(3, 2, 0, 4, "S").line(0, 5, 3, 7, "S").line(6, 2, 9, 4, "S").line(9, 5, 6, 7, "S")
    g.line(5, 1, 4, 8, "G")
    return g


def _mail():
    g = Grid().rect(0, 1, 9, 8, "S").line(0, 1, 4, 5, "G").line(9, 1, 5, 5, "G")
    return g


def _github():
    g = Grid().disc(4.5, 5, 4, "S").rect(1, 0, 2, 2, "S", fill=True).rect(7, 0, 8, 2, "S", fill=True)
    g.rect(2, 4, 3, 5, "K", fill=True).rect(6, 4, 7, 5, "K", fill=True).line(4, 7, 5, 7, "K")
    return g


def _linkedin():
    g = Grid().rect(0, 0, 9, 9, "S")
    g.rect(2, 4, 2, 7, "W", fill=True).set(2, 2, "W").rect(4, 4, 4, 7, "W", fill=True).line(5, 4, 7, 4, "W").line(7, 5, 7, 7, "W")
    return g


def _up():
    g = Grid().line(4, 0, 0, 4, "G").line(5, 0, 9, 4, "G").rect(3, 4, 6, 9, "G", fill=True)
    return g


def _down():
    g = Grid().line(4, 9, 0, 5, "G").line(5, 9, 9, 5, "G").rect(3, 0, 6, 5, "G", fill=True)
    return g


def _cap():
    g = Grid().line(4, 1, 0, 3, "S").line(5, 1, 9, 3, "S").line(0, 3, 4, 5, "S").line(9, 3, 5, 5, "S")
    g.rect(2, 5, 7, 7, "G").line(9, 3, 9, 7, "G")
    return g


def _medal():
    g = Grid().rect(2, 0, 3, 3, "B", fill=True).rect(6, 0, 7, 3, "B", fill=True).disc(4.5, 6.3, 3.2, "G")
    g.rect(4, 5, 5, 7, "W", fill=True)
    return g


def _flag():
    g = Grid().line(1, 0, 1, 9, "S").rect(2, 1, 8, 2, "G", fill=True).rect(2, 3, 8, 4, "W", fill=True).rect(2, 5, 8, 6, "O", fill=True)
    return g


def _wifi():
    g = Grid().line(1, 4, 4, 1, "S").line(4, 1, 7, 4, "S").line(3, 6, 4, 5, "S").line(4, 5, 5, 6, "S").set(4, 8, "G")
    return g


def _folder():
    g = Grid().rect(0, 2, 9, 8, "S").line(0, 2, 3, 2, "G").rect(1, 4, 8, 4, "G")
    return g


def _chip():
    g = Grid().rect(2, 2, 7, 7, "S").rect(4, 4, 5, 5, "G", fill=True)
    for k in (3, 4, 5, 6):
        g.set(k, 1, "S").set(k, 8, "S").set(1, k, "S").set(8, k, "S")
    return g


ICONS = {n[1:]: f for n, f in list(globals().items()) if n.startswith("_") and callable(f) and n not in ("_c",) and n[1:] in
         "terminal nodes chat spark table chart text branch cloud window database matrix mic shield doc eye globe play code mail github linkedin up down cap medal flag wifi folder chip".split()}


def rows(name: str) -> list[str]:
    return ICONS[name]().rows()


def icon_markup(name: str, px: int, x: float = 0, y: float = 0, extra: str = "") -> str:
    return sprite(rows(name), PAL, px, x, y, extra)


def icon_svg(name: str, px: int = 2, title: str | None = None) -> Doc:
    pad = 3
    size = N * px + 2 * pad
    d = Doc(size, size, title or name.title(), f"Pixel icon: {name}.")
    d.add(f'<rect width="{size}" height="{size}" fill="{P.PANEL}"/><rect x=".5" y=".5" width="{size - 1}" height="{size - 1}" fill="none" stroke="{P.KHAKI}" stroke-opacity=".5"/>')
    d.add(icon_markup(name, px, pad, pad))
    return d


ICON_FILES = ["github", "linkedin", "mail", "code", "play", "globe", "up", "folder"]
