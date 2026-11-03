#!/usr/bin/env python3
"""Build a printable interior mood board from a board spec.

    python3 compose.py board/spec.json [--format html,pdf,png,pptx] [-o board/board.html]

Standard library only and no network access, so it runs in locked-down
sandboxes. Image paths in the spec are read relative to the spec file and
embedded into the page, so the finished board.html is a single file that can
be shared, opened anywhere or printed to PDF.

board.html is always written. PDF and PNG are printed from it by a local
Chrome, Edge, Brave or Chromium (export_browser.py); PPTX is an editable
PowerPoint slide (export_pptx.py).

Slots without an image still render: material samples are drawn in code from
their texture and colour, and scenes and furniture show a placeholder.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import math
import mimetypes
import random
import re
import struct
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
TEMPLATE = SCRIPTS.parent / "templates" / "board.html"
FORMATS = ("html", "pdf", "png", "pptx")

# Sheet geometry in mm. templates/board.html and export_pptx.py use the same grid.
SHEET_W, SHEET_H = 420, 297
PAD_TOP, PAD_SIDE, PAD_BOTTOM = 13, 14, 11
COL_GAP, ROW_GAP = 8, 7
COLUMNS = (0.30, 0.26)        # first two columns, as shares of the inner width
FURNITURE_ROW = (45, 82)      # smallest and largest height of the furniture row
FURNITURE_GAP = 5

LIMITS = {"palette": 6, "materials": 8, "scenes": 6, "furniture": 6}
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
TEXTURES = {"wood", "fluted", "marble", "terrazzo", "stone", "concrete",
            "fabric", "boucle", "leather", "carpet", "metal", "paint"}

# Grainy surfaces drawn with SVG noise: base frequency, octaves, strength.
NOISE = {
    "stone": (0.55, 4, 0.45),
    "concrete": (0.9, 4, 0.35),
    "fabric": (1.1, 2, 0.4),
    "boucle": (0.32, 3, 0.6),
    "leather": (0.22, 3, 0.3),
    "carpet": (1.6, 2, 0.55),
    "paint": (0.9, 1, 0.1),
}

# The scene area is a 6 x 6 grid; each entry is (column span, row span).
SCENE_LAYOUTS = {
    1: [(6, 6)],
    2: [(6, 3), (6, 3)],
    3: [(6, 3), (3, 3), (3, 3)],
    4: [(3, 3), (3, 3), (3, 3), (3, 3)],
    5: [(2, 3), (2, 3), (2, 3), (3, 3), (3, 3)],
    6: [(2, 2), (2, 2), (2, 2), (3, 2), (3, 2), (6, 2)],
}


def esc(value) -> str:
    return html.escape(str(value or ""), quote=True)


def rgb(hex_color) -> tuple[int, int, int]:
    digits = str(hex_color or "").strip().lstrip("#")
    if len(digits) == 3:
        digits = "".join(d * 2 for d in digits)
    if len(digits) != 6 or any(d not in "0123456789abcdefABCDEF" for d in digits):
        raise ValueError(f"not a hex colour: {hex_color!r}")
    return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))


def shade(hex_color: str, amount: float) -> str:
    """Mix towards white (amount > 0) or black (amount < 0)."""
    target = 255 if amount > 0 else 0
    return "#%02x%02x%02x" % tuple(
        round(c + (target - c) * abs(amount)) for c in rgb(hex_color))


def image_size(data: bytes) -> tuple[int, int] | None:
    """Pixel size of a PNG, JPEG or WebP, or None for anything else."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF or data[i + 1] == 0xFF:
                i += 1
                continue
            if data[i + 1] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                height, width = struct.unpack(">HH", data[i + 5:i + 9])
                return width, height
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
        return None
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8X":
            return (1 + int.from_bytes(data[24:27], "little"),
                    1 + int.from_bytes(data[27:30], "little"))
        if chunk == b"VP8 ":
            width, height = struct.unpack("<HH", data[26:30])
            return width & 0x3FFF, height & 0x3FFF
        if chunk == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    return None


def furniture_grow(aspect: float) -> float:
    """Share of the furniture row for an image of this width/height, so a sofa outsizes a pouf."""
    return min(max(aspect, 0.6), 2.2)


def furniture_row_mm(aspects: list[float]) -> float:
    """Furniture row height: just tall enough for the tallest piece at its share of the width.
    Height it doesn't need goes to the materials above."""
    if not aspects:
        return FURNITURE_ROW[0]
    row_w = (SHEET_W - 2 * PAD_SIDE) * sum(COLUMNS) + COL_GAP
    usable = row_w - (len(aspects) - 1) * FURNITURE_GAP
    grows = [furniture_grow(a) for a in aspects]
    tallest = max(usable * g / sum(grows) / a for g, a in zip(grows, aspects))
    return min(max(tallest + 7, FURNITURE_ROW[0]), FURNITURE_ROW[1])


def load_spec(path: Path) -> dict:
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        sys.exit(f"Could not read the spec: {error}")

    problems = []
    if not spec.get("title"):
        problems.append("title is required")
    if not spec.get("palette"):
        problems.append("palette needs at least one colour")
    for key, limit in LIMITS.items():
        count = len(spec.get(key) or [])
        if count > limit:
            problems.append(f"{key} has {count} items; the board fits at most {limit}")
    for key in ("palette", "materials"):
        for i, item in enumerate(spec.get(key) or []):
            try:
                item["hex"] = "#%02x%02x%02x" % rgb(item.get("hex"))
            except ValueError as error:
                problems.append(f"{key}[{i}]: {error}")
    for i, item in enumerate(spec.get("materials") or []):
        if not item.get("name"):
            problems.append(f"materials[{i}]: name is required")
    if problems:
        sys.exit("The spec needs fixing:\n  - " + "\n  - ".join(problems))
    return spec


class Composer:
    def __init__(self, base: Path):
        self.base = base
        self.missing: list[str] = []  # slots still waiting for an image
        self.notes: list[str] = []    # other problems worth reporting
        self.furniture_aspects: list[float] = []
        self._ids = 0

    def load(self, rel: str | None, slot: str) -> tuple[str, tuple[int, int] | None] | None:
        """Return (data URI, pixel size) for a usable image, or None."""
        if not rel:
            return None
        path = (self.base / rel).resolve()
        if path.suffix.lower() not in IMAGE_TYPES:
            self.notes.append(f"{slot}: not an image file: {rel}")
        elif not path.is_file():
            self.notes.append(f"{slot}: file not found: {rel}")
        else:
            data = path.read_bytes()
            mime = mimetypes.guess_type(path.name)[0] or "image/png"
            try:
                size = image_size(data)
            except (struct.error, IndexError):  # truncated or unusual file
                size = None
            return f"data:{mime};base64,{base64.b64encode(data).decode()}", size
        self.missing.append(slot)
        return None

    def image(self, rel: str | None, slot: str) -> str | None:
        loaded = self.load(rel, slot)
        return loaded[0] if loaded else None

    def swatch(self, texture: str, hex_color: str, seed: str) -> str:
        """Inline SVG that suggests a material sample in the given colour."""
        self._ids += 1
        uid = f"t{self._ids}"
        if texture not in TEXTURES:
            self.notes.append(f"unknown texture {texture!r} for {seed}; drawn as paint")
            texture = "paint"
        rng = random.Random(f"{seed}|{texture}|{hex_color}")
        dark, light = shade(hex_color, -0.2), shade(hex_color, 0.18)
        defs = marks = ""

        if texture == "wood":
            for i in range(34):
                x = i * 6 + rng.uniform(-2, 2)
                bend = rng.uniform(-6, 6)
                colour = dark if rng.random() < 0.65 else light
                marks += (f'<path d="M{x:.1f} -10 Q{x + bend:.1f} 60 {x:.1f} 100 T{x:.1f} 210" '
                          f'stroke="{colour}" stroke-width="{rng.uniform(0.4, 2.4):.1f}" '
                          f'fill="none" opacity="{rng.uniform(0.25, 0.6):.2f}"/>')
        elif texture == "fluted":
            defs = (f'<linearGradient id="{uid}"><stop offset="0" stop-color="{dark}"/>'
                    f'<stop offset=".5" stop-color="{light}"/><stop offset="1" stop-color="{dark}"/>'
                    f'</linearGradient>')
            marks = "".join(f'<rect x="{x}" width="18" height="200" fill="url(#{uid})"/>'
                            for x in range(0, 200, 18))
        elif texture == "marble":
            vein = shade(hex_color, -0.45)
            defs = f'<filter id="{uid}"><feGaussianBlur stdDeviation="0.6"/></filter>'
            for main in [True] * rng.randint(1, 2) + [False] * rng.randint(3, 5):
                x, y = rng.uniform(-40, 40), rng.uniform(20, 220)
                points = []
                for _ in range(12):
                    points.append((x, y))
                    x += rng.uniform(14, 26)
                    y += rng.uniform(-14, 6)
                # Curve through the midpoints so veins flow rather than zigzag.
                path = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
                for (x1, y1), (x2, y2) in zip(points, points[1:]):
                    path += f" Q{x1:.1f} {y1:.1f} {(x1 + x2) / 2:.1f} {(y1 + y2) / 2:.1f}"
                width = rng.uniform(1.2, 2.4) if main else rng.uniform(0.3, 0.8)
                opacity = rng.uniform(0.45, 0.65) if main else rng.uniform(0.2, 0.4)
                marks += (f'<path d="{path}" stroke="{vein}" fill="none" stroke-linecap="round" '
                          f'stroke-width="{width:.1f}" opacity="{opacity:.2f}" filter="url(#{uid})"/>')
        elif texture == "terrazzo":
            chips = (dark, light, shade(hex_color, -0.4), shade(hex_color, 0.35))
            for _ in range(150):
                cx, cy, r = rng.uniform(0, 200), rng.uniform(0, 200), rng.uniform(1, 5)
                sides = rng.randint(4, 6)
                points = " ".join(
                    f"{cx + r * rng.uniform(0.6, 1.2) * math.cos(2 * math.pi * k / sides):.1f},"
                    f"{cy + r * rng.uniform(0.6, 1.2) * math.sin(2 * math.pi * k / sides):.1f}"
                    for k in range(sides))
                marks += f'<polygon points="{points}" fill="{rng.choice(chips)}" opacity=".85"/>'
        elif texture == "metal":
            defs = (f'<linearGradient id="{uid}" x1="0" y1="0" x2="1" y2="1">'
                    f'<stop offset="0" stop-color="{dark}"/><stop offset=".35" stop-color="{light}"/>'
                    f'<stop offset=".6" stop-color="{hex_color}"/><stop offset=".8" stop-color="{light}"/>'
                    f'<stop offset="1" stop-color="{dark}"/></linearGradient>')
            marks = f'<rect width="200" height="200" fill="url(#{uid})"/>'
            marks += "".join(f'<line x1="0" y1="{y}" x2="200" y2="{y}" stroke="{dark}" opacity=".08"/>'
                             for y in range(0, 200, 3))
        else:
            freq, octaves, strength = NOISE[texture]
            defs = (f'<filter id="{uid}" x="0" y="0" width="100%" height="100%">'
                    f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" '
                    f'numOctaves="{octaves}" seed="{rng.randint(1, 999)}"/>'
                    f'<feColorMatrix type="saturate" values="0"/></filter>')
            marks = (f'<rect width="200" height="200" filter="url(#{uid})" '
                     f'opacity="{strength}" style="mix-blend-mode:multiply"/>')

        return (f'<svg class="swatch" viewBox="0 0 200 200" preserveAspectRatio="xMidYMid slice" '
                f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><defs>{defs}</defs>'
                f'<rect width="200" height="200" fill="{hex_color}"/>{marks}</svg>')

    def palette(self, colours: list[dict]) -> str:
        chips = []
        for colour in colours:
            if colour.get("texture"):
                face = self.swatch(colour["texture"], colour["hex"], colour.get("name", ""))
            else:
                face = f'<span style="background:{colour["hex"]}"></span>'
            chips.append(f'<figure class="chip"><div class="chip-face">{face}</div>'
                         f'<figcaption>{esc(colour.get("name"))}'
                         f'<span>{colour["hex"].upper()}</span></figcaption></figure>')
        return "".join(chips)

    def materials(self, spec: dict) -> str:
        materials = spec.get("materials") or []
        flatlay = spec.get("materials_flatlay") or {}
        src = self.image(flatlay.get("image"), "materials flat-lay")
        if src:
            legend = " · ".join(esc(m["name"]) for m in materials)
            return (f'<img class="flatlay blend" src="{src}" alt="Material samples">'
                    + (f'<p class="legend">{legend}</p>' if legend else ""))
        if flatlay.get("prompt") and not flatlay.get("image"):
            self.missing.append("materials flat-lay (drawn samples shown instead)")

        tiles = []
        for i, material in enumerate(materials, 1):
            src = self.image(material.get("image"), f"material: {material['name']}")
            face = (f'<img src="{src}" alt="">' if src
                    else self.swatch(material.get("texture", "paint"), material["hex"], material["name"]))
            finish = f'<span>{esc(material["finish"])}</span>' if material.get("finish") else ""
            tiles.append(f'<figure class="sample"><div class="sample-face">{face}</div>'
                         f'<figcaption>{esc(material["name"])}{finish}</figcaption></figure>')
        return f'<div class="samples n{len(tiles)}">{"".join(tiles)}</div>'

    def plan(self, spec: dict) -> str:
        plan = spec.get("floor_plan") or {}
        src = self.image(plan.get("image"), "floor plan")
        if not src:
            return ""
        caption = f'<figcaption>{esc(plan["caption"])}</figcaption>' if plan.get("caption") else ""
        return f'<figure class="plan"><img class="blend" src="{src}" alt="Floor plan">{caption}</figure>'

    def scenes(self, scenes: list[dict], palette: list[dict]) -> str:
        tints = [c["hex"] for c in palette]
        out = []
        for i, (scene, (cols, rows)) in enumerate(zip(scenes, SCENE_LAYOUTS.get(len(scenes), []))):
            title = scene.get("title") or f"Scene {i + 1}"
            src = self.image(scene.get("image"), f"scene: {title}")
            span = f"grid-column:span {cols};grid-row:span {rows}"
            if src:
                out.append(f'<figure class="scene" style="{span}">'
                           f'<img src="{src}" alt="{esc(title)}"></figure>')
                continue
            if not scene.get("image"):
                self.missing.append(f"scene: {title}")
            a, b = tints[i % len(tints)], tints[(i + 1) % len(tints)]
            out.append(f'<figure class="scene empty" style="{span};'
                       f'background:linear-gradient(135deg,{a},{b})">'
                       f'<div class="todo"><strong>{esc(title)}</strong>'
                       f'<span>Image to add</span></div></figure>')
        return "".join(out)

    def furniture(self, pieces: list[dict]) -> str:
        out = []
        for piece in pieces:
            name = piece.get("name") or "Furniture"
            loaded = self.load(piece.get("image"), f"furniture: {name}")
            aspect = 1.0
            if loaded:
                src, size = loaded
                if size and size[1]:
                    aspect = size[0] / size[1]
                face = f'<img class="blend" src="{src}" alt="{esc(name)}">'
            else:
                if not piece.get("image"):
                    self.missing.append(f"furniture: {name}")
                face = '<div class="todo"><span>Image to add</span></div>'
            self.furniture_aspects.append(aspect)
            out.append(f'<figure class="piece" style="flex-grow:{furniture_grow(aspect):.2f}">{face}'
                       f'<figcaption>{esc(name)}</figcaption></figure>')
        return "".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a printable mood board from a board spec.")
    parser.add_argument("spec", type=Path, help="path to spec.json")
    parser.add_argument("-f", "--format", default="html",
                        help="comma-separated list of html, pdf, png, pptx (board.html is always written)")
    parser.add_argument("-o", "--out", type=Path, help="output file (default: board.html next to the spec)")
    args = parser.parse_args()
    formats = [f.strip().lower().lstrip(".") for f in args.format.split(",") if f.strip()]
    unknown = [f for f in formats if f not in FORMATS]
    if unknown:
        sys.exit(f"Unknown format: {', '.join(unknown)}. Choose from {', '.join(FORMATS)}.")

    spec = load_spec(args.spec)
    composer = Composer(args.spec.parent)
    plan = composer.plan(spec)
    concept = "".join(f"<p>{esc(p.strip())}</p>"
                      for p in str(spec.get("concept") or "").split("\n\n") if p.strip())
    fills = {
        "PAGE_TITLE": esc(spec.get("project") or spec["title"]),
        "PROJECT": esc(spec.get("project")),
        "TITLE": esc(spec["title"]),
        "CONCEPT": concept,
        "PALETTE": composer.palette(spec["palette"]),
        "MATERIALS": composer.materials(spec),
        "PLAN": plan,
        "SCENES": composer.scenes(spec.get("scenes") or [], spec["palette"]),
        "FURNITURE": composer.furniture(spec.get("furniture") or []),
        "BOARD_CLASS": "" if plan else "no-plan",
    }
    fills["FURNITURE_ROW"] = f"{furniture_row_mm(composer.furniture_aspects):.1f}mm"
    # One pass, so text from the spec can never be read as a placeholder.
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: fills.get(m.group(1), m.group(0)),
                  TEMPLATE.read_text(encoding="utf-8"))

    out = args.out or args.spec.parent / "board.html"
    out.write_text(page, encoding="utf-8")
    print(f"Board written to {out}")
    for note in composer.notes:
        print(f"Note: {note}")
    if composer.missing:
        print("Slots still without an image:")
        for slot in composer.missing:
            print(f"  - {slot}")

    # The exporters sit next to this file; -I and other launchers may leave it off sys.path.
    sys.path.insert(0, str(SCRIPTS))
    for fmt in dict.fromkeys(formats):
        target = out.with_suffix(f".{fmt}")
        if fmt == "pptx":
            from export_pptx import write_pptx
            notes = write_pptx(spec, args.spec.parent, target)
            print(f"PowerPoint written to {target}")
            for note in notes:
                print(f"Note: {note}")
        elif fmt in ("pdf", "png"):
            from export_browser import export
            error = export(out, target, fmt)
            if error:
                print(f"Could not make the {fmt.upper()}: {error}. Open {out.name} in a browser "
                      f"and {'print it to PDF' if fmt == 'pdf' else 'take a screenshot'} instead.")
            else:
                print(f"{fmt.upper()} written to {target}")


if __name__ == "__main__":
    main()
