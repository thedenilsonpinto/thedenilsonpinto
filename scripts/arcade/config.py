"""README configuration block, preserved custom block and fingerprint helpers (standard library only).

The README starts with an invisible HTML comment the owner can edit:

    <!-- HIMALAYAN-ARCADE-CONFIG
    FLASHDROP_BUILT=FlashHub,FlashSend
    FLASHDROP_IN_PROGRESS=FlashReceive
    -->

Modules named in FLASHDROP_BUILT are shown COMPLETED, modules in FLASHDROP_IN_PROGRESS are shown
IN PROGRESS, every other module stays PLANNED (the default, matching the previous README which
said the whole scope is still planned). Free text between the CUSTOM markers is kept on rebuilds.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

CFG_RE = re.compile(r"<!--\s*HIMALAYAN-ARCADE-CONFIG\s*\n(.*?)-->", re.S)
CUSTOM_RE = re.compile(r"<!-- CUSTOM:START -->\n?(.*?)<!-- CUSTOM:END -->", re.S)
SHA_RE = re.compile(r"\n?<!-- body-sha256: ([0-9a-f]{64}) -->\s*$")

DEFAULTS = {"FLASHDROP_BUILT": "", "FLASHDROP_IN_PROGRESS": ""}


def parse_config(text: str) -> dict[str, str]:
    cfg = dict(DEFAULTS)
    m = CFG_RE.search(text or "")
    if m:
        for line in m.group(1).splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                cfg[k.strip().upper()] = v.strip()
    return cfg


def config_block(cfg: dict[str, str]) -> str:
    lines = "\n".join(f"{k}={cfg.get(k, '')}" for k in DEFAULTS)
    return f"<!-- HIMALAYAN-ARCADE-CONFIG\n{lines}\n-->"


def parse_custom(text: str) -> str:
    m = CUSTOM_RE.search(text or "")
    return m.group(1).strip("\n") if m else ""


def flashdrop_status(module_names: list[str], cfg: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """Map module -> PLANNED | IN PROGRESS | COMPLETED. Returns (status, warnings for unknown names)."""
    def names(key):
        return [n.strip() for n in cfg.get(key, "").split(",") if n.strip()]

    lookup = {m.lower(): m for m in module_names}
    status = {m: "PLANNED" for m in module_names}
    warnings = []
    for key, label in (("FLASHDROP_IN_PROGRESS", "IN PROGRESS"), ("FLASHDROP_BUILT", "COMPLETED")):
        for n in names(key):
            real = lookup.get(n.lower())
            if real is None:
                warnings.append(f"{key}: unknown module '{n}' (known: {', '.join(module_names)})")
            else:
                status[real] = label
    return status, warnings


def _canon(text: str) -> str:
    """Text with the two owner-editable regions blanked, so editing them never looks like a hand edit."""
    text = CFG_RE.sub("<!--CFG-->", text)
    text = CUSTOM_RE.sub("<!-- CUSTOM:START --><!-- CUSTOM:END -->", text)
    return text.rstrip("\n") + "\n"


def seal(body: str) -> str:
    """Append the fingerprint line used to detect hand edits (config and CUSTOM blocks excluded)."""
    body = body.rstrip("\n") + "\n"
    return body + f"<!-- body-sha256: {hashlib.sha256(_canon(body).encode()).hexdigest()} -->\n"


def is_pristine(text: str) -> bool | None:
    """True if the fingerprint matches, False if the body was edited, None if there is no fingerprint."""
    m = SHA_RE.search(text)
    if not m:
        return None
    body = text[: m.start()].rstrip("\n") + "\n"
    return hashlib.sha256(_canon(body).encode()).hexdigest() == m.group(1)


def read_config(root: Path) -> dict[str, str]:
    p = root / "README.md"
    return parse_config(p.read_text(encoding="utf-8")) if p.exists() else dict(DEFAULTS)
