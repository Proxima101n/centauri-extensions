#!/usr/bin/env python3
"""Generate the Centauri Extensions repository icon (assets/repo-icon.png).

Pure Pillow, deterministic. Draws a luminous four-point star encircled by a
tilted cyan-to-violet orbital ring on a deep-space background.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "repo-icon.png"
S = 1024
C = S // 2


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(round(lerp(c1[i], c2[i], t))) for i in range(3))  # type: ignore[return-value]


def vertical_gradient(size: int, stops: list[tuple[float, tuple[int, int, int]]]) -> Image.Image:
    strip = Image.new("RGB", (1, size))
    pixels = []
    for y in range(size):
        t = y / (size - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                pixels.append(lerp_rgb(c0, c1, (t - t0) / (t1 - t0)))
                break
        else:
            pixels.append(stops[-1][1])
    strip.putdata(pixels)
    return strip.resize((size, size), Image.Resampling.BILINEAR)


def radial_alpha(radius: int, power: float = 2.0) -> Image.Image:
    """White-to-black radial falloff, 512px source."""
    n = 512
    img = Image.new("L", (n, n))
    data = []
    for y in range(n):
        dy = (y - (n - 1) / 2) / ((n - 1) / 2)
        for x in range(n):
            dx = (x - (n - 1) / 2) / ((n - 1) / 2)
            d = min(1.0, math.hypot(dx, dy))
            data.append(int(round(255 * ((1.0 - d) ** power))))
    img.putdata(data)
    return img.resize((radius * 2, radius * 2), Image.Resampling.LANCZOS)


def glow_layer(
    canvas: Image.Image,
    center: tuple[int, int],
    radius: int,
    color: tuple[int, int, int],
    opacity: float,
    power: float = 2.0,
) -> None:
    alpha = radial_alpha(radius, power)
    if opacity < 1.0:
        alpha = alpha.point(lambda v: int(v * opacity))
    layer = Image.new("RGBA", (radius * 2, radius * 2), (*color, 0))
    layer.putalpha(alpha)
    x = int(center[0] - radius)
    y = int(center[1] - radius)
    tmp = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    tmp.paste(layer, (x, y))
    canvas.alpha_composite(tmp)


def ring_mask(thickness: int = 26, rx: int = 356, ry: int = 150, angle: float = -21.0) -> Image.Image:
    mask = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse((C - rx, C - ry, C + rx, C + ry), fill=255)
    d.ellipse(
        (C - rx + thickness, C - ry + thickness, C + rx - thickness, C + ry - thickness),
        fill=0,
    )
    return mask.rotate(angle, resample=Image.Resampling.BICUBIC, center=(C, C))


def front_half(mask: Image.Image) -> Image.Image:
    """Lower half of an already-rotated ring (the segment passing in front)."""
    half = Image.new("L", (S, S), 0)
    half.paste(mask.crop((0, C, S, S)), (0, C))
    return half


def horizontal_gradient(stops: list[tuple[float, tuple[int, int, int]]], width: int = S) -> Image.Image:
    strip = Image.new("RGB", (width, 1))
    pixels = []
    for x in range(width):
        t = x / (width - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                pixels.append(lerp_rgb(c0, c1, (t - t0) / (t1 - t0)))
                break
        else:
            pixels.append(stops[-1][1])
    strip.putdata(pixels)
    return strip.resize((width, S), Image.Resampling.BILINEAR)


def colorize_mask(mask: Image.Image, rgb: Image.Image, opacity: float = 1.0) -> Image.Image:
    out = rgb.convert("RGBA")
    a = mask
    if opacity < 1.0:
        a = a.point(lambda v: int(v * opacity))
    out.putalpha(a)
    return out


def star_polygon(r_outer: int, r_inner: int, cx: int, cy: int) -> list[tuple[float, float]]:
    pts = []
    for i in range(8):
        angle = -math.pi / 2 + i * math.pi / 4
        r = r_outer if i % 2 == 0 else r_inner * math.sqrt(2)
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return pts


def main() -> None:
    # Deep-space backdrop
    canvas = vertical_gradient(
        S,
        [
            (0.0, (11, 14, 42)),
            (0.5, (16, 11, 42)),
            (1.0, (4, 4, 15)),
        ],
    ).convert("RGBA")

    # Soft nebula glows
    glow_layer(canvas, (C, C - 20), 560, (36, 88, 210), 0.34, 2.4)
    glow_layer(canvas, (760, 770), 430, (118, 58, 210), 0.30, 2.2)
    glow_layer(canvas, (250, 760), 360, (24, 140, 180), 0.18, 2.4)

    # Background dust stars
    dust = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dust)
    for i in range(64):
        x = (i * 379 + 97) % S
        y = (i * 613 + 41) % S
        # Keep the central area mostly clear.
        if math.hypot(x - C, y - C) < 300:
            continue
        radius = 1 if i % 7 else 2
        alpha = 60 + (i * 37) % 100
        tint = (200, 225, 255) if i % 3 else (255, 236, 200)
        dd.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(*tint, alpha))
    canvas.alpha_composite(dust)

    # Orbital ring gradient (cyan -> blue -> violet -> pink -> cyan)
    ring_rgb = horizontal_gradient(
        [
            (0.0, (70, 235, 255)),
            (0.35, (86, 160, 255)),
            (0.68, (170, 108, 255)),
            (1.0, (235, 120, 235)),
        ]
    )

    full_ring = ring_mask()
    back_ring = ImageChops.subtract(full_ring, front_half(full_ring))

    # Back ring glow + body
    back_glow = back_ring.filter(ImageFilter.GaussianBlur(20))
    canvas.alpha_composite(colorize_mask(back_glow, ring_rgb, 0.35))
    canvas.alpha_composite(colorize_mask(back_ring, ring_rgb, 0.78))

    # Central star
    r_outer, r_inner = 302, 90
    star_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(star_mask).polygon(star_polygon(r_outer, r_inner, C, C), fill=255)

    star_glow = star_mask.filter(ImageFilter.GaussianBlur(46))
    gold = Image.new("RGB", (S, S), (255, 206, 112))
    canvas.alpha_composite(colorize_mask(star_glow, gold, 0.55))

    core_glow = star_mask.filter(ImageFilter.GaussianBlur(14))
    ivory = Image.new("RGB", (S, S), (255, 244, 214))
    canvas.alpha_composite(colorize_mask(core_glow, ivory, 0.75))

    # Two-tone faceted star fill
    left = Image.new("L", (S, S), 0)
    ImageDraw.Draw(left).polygon(
        [
            (C, C - r_outer),
            (C - r_inner, C - r_inner),
            (C - r_outer, C),
            (C - r_inner, C + r_inner),
            (C, C + r_outer),
        ],
        fill=255,
    )
    right = ImageChops.subtract(star_mask, left)

    # Left facet: rich gold gradient; right facet: warm ivory gradient.
    star_grad = vertical_gradient(
        S,
        [
            (0.0, (255, 247, 224)),
            (0.45, (255, 217, 130)),
            (1.0, (255, 178, 74)),
        ],
    )
    left_rgb = ImageOps.colorize(
        ImageOps.grayscale(star_grad), black=(196, 118, 28), white=(255, 208, 104)
    )
    right_rgb = ImageOps.colorize(
        ImageOps.grayscale(star_grad), black=(255, 227, 160), white=(255, 252, 240)
    )
    canvas.alpha_composite(colorize_mask(left, left_rgb, 1.0))
    canvas.alpha_composite(colorize_mask(right, right_rgb, 1.0))

    # Bright core at the star's centre
    core = Image.new("L", (S, S), 0)
    ImageDraw.Draw(core).ellipse((C - 86, C - 86, C + 86, C + 86), fill=255)
    core = core.filter(ImageFilter.GaussianBlur(34))
    canvas.alpha_composite(colorize_mask(core, Image.new("RGB", (S, S), (255, 255, 248)), 0.85))

    # Front half of the ring passing over the lower arm
    front = front_half(full_ring)
    front_glow = front.filter(ImageFilter.GaussianBlur(20))
    canvas.alpha_composite(colorize_mask(front_glow, ring_rgb, 0.45))
    canvas.alpha_composite(colorize_mask(front, ring_rgb, 1.0))

    # Crisp highlight along the front ring
    highlight = Image.new("L", (S, S), 0)
    ImageDraw.Draw(highlight).ellipse(
        (C - 356, C - 147, C + 356, C + 147), outline=255, width=5
    )
    highlight = highlight.rotate(-21.0, resample=Image.Resampling.BICUBIC, center=(C, C))
    highlight = ImageChops.multiply(front_half(highlight).filter(ImageFilter.GaussianBlur(2)), front)
    canvas.alpha_composite(colorize_mask(highlight, Image.new("RGB", (S, S), (255, 255, 255)), 0.65))

    # Three small companion stars (triple-star Alpha Centauri motif)
    for (x, y, size, tint) in (
        (268, 376, 34, (130, 240, 255)),
        (776, 430, 28, (208, 170, 255)),
        (612, 742, 30, (255, 228, 160)),
    ):
        halo = Image.new("L", (S, S), 0)
        ImageDraw.Draw(halo).ellipse((x - size * 2, y - size * 2, x + size * 2, y + size * 2), fill=255)
        halo = halo.filter(ImageFilter.GaussianBlur(size * 0.9))
        canvas.alpha_composite(colorize_mask(halo, Image.new("RGB", (S, S), tint), 0.5))
        poly = star_polygon(size, size * 0.28, x, y)
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        canvas.alpha_composite(colorize_mask(m, Image.new("RGB", (S, S), tint), 1.0))

    # Gentle vignette
    v = Image.new("L", (S, S), 0)
    vd = ImageDraw.Draw(v)
    vd.rectangle((0, 0, S, S), fill=88)
    v.paste(0, (120, 120, S - 120, S - 120))
    v = v.filter(ImageFilter.GaussianBlur(150))
    dark = Image.new("RGB", (S, S), (2, 3, 12))
    canvas.alpha_composite(colorize_mask(v, dark, 0.65))

    final = canvas.convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    final.save(OUT, optimize=True)
    print("Wrote", OUT, final.size)


if __name__ == "__main__":
    main()
