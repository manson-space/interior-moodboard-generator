"""Material samples drawn as PNG images, for formats that can't take the
SVG samples board.html uses (PowerPoint).

Standard library only: pixels are computed in Python and written with zlib.
"""

from __future__ import annotations

import math
import random
import struct
import zlib


def encode_png(width: int, height: int, pixels: bytearray) -> bytes:
    """Encode 8-bit RGB pixels, row by row, as a PNG file."""
    stride = width * 3
    raw = b"".join(b"\x00" + bytes(pixels[y * stride:(y + 1) * stride]) for y in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


class Noise:
    """Smooth value noise in 0..1 over the unit square."""

    def __init__(self, rng: random.Random, cells: int):
        self.cells = cells
        self.grid = [[rng.random() for _ in range(cells + 1)] for _ in range(cells + 1)]

    def at(self, u: float, v: float) -> float:
        x, y = (u % 1) * self.cells, (v % 1) * self.cells
        i, j = int(x), int(y)
        fx, fy = x - i, y - j
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        g = self.grid
        top = g[j][i] + (g[j][i + 1] - g[j][i]) * fx
        bottom = g[j + 1][i] + (g[j + 1][i + 1] - g[j + 1][i]) * fx
        return top + (bottom - top) * fy


def fractal(rng: random.Random, octaves: int, cells: int):
    layers = [Noise(rng, cells * 2 ** k) for k in range(octaves)]
    weights = [0.5 ** k for k in range(octaves)]
    total = sum(weights)
    return lambda u, v: sum(layer.at(u, v) * w for layer, w in zip(layers, weights)) / total


def _rgb(hex_color: str) -> tuple[int, int, int]:
    digits = hex_color.lstrip("#")
    return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t: float):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _toward(colour, amount: float):
    return _mix(colour, (255, 255, 255) if amount > 0 else (0, 0, 0), abs(amount))


def swatch_png(texture: str, hex_color: str, seed: str, size: int = 224) -> bytes:
    """A square PNG suggesting the material in the given colour."""
    rng = random.Random(f"{seed}|{texture}|{hex_color}")
    base = _rgb(hex_color)
    dark, light = _toward(base, -0.24), _toward(base, 0.2)

    def tone(t: float):
        """0 is dark, 0.5 the base colour, 1 light."""
        t = min(max(t, 0.0), 1.0)
        return _mix(dark, base, t * 2) if t < 0.5 else _mix(base, light, (t - 0.5) * 2)

    fine = fractal(rng, 2, 24)
    if texture == "wood":
        # Fine, uneven grain: two drifting line patterns plus long fibre streaks.
        warp, period = fractal(rng, 3, 3), rng.uniform(34, 48)
        streaks = fractal(rng, 2, 40)
        pick = lambda u, v: tone(0.5 + 0.1 * math.sin((u * period + warp(u * 0.7, v * 0.12) * 6) * math.tau)
                                 + 0.07 * math.sin((u * period * 2.3 + warp(v * 0.1, u) * 4) * math.tau)
                                 + 0.45 * (streaks(u, v * 0.04) - 0.5))
    elif texture == "fluted":
        flutes = 10
        pick = lambda u, v: tone(0.5 + 0.36 * math.cos(math.tau * ((u * flutes) % 1 - 0.5))
                                 + 0.16 * (fine(u, v * 0.1) - 0.5))
    elif texture == "marble":
        swirl, vein = fractal(rng, 5, 2), _toward(base, -0.45)
        angle = rng.uniform(0.6, 1.4)

        def pick(u, v):
            line = abs(math.sin((u * angle + v) * math.pi * 2.4 + swirl(u, v) * 7))
            cloud = _mix(base, light, swirl(v, u) * 0.5)
            return _mix(cloud, vein, (1 - line) ** 12 * 0.8)
    elif texture == "fabric":  # herringbone weave
        def pick(u, v):
            x, y = u * size, v * size
            d = (x + y) if int(x // 14) % 2 else (x - y)
            return tone(0.5 + 0.3 * math.sin(d * math.tau / 5) + 0.3 * (fine(u, v) - 0.5))
    elif texture == "metal":
        streaks = [rng.gauss(0, 0.04) for _ in range(size)]
        pick = lambda u, v: tone(0.3 + 0.5 * (0.5 + 0.5 * math.sin((u + v) * math.pi * 2.2 + 0.6))
                                 + streaks[int(v * size) % size])
    else:  # grainy surfaces: stone, concrete, bouclé, leather, carpet, paint, terrazzo base
        cells, strength = {"stone": (4, 0.9), "concrete": (3, 0.6), "boucle": (12, 1.1),
                           "leather": (3, 0.5), "carpet": (48, 1.0), "terrazzo": (4, 0.2),
                           }.get(texture, (6, 0.14))
        grain = fractal(rng, 3 if texture != "carpet" else 2, cells)
        pick = lambda u, v: tone(0.5 + (grain(u, v) - 0.5) * strength)

    pixels = bytearray(size * size * 3)
    for y in range(size):
        for x in range(size):
            r, g, b = pick(x / size, y / size)
            i = (y * size + x) * 3
            pixels[i:i + 3] = bytes((int(r), int(g), int(b)))

    if texture == "terrazzo":
        chips = [_toward(base, -0.4), _toward(base, 0.35), dark, light]
        for _ in range(size * size // 160):
            cx, cy = rng.uniform(0, size), rng.uniform(0, size)
            rx, ry = rng.uniform(1, 4) * size / 200, rng.uniform(1, 4) * size / 200
            colour = bytes(int(c) for c in rng.choice(chips))
            for y in range(max(0, int(cy - ry)), min(size, int(cy + ry) + 1)):
                for x in range(max(0, int(cx - rx)), min(size, int(cx + rx) + 1)):
                    if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                        i = (y * size + x) * 3
                        pixels[i:i + 3] = colour
    return encode_png(size, size, pixels)
