"""Draw the app icon: a neon sound wave whose flagged moments light up amber (Timestampede finds the moments in a
stream). Writes assets/icon.png (512 px), assets/icon-small.png (a simpler drawing with fewer, thicker bars, used at
32 px and below) and assets/icon.ico (the small drawing at 16-32 px, the full one above).

Usage: python assets/make_icon.py        (needs Pillow and numpy; takes about half a minute)
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent
S = 4096  # drawn this big, then scaled down, for smooth edges

BACKGROUND = ((30, 27, 75), (91, 33, 182))  # deep night -> violet, top left to bottom right
BARS = ((103, 232, 249), (167, 139, 250))  # cyan -> violet, top to bottom
MOMENTS = ((253, 224, 71), (249, 115, 22))  # amber -> orange: the flagged bars and the flags
BAR_GLOW = (103, 232, 249, 255)
MOMENT_GLOW = (255, 190, 60, 255)

FULL = dict(heights=[0.16, 0.30, 0.44, 0.26, 0.36, 0.52, 0.30, 0.40, 0.20], flagged=(2, 6))
SMALL = dict(heights=[0.22, 0.44, 0.30, 0.54, 0.34], flagged=(1, 3))
ICO_SMALL_SIZES = [16, 20, 24, 32]
ICO_FULL_SIZES = [40, 48, 64, 128, 256]


def P(v: float) -> float:
    return v * S


def gradient(c1, c2, diagonal=True) -> Image.Image:
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / (S - 1)
    t = np.clip((x + y) / 2 if diagonal else y, 0, 1)[..., None]
    rgb = (1 - t) * np.array(c1, np.float32) + t * np.array(c2, np.float32)
    return Image.fromarray(np.dstack([rgb, np.full((S, S, 1), 255, np.float32)]).astype(np.uint8), "RGBA")


def radial_light(cx, cy, r, alpha) -> Image.Image:
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    a = np.clip(1 - np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r, 0, 1) ** 2 * alpha
    arr = np.zeros((S, S, 4), np.float32)
    arr[..., :3] = 255
    arr[..., 3] = a
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def paint(img, mask, fill) -> None:
    """Paint `fill` (an image) onto img where `mask` is white."""
    layer = fill.copy()
    layer.putalpha(Image.fromarray(np.minimum(np.array(fill.getchannel("A")), np.array(mask))))
    img.alpha_composite(layer)


def glow(img, mask, color, blur, strength) -> None:
    g = Image.new("RGBA", (S, S), color)
    a = np.array(mask.filter(ImageFilter.GaussianBlur(blur)), np.float32) * strength
    g.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    img.alpha_composite(g)


def sparkle(draw, x, y, r) -> None:
    k = 0.22
    draw.polygon([(x, y - r), (x + r * k, y - r * k), (x + r, y), (x + r * k, y + r * k),
                  (x, y + r), (x - r * k, y + r * k), (x - r, y), (x - r * k, y - r * k)], fill=255)


def draw_icon(heights, flagged, small=False) -> Image.Image:
    full = not small
    cy = P(0.54 if full else 0.62)
    if full:
        heights = [h * 0.86 for h in heights]  # leaves room for the reflection
    img = gradient(*BACKGROUND)
    img.alpha_composite(radial_light(P(0.5), cy, P(0.55), 60))  # light behind the wave
    sheen = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sheen).ellipse((-S * 0.3, -S * 0.9, S * 1.3, S * 0.35), fill=(255, 255, 255, 26))
    img.alpha_composite(sheen.filter(ImageFilter.GaussianBlur(S * 0.08)))

    n, bw, gap = len(heights), P(0.052 if full else 0.075), P(0.028 if full else 0.040)
    x0 = (S - (n * bw + (n - 1) * gap)) / 2
    bars, moments = Image.new("L", (S, S), 0), Image.new("L", (S, S), 0)
    for i, h in enumerate(heights):
        x = x0 + i * (bw + gap)
        ImageDraw.Draw(moments if i in flagged else bars).rounded_rectangle(
            (x, cy - P(h) / 2, x + bw, cy + P(h) / 2), radius=bw / 2, fill=255)
    wave = Image.fromarray(np.maximum(np.array(bars), np.array(moments)))
    shadow = Image.new("RGBA", (S, S), (10, 0, 40, 0))
    shadow.putalpha(Image.fromarray(
        (np.array(wave.filter(ImageFilter.GaussianBlur(P(0.02))), np.float32) * 0.35).astype(np.uint8)))
    img.alpha_composite(shadow, (0, int(P(0.012))))
    glow(img, wave, BAR_GLOW, P(0.05), 0.55)
    glow(img, moments, MOMENT_GLOW, P(0.045), 0.9)
    paint(img, bars, gradient(*BARS, diagonal=False))
    paint(img, moments, gradient(*MOMENTS, diagonal=False))

    flags = Image.new("L", (S, S), 0)
    fd = ImageDraw.Draw(flags)
    stem, fh, fw, sw = (P(0.14), P(0.075), P(0.11), P(0.02)) if full else (P(0.12), P(0.09), P(0.13), P(0.03))
    for i in flagged:
        x = x0 + i * (bw + gap) + bw / 2
        top = cy - P(heights[i]) / 2 - P(0.045)
        fd.rounded_rectangle((x - sw / 2, top - stem, x + sw / 2, top), radius=sw / 2, fill=255)
        fd.polygon([(x, top - stem), (x + fw, top - stem + fh * 0.5), (x, top - stem + fh)], fill=255)
    glow(img, flags, MOMENT_GLOW, P(0.03), 0.8)
    paint(img, flags, gradient(*MOMENTS, diagonal=False))

    if full:
        # a faint reflection of the wave below it, fading out quickly
        base = cy + max(P(h) / 2 for h in heights)
        colored = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        paint(colored, bars, gradient(*BARS, diagonal=False))
        paint(colored, moments, gradient(*MOMENTS, diagonal=False))
        part = colored.crop((0, int(cy), S, int(base))).transpose(Image.FLIP_TOP_BOTTOM)
        rows = np.arange(part.height, dtype=np.float32)
        fade = (0.28 * np.clip(1 - rows / (0.55 * part.height), 0, 1))[:, None]
        part.putalpha(Image.fromarray((np.array(part.getchannel("A"), np.float32) * fade).astype(np.uint8)))
        img.alpha_composite(part.filter(ImageFilter.GaussianBlur(P(0.004))), (0, int(base + P(0.012))))
        # three small sparkles in the night sky
        stars = Image.new("L", (S, S), 0)
        for x, y, r in ((0.20, 0.22, 0.030), (0.82, 0.30, 0.022), (0.74, 0.16, 0.014)):
            sparkle(ImageDraw.Draw(stars), P(x), P(y), P(r))
        glow(img, stars, (190, 240, 255, 255), P(0.012), 0.9)
        paint(img, stars, Image.new("RGBA", (S, S), (235, 250, 255, 235)))

    # rounded corners, transparent outside
    inset, radius = int(S * 0.004), int(S * 0.185)
    corners = Image.new("L", (S, S), 0)
    ImageDraw.Draw(corners).rounded_rectangle((inset, inset, S - inset - 1, S - inset - 1), radius=radius, fill=255)
    img.putalpha(Image.fromarray(np.minimum(np.array(img.getchannel("A")), np.array(corners))))
    return img


def main() -> None:
    full = draw_icon(**FULL).resize((1024, 1024), Image.LANCZOS)
    small = draw_icon(**SMALL, small=True).resize((1024, 1024), Image.LANCZOS)
    full.resize((512, 512), Image.LANCZOS).save(OUT / "icon.png")
    small.resize((256, 256), Image.LANCZOS).save(OUT / "icon-small.png")
    frames = [small.resize((s, s), Image.LANCZOS) for s in ICO_SMALL_SIZES]
    frames += [full.resize((s, s), Image.LANCZOS) for s in ICO_FULL_SIZES]
    frames[-1].save(OUT / "icon.ico", sizes=[(s, s) for s in ICO_SMALL_SIZES + ICO_FULL_SIZES],
                    append_images=frames[:-1])
    print("wrote", OUT / "icon.png", OUT / "icon-small.png", "and", OUT / "icon.ico")


if __name__ == "__main__":
    main()
