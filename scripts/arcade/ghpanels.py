"""Arcade-styled GitHub statistics panels (standard library only).

Every number drawn here comes from ``assets/github/stats.json`` / ``calendar.json`` written by
``scripts/update_github_stats.py`` from the GitHub GraphQL API. Nothing is estimated. When no
data exists yet the panels say so instead of inventing values.
"""
from __future__ import annotations

import random

from . import palette as P
from .pixfont import text_width
from .pixsoldier import pixel_soldier_icon, soldier_icon_css
from .svgkit import Doc, panel

LEVEL_FILL = {"NONE": P.PANEL_LT, "FIRST_QUARTILE": P.OLIVE, "SECOND_QUARTILE": P.OLIVE_LT, "THIRD_QUARTILE": P.GOLD, "FOURTH_QUARTILE": P.KHAKI}
LANG_COLORS = [P.GOLD, P.OLIVE_LT, P.BLUE_LT, P.KHAKI, P.BROWN, P.FOREST_LT, P.BLUE, P.KHAKI_DK]


def _mountains(w: int, h: int, seed: int, a: str, b: str) -> str:
    r = random.Random(seed)
    out = []
    for col, lo, hi, step in ((b, 0.35, 0.95, (22, 50)), (a, 0.2, 0.6, (16, 36))):
        pts, x = [(0, h)], 0.0
        while x < w + 40:
            pts.append((x, h - r.uniform(lo, hi) * h))
            x += r.uniform(*step)
        pts.append((w, h))
        out.append('<path d="M' + "L".join(f"{int(px)} {int(py)}" for px, py in pts) + f'z" fill="{col}"/>')
    return "".join(out)


def _base(w: int, h: int, title: str, desc: str, seed: int) -> Doc:
    d = Doc(w, h, title, desc)
    d.add(f'<rect width="{w}" height="{h}" fill="{P.PANEL}"/>')
    d.add(f'<g transform="translate(0 {h - 60})" opacity=".5">{_mountains(w, 60, seed, P.FOREST_DK, P.BLUE_XDK)}</g>')
    d.add(f'<rect x="3" y="3" width="{w - 6}" height="{h - 6}" fill="none" stroke="{P.KHAKI}" stroke-width="2"/>')
    return d


def _stamp(data: dict) -> str:
    return f"UPDATED {data.get('generated_at', 'N/A')}".upper()


def placeholder(title: str, what: str, w: int, h: int) -> Doc:
    d = _base(w, h, title, f"Placeholder: {what} will appear after the first GitHub Pulse run. No data is shown until then.", 3)
    d.add(d.text(title.upper(), 24, 20, 2, P.GOLD))
    d.add(d.text("AWAITING FIRST PULSE RUN", w // 2, h // 2 - 10, 2, P.SNOW, anchor="middle"))
    d.add(d.text("NO DATA SHOWN UNTIL THEN", w // 2, h // 2 + 18, 1, P.BLUE_LT, anchor="middle"))
    return d


def stats(data: dict) -> Doc:
    W, H = 1000, 250
    d = _base(W, H, "GitHub scoreboard",
              f"GitHub statistics for {data.get('login', '')}: {data['repos']} public repositories, {data['stars']} stars, {data['followers']} followers, "
              f"{data['contributions_year']} contributions in the last year ({data['commits_year']} commits, {data['prs_year']} pull requests, {data['issues_year']} issues). "
              f"{_stamp(data).capitalize()}.", 5)
    d.add(d.text("SCOREBOARD", 24, 18, 3, P.GOLD))
    d.add(d.text(_stamp(data), W - 24, 22, 1, P.BLUE_LT, anchor="end"))
    tiles = [
        ("PUBLIC REPOS", data["repos"]), ("TOTAL STARS", data["stars"]), ("FOLLOWERS", data["followers"]), (f"SINCE {data['first_year']}", data["contributions_total"]),
        ("CONTRIBUTIONS", data["contributions_year"]), ("COMMITS", data["commits_year"]), ("PULL REQUESTS", data["prs_year"]), ("ISSUES", data["issues_year"]),
    ]
    sub = {"CONTRIBUTIONS": "LAST 12 MONTHS", "COMMITS": "LAST 12 MONTHS", "PULL REQUESTS": "LAST 12 MONTHS", "ISSUES": "LAST 12 MONTHS"}
    tw, th, gap = 226, 82, 12
    d.keyframes("sb", "0%,100%{opacity:1}50%{opacity:.8}")
    for i, (lab, val) in enumerate(tiles):
        r, c = divmod(i, 4)
        x0, y0 = 24 + c * (tw + gap), 52 + r * (th + gap)
        d.add(panel(x0, y0, tw, th, fill=P.PANEL_LT, alpha=0.95, rivets=False))
        d.add(d.text(lab, x0 + 16, y0 + 12, 2, P.KHAKI))
        d.add(f'<g style="animation:sb {3 + i % 3}s ease-in-out infinite">' + d.text(f"{val:,}", x0 + 16, y0 + 34, 4, P.SNOW) + "</g>")
        if lab in sub:
            d.add(d.text(sub[lab], x0 + 16, y0 + 68, 1, P.BLUE_LT))
        elif lab.startswith("SINCE"):
            d.add(d.text("ALL-TIME CONTRIBUTIONS", x0 + 16, y0 + 68, 1, P.BLUE_LT))
    return d


def streak(data: dict) -> Doc:
    W, H = 490, 250
    d = _base(W, H, "Contribution streak",
              f"Current streak {data['streak_current']} days. Longest streak {data['streak_longest']} days ({data['streak_longest_range'] or 'no range'}). {_stamp(data).capitalize()}.", 7)
    d.add(d.text("STREAK", 24, 18, 3, P.GOLD))
    d.add(d.text(_stamp(data), W - 24, 22, 1, P.BLUE_LT, anchor="end"))
    cols = [("CURRENT", data["streak_current"], data.get("streak_current_range") or "NO ACTIVE STREAK"),
            ("LONGEST", data["streak_longest"], data.get("streak_longest_range") or "NONE YET")]
    for i, (lab, val, rng) in enumerate(cols):
        x0 = 24 + i * 222
        d.add(panel(x0, 58, 208, 130, fill=P.PANEL_LT, alpha=0.95, rivets=False))
        d.add(d.text(lab, x0 + 104, 72, 2, P.KHAKI, anchor="middle"))
        d.add(d.text(str(val), x0 + 104, 100, 6, P.SNOW, anchor="middle"))
        d.add(d.text("DAYS", x0 + 104, 148, 2, P.GOLD, anchor="middle"))
        d.add(d.text(rng.upper(), x0 + 104, 170, 1, P.BLUE_LT, anchor="middle"))
    return d


def languages(data: dict) -> Doc:
    langs = data.get("languages", [])[:6]
    W, H = 490, 250
    d = _base(W, H, "Top languages",
              "Top languages by bytes of code across public repositories: " + ", ".join(f"{l['name']} {l['pct']:.1f}%" for l in langs) + f". {_stamp(data).capitalize()}.", 9)
    d.add(d.text("TOP LANGUAGES", 24, 18, 3, P.GOLD))
    d.add(d.text(_stamp(data), W - 24, 22, 1, P.BLUE_LT, anchor="end"))
    y = 52
    for i, lg in enumerate(langs):
        d.add(d.text(lg["name"].upper(), 24, y, 2, P.SNOW))
        pct = f"{lg['pct']:.1f}%"
        d.add(d.text(pct, W - 24, y, 2, P.KHAKI, anchor="end"))
        bw = W - 48
        d.add(f'<rect x="24" y="{y + 17}" width="{bw}" height="7" fill="{P.PANEL_LT}"/>')
        d.add(f'<rect x="24" y="{y + 17}" width="{max(3, round(bw * lg["pct"] / 100))}" height="7" fill="{LANG_COLORS[i % len(LANG_COLORS)]}"/>')
        y += 31
    return d


def calendar(data: dict, weeks: list | None) -> Doc:
    """Contribution calendar from real day counts, with a decorative pixel soldier walking above it."""
    W = 1000
    cell, gap = 14, 4
    left, top = 26, 84
    H = top + 7 * (cell + gap) + 44
    if not weeks:
        d = _base(W, H, "Contribution calendar", "The contribution calendar will appear after the first GitHub Pulse run. No data is shown until then.", 11)
        d.add(d.text("CONTRIBUTION CALENDAR", 24, 18, 3, P.GOLD))
        d.add(f'<rect x="{left}" y="{top}" width="{W - 2 * left}" height="{7 * (cell + gap)}" fill="none" stroke="{P.KHAKI}" stroke-width="1" stroke-dasharray="6 6" opacity=".6"/>')
        d.add(d.text("AWAITING FIRST PULSE RUN", W // 2, top + 40, 2, P.SNOW, anchor="middle"))
        d.add(d.text("THE CALENDAR IS DRAWN FROM THE GITHUB API ONLY. NOTHING IS SHOWN UNTIL THEN.", W // 2, top + 72, 1, P.BLUE_LT, anchor="middle"))
        return d
    nweeks = len(weeks)
    total = sum(day["count"] for w in weeks for day in w)
    d = _base(W, H, "Contribution calendar", f"Contribution calendar for the last year: {total} contributions over {nweeks} weeks. Decorative pixel soldier walks above the grid; it does not change any value. {_stamp(data).capitalize()}.", 11)
    d.add(d.text("CONTRIBUTION CALENDAR", 24, 18, 3, P.GOLD))
    d.add(d.text(f"{total:,} CONTRIBUTIONS · LAST 12 MONTHS", W - 24, 22, 1, P.KHAKI, anchor="end"))
    cw = (W - 2 * left) / max(nweeks, 1)
    size = min(cell, int(cw - 3))
    by_level: dict[str, list[str]] = {}
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week):
            x = left + wi * cw
            y = top + di * (size + 4)
            by_level.setdefault(day["level"], []).append(f"M{x:.1f} {y}h{size}v{size}h-{size}z")
    for lvl, path in by_level.items():
        d.add(f'<path d="{"".join(path)}" fill="{LEVEL_FILL.get(lvl, P.PANEL_LT)}"/>')
    # walker (decorative): travels the lane above the grid
    soldier_icon_css(d)
    d.keyframes("wk", f"from{{transform:translateX({left - 30}px)}}to{{transform:translateX({W - left}px)}}")
    d.add(f'<g style="animation:wk 26s linear infinite">{pixel_soldier_icon(0, 46, 2)}</g>')
    d.add(f'<rect x="{left}" y="{top - 8}" width="{W - 2 * left}" height="1" fill="{P.KHAKI}" opacity=".3"/>')
    # legend
    lx = W - left - 5 * 20 - 90
    ly = top + 7 * (size + 4) + 10
    d.add(d.text("LESS", lx, ly, 1, P.BLUE_LT))
    for i, lvl in enumerate(("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")):
        d.add(f'<rect x="{lx + 34 + i * 20}" y="{ly - 3}" width="14" height="14" fill="{LEVEL_FILL[lvl]}"/>')
    d.add(d.text("MORE", lx + 34 + 5 * 20 + 6, ly, 1, P.BLUE_LT))
    d.add(d.text("DECORATIVE WALKER · VALUES COME FROM THE GITHUB API", left, ly, 1, P.BLUE_LT))
    return d
