"""Original 11x16 pixel-art soldier icon used as a decorative walker (standard library only).

Kept separate from panels.py so the GitHub-stats script can draw it without numpy/OpenCV.
It is original artwork, not the photographic sprite.
"""
from __future__ import annotations

from . import palette as P
from .svgkit import Doc, sprite


def pixel_soldier_icon(x: float, y: float, px: int = 2, frame_ab: bool = True) -> str:
    """Decorative 11x16 pixel-art soldier icon (original art, not the photo sprite)."""
    base = ["....KKK....",
            "...KGGGK...",
            "...KSSSK...",
            "...KBBBK...",
            "....SSS....",
            "..KKOOOKK..",
            ".KOOOOOOOK.",
            ".KOOFFOOOK.",
            ".KOOOOOOOK.",
            "..OOOOOOO.."]
    legA = ["..OO...OO..", "..OO...OO..", "..KK...KK.."]
    legB = ["...OO.OO...", "..OO...OO..", ".KK.....KK."]
    pal = {"K": P.BLACK, "G": P.OLIVE_LT, "S": P.KHAKI, "B": P.BLACK, "O": P.OLIVE, "F": P.SAFFRON}
    return (sprite(base + legA, pal, px, x, y, 'class="ps1"') + sprite(base + legB, pal, px, x, y, 'class="ps2"'))


def soldier_icon_css(d: Doc) -> None:
    d.keyframes("psa", "0%,49%{opacity:1}50%,100%{opacity:0}")
    d.keyframes("psb", "0%,49%{opacity:0}50%,100%{opacity:1}")
    d.css(".ps1{animation:psa .5s steps(1) infinite}.ps2{animation:psb .5s steps(1) infinite}")
