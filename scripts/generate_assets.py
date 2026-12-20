#!/usr/bin/env python3
"""Generate every static asset of THE HIMALAYAN AI FRONTIER (SVG panels, sprites, environments).

    python scripts/generate_assets.py                      # everything except the WebP animations
    python scripts/generate_assets.py --only sections icons
    python scripts/generate_assets.py --list

Groups: sections, icons, effects, backgrounds, environments, sprites, projects.
Requires numpy, opencv-python-headless and Pillow (the SVG panels embed small pixel-art PNGs).
Files are rewritten only when their bytes change, so repeated runs leave git clean.

The WebP character animations are produced by generate_animations.py; GitHub statistics images
by update_github_stats.py. FlashDrop module status comes from the README config block
(see arcade/config.py); the default is PLANNED for every module.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

A = ROOT / "assets"
changed: list[str] = []


def put(path: Path, data: bytes | str) -> None:
    data = data.encode("utf-8") if isinstance(data, str) else data
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == data:
        return
    path.write_bytes(data)
    changed.append(str(path.relative_to(ROOT)))


def load() -> dict:
    return json.loads((ROOT / "data" / "portfolio.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------
def g_sections(D: dict) -> None:
    from arcade import panels, sections as S
    out = A / "sections"
    put(out / "hero.svg", panels.hero(D["profile"]).render())
    for n in range(2, 10):
        put(out / f"level-{n:02d}.svg", panels.level_banner(n).render())
    for n in range(1, 9):
        label = panels.LEVELS[n + 1]["title"]
        put(out / f"transition-{n:02d}-{n + 1:02d}.svg", panels.transition(n, n + 1, label).render())
    put(out / "experience-road.svg", S.experience_road(D["experience"]).render())
    put(out / "education-path.svg", S.education_path(D["education"]).render())
    put(out / "certification-badges.svg", S.certification_badges(D["certifications"]).render())
    put(out / "skills-board.svg", S.skills_board(D["skills"]["categories"], S.SKILL_ICONS).render())
    put(out / "footer.svg", S.footer(D["profile"]["tagline"], D["profile"]["name"]).render())


def g_icons(D: dict) -> None:
    from arcade import icons, sections as S
    from arcade.pixsoldier import pixel_soldier_icon, soldier_icon_css
    from arcade.svgkit import Doc
    for key, label, icon, _anchor in S.NAV:
        put(A / "icons" / f"nav-{key}.svg", S.nav_button(label, icon).render())
    for name in icons.ICON_FILES:
        put(A / "icons" / f"icon-{name}.svg", icons.icon_svg(name, 2).render())
    d = Doc(26, 36, "Pixel soldier icon", "Original pixel-art soldier icon with a two-frame walk cycle.")
    soldier_icon_css(d)
    d.add(pixel_soldier_icon(2, 2, 2))
    put(A / "icons" / "soldier-walker.svg", d.render())


def g_effects(D: dict) -> None:
    import io
    import numpy as np
    from PIL import Image
    from arcade import sections as S
    from arcade.raster import fx
    put(A / "effects" / "divider.svg", S.divider().render())
    put(A / "effects" / "loader.svg", S.loader().render())

    def sheet(frames: list, name: str, k: int = 3) -> None:
        tiles = []
        for art in frames:
            rgb, a = art.upscale(k)
            tiles.append(np.dstack([rgb, a * 255]).astype(np.uint8))
        im = Image.fromarray(np.concatenate(tiles, axis=1), "RGBA")
        buf = io.BytesIO()
        im.quantize(colors=64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(buf, format="PNG", optimize=True)
        put(A / "effects" / name, buf.getvalue())

    ex = []
    for i in range(8):
        art = fx.Art(48, 48)
        fx.explosion(art, 24, 26, i / 7, 1.2)
        ex.append(art)
    sheet(ex, "explosion-sheet.png")
    sm = []
    for i in range(6):
        art = fx.Art(32, 40)
        fx.smoke_puff(art, 14, 34, i / 5, 1.6)
        sm.append(art)
    sheet(sm, "smoke-sheet.png")
    mz = []
    for sz in (0.7, 1.0, 1.3):
        art = fx.Art(40, 28)
        fx.muzzle_flash(art, 12, 14, 0.0, sz)
        mz.append(art)
    sheet(mz, "muzzle-flash-sheet.png")


def g_backgrounds(D: dict) -> None:
    from arcade import sections as S
    for kind in ("day", "dusk", "night"):
        put(A / "backgrounds" / f"mountains-{kind}.svg", S.mountain_panorama(kind).render())


def g_environments(D: dict) -> None:
    from arcade import panels
    from arcade.raster.envs import ENVS
    for key in ENVS:
        put(A / "environments" / f"{key.replace('_', '-')}.png", panels.env_png(key, 130, 96))


def g_sprites(D: dict) -> None:
    import io
    from PIL import Image
    from arcade import panels
    ims = []
    for pose in panels.POSES:
        data, w, h = panels.sprite_png(pose, 300, None)
        put(A / "sprites" / f"soldier-{pose}.png", data)
        ims.append(Image.open(io.BytesIO(data)).convert("RGBA"))
    total_w = sum(i.width for i in ims) + 16 * (len(ims) + 1)
    sheet = Image.new("RGBA", (total_w, 332), (0, 0, 0, 0))
    x = 16
    for im in ims:
        sheet.paste(im, (x, 332 - im.height - 8), im)
        x += im.width + 16
    buf = io.BytesIO()
    sheet.quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(buf, format="PNG", optimize=True)
    put(A / "sprites" / "soldier-sheet.png", buf.getvalue())


def g_projects(D: dict) -> None:
    from arcade import config, projects as PR
    cfg = config.read_config(ROOT)
    status, warns = config.flashdrop_status([m["name"] for m in D["flashdrop"]["modules"]], cfg)
    for w in warns:
        print("warning:", w, file=sys.stderr)
    out = A / "projects"
    for key, fn in PR.PROJECT_ART.items():
        put(out / f"{key}.svg", fn().render())
    put(out / "flashdrop-card.svg", PR.flashdrop_card().render())
    put(out / "flashdrop-command-centre.svg", PR.flashdrop_centre().render())
    put(out / "flashdrop-modules.svg", PR.flashdrop_modules(D["flashdrop"]["modules"], status).render())


GROUPS = {"sections": g_sections, "icons": g_icons, "effects": g_effects, "backgrounds": g_backgrounds,
          "environments": g_environments, "sprites": g_sprites, "projects": g_projects}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", nargs="*", choices=sorted(GROUPS), default=[])
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        print("\n".join(GROUPS))
        return 0
    D = load()
    for name, fn in GROUPS.items():
        if a.only and name not in a.only:
            continue
        fn(D)
        print(f"{name}: done", flush=True)
    print(f"{len(changed)} file(s) written" + (":" if changed else "; everything already up to date"))
    for c in changed:
        print("  ", c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
