#!/usr/bin/env python3
"""Arcade Asset Validator: static checks for the whole profile repository.

    python scripts/validate_assets.py            # run every check, exit 1 on any FAIL
    python scripts/validate_assets.py --online   # also HEAD-request external links (needs network)
    python scripts/validate_assets.py --json report.json

Checks: SVG well-formedness and safety, palette, animated WebP/GIF/PNG files and sizes, banner
dimensions, README local references and anchors, README fingerprint and freshness, resume facts
against data/resume_extract.txt, GitHub Actions workflows (YAML, permissions, loop guards, banned
legacy references, duplicate generators) and Python syntax.

Standard library only (PyYAML is used for workflow checks when it is installed). Pillow is used
for image checks when installed.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from arcade import config, palette  # noqa: E402

RESULTS: list[tuple[str, str, str]] = []  # (status, check, detail)
MAX_ANIM = 1024 * 1024
BANNED = re.compile(r"vampire|dracula|castle|summon\.py|summon\.yml|forge/|violet|midnight[- ]ai[- ]lab|Platane", re.I)
SVG_NS = "{http://www.w3.org/2000/svg}"


def rec(status: str, check: str, detail: str = "") -> None:
    RESULTS.append((status, check, detail))


def ok(check, detail=""): rec("PASS", check, detail)
def warn(check, detail=""): rec("WARN", check, detail)
def fail(check, detail=""): rec("FAIL", check, detail)


# ------------------------------------------------------------------------------------------ SVG
EXPECTED = {"assets/sections/hero.svg": (1000, 440), "assets/projects/flashdrop-command-centre.svg": (1000, 440)}
for _n in range(2, 10):
    EXPECTED[f"assets/sections/level-{_n:02d}.svg"] = (1000, 260)
    EXPECTED[f"assets/sections/transition-{_n - 1:02d}-{_n:02d}.svg"] = (1000, 70)


def check_svgs() -> None:
    files = sorted((ROOT / "assets").rglob("*.svg"))
    bad = 0
    for f in files:
        rel = f.relative_to(ROOT).as_posix()
        text = f.read_text(encoding="utf-8")
        try:
            root = ET.fromstring(text)
        except ET.ParseError as e:
            fail(f"SVG syntax {rel}", str(e))
            bad += 1
            continue
        problems = []
        if root.tag != SVG_NS + "svg":
            problems.append("root is not <svg>")
        if not root.get("viewBox"):
            problems.append("no viewBox")
        if root.find(SVG_NS + "title") is None:
            problems.append("no <title>")
        if re.search(r"<script|<foreignObject|\son[a-z]+\s*=|@import|javascript:", text, re.I):
            problems.append("script/foreignObject/event handler/@import found")
        plain = re.sub(r"data:[a-z/+-]+;base64,[A-Za-z0-9+/=]+", "data:", text)
        ext = [u for u in re.findall(r"(?:href|src)=\"(https?://[^\"]+)\"", plain)]
        if ext:
            problems.append(f"external reference {ext[0]}")
        if f.stat().st_size > 300 * 1024:
            problems.append(f"large file ({f.stat().st_size // 1024} KB)")
        stray = sorted({c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", plain)} - palette.ALLOWED)
        if stray and "environments" not in rel:
            problems.append("colours outside the design system: " + ", ".join(stray[:6]))
        if rel in EXPECTED:
            vb = [float(v) for v in root.get("viewBox").split()]
            if (vb[2], vb[3]) != EXPECTED[rel]:
                problems.append(f"viewBox {vb[2]:.0f}x{vb[3]:.0f}, expected {EXPECTED[rel][0]}x{EXPECTED[rel][1]}")
        if problems:
            bad += 1
            (warn if all(p.startswith(("large", "colours")) for p in problems) else fail)(f"SVG {rel}", "; ".join(problems))
    if not bad:
        ok("SVG files", f"{len(files)} files well-formed, titled, script-free, no external references, palette respected")


# ---------------------------------------------------------------------------------- raster files
def check_rasters() -> None:
    try:
        from PIL import Image
    except ImportError:
        warn("Raster checks", "Pillow not installed; skipped")
        return
    n_anim = n_png = 0
    for f in sorted((ROOT / "assets").rglob("*")):
        rel = f.relative_to(ROOT).as_posix()
        if f.suffix.lower() not in (".webp", ".gif", ".png"):
            continue
        try:
            im = Image.open(f)
            im.load()
        except Exception as e:  # noqa: BLE001
            fail(f"Image {rel}", f"cannot decode: {e}")
            continue
        frames = getattr(im, "n_frames", 1)
        if f.suffix.lower() in (".webp", ".gif") and f.parent.name == "animations":
            n_anim += 1
            if frames < 2:
                fail(f"Animation {rel}", "only one frame")
            elif f.stat().st_size > MAX_ANIM:
                warn(f"Animation {rel}", f"{f.stat().st_size // 1024} KB is over the 1 MB target")
            if im.width > 800 or im.height > 600:
                warn(f"Animation {rel}", f"{im.width}x{im.height} is larger than needed")
        else:
            n_png += 1
            if f.stat().st_size > 400 * 1024 and "characters" not in rel:
                warn(f"Image {rel}", f"{f.stat().st_size // 1024} KB")
    ok("Raster files", f"{n_anim} animated files decoded (all multi-frame), {n_png} still images decoded")
    mf = ROOT / "assets/animations/manifest.json"
    if mf.exists():
        items = json.loads(mf.read_text())["animations"]
        over = [i["key"] for i in items if not i["under_1mb"]]
        (fail if over else ok)("Animation size budget", f"over 1 MB: {over}" if over else f"all {len(items)} animations are under 1 MB")
    else:
        warn("Animation manifest", "assets/animations/manifest.json missing")


# ------------------------------------------------------------------------------------- README
def md_targets(text: str) -> tuple[list[str], list[str], set[str]]:
    refs = re.findall(r'(?:src|href)="([^"]+)"', text) + re.findall(r"\]\(([^)\s]+)\)", text)
    ids = set(re.findall(r'id="([^"]+)"', text))
    local, external = [], []
    for r in refs:
        (external if re.match(r"(https?:|mailto:)", r) else local).append(r)
    return local, external, ids


def check_readme(online: bool) -> None:
    readme = ROOT / "README.md"
    if not readme.exists():
        fail("README.md", "missing")
        return
    text = readme.read_text(encoding="utf-8")
    local, external, ids = md_targets(text)
    missing, bad_anchor = [], []
    for r in local:
        if r.startswith("#"):
            if r[1:] not in ids:
                bad_anchor.append(r)
            continue
        path = r.split("#")[0].split("?")[0]
        if path and not (ROOT / path).exists():
            missing.append(r)
    (fail if missing else ok)("README local references", f"missing: {missing}" if missing else f"{len(set(local))} distinct local targets exist")
    (fail if bad_anchor else ok)("README anchors", f"no matching id: {bad_anchor}" if bad_anchor else "every #anchor has a matching id")
    for doc in (ROOT / "docs").glob("*.md"):
        t = doc.read_text(encoding="utf-8")
        lo, _, _ = md_targets(t)
        miss = [r for r in lo if not r.startswith("#") and r.split("#")[0] and not (doc.parent / r.split("#")[0].split("?")[0]).exists()]
        (fail if miss else ok)(f"{doc.relative_to(ROOT)} references", f"missing: {miss}" if miss else "all relative references exist")
    # structure and safety
    (ok if config.CFG_RE.search(text) else fail)("README config block", "FLASHDROP_* keys present" if config.CFG_RE.search(text) else "missing")
    pr = config.is_pristine(text)
    (ok if pr else fail)("README fingerprint", "matches body" if pr else "missing or mismatched: README was edited outside the generator")
    r = subprocess.run([sys.executable, str(ROOT / "scripts/generate_readme.py"), "--check"], capture_output=True, text=True)
    (ok if r.returncode == 0 else fail)("README freshness", r.stdout.strip() or r.stderr.strip())
    if re.search(r"<script|javascript:|<style|<canvas|<iframe", text, re.I):
        fail("README HTML safety", "script/style/canvas/iframe found (GitHub strips them)")
    else:
        ok("README HTML safety", "no script, style, canvas or iframe")
    hit = BANNED.findall(text)
    (fail if hit else ok)("README legacy theme", f"found {sorted(set(hit))}" if hit else "no vampire-edition wording")
    phone = re.search(r"(?<![\d.])(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?![\d.])", text)
    (fail if phone else ok)("README privacy", "a phone-number-like string is present" if phone else "no phone number published")
    imgs = [r for r in local if r.lower().endswith(".svg") or "assets/" in r]
    no_alt = re.findall(r"<img(?![^>]*\balt=)[^>]*>", text)
    (fail if no_alt else ok)("README image alt text", f"{len(no_alt)} <img> without alt" if no_alt else f"all <img> tags carry alt ({len(imgs)} asset references)")
    if online:
        bad = []
        for u in sorted(set(external)):
            if u.startswith("mailto:"):
                continue
            try:
                req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "arcade-validator"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    if resp.status >= 400:
                        bad.append((u, resp.status))
            except urllib.error.HTTPError as e:
                if e.code not in (405, 403):
                    bad.append((u, e.code))
            except Exception as e:  # noqa: BLE001
                bad.append((u, type(e).__name__))
        (fail if bad else ok)("External links (online)", f"unreachable: {bad}" if bad else f"{len(set(external))} links answered")
    else:
        ok("External links", f"{len(set(external))} external URLs listed; not fetched (use --online)")


# ------------------------------------------------------------------------------------- resume
def norm(s: str) -> str:
    return re.sub(r"[\s\u2013\u2014\-–—]+", "", s).lower().replace("&amp;", "&")


def check_resume_facts() -> None:
    ex = ROOT / "data/resume_extract.txt"
    if not ex.exists():
        warn("Resume facts", "data/resume_extract.txt missing")
        return
    resume = norm(ex.read_text(encoding="utf-8"))
    D = json.loads((ROOT / "data/portfolio.json").read_text(encoding="utf-8"))
    miss = []
    for c in D["skills"]["categories"]:
        for it in c["items"]:
            if norm(it) not in resume:
                miss.append(f"skill {it}")
    for x in D["experience"]:
        for k in ("org", "role"):
            if norm(x[k]) not in resume:
                miss.append(f"experience {x[k]}")
    for e in D["education"]:
        for k in ("degree", "years"):
            if norm(e[k]) not in resume:
                miss.append(f"education {e[k]}")
    for c in D["certifications"]:
        if norm(c["name"]) not in resume:
            miss.append(f"certification {c['name']}")
        if c["issuer"] and norm(c["issuer"]) not in resume:
            miss.append(f"issuer {c['issuer']}")
    if norm(D["profile"]["name"]) not in resume:
        miss.append("name")
    if norm(D["profile"]["summary"]) not in resume:
        miss.append("summary")
    for p in D["projects"]:
        if p["resume"] and norm(p["resume_line"].split(" (")[0].split(" — ")[0]) not in resume:
            miss.append(f"project {p['name']}")
    (fail if miss else ok)("Resume facts", f"not found in resume: {miss}" if miss else "skills, roles, organisations, education, certifications, name and summary all appear in the resume text")
    forbidden = [k for c in D["skills"]["categories"] for k in c if k in ("level", "percent", "percentage", "rating")]
    (fail if forbidden else ok)("No skill levels", f"found {forbidden}" if forbidden else "skills carry no level/percentage fields")


# ----------------------------------------------------------------------------------- workflows
def check_workflows() -> None:
    wf_dir = ROOT / ".github/workflows"
    files = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml")))
    if not files:
        fail("Workflows", "none found")
        return
    try:
        import yaml
    except ImportError:
        yaml = None
        warn("Workflow YAML", "PyYAML not installed; structural checks use text only")
    scripts_by_wf: dict[str, set[str]] = {}
    scheduled = []
    for f in files:
        txt = f.read_text(encoding="utf-8")
        rel = f.relative_to(ROOT).as_posix()
        data = None
        if yaml:
            try:
                data = yaml.safe_load(txt)
            except yaml.YAMLError as e:
                fail(f"Workflow {rel}", f"YAML error: {e}")
                continue
            on = data.get(True, data.get("on"))
            if not on or "jobs" not in data or "name" not in data:
                fail(f"Workflow {rel}", "needs name, on and jobs")
                continue
        problems = []
        if BANNED.search(txt):
            problems.append(f"legacy reference: {sorted(set(m.lower() for m in BANNED.findall(txt)))}")
        if re.search(r"permissions:\s*write-all", txt):
            problems.append("write-all permissions")
        if not re.search(r"^permissions:|^\s+permissions:", txt, re.M):
            problems.append("no explicit permissions")
        if not re.search(r"^concurrency:", txt, re.M):
            problems.append("no concurrency group")
        if re.search(r"echo\s+.*\$\{\{\s*secrets\.", txt):
            problems.append("echoes a secret")
        if "git push" in txt or "git commit" in txt:
            if "[skip ci]" not in txt:
                problems.append("commits without [skip ci]")
            if re.search(r"^\s+push:", txt, re.M) and "github-actions[bot]" not in txt:
                problems.append("push-triggered commit job lacks a bot-actor guard")
        if re.search(r"^\s+schedule:", txt, re.M):
            scheduled.append(f.name)
        used = set(re.findall(r"scripts/(generate_\w+\.py|update_github_stats\.py)", txt))
        scripts_by_wf[f.name] = used
        (fail if problems else ok)(f"Workflow {rel}", "; ".join(problems) if problems else "valid YAML, explicit permissions, concurrency group, loop guards, no legacy references")
    dups = {}
    for wf, used in scripts_by_wf.items():
        for s in used:
            dups.setdefault(s, []).append(wf)
    dup = {s: w for s, w in dups.items() if len(w) > 1}
    (fail if dup else ok)("No duplicate generator workflows", f"{dup}" if dup else "each generator script is run by exactly one workflow")
    only_pulse = scheduled == ["github-pulse.yml"]
    (ok if only_pulse else fail)("Scheduled runs", "only GitHub Pulse (cheap, stats only) runs on a schedule" if only_pulse else f"scheduled workflows: {scheduled}")
    # only the Builder may write README.md
    writers = [f.name for f in files if re.search(r"git add[^\n]*README", f.read_text(encoding="utf-8"))]
    (ok if writers in ([], ["himalayan-arcade-builder.yml"]) else fail)("README write access", f"workflows that stage README: {writers or 'none'}")


def check_repo_hygiene() -> None:
    for gone in ("forge", "assets/vampire", ".github/workflows/summon.yml", "SETUP_GUIDE.md"):
        (fail if (ROOT / gone).exists() else ok)(f"Legacy path removed: {gone}", "still present" if (ROOT / gone).exists() else "absent")
    needed = ["README.md", "data/portfolio.json", "IMPLEMENTATION_PLAN.md", "ASSET_MANIFEST.md", "TEST_REPORT.md", "docs/RESUME_VERIFICATION.md",
              "scripts/generate_assets.py", "scripts/generate_animations.py", "scripts/generate_readme.py", "scripts/update_github_stats.py"]
    miss = [n for n in needed if not (ROOT / n).exists()]
    (fail if miss else ok)("Required files", f"missing: {miss}" if miss else "all required files present")
    bad = []
    for f in sorted((ROOT / "scripts").rglob("*.py")):
        try:
            compile(f.read_text(encoding="utf-8"), str(f), "exec", dont_inherit=True)  # syntax check only, writes nothing
        except SyntaxError as e:
            bad.append(f"{f.relative_to(ROOT)}:{e.lineno}: {e.msg}")
    (fail if bad else ok)("Python syntax", "; ".join(bad) if bad else f"{len(list((ROOT / 'scripts').rglob('*.py')))} scripts compile")
    stdlib_only = ["scripts/update_github_stats.py", "scripts/generate_readme.py", "scripts/validate_assets.py"]
    heavy = [s for s in stdlib_only if re.search(r"^(import|from)\s+(numpy|cv2|PIL)\b", (ROOT / s).read_text(), re.M)]
    (fail if heavy else ok)("Light scripts stay dependency-free", f"imports heavy libs: {heavy}" if heavy else "Pulse, README generator and validator use the standard library only")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--online", action="store_true")
    ap.add_argument("--json", help="write results to this JSON file")
    a = ap.parse_args()
    check_svgs()
    check_rasters()
    check_readme(a.online)
    check_resume_facts()
    check_workflows()
    check_repo_hygiene()
    width = max(len(c) for _, c, _ in RESULTS)
    for s, c, d in RESULTS:
        print(f"{s:4s} {c:<{width}}  {d}")
    n = {k: sum(1 for s, _, _ in RESULTS if s == k) for k in ("PASS", "WARN", "FAIL")}
    print(f"\n{n['PASS']} passed, {n['WARN']} warnings, {n['FAIL']} failed")
    if a.json:
        Path(a.json).write_text(json.dumps([dict(status=s, check=c, detail=d) for s, c, d in RESULTS], indent=2), encoding="utf-8")
    return 1 if n["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
