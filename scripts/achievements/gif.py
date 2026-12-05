"""Exact GIF assembly for the achievement cards, with Pillow only (the runner
needs no ImageMagick).

A card has a fixed silhouette and well under 255 colours, so one global
palette holds every pixel exactly and each frame only draws over the previous
one (disposal 1). Pixels are mapped by lookup because Pillow's quantize()
matches colours approximately, which tints the white card.
"""
import io

from PIL import Image

TRANSPARENT = 255          # palette index reserved for clear pixels
CLEAR = (0, 0, 0, 0)


def crisp(img):
    """RGBA with alpha snapped to 0/255 and black RGB under clear pixels."""
    img = img.convert("RGBA")
    a = img.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    out = Image.new("RGBA", img.size, CLEAR)
    out.paste(img, (0, 0), a)
    return out


def encode(frames):
    """frames: list of (image, delay in centiseconds). Returns GIF bytes."""
    imgs = [crisp(img) for img, _ in frames]
    if any(img.getchannel("A").tobytes() != imgs[0].getchannel("A").tobytes() for img in imgs):
        raise ValueError("the silhouette changes between frames")
    colors = sorted({c for img in imgs for _, c in img.getcolors(img.width * img.height) if c != CLEAR})
    if len(colors) > TRANSPARENT:
        raise ValueError(f"{len(colors)} colours do not fit one GIF palette")
    index = {c: i for i, c in enumerate(colors)}
    index[CLEAR] = TRANSPARENT
    palette = [v for c in colors for v in c[:3]]
    palette += [0] * (768 - len(palette))
    out = []
    for img in imgs:
        p = Image.frombytes("P", img.size, bytes(map(index.__getitem__, img.get_flattened_data())))
        p.putpalette(palette)
        p.info["transparency"] = TRANSPARENT
        out.append(p)
    buf = io.BytesIO()
    out[0].save(buf, "GIF", save_all=True, append_images=out[1:], loop=0,
                duration=[d * 10 for _, d in frames], disposal=1,
                transparency=TRANSPARENT, background=TRANSPARENT, optimize=True)
    return buf.getvalue()
