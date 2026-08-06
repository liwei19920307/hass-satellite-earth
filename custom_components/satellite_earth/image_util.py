"""Transparent / wallpaper helpers for full-disk Earth imagery."""
from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageFilter

from .const import WALLPAPER_ASPECT, WALLPAPER_EARTH_FILL

OPAQUE_FRAC = 0.968
FADE_END_FRAC = 0.981
DARK_LUM = 36


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _circular_rgba(earth: Image.Image) -> Image.Image:
    """Keep the globe, dissolve the black limb into transparency."""
    rgba = earth.convert("RGBA")
    w, h = rgba.size
    short = float(min(w, h))
    cx = (w - 1) / 2.0
    cy = (h - 1) / 2.0
    opaque_r = short / 2.0 * OPAQUE_FRAC
    fade_end = short / 2.0 * FADE_END_FRAC
    fade_span = max(1.0, fade_end - opaque_r)

    rgb = rgba.load()
    mask = Image.new("L", (w, h), 0)
    alpha = mask.load()

    for y in range(h):
        dy = y - cy
        for x in range(w):
            dist = ((x - cx) * (x - cx) + dy * dy) ** 0.5
            if dist <= opaque_r:
                a = 255
            elif dist >= fade_end:
                a = 0
            else:
                a = int(255 * _smoothstep((fade_end - dist) / fade_span))

            if a and dist > opaque_r:
                r, g, b, _ = rgb[x, y]
                lum = (r + g + b) / 3.0
                if lum < DARK_LUM:
                    a = int(a * (lum / DARK_LUM) ** 2)

            alpha[x, y] = a

    mask = mask.filter(ImageFilter.GaussianBlur(radius=1.2))
    rgba.putalpha(mask)
    return rgba


def make_transparent_png(content: bytes) -> bytes:
    earth = Image.open(BytesIO(content))
    rgba = _circular_rgba(earth)
    out = BytesIO()
    rgba.save(out, format="PNG", optimize=True)
    return out.getvalue()


def make_wallpaper_png(content: bytes) -> bytes:
    earth = _circular_rgba(Image.open(BytesIO(content)))
    ew, eh = earth.size
    earth_side = max(ew, eh)

    aw, ah = WALLPAPER_ASPECT
    short = int(earth_side / WALLPAPER_EARTH_FILL)
    if aw >= ah:
        canvas_h = short
        canvas_w = int(short * aw / ah)
    else:
        canvas_w = short
        canvas_h = int(short * ah / aw)

    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    canvas.paste(earth, ((canvas_w - ew) // 2, (canvas_h - eh) // 2), earth)

    out = BytesIO()
    canvas.save(out, format="PNG", optimize=True)
    return out.getvalue()


def make_wallpaper_jpeg(content: bytes, quality: int = 90) -> bytes:
    earth = Image.open(BytesIO(content)).convert("RGB")
    ew, eh = earth.size
    earth_side = max(ew, eh)

    aw, ah = WALLPAPER_ASPECT
    short = int(earth_side / WALLPAPER_EARTH_FILL)
    if aw >= ah:
        canvas_h = short
        canvas_w = int(short * aw / ah)
    else:
        canvas_w = short
        canvas_h = int(short * ah / aw)

    canvas = Image.new("RGB", (canvas_w, canvas_h), (0, 0, 0))
    canvas.paste(earth, ((canvas_w - ew) // 2, (canvas_h - eh) // 2))

    out = BytesIO()
    canvas.save(out, format="JPEG", quality=quality, optimize=True)
    return out.getvalue()
