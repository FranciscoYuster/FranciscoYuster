"""Pixel cards for the GitHub achievements: the badge pixelated to a small
palette, the Spanish name of what it rewards, the tier (x2, x3...) as pixel
pips, and a shine that sweeps across like a hover. Cards wear the brand accent,
except GitHub's top tier, which turns the whole card gold. One GIF per card; the
shine is offset per card so it walks along the row.

Port of ascii-tree/combo_achievements.py. render(...) returns the GIF bytes,
392x168 shown at 196x84.
"""
from PIL import Image

from todo_common import ACCENT, THEMES, canvas, encode, mix, text, text_w

W, H = 190, 84
PAD = 3                  # transparent margin around the card
FRAMES, SHINE, DELAY = 30, 9, 8
BADGE, CELL = 56, 1      # badge grid (cells) and display px per cell: same grain as the other pieces
COLORS = 20              # badge palette size
PHASE = 5                # frames between the shine of one card and the next
GOLD_TIER = 4            # GitHub's top tier
# card: background, edge: border, rim: inner bevel, flash: border while the
# shine passes, tint/lift: colour and strength of the shine
GOLD = {
    "light": {"card": (255, 236, 168, 255), "edge": (176, 126, 8, 255), "rim": (232, 190, 70, 255),
              "ink": (72, 46, 0, 255), "muted": (116, 82, 6, 255), "accent": (140, 92, 0, 255),
              "flash": (214, 158, 20, 255), "tint": (255, 255, 255), "lift": 0.6},
    "dark": {"card": (48, 37, 9, 255), "edge": (201, 154, 35, 255), "rim": (112, 85, 20, 255),
             "ink": (255, 229, 143, 255), "muted": (214, 183, 108, 255), "accent": (245, 197, 66, 255),
             "flash": (255, 232, 140, 255), "tint": (255, 214, 92), "lift": 0.22},
}
# (slug, name on GitHub, Spanish meaning), in README order
ACHIEVEMENTS = [
    ("pull-shark", "Pull Shark", "PRs mergeados"),
    ("pair-extraordinaire", "Pair Extraordinaire", "PRs en coautoría"),
    ("quickdraw", "Quickdraw", "cierre en <5 min"),
    ("yolo", "YOLO", "merge sin review"),
]


def pixel_badge(path):
    """Badge shrunk to a BADGE x BADGE grid, quantized, 1-bit alpha, CELL px per cell."""
    src = Image.open(path).convert("RGBA").resize((BADGE, BADGE), Image.LANCZOS)
    alpha = src.getchannel("A").point(lambda v: 255 if v >= 110 else 0)
    flat = Image.new("RGB", src.size, (128, 128, 128))
    flat.paste(src, mask=src.getchannel("A"))
    pal = flat.quantize(COLORS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGBA")
    pal.putalpha(alpha)
    return pal.resize((BADGE * CELL, BADGE * CELL), Image.NEAREST)


def skin(theme, tier):
    """Colours of a card: gold for the top tier, the brand blue otherwise."""
    if tier >= GOLD_TIER:
        return {"color": "gold", **GOLD[theme]}
    th, accent = THEMES[theme], ACCENT[theme]
    return {"color": "blue", "card": th["card"], "edge": th["edge"], "rim": None, "ink": th["ink"],
            "muted": th["muted"], "accent": accent, "flash": accent,
            "tint": (255, 255, 255) if theme == "dark" else (236, 242, 255),
            "lift": 0.55 if theme == "light" else 0.14}


def gif_name(slug, theme, tier):
    """File name in assets/. It changes with the colour so GitHub's image cache is not reused."""
    return f"{skin(theme, tier)['color']}-achievement-{slug}-{theme}.gif"


def card(theme, name, meaning, tier, badge, f, phase):
    th = skin(theme, tier)
    accent = th["accent"]
    img, d = canvas(W, H)
    t = (f - phase) % FRAMES
    hot = t < SHINE
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=6, fill=th["card"],
                        outline=th["flash"] if hot and 2 <= t <= SHINE - 2 else th["edge"])
    if th["rim"]:
        d.rounded_rectangle([1, 1, W - 2, H - 2], radius=5, outline=th["rim"])
    side = BADGE * CELL
    img.alpha_composite(badge, (10, (H - side) // 2))
    x0 = 10 + side + 10
    room = W - x0 - 6
    lines = [name] if text_w(d, name, 11) <= room else name.split(" ", 1)   # "Pair / Extraordinaire"
    y = 12 if len(lines) == 1 else 7
    for line in lines:
        text(d, (x0, y), line, 11, th["ink"])
        y += 13
    text(d, (x0, y + 5), meaning, 11, th["muted"])
    # tier: one pip per level, then the GitHub "xN" label
    py = y + 26
    for k in range(tier):
        px = x0 + k * 10
        d.rectangle([px, py, px + 6, py + 6], fill=accent)
        d.rectangle([px + 1, py + 1, px + 2, py + 2], fill=mix(accent, (255, 255, 255), 0.55))
    tx = x0 + tier * 10 + 2
    text(d, (tx, py - 4), f"x{tier}" if tier > 1 else "logro", 11, accent if tier > 1 else th["muted"])
    if hot:
        # a diagonal band of light crossing the card
        band = -30 + (W + 60) * t / (SHINE - 1)
        px = img.load()
        for y in range(1, H - 1):
            for xx in range(1, W - 1):
                u = xx - band + (y - H / 2) * 0.5
                if px[xx, y][3] and (-6 <= u < 4 or 7 <= u < 9):
                    px[xx, y] = mix(px[xx, y], th["tint"], th["lift"])
    padded, _ = canvas(W + 2 * PAD, H)
    padded.paste(img, (PAD, 0))
    return padded


def render(theme, name, meaning, tier, badge_path, index):
    """GIF bytes of one card; index is its position in the row."""
    badge = pixel_badge(badge_path)
    return encode([(card(theme, name, meaning, tier, badge, f, index * PHASE), DELAY) for f in range(FRAMES)])
