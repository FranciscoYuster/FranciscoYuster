"""Pixel cards for the GitHub achievements: the badge pixelated to a small
palette, the Spanish name of what it rewards, the tier (x2, x3...) as pixel
pips, and a shine in the brand accent that sweeps across like a hover. One GIF
per card; the shine is offset per card so it walks along the row.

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


def card(theme, name, meaning, tier, badge, f, phase):
    th = THEMES[theme]
    accent = ACCENT[theme]
    img, d = canvas(W, H)
    t = (f - phase) % FRAMES
    hot = t < SHINE
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=6, fill=th["card"],
                        outline=accent if hot and 2 <= t <= SHINE - 2 else th["edge"])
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
        lift = 0.55 if theme == "light" else 0.14
        tint = (255, 255, 255) if theme == "dark" else (236, 242, 255)
        for y in range(1, H - 1):
            for xx in range(1, W - 1):
                u = xx - band + (y - H / 2) * 0.5
                if px[xx, y][3] and (-6 <= u < 4 or 7 <= u < 9):
                    px[xx, y] = mix(px[xx, y], tint, lift)
    padded, _ = canvas(W + 2 * PAD, H)
    padded.paste(img, (PAD, 0))
    return padded


def render(theme, name, meaning, tier, badge_path, index):
    """GIF bytes of one card; index is its position in the row."""
    badge = pixel_badge(badge_path)
    return encode([(card(theme, name, meaning, tier, badge, f, index * PHASE), DELAY) for f in range(FRAMES)])
