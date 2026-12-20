"""Design-system palette for THE HIMALAYAN AI FRONTIER · Indian Army Classic Arcade Edition 2.0.

Pure standard library. Every colour used by the SVG generators comes from here, so the
validator can check that nothing outside the design system (no neon, no purple) sneaks in.
"""

OLIVE = "#4B5320"          # Olive Green
DARK_OLIVE = "#283618"     # Dark Olive
KHAKI = "#C3B091"          # Military Khaki
BLACK = "#101510"          # Tactical Black
FOREST = "#344E41"         # Forest Green
BROWN = "#8B7355"          # Desert Brown
SNOW = "#F1F5F9"           # Snow White
GOLD = "#B5A46C"           # Muted Gold
BLUE = "#64748B"           # Himalayan Blue

# Tints derived from the design system (lighter / darker steps of the same hues).
OLIVE_LT = "#6B7430"
OLIVE_DK = "#1E2A10"
FOREST_DK = "#22362C"
FOREST_LT = "#4B6B5A"
BLUE_LT = "#94A3B8"
BLUE_DK = "#475569"
BLUE_XDK = "#2B3646"
KHAKI_DK = "#9C8B6B"
BROWN_DK = "#5E4E38"
PANEL = "#171E14"          # panel fill, a hair lighter than Tactical Black
PANEL_LT = "#222B1C"

# Accents that belong to the national flag patch / fire effects only (used sparingly).
SAFFRON = "#FF9933"
FLAG_WHITE = "#FFFFFF"
FLAG_GREEN = "#138808"
FLAG_BLUE = "#000080"
EMBER = "#E8A33D"          # campfire / muzzle ember, amber rather than neon

# Pale sky and light tints used behind mountains (snow-lit blues and warm dawn creams). Not neon, not purple.
SKY_TINTS = ("#DCE5EC", "#B8C7D3", "#DFE7EE", "#AFC0CF", "#C9D5E0", "#F6C07C", "#C8D6E2", "#FAD99A", "#F6E7B0")

DESIGN = {OLIVE, DARK_OLIVE, KHAKI, BLACK, FOREST, BROWN, SNOW, GOLD, BLUE}

# Colours the validator accepts in generated SVG (design system + tints + flag/fire accents + neutrals).
ALLOWED = {c.upper() for c in (
    OLIVE, DARK_OLIVE, KHAKI, BLACK, FOREST, BROWN, SNOW, GOLD, BLUE,
    OLIVE_LT, OLIVE_DK, FOREST_DK, FOREST_LT, BLUE_LT, BLUE_DK, BLUE_XDK, KHAKI_DK, BROWN_DK,
    PANEL, PANEL_LT, SAFFRON, FLAG_WHITE, FLAG_GREEN, FLAG_BLUE, EMBER, "#FFFFFF", "#000000", *SKY_TINTS)}


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
