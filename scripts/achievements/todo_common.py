"""Shared helpers for the achievement cards (minimal port of
ascii-tree/todo_common.py).

Every card is drawn at display resolution (1 px = 1 CSS px in the README)
with aliased shapes and a non-antialiased bold monospace, then scaled 2x with
nearest neighbour so it stays crisp on retina screens. The font is the bundled
DejaVu Sans Mono (free licence, see fonts/LICENSE-DejaVu.txt), the family
Menlo is derived from, so the cards render the same on a Linux runner.
"""
import os

from PIL import Image, ImageDraw, ImageFont

import gif

SCALE = 2
# Koder brand accent: #1D4ED8 / #3B82F6
ACCENT = {"light": (29, 78, 216, 255), "dark": (59, 130, 246, 255)}
CLEAR = (0, 0, 0, 0)
THEMES = {
    "light": {"ink": (17, 17, 17, 255), "muted": (110, 119, 129, 255), "faint": (208, 215, 222, 255),
              "card": (255, 255, 255, 255), "edge": (208, 215, 222, 255), "bg": (255, 255, 255, 255)},
    "dark": {"ink": (255, 255, 255, 255), "muted": (139, 148, 158, 255), "faint": (48, 54, 61, 255),
             "card": (22, 27, 34, 255), "edge": (48, 54, 61, 255), "bg": (13, 17, 23, 255)},
}
FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "DejaVuSansMono-Bold.ttf")
_FONTS = {}


def font(size):
    """Bold monospace; at 11 px, unantialiased, it reads as a clean bold pixel font."""
    if size not in _FONTS:
        _FONTS[size] = ImageFont.truetype(FONT_PATH, size)
    return _FONTS[size]


def canvas(w, h, fill=CLEAR):
    img = Image.new("RGBA", (w, h), fill)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    return img, d


def text_w(d, text, size):
    return int(round(d.textlength(text, font=font(size))))


def text(d, xy, s, size, fill, anchor="la"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor)


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)) + (255,)


def encode(frames, scale=SCALE):
    """frames: list of (display-size RGBA image, delay in centiseconds) -> GIF bytes."""
    big = [(img.resize((img.width * scale, img.height * scale), Image.NEAREST), d) for img, d in frames]
    return gif.encode(big)
